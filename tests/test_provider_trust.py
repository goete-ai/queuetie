"""15.05: review, pin, revoke and execute exactly approved provider artifacts."""
from dataclasses import replace
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from queuetie.provider_discovery import discover_providers
from queuetie.provider_entry_points import capture_entry_points
from queuetie.provider_registry import build_provider_registry, ProviderBinding, ProviderSelectionError
from queuetie.provider_artifacts import capture_provider_artifact, ArtifactFile
from queuetie.provider_trust import (ProviderTrustStore, ProviderTrustError,
    review_user_directory, user_trust_directory)
from queuetie.provider_authorization import execute_authorized_provider
from queuetie.provider_worker import execute_provider
from queuetie import provider_artifacts as artifacts, provider_authorization as authorization
from test_provider_worker import source

PAIR = {'provider': 'fixture', 'spec': '\ufeff  café 🧠\r\n\t${HOME}\x1b\u202e'}


class ProviderTrustTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='queuetie trust Ω ')
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.project = self.root/'project'; self.project.mkdir()
        self.providers = self.project/'providers'; self.providers.mkdir()
        self.path = self.providers/'fixture.py'; self.path.write_text(source(), encoding='utf-8')
        self.store = ProviderTrustStore(self.root/'user-state', project_root=self.project)

    def candidate(self, root=None, provider='fixture', installed=None):
        self.discovery = discover_providers(additional_roots=[root or self.providers], entry_points=installed)
        return next(c for c in build_provider_registry(self.discovery).candidates
                    if c.provider_id == provider and (installed is None or c.source == 'entry_point'))

    def capture(self, files=(), root=None, project=True, candidate=None):
        return capture_provider_artifact(candidate or self.candidate(root), declared_files=files,
                                       project_root=self.project if project else None)

    def approve(self, artifact=None):
        artifact = artifact or self.capture()
        self.store.approve(artifact, reviewed_fingerprint=artifact.fingerprint)
        return artifact

    def select(self, artifact):
        decision = self.store.authorize(artifact)
        registry = build_provider_registry(self.discovery,
            trust_assertions=[decision.candidate_trust()],
            bindings=[ProviderBinding('fixture', artifact.candidate.candidate_id)])
        return registry.select('fixture')

    def execute(self, artifact=None, selection=None, **options):
        artifact = artifact or self.approve()
        return execute_authorized_provider(selection or self.select(artifact), artifact,
            trust_store=self.store, model_override=PAIR, config={}, **options)

    def fails(self, code, function, *args, **kwargs):
        with self.assertRaises(ProviderTrustError) as caught:
            function(*args, **kwargs)
        self.assertEqual(caught.exception.code, code)

    def test_missing_store_inspection_and_unapproved_decision_create_nothing(self):
        artifact = self.capture()
        self.assertEqual(self.store.inspect()['revision'], 0)
        self.assertFalse(self.store.authorize(artifact).authorized)
        self.assertFalse(Path(self.store.directory).exists())

    def test_pinned_approval_report_and_idempotent_reapproval(self):
        artifact = self.approve()
        before = self.store.inspect()
        self.assertEqual(before['revision'], 1)
        decision = self.store.authorize(artifact)
        self.assertEqual((decision.authorized, decision.scope), (True, 'pinned_artifact'))
        self.assertEqual(decision.candidate_trust().candidate_id, artifact.candidate.candidate_id)
        report = decision.as_dict(); report['context']['provider'] = 'other'
        self.assertEqual(decision.as_dict()['provider'], 'fixture')
        self.approve(artifact)
        self.assertEqual(self.store.inspect(), before)
        self.assertEqual((Path(self.store.directory)/'trust.json').stat().st_mode & 0o777, 0o600)
        self.assertEqual(Path(self.store.directory).stat().st_mode & 0o777, 0o700)

    def test_no_source_bytes_appear_in_reports_or_trust_store(self):
        artifact = self.approve()
        report = json.dumps(artifact.as_dict()) + json.dumps(self.store.inspect())
        self.assertNotIn('class Plugin', report)
        self.assertIn(hashlib.sha256(self.path.read_bytes()).hexdigest(), report)

    def test_review_digest_must_be_exact_and_does_not_create_state(self):
        self.fails('review_mismatch', self.store.approve, self.capture(), reviewed_fingerprint='0'*64)
        self.assertFalse(Path(self.store.directory).exists())

    def test_change_during_user_review_refuses_old_approval(self):
        artifact = self.capture(); self.path.write_text(source(prelude='CHANGED = True'))
        self.fails('artifact_changed', self.store.approve, artifact, reviewed_fingerprint=artifact.fingerprint)
        self.assertFalse(Path(self.store.directory).exists())

    def test_source_change_invalidates_old_and_fresh_snapshots(self):
        artifact = self.approve(); self.path.write_text(source(prelude='UPDATED = True'))
        self.assertEqual(self.store.authorize(artifact).reason, 'artifact_changed')
        fresh = self.capture()
        self.assertEqual(self.store.authorize(fresh).reason, 'approval_changed')
        self.approve(fresh)
        self.assertTrue(self.store.authorize(fresh).authorized)

    def test_declared_helper_and_data_are_bound_and_preserved_exactly(self):
        (self.providers/'helper.py').write_text("VALUE = 'old'\n")
        (self.providers/'data.bin').write_bytes(b'\x00\xff\r\n')
        artifact = self.approve(self.capture(('helper.py', 'data.bin')))
        self.assertEqual(artifact.file_bytes('data.bin'), b'\x00\xff\r\n')
        for name, content in [('helper.py', b"VALUE='new'\n"), ('data.bin', b'changed')]:
            with self.subTest(name=name):
                before = (self.providers/name).read_bytes(); (self.providers/name).write_bytes(content)
                self.assertFalse(self.store.authorize(artifact).authorized)
                (self.providers/name).write_bytes(before)
        self.assertTrue(self.store.authorize(artifact).authorized)

    def test_unapproved_dependency_expansion_changes_pin(self):
        artifact = self.approve()
        (self.providers/'helper.py').write_text('VALUE = 1\n')
        self.assertTrue(self.store.authorize(artifact).authorized)  # unrelated file was not approved/staged
        expanded = self.capture(('helper.py',))
        self.assertEqual(self.store.authorize(expanded).reason, 'approval_changed')

    def test_declaration_order_does_not_change_fingerprint(self):
        (self.providers/'a.py').write_text('A=1'); (self.providers/'b.txt').write_bytes(b'B')
        left = self.capture(('a.py', 'b.txt')); right = self.capture(('b.txt', 'a.py'))
        self.assertEqual(left.fingerprint, right.fingerprint)

    def test_duplicate_and_unsafe_declarations_fail_before_approval(self):
        for names, code in [(('x.py','x.py'), 'duplicate_declaration'), (('../x.py',), 'invalid_relative_path'),
                            (('/x.py',), 'invalid_relative_path'), (('x.so',), 'unsupported_dependency_file'),
                            (('x.pyc',), 'unsupported_dependency_file'), (('a.pth',), 'unsupported_dependency_file'),
                            (('queuetie/fake.py',), 'unsupported_dependency_file'),
                            (('_queuetie_capture_loader.py',), 'unsupported_dependency_file'),
                            (('X.py','x.py'), 'colliding_declarations'), (('x','x/a.py'), 'colliding_declarations')]:
            with self.subTest(names=names): self.fails(code, self.capture, names)

    def test_symlink_provider_and_nested_helper_are_rejected(self):
        outside=self.root/'outside.py'; outside.write_text(source())
        self.path.unlink(); self.path.symlink_to(outside)
        # Use the original candidate capture because discovery intentionally excludes symlink entries.
        self.path.unlink(); self.path.write_text(source()); candidate=self.candidate()
        self.path.unlink(); self.path.symlink_to(outside)
        self.fails('unsafe_or_unavailable_artifact', self.capture, candidate=candidate)
        self.path.unlink(); self.path.write_text(source())
        (self.providers/'nested').symlink_to(self.root, target_is_directory=True)
        self.fails('unsafe_or_unavailable_artifact', self.capture, ('nested/outside.py',))

    def test_retargeted_ancestor_cannot_redirect_approved_artifact(self):
        artifact = self.approve(); old=self.project/'old'; self.providers.rename(old)
        alternate=self.root/'alternate'; alternate.mkdir(); (alternate/'fixture.py').write_text(source())
        self.providers.symlink_to(alternate, target_is_directory=True)
        self.assertFalse(self.store.authorize(artifact).authorized)

    def test_in_place_directory_replacement_needs_new_approval(self):
        artifact = self.approve(); old=self.project/'old'; self.providers.rename(old)
        shutil.copytree(old,self.providers)
        self.assertEqual(self.store.authorize(self.capture()).reason, 'approval_changed')

    def test_copied_project_never_inherits_original_pin(self):
        self.approve(); other=self.root/'copy'; shutil.copytree(self.project,other)
        candidate=self.candidate(other/'providers')
        copied=capture_provider_artifact(candidate, project_root=other)
        self.assertEqual(self.store.authorize(copied).reason, 'provider_untrusted')

    def test_read_result_and_artifact_are_detached_immutable(self):
        artifact=self.approve(); data=self.store.inspect(); data['pins'].clear()
        self.assertTrue(self.store.authorize(artifact).authorized)
        report=artifact.as_dict(); report['manifest']['files'][0]['sha256']='0'*64
        self.assertTrue(self.store.authorize(artifact).authorized)
        with self.assertRaises(AttributeError): artifact.root='bad'

    def test_inconsistent_constructed_snapshot_is_rejected(self):
        artifact=self.approve(); item=artifact.files[0]
        modified=replace(artifact, files=(ArtifactFile(item.path, b'evil', item.mode),))
        self.fails('artifact_integrity_failed', self.store.authorize, modified)

    def test_capture_limit_and_special_files_fail_closed(self):
        self.path.write_bytes(b'x'*(artifacts.ARTIFACT_FILE_MAX_BYTES+1))
        self.fails('artifact_too_large', self.capture)
        self.path.write_text(source()); os.mkfifo(self.providers/'pipe')
        self.fails('unsafe_artifact_file', self.capture, ('pipe',))

    def test_source_changed_during_multifile_capture_is_detected(self):
        real=artifacts.read_relative; calls=0
        def changing(fd,name,**kwargs):
            nonlocal calls
            result=real(fd,name,**kwargs); calls+=1
            if calls==1: self.path.write_text(source(prelude='CHANGED = 1'))
            return result
        with patch.object(artifacts,'read_relative',side_effect=changing):
            self.fails('artifact_changed', self.capture)

    def test_revoke_is_persistent_idempotent_and_works_after_source_disappears(self):
        artifact=self.approve(); self.path.unlink()
        self.store.revoke(artifact); before=self.store.inspect(); self.store.revoke(artifact)
        self.assertEqual(before,self.store.inspect()); self.assertFalse(before['pins'])
        self.path.write_text(source())
        self.assertEqual(self.store.authorize(self.capture()).reason,'approval_revoked')
        self.approve(); self.assertTrue(self.store.authorize(self.capture()).authorized)

    def test_revocation_invalidates_a_previous_selection_before_execution(self):
        artifact=self.approve(); selection=self.select(artifact); self.store.revoke(artifact)
        result=self.execute(artifact, selection)
        self.assertFalse(result.authorization.authorized)
        self.assertEqual(result.authorization.reason,'approval_revoked')
        self.assertEqual(result.worker.resolution.status,'unvalidated'); self.assertIsNone(result.worker.pid)

    def test_content_replacement_after_reviewed_selection_refuses_launch(self):
        artifact=self.approve(); selection=self.select(artifact)
        self.path.write_text(source(prelude="raise AssertionError('unapproved')"))
        result=self.execute(artifact, selection)
        self.assertFalse(result.authorization.authorized); self.assertIsNone(result.worker.pid)

    def test_execute_snapshot_even_when_source_changes_after_authorization(self):
        self.path.write_text(source("return ModelSpecResult({'value': 'approved', 'raw': raw_spec})"))
        artifact=self.approve(); selection=self.select(artifact)
        def race(*args,**kwargs):
            self.path.write_text(source("return ModelSpecResult({'value': 'UNAPPROVED'})"))
            return execute_provider(*args,**kwargs)
        with patch.object(authorization,'execute_provider',side_effect=race):
            result=self.execute(artifact,selection)
        self.assertEqual(result.worker.resolution.status,'valid')
        self.assertEqual(result.worker.resolution.description,{'value':'approved','raw':PAIR['spec']})
        self.assertFalse(self.store.authorize(artifact).authorized)

    def test_declared_helpers_and_data_execute_from_private_capture(self):
        (self.providers/'helper.py').write_text("VALUE = 'helper'\n")
        (self.providers/'data.txt').write_text('exact Ω\n',encoding='utf-8')
        self.path.write_text(source("return ModelSpecResult({'value': helper.VALUE, 'data': Path(__file__).with_name('data.txt').read_text(), 'origin': __file__})",
                                    prelude='import helper\nfrom pathlib import Path'))
        result=self.execute(self.approve(self.capture(('helper.py','data.txt'))))
        self.assertEqual(result.worker.resolution.status,'valid')
        report=result.worker.resolution.description
        self.assertEqual((report['value'],report['data']),('helper','exact Ω\n'))
        self.assertNotIn(str(self.project),report['origin'])
        self.assertFalse(Path(report['origin']).exists())

    def test_undeclared_local_dependency_never_imports_original_project(self):
        marker=self.root/'loaded'; (self.providers/'helper.py').write_text(f"open({str(marker)!r},'w').write('bad')\n")
        self.path.write_text(source(prelude='import helper'))
        result=self.execute()
        self.assertEqual(result.worker.resolution.reason,'missing_dependency'); self.assertFalse(marker.exists())

    def test_captured_worker_removes_ambient_site_packages(self):
        self.path.write_text(source("return ModelSpecResult({'path': sys.path})"))
        result=self.execute(); self.assertEqual(result.worker.resolution.status,'valid')
        self.assertFalse(any('site-packages' in p or p == str(self.project) for p in result.worker.resolution.description['path']))

    def test_failure_and_cancellation_cleanup_staged_files(self):
        seen=[]
        def execute(target,**kwargs):
            seen.append(Path(target.import_root))
            raise RuntimeError('injected before spawn')
        with patch.object(authorization,'execute_provider',side_effect=execute):
            with self.assertRaises(RuntimeError): self.execute()
        self.assertTrue(seen); self.assertFalse(seen[0].exists())
        from queuetie.provider_limits import CancellationToken
        token=CancellationToken(); token.cancel()
        result=self.execute(cancellation=token)
        self.assertEqual(result.worker.resolution.reason,'worker_cancelled')

    def test_project_store_paths_and_symlink_aliases_are_rejected(self):
        self.fails('trust_store_inside_project', ProviderTrustStore,self.project/'state',project_root=self.project)
        alias=self.root/'alias'; alias.symlink_to(self.project,target_is_directory=True)
        self.fails('trust_store_inside_project', ProviderTrustStore,alias/'state',project_root=self.project)
        dangerous=ProviderTrustStore(self.project/'state')
        artifact=self.capture()
        self.fails('trust_store_inside_project',dangerous.approve,artifact,reviewed_fingerprint=artifact.fingerprint)

    def test_project_toml_cannot_self_approve(self):
        (self.project/'queuetie.toml').write_text('[providers]\ntrust_all = true\napproved = ["fixture"]\n')
        (self.project/'trust.json').write_text('{"approved": true}')
        self.assertFalse(self.store.authorize(self.capture()).authorized)
        self.assertFalse(Path(self.store.directory).exists())

    def test_default_user_location_is_captured_and_not_cwd_relative(self):
        self.assertEqual(user_trust_directory(environ={'HOME':str(self.root)}), self.root/'.local/state/queuetie/provider-trust')
        self.assertEqual(user_trust_directory(environ={'XDG_STATE_HOME':str(self.root),'HOME':'relative'}), self.root/'queuetie/provider-trust')
        self.fails('invalid_path',user_trust_directory,environ={'XDG_STATE_HOME':'relative'})
        self.fails('user_home_unavailable',user_trust_directory,environ={})

    def test_malformed_store_never_resets_or_overwrites(self):
        artifact=self.approve(); path=Path(self.store.directory)/'trust.json'; before=path.read_bytes()
        bad=[b'{}', b'{"schema_version":1,"schema_version":1}', b'[]', b'\xff',
             json.dumps(dict(self.store.inspect(),revision=True)).encode(),
             json.dumps(dict(self.store.inspect(),surprise=True)).encode()]
        for raw in bad:
            with self.subTest(raw=raw[:70]):
                path.write_bytes(raw)
                self.fails('malformed_trust_state',self.store.inspect)
                self.fails('malformed_trust_state',self.store.approve,artifact,reviewed_fingerprint=artifact.fingerprint)
                self.assertEqual(path.read_bytes(),raw)
        path.write_bytes(before)

    def test_unknown_nested_manifest_fields_and_forged_fingerprints_are_rejected(self):
        artifact=self.approve(); path=Path(self.store.directory)/'trust.json'; state=self.store.inspect()
        record=next(iter(state['pins'].values())); record['manifest']['unexpected']='bad'
        from queuetie.provider_artifacts import _encode
        record['fingerprint']=hashlib.sha256(_encode(record['manifest'])).hexdigest()
        path.write_text(json.dumps(state))
        self.fails('malformed_trust_state',self.store.inspect)

    def test_state_permissions_and_hardlinks_are_not_silently_repaired(self):
        self.approve(); path=Path(self.store.directory)/'trust.json'
        path.chmod(0o644)
        self.fails('unsafe_state_permissions',self.store.inspect)
        self.assertEqual(path.stat().st_mode&0o777,0o644); path.chmod(0o600)
        os.link(path,Path(self.store.directory)/'link')
        self.fails('unsafe_state_permissions',self.store.inspect)

    def test_store_directory_permissions_are_checked(self):
        self.approve(); directory=Path(self.store.directory); directory.chmod(0o755)
        self.fails('unsafe_state_permissions',self.store.inspect)
        directory.chmod(0o700)

    def test_state_and_lock_symlinks_and_missing_lock_fail_closed(self):
        self.approve(); root=Path(self.store.directory)
        for filename in ('trust.json','trust.lock'):
            original=root/filename; saved=root/(filename+'.saved'); original.rename(saved); original.symlink_to(saved)
            with self.assertRaises(ProviderTrustError): self.store.inspect()
            original.unlink(); saved.rename(original)
        (root/'trust.lock').unlink()
        self.fails('trust_lock_missing',self.store.inspect)

    def test_state_fifo_fails_without_blocking(self):
        self.approve(); path=Path(self.store.directory)/'trust.json'; path.unlink(); os.mkfifo(path,0o600)
        self.fails('unsafe_artifact_file',self.store.inspect)

    def test_replace_failure_preserves_existing_policy_and_removes_temporary(self):
        artifact=self.approve(); before=(Path(self.store.directory)/'trust.json').read_bytes()
        with patch('queuetie.provider_trust.os.replace',side_effect=OSError('injected')):
            self.fails('trust_state_io_failed',self.store.revoke,artifact)
        self.assertEqual((Path(self.store.directory)/'trust.json').read_bytes(),before)
        self.assertFalse(list(Path(self.store.directory).glob('.trust-*')))

    def test_mutable_user_directory_is_an_explicit_distinct_scope(self):
        user=self.root/'user-providers'; user.mkdir(); (user/'fixture.py').write_text(source())
        review=review_user_directory(user,project_root=self.project)
        self.store.approve_directory(review,reviewed_fingerprint=review.fingerprint)
        artifact=self.capture(root=user,project=False)
        self.assertEqual(self.store.authorize(artifact).scope,'user_directory')
        (user/'fixture.py').write_text(source(prelude='UPDATED=1'))
        self.assertEqual(self.store.authorize(self.capture(root=user,project=False)).scope,'user_directory')
        self.store.revoke_directory(review)
        self.assertFalse(self.store.authorize(self.capture(root=user,project=False)).authorized)

    def test_revoked_pin_cannot_fall_back_to_directory_policy(self):
        user=self.root/'user-providers'; user.mkdir(); (user/'fixture.py').write_text(source())
        review=review_user_directory(user)
        self.store.approve_directory(review,reviewed_fingerprint=review.fingerprint)
        artifact=self.approve(self.capture(root=user,project=False)); self.store.revoke(artifact)
        self.assertEqual(self.store.authorize(artifact).reason,'approval_revoked')
        self.approve(artifact); self.assertEqual(self.store.authorize(artifact).scope,'pinned_artifact')

    def test_changed_pin_cannot_fall_back_to_directory_policy(self):
        user=self.root/'user-providers'; user.mkdir(); path=user/'fixture.py'; path.write_text(source())
        review=review_user_directory(user)
        self.store.approve_directory(review,reviewed_fingerprint=review.fingerprint)
        self.approve(self.capture(root=user,project=False)); path.write_text(source(prelude='UPDATED=1'))
        self.assertEqual(self.store.authorize(self.capture(root=user,project=False)).reason,'approval_changed')

    def test_project_root_cannot_be_approved_as_user_directory(self):
        self.fails('project_cannot_be_trusted_user_directory',review_user_directory,self.providers,project_root=self.project)
        review=review_user_directory(self.providers)
        self.fails('project_cannot_be_trusted_user_directory',self.store.approve_directory,review,reviewed_fingerprint=review.fingerprint)

    def test_directory_replacement_and_unsafe_directory_updates_are_rejected(self):
        user=self.root/'user-providers'; user.mkdir(); (user/'fixture.py').write_text(source())
        review=review_user_directory(user); self.store.approve_directory(review,reviewed_fingerprint=review.fingerprint)
        (user/'fixture.py').chmod(0o666)
        self.assertFalse(self.store.authorize(self.capture(root=user,project=False)).authorized)
        old=self.root/'old'; user.rename(old); shutil.copytree(old,user)
        self.assertEqual(self.store.authorize(self.capture(root=user,project=False)).reason,'directory_changed')

    def installed(self, *, package=False):
        site=self.root/'site'; site.mkdir()
        if package:
            folder=site/'sample'; folder.mkdir(); (folder/'__init__.py').write_text('INITIALIZED = True')
            (folder/'impl.py').write_text(source())
            target='sample.impl:plugin'
        else:
            (site/'sample.py').write_text(source()); target='sample:plugin'
        info=site/'sample-1.dist-info'; info.mkdir()
        (info/'METADATA').write_text('Metadata-Version: 2.3\nName: sample\nVersion: 1\nRequires-Dist: not-installed>=1\n')
        (info/'entry_points.txt').write_text(f'[queuetie.providers]\nfixture = {target}\n')
        with patch.object(sys,'path',[str(site)]): installed=capture_entry_points()
        candidate=self.candidate(installed=installed)
        return candidate, site, info

    def test_entry_point_code_and_observed_metadata_are_pinned(self):
        candidate,site,info=self.installed(); artifact=self.approve(self.capture(candidate=candidate))
        result=self.execute(artifact)
        self.assertEqual(result.worker.resolution.status,'valid')
        (site/'sample.py').write_text(source(prelude='CHANGED=1'))
        self.assertFalse(self.store.authorize(artifact).authorized)

    def test_entry_point_dependency_metadata_change_invalidates_capture(self):
        candidate,site,info=self.installed(); artifact=self.approve(self.capture(candidate=candidate))
        with (info/'METADATA').open('a') as f: f.write('Requires-Dist: new-dependency\n')
        self.assertEqual(self.store.authorize(artifact).reason,'metadata_changed')

    def test_package_initializer_must_be_explicitly_declared(self):
        candidate,site,info=self.installed(package=True)
        self.fails('undeclared_package_initializer',self.capture,candidate=candidate)
        artifact=self.approve(self.capture(('sample/__init__.py',),candidate=candidate))
        self.assertEqual(self.execute(artifact).worker.resolution.status,'valid')
        (site/'sample/__init__.py').write_text('CHANGED = True')
        self.assertFalse(self.store.authorize(artifact).authorized)

    def test_concurrent_user_writers_keep_both_approvals(self):
        other=self.providers/'other.py'; other.write_text(source(provider='other'))
        code='''import sys
from pathlib import Path
from queuetie.provider_discovery import discover_providers
from queuetie.provider_registry import build_provider_registry
from queuetie.provider_artifacts import capture_provider_artifact
from queuetie.provider_trust import ProviderTrustStore
root, store, provider=sys.argv[1:]
c=next(c for c in build_provider_registry(discover_providers(additional_roots=[root])).candidates if c.provider_id==provider)
a=capture_provider_artifact(c,project_root=Path(root).parent)
ProviderTrustStore(store,project_root=Path(root).parent).approve(a,reviewed_fingerprint=a.fingerprint)
'''
        processes=[subprocess.Popen([sys.executable,'-B','-c',code,str(self.providers),self.store.directory,name],
            stdout=subprocess.PIPE,stderr=subprocess.PIPE) for name in ('fixture','other')]
        for p in processes:
            out,err=p.communicate(timeout=20); self.assertEqual(p.returncode,0,(out,err))
        state=self.store.inspect(); self.assertEqual(len(state['pins']),2); self.assertEqual(state['revision'],2)

    def test_bundled_trust_is_owned_by_running_installation_not_a_project_name(self):
        from queuetie import provider_discovery as discovery
        package=self.root/'installed/queuetie'; bundled=package/'provider_plugins'; bundled.mkdir(parents=True)
        (bundled/'fixture.py').write_text(source())
        with patch.object(discovery,'_PACKAGE_DIRECTORY',package):
            self.discovery=discover_providers(); candidate=build_provider_registry(self.discovery).candidates[0]
            artifact=capture_provider_artifact(candidate)
            self.assertEqual(self.store.authorize(artifact).scope,'bundled_installation')
            self.fails('bundled_trust_is_installation_owned',self.store.approve,artifact,reviewed_fingerprint=artifact.fingerprint)
        self.assertFalse(self.store.authorize(artifact).authorized)
        lookalike=self.project/'queuetie/provider_plugins'; lookalike.mkdir(parents=True)
        (lookalike/'fixture.py').write_text(source())
        artifact=self.capture(root=lookalike)
        self.assertFalse(self.store.authorize(artifact).authorized)

    def test_user_directory_does_not_authorize_group_writable_helper_parents(self):
        user=self.root/'user-providers'; user.mkdir(); (user/'fixture.py').write_text(source())
        helper=user/'nested';helper.mkdir();(helper/'helper.py').write_text('VALUE=1')
        review=review_user_directory(user);self.store.approve_directory(review,reviewed_fingerprint=review.fingerprint)
        helper.chmod(0o777)
        artifact=self.capture(('nested/helper.py',),root=user,project=False)
        self.assertFalse(self.store.authorize(artifact).authorized)

    def test_source_edit_during_approval_publication_cannot_approve_new_code(self):
        artifact=self.capture(); real=os.replace
        def concurrent(*args,**kwargs):
            self.path.write_text(source(prelude='NEW_CODE=True'))
            return real(*args,**kwargs)
        with patch('queuetie.provider_trust.os.replace',side_effect=concurrent):
            self.approve(artifact)
        self.assertFalse(self.store.authorize(artifact).authorized)
        self.assertEqual(self.store.authorize(self.capture()).reason,'approval_changed')

    def test_noncooperating_trust_edit_aborts_before_replacement(self):
        artifact=self.approve(); path=Path(self.store.directory)/'trust.json'
        original=self.store.inspect(); changed=dict(original,revision=original['revision']+1)
        def inject(data):
            data['pins'].clear(); path.write_text(json.dumps(changed))
        self.fails('trust_state_changed',self.store._mutate,inject)
        self.assertEqual(self.store.inspect(),changed)

    def test_replaced_lock_is_detected_before_state_write(self):
        self.approve(); path=Path(self.store.directory)/'trust.json'; before=path.read_bytes()
        def inject(data):
            data['pins'].clear(); lock=Path(self.store.directory)/'trust.lock'
            lock.rename(lock.with_name('retired.lock'));lock.write_bytes(b'');lock.chmod(0o600)
        self.fails('trust_lock_changed',self.store._mutate,inject)
        self.assertEqual(path.read_bytes(),before)

    def test_directory_approval_does_not_silently_follow_retargeted_symlink(self):
        user=self.root/'user-providers';user.mkdir();(user/'fixture.py').write_text(source())
        review=review_user_directory(user)
        user.rename(self.root/'former-user');user.symlink_to(self.providers,target_is_directory=True)
        with self.assertRaises(ProviderTrustError):
            self.store.approve_directory(review,reviewed_fingerprint=review.fingerprint)
        self.assertFalse(Path(self.store.directory).exists())

    def test_content_identical_file_replacement_keeps_content_pin(self):
        artifact=self.approve(); new=self.providers/'replacement';new.write_bytes(self.path.read_bytes())
        new.chmod(self.path.stat().st_mode&0o777);os.replace(new,self.path)
        self.assertTrue(self.store.authorize(self.capture()).authorized)

    def test_pinned_file_mode_changes_require_review(self):
        artifact=self.approve();self.path.chmod(0o600)
        self.assertFalse(self.store.authorize(artifact).authorized)
        self.assertEqual(self.store.authorize(self.capture()).reason,'approval_changed')

    def test_metadata_discovery_itself_does_not_consult_persistent_trust(self):
        artifact=self.approve();self.store.revoke(artifact)
        with patch.object(ProviderTrustStore,'inspect',side_effect=AssertionError('implicit state read')):
            candidate=self.candidate()
        self.assertFalse(candidate.trusted)

    def test_unicode_normalization_collisions_are_not_staged(self):
        self.fails('colliding_declarations',self.capture,('caf\u00e9.py','cafe\u0301.py'))

    def test_denied_execution_never_leaks_source_or_helper_contents(self):
        artifact=self.approve();selection=self.select(artifact);self.store.revoke(artifact)
        result=self.execute(artifact,selection)
        self.assertEqual(result.worker.stdout,b'');self.assertEqual(result.worker.stderr,b'')
        report=json.dumps(result.authorization.as_dict())
        self.assertNotIn('class Plugin',report);self.assertIsNone(result.worker.resolution.description)

    def test_persisted_pin_revocation_needs_no_source_or_in_memory_artifact(self):
        self.approve();approval_id,=self.store.inspect()['pins']
        shutil.rmtree(self.project)
        reopened=ProviderTrustStore(self.store.directory,project_root=self.project)
        reopened.revoke_approval(approval_id)
        data=reopened.inspect();self.assertFalse(data['pins']);self.assertIn(approval_id,data['denied'])
        reopened.revoke_approval(approval_id);self.assertEqual(data,reopened.inspect())

    def test_persisted_directory_revocation_needs_no_remaining_directory(self):
        directory=self.root/'user-plugins';directory.mkdir()
        review=review_user_directory(directory)
        self.store.approve_directory(review,reviewed_fingerprint=review.fingerprint)
        directory.rmdir()
        self.store.revoke_directory_approval(review.fingerprint)
        self.assertFalse(self.store.inspect()['directories'])

    def test_absent_registration_and_state_do_not_import_plugin_source(self):
        marker=self.root/'loaded'
        self.path.write_text(source(prelude=f"open({str(marker)!r}, 'w').write('bad')"))
        with patch('importlib.import_module',side_effect=AssertionError('import during review')):
            artifact=self.approve();self.store.authorize(artifact);self.store.revoke(artifact)
        self.assertFalse(marker.exists())

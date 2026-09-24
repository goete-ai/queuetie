"""14.05: real lazy resolver, scoped trust, typed failures and host provenance."""
from __future__ import annotations

from dataclasses import FrozenInstanceError, replace
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

from queuetie.config import Config
from queuetie.tracker import Tracker
from queuetie.provider_api import Diagnostic
from queuetie.provider_artifacts import capture_artifact, ArtifactError
from queuetie.provider_configuration import capture_provider_configuration, resolve_provider_configuration
from queuetie.configuration_schema import ProviderConfigurationError
from queuetie.provider_discovery import bundled_provider_directory
from queuetie.provider_limits import CancellationToken
from queuetie.provider_resolution import ProviderResolver, ProviderResolution
from queuetie.provider_results import ModelResolution
from queuetie.provider_trust import UserTrustStore, AuthorizedArtifact, ProviderTrustError
from queuetie import provider_resolution as module

PYTHON = sys.executable
SOURCE = '''from queuetie.provider_api import ModelSpecResult, InvalidModelSpecError, InvalidProviderConfigError
class Plugin:
 api_version=1
 provider_id="example"
 plugin_version="1.0"
 description_schema="example.resolution.v1"
 def parse_model_spec(self, raw_spec, *, config):
  if config.get("bad"): raise InvalidProviderConfigError("unsupported option")
  if raw_spec == "bad": raise InvalidModelSpecError("bad specification")
  return ModelSpecResult({"raw":raw_spec, "settings":dict(config)})
plugin=Plugin()
'''
PAIR = {'provider': 'example', 'spec': '\ufeff  Ω\r\n${UNCHANGED}\t'}


class ProviderResolutionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='qt resolver Ω ')
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.project = self.root / 'project'; self.project.mkdir(mode=0o700)
        self.plugins = self.project / 'plugins'; self.plugins.mkdir(mode=0o700)
        self.user = self.root / 'user'; self.user.mkdir(mode=0o700)
        self.store = UserTrustStore(self.user / 'state', self.project)
        self.provider = self.write(self.plugins / 'example.py', SOURCE)
        self.env = {'HOME': str(self.user), 'XDG_CONFIG_HOME': str(self.user / 'config')}
        self.cfg = self.config()

    def write(self, path, text):
        path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        path.write_bytes(text if isinstance(text, bytes) else text.encode('utf-8'))
        path.chmod(0o600)
        return path

    def config(self, *, invocation=None, user=None):
        return resolve_provider_configuration(project_root=self.project, environment=self.env,
            project={'discovery': {'include_user': False, 'include_entry_points': False,
                                    'directories': ['plugins']}}, invocation=invocation, user=user)

    def resolver(self, cfg=None):
        return ProviderResolver(self.cfg if cfg is None else cfg, self.store)

    def candidate(self, cfg=None, path=None):
        cfg = self.cfg if cfg is None else cfg
        candidates = cfg.registry(cfg.discover()).candidates
        return next(c for c in candidates if c.provider_id == 'example' and
            (path is None or c.as_dict()['candidate']['path'] == str(path)))

    def approve(self, cfg=None, path=None):
        a = capture_artifact(self.candidate(cfg, path), project_root=self.project)
        self.store.approve(a)
        return a

    def assert_outcome(self, result, status, reason, request=PAIR):
        self.assertEqual(result.resolution.status, status, result.to_dict())
        self.assertEqual(result.resolution.reason, reason)
        self.assertEqual(result.resolution.model_override, request)
        self.assertEqual(result.resolution.validation_scope, 'local')
        if status != 'valid': self.assertIsNone(result.resolution.description)
        json.dumps(result.to_dict(), allow_nan=False)

    def test_absence_inspect_skip_are_completely_lazy_even_with_stale_inputs(self):
        def fail(*a, **k): raise AssertionError('unexpected provider/file work')
        with patch.object(type(self.cfg), 'discover', fail), patch.object(type(self.cfg), 'assert_current', fail), \
             patch.object(UserTrustStore, 'snapshot', fail), patch.object(UserTrustStore, 'inspect', fail), \
             patch.object(module, 'capture_artifact', fail), patch.object(AuthorizedArtifact, 'execute', fail):
            for mode in ('resolve', 'inspect', 'skip'):
                r = self.resolver().resolve(None, mode=mode)
                self.assert_outcome(r, 'not_applicable', 'no_override', None)
                self.assertIsNone(r.provenance)
            for mode, reason in (('inspect', 'not_requested'), ('skip', 'validation_skipped')):
                r = self.resolver().resolve(PAIR, mode=mode)
                self.assert_outcome(r, 'unchecked', reason)
                self.assertIsNone(r.provenance)

    def test_unknown_provider_is_unvalidated_not_invalid_and_creates_nothing(self):
        r = self.resolver().resolve({'provider':'missing', 'spec':'raw'})
        self.assert_outcome(r, 'unvalidated', 'provider_missing', {'provider':'missing', 'spec':'raw'})
        self.assertIsNone(r.provenance['artifact'])
        self.assertIsNone(r.provenance['worker'])
        self.assertFalse(self.store.directory.exists())

    def test_existing_unapproved_candidate_is_unvalidated_and_never_loaded(self):
        with patch.object(AuthorizedArtifact, 'execute', side_effect=AssertionError('executed')):
            r = self.resolver().resolve(PAIR)
        self.assert_outcome(r, 'unvalidated', 'provider_untrusted')
        self.assertEqual(r.provenance['assessments'][0]['reason'], 'provider_untrusted')
        self.assertFalse(self.store.directory.exists())

    def test_disabled_candidate_is_not_captured_or_authorized(self):
        cfg = self.config(invocation={'disabled_candidates':[self.candidate().candidate_id]})
        with patch.object(module, 'capture_artifact', side_effect=AssertionError('capture')), \
             patch.object(UserTrustStore, 'snapshot', side_effect=AssertionError('store')):
            r = self.resolver(cfg).resolve(PAIR)
        self.assert_outcome(r, 'unvalidated', 'provider_disabled')

    def test_file_success_exact_raw_and_complete_detached_provenance(self):
        artifact = self.approve()
        r = self.resolver().resolve(PAIR)
        self.assert_outcome(r, 'valid', None)
        self.assertEqual(r.resolution.description, {'raw':PAIR['spec'], 'settings':{}})
        p = r.provenance
        self.assertEqual(p['source'], 'file')
        self.assertEqual(p['artifact'], artifact.as_dict())
        self.assertEqual(p['configuration']['provider_settings_fingerprint'], self.cfg.settings_fingerprint('example'))
        self.assertEqual(p['configuration']['capture_fingerprint'], self.cfg.capture_fingerprint)
        self.assertEqual(r.resolution.plugin.plugin_version, '1.0')
        self.assertEqual(r.resolution.description_schema, 'example.resolution.v1')
        self.assertTrue(p['worker']['cleanup']['leader_reaped'])
        self.assertNotIn('token', p['authorization'])
        self.assertFalse(p['runtime']['runtime_content_verified'])
        data = r.to_dict(); data['model_override']['spec'] = 'changed'
        data['model_resolution']['description']['raw'] = 'changed'
        p['artifact']['files'].clear(); p['selection']['selected'].clear()
        self.assertEqual(r.resolution.model_override, PAIR)
        self.assertEqual(r.resolution.description['raw'], PAIR['spec'])
        self.assertTrue(r.provenance['artifact']['files'])
        with self.assertRaises(FrozenInstanceError): r.stdout = b'changed'

    def test_only_requested_provider_source_is_captured_or_loaded(self):
        bad = self.write(self.plugins/'unrelated.py', 'raise RuntimeError("never import")')
        self.write(self.plugins/'unrelated.provider.json', 'malformed declaration')
        cfg = self.config(invocation={'settings':{'unrelated':{'bad':True}}})
        self.approve(cfg)
        real = module.capture_artifact
        def guarded(c, **kwargs):
            self.assertEqual(c.provider_id, 'example')
            return real(c, **kwargs)
        with patch.object(module, 'capture_artifact', side_effect=guarded):
            self.assert_outcome(self.resolver(cfg).resolve(PAIR), 'valid', None)
        self.assertNotIn('unrelated', sys.modules)
        self.assertTrue(bad.exists())

    def test_same_provider_ambiguity_and_explicit_binding(self):
        other = self.root/'other'; path = self.write(other/'example.py', SOURCE)
        cfg = self.config(invocation={'discovery':{'directories':[str(other)]}})
        self.approve(cfg, self.provider); self.approve(cfg, path)
        self.assert_outcome(self.resolver(cfg).resolve(PAIR), 'plugin_error', 'provider_ambiguous')
        chosen = self.candidate(cfg, path)
        bound = self.config(invocation={'discovery':{'directories':[str(other)]},
                                        'bindings':{'example':chosen.candidate_id}})
        r = self.resolver(bound).resolve(PAIR)
        self.assert_outcome(r, 'valid', None)
        self.assertEqual(r.provenance['selection']['reason'], 'explicit_binding')
        self.assertEqual(r.provenance['artifact']['identity']['root'], str(other))

    def test_binding_does_not_read_other_same_provider_candidates(self):
        other = self.root/'other'; self.write(other/'example.py', SOURCE)
        self.write(other/'example.provider.json', 'broken')
        self.approve()
        cfg = self.config(invocation={'discovery':{'directories':[str(other)]},
                                     'bindings':{'example':self.candidate().candidate_id}})
        real = module.capture_artifact
        with patch.object(module, 'capture_artifact', side_effect=lambda c, **kw: real(c, **kw) if
            c.as_dict()['candidate']['path']==str(self.provider) else self.fail('unselected capture')):
            self.assert_outcome(self.resolver(cfg).resolve(PAIR), 'valid', None)

    def test_stale_mismatched_disabled_and_untrusted_bindings_never_fallback(self):
        self.approve()
        unrelated = self.write(self.plugins/'other.py', SOURCE.replace('"example"','"other"'))
        candidates = self.cfg.registry(self.cfg.discover()).candidates
        other = next(c for c in candidates if c.provider_id=='other')
        for inv, status, reason, detail in (
            ({'bindings':{'example':'file:'+'1'*64}}, 'plugin_error','provider_selection_failed','binding_stale'),
            ({'bindings':{'example':other.candidate_id}}, 'plugin_error','provider_selection_failed','binding_provider_mismatch'),
            ({'bindings':{'example':self.candidate().candidate_id},'disabled_candidates':[self.candidate().candidate_id]},
                'unvalidated','provider_disabled','binding_disabled')):
            with self.subTest(detail=detail):
                r = self.resolver(self.config(invocation=inv)).resolve(PAIR)
                self.assert_outcome(r, status, reason)
                self.assertEqual(r.provenance['selection']['reason'], detail)
                self.assertIsNone(r.provenance['worker'])
        self.store.revoke(self.approve())
        r = self.resolver(self.config(invocation={'bindings':{'example':self.candidate().candidate_id}})).resolve(PAIR)
        self.assert_outcome(r, 'unvalidated', 'provider_untrusted')
        self.assertEqual(r.provenance['selection']['reason'], 'binding_untrusted')

    def test_disappeared_pin_cannot_switch_to_other_approved_candidate(self):
        self.approve()
        other = self.root/'other'; path=self.write(other/'example.py', SOURCE)
        cfg=self.config(invocation={'discovery':{'directories':[str(other)]}})
        self.approve(cfg,path)
        self.provider.unlink()
        r=self.resolver(cfg).resolve(PAIR)
        self.assert_outcome(r,'plugin_error','provider_selection_failed')
        self.assertEqual(r.provenance['selection']['reason'],'trusted_candidate_missing')

    def test_incomplete_discovery_is_failure_not_absence(self):
        self.plugins.chmod(0)
        self.addCleanup(self.plugins.chmod,0o700)
        if os.geteuid()==0:
            # Deterministic capture fault also exercises the same production path
            # under privileged developer runs; non-root qualification uses EACCES.
            from queuetie.provider_discovery import ProviderDiscovery, DiscoveryRoot
            discovery=ProviderDiscovery(str(bundled_provider_directory().parent),
                (DiscoveryRoot(str(bundled_provider_directory()),'bundled',True,'ok'),
                 DiscoveryRoot(str(self.plugins),'file',False,'unreadable')),())
            with patch.object(type(self.cfg),'discover',return_value=discovery): r=self.resolver().resolve(PAIR)
        else: r=self.resolver().resolve(PAIR)
        self.assert_outcome(r,'plugin_error','provider_discovery_failed')
        self.assertEqual(r.provenance['selection']['reason'],'discovery_incomplete')

    def test_invalid_spec_and_selected_plugin_config_failure(self):
        self.approve()
        request={'provider':'example','spec':'bad'}
        self.assert_outcome(self.resolver().resolve(request),'invalid','invalid_model_spec',request)
        cfg=self.config(invocation={'settings':{'example':{'bad':True},'other':{'unused':True}}})
        r=self.resolver(cfg).resolve(PAIR)
        self.assert_outcome(r,'plugin_error','invalid_provider_config')
        self.assertEqual(r.provenance['configuration']['provider_settings_fingerprint'],cfg.settings_fingerprint('example'))
        self.assertIsNotNone(r.resolution.plugin)

    def test_plugin_failure_matrix_never_falls_back(self):
        for source,reason in (
            ('syntax @ error','import_failed'),
            ('import absolutely_missing_dependency','missing_dependency'),
            ('plugin=object()','invalid_plugin_interface'),
            (SOURCE.replace('api_version=1','api_version=99'),'unsupported_api_version'),
            (SOURCE.replace('provider_id="example"','provider_id="other"'),'provider_identity_mismatch'),
            (SOURCE.replace('return ModelSpecResult({"raw":raw_spec, "settings":dict(config)})','raise RuntimeError("DO-NOT-ECHO")'),'plugin_exception'),
            (SOURCE.replace('return ModelSpecResult({"raw":raw_spec, "settings":dict(config)})','return {}'),'invalid_plugin_result'),
        ):
            with self.subTest(reason=reason):
                self.write(self.provider,source);self.approve()
                r=self.resolver().resolve(PAIR)
                self.assert_outcome(r,'plugin_error',reason)
                self.assertEqual(r.provenance['source'],'file')
                self.assertIsNotNone(r.provenance['artifact'])
                self.assertNotIn('DO-NOT-ECHO',json.dumps(r.to_dict()))

    def test_config_changes_before_resolution_do_not_launch(self):
        raw='schema=1\n[providers.discovery]\ninclude_user=false\ninclude_entry_points=false\ndirectories=["plugins"]\n'
        path=self.write(self.project/'queuetie.toml',raw)
        cfg=capture_provider_configuration(project=Config.load(self.project),load_user=False)
        self.approve(cfg);self.write(path,raw+'# changed\n')
        with patch.object(AuthorizedArtifact,'execute',side_effect=AssertionError('launch')):
            r=self.resolver(cfg).resolve(PAIR)
        self.assert_outcome(r,'plugin_error','configuration_changed')
        self.assertEqual(r.provenance['failure']['stage'],'configuration')

    def test_config_changes_during_work_discard_success_and_keep_old_fingerprint(self):
        path=self.write(self.project/'queuetie.toml','schema=1\n[providers.discovery]\ninclude_user=false\ninclude_entry_points=false\ndirectories=["plugins"]\n')
        cfg=capture_provider_configuration(project=Config.load(self.project),load_user=False)
        self.approve(cfg);real=AuthorizedArtifact.execute
        def changed(handle,**kw):
            r=real(handle,**kw);path.write_bytes(path.read_bytes()+b'# newer')
            return r
        with patch.object(AuthorizedArtifact,'execute',changed):r=self.resolver(cfg).resolve(PAIR)
        self.assert_outcome(r,'plugin_error','configuration_changed')
        self.assertEqual(r.provenance['configuration']['capture_fingerprint'],cfg.capture_fingerprint)
        self.assertIsNotNone(r.resolution.plugin)
        self.assertIsNone(r.to_dict()['model_resolution']['description'])
        self.assertFalse(hasattr(r,'execution'))

    def test_changed_helper_and_reapproval_update_provenance(self):
        helper=self.write(self.plugins/'helper.py','VALUE=1\n')
        self.write(self.plugins/'example.provider.json',json.dumps({'schema_version':1,'files':['helper.py']}))
        self.approve();one=self.resolver().resolve(PAIR)
        self.assert_outcome(one,'valid',None)
        self.write(helper,'VALUE=2\n')
        failed=self.resolver().resolve(PAIR)
        self.assert_outcome(failed,'plugin_error','provider_artifact_error')
        self.assertEqual(failed.provenance['failure']['code'],'artifact_changed')
        self.approve();two=self.resolver().resolve(PAIR)
        self.assert_outcome(two,'valid',None)
        self.assertNotEqual(one.provenance['artifact']['fingerprint'],two.provenance['artifact']['fingerprint'])
        self.assertEqual(one.provenance['configuration'],two.provenance['configuration'])

    def test_missing_declaration_dependency_is_artifact_error(self):
        self.approve()
        self.write(self.plugins/'example.provider.json',json.dumps({'schema_version':1,'files':['missing.py']}))
        r=self.resolver().resolve(PAIR)
        self.assert_outcome(r,'plugin_error','provider_artifact_error')
        self.assertEqual(r.provenance['failure']['code'],'artifact_file_missing')
        self.assertIsNone(r.provenance['worker'])

    def test_revocation_and_unsafe_store_are_not_invalid_specifications(self):
        artifact=self.approve();self.store.revoke(artifact)
        r=self.resolver().resolve(PAIR)
        self.assert_outcome(r,'unvalidated','provider_untrusted')
        self.assertEqual(r.provenance['assessments'][0]['reason'],'approval_revoked')
        state=self.store.directory/'provider-trust.json';self.write(state,'{}')
        r=self.resolver().resolve(PAIR)
        self.assert_outcome(r,'plugin_error','provider_trust_error')
        self.assertEqual(r.provenance['failure']['code'],'invalid_trust_state')

    def test_revocation_inside_authorized_execution_discards_result(self):
        artifact=self.approve()
        from queuetie import provider_trust
        real=provider_trust.execute_provider
        def revoke(*args,**kw):
            r=real(*args,**kw);self.store.revoke(artifact);return r
        with patch.object(provider_trust,'execute_provider',side_effect=revoke):r=self.resolver().resolve(PAIR)
        self.assert_outcome(r,'plugin_error','provider_trust_error')
        self.assertEqual(r.provenance['failure']['code'],'approval_revoked')
        self.assertTrue(r.provenance['execution_requested'])
        self.assertIsNone(r.resolution.plugin) # no result escaped the failed authorization handle

    def test_effective_settings_and_plugin_version_fingerprints_change_independently(self):
        self.approve();one=self.resolver().resolve(PAIR)
        cfg=self.config(invocation={'settings':{'example':{'profile':'local'}}})
        two=self.resolver(cfg).resolve(PAIR)
        self.assertEqual(one.provenance['artifact'],two.provenance['artifact'])
        self.assertNotEqual(one.provenance['configuration']['provider_settings_fingerprint'],two.provenance['configuration']['provider_settings_fingerprint'])
        self.write(self.provider,SOURCE.replace('plugin_version="1.0"','plugin_version="2.0"'));self.approve()
        three=self.resolver(cfg).resolve(PAIR)
        self.assertEqual(three.resolution.plugin.plugin_version,'2.0')
        self.assertNotEqual(two.provenance['artifact']['fingerprint'],three.provenance['artifact']['fingerprint'])

    def test_malformed_native_configuration_remains_structural_error(self):
        with self.assertRaises(ProviderConfigurationError): self.config(invocation={'settings':{'example':{'api_key':'NO-ECHO'}}})
        with self.assertRaises(ProviderConfigurationError): self.config(invocation={'trust':True})

    def test_unrelated_settings_are_not_forwarded_or_exposed_in_provenance(self):
        self.approve()
        cfg=self.config(invocation={'settings':{'example':{'choice':1},'other':{'hidden':'not-for-this-provider'}}})
        r=self.resolver(cfg).resolve(PAIR)
        self.assertEqual(r.resolution.description['settings'],{'choice':1})
        self.assertNotIn('not-for-this-provider',json.dumps(r.to_dict()))

    def test_incidental_output_remains_separate_bytes_with_capture_observations(self):
        self.write(self.provider,'import os\nos.write(1,b"\\xfflog")\n'+SOURCE)
        self.approve();r=self.resolver().resolve(PAIR)
        self.assert_outcome(r,'valid',None)
        self.assertEqual(r.stdout,b'\xfflog')
        self.assertEqual(r.provenance['worker']['stdout']['retained_bytes'],4)
        self.assertTrue(r.provenance['worker']['stdout']['complete'])
        self.assertNotIn('log',json.dumps(r.to_dict()))

    def test_pre_cancelled_and_tighter_input_limit_do_not_discover(self):
        token=CancellationToken();token.cancel()
        with patch.object(type(self.cfg),'discover',side_effect=AssertionError('discovery')):
            self.assert_outcome(self.resolver().resolve(PAIR,cancellation=token),'plugin_error','worker_cancelled')
            cfg=self.config(invocation={'limits':{'spec_max_bytes':1}})
            self.assert_outcome(self.resolver(cfg).resolve(PAIR),'plugin_error','worker_input_limit')

    def test_worker_time_limit_propagates_cleanup_and_failure(self):
        self.write(self.provider,'import time\ntime.sleep(30)\n'+SOURCE);self.approve()
        cfg=self.config(invocation={'limits':{'timeout_seconds':0.3}})
        r=self.resolver(cfg).resolve(PAIR)
        self.assert_outcome(r,'plugin_error','worker_timeout')
        self.assertTrue(r.provenance['worker']['cleanup']['leader_reaped'])

    def test_host_keyboard_interrupt_is_not_swallowed(self):
        self.approve()
        with patch.object(AuthorizedArtifact,'execute',side_effect=KeyboardInterrupt), self.assertRaises(KeyboardInterrupt):
            self.resolver().resolve(PAIR)

    def test_source_capture_error_never_becomes_unvalidated_missing(self):
        self.approve()
        with patch.object(module,'capture_artifact',side_effect=ArtifactError('artifact_changed')):
            r=self.resolver().resolve(PAIR)
        self.assert_outcome(r,'plugin_error','provider_artifact_error')

    def test_execution_filesystem_failure_is_typed_and_does_not_echo_exception(self):
        self.approve()
        with patch.object(AuthorizedArtifact,'execute',side_effect=OSError('PRIVATE-PATH-DETAIL')):
            r=self.resolver().resolve(PAIR)
        self.assert_outcome(r,'plugin_error','provider_execution_error')
        self.assertNotIn('PRIVATE-PATH-DETAIL',json.dumps(r.to_dict()))

    def test_report_overflow_discards_description_instead_of_partial_provenance(self):
        self.approve()
        with patch.object(module,'RESOLUTION_MAX_BYTES',2000):r=self.resolver().resolve(PAIR)
        self.assert_outcome(r,'plugin_error','resolution_output_limit')
        self.assertTrue(r.provenance['detail_omitted'])

    def test_invalid_host_requests_modes_and_contexts_are_rejected(self):
        for pair in ({}, {'provider':'example'}, {'provider':'UPPER','spec':'x'}, {'provider':'example','spec':''}):
            with self.subTest(pair=pair),self.assertRaises(ValueError): self.resolver().resolve(pair)
        for mode in ('bad',True,[]):
            with self.subTest(mode=mode),self.assertRaises(ValueError): self.resolver().resolve(PAIR,mode=mode)
        with self.assertRaises(TypeError): self.resolver().resolve(PAIR,cancellation=True)
        with self.assertRaises(TypeError): self.resolver().resolve_task({})
        with self.assertRaises(ValueError): ProviderResolver(self.cfg,UserTrustStore(self.user/'state'))
        with self.assertRaises(TypeError): ProviderResolver({},self.store)

    def test_task_adapter_preserves_metadata_and_does_not_inherit(self):
        env=dict(os.environ,PYTHONPATH=str(Path(__file__).resolve().parents[1]/'src'))
        def run(*args):
            r=subprocess.run([PYTHON,'-B','-m','queuetie','--root',str(self.project),*args,'--json'],
                env=env,capture_output=True,timeout=20)
            self.assertEqual(r.returncode,0,r.stderr)
        run('init');run('add','01.01','--title','Parent','--model-provider','example','--model-spec',PAIR['spec'])
        run('add','01.02','--title','Child','--parent','01.01')
        tracker=Tracker(self.project)
        self.approve();before={p.name:p.read_bytes() for p in self.project.iterdir() if p.is_file()}
        standalone=self.resolver().resolve(PAIR)
        addressed=self.resolver().resolve_task(tracker.tasks['01.01'])
        self.assertEqual(standalone.resolution.to_dict(),addressed.resolution.to_dict())
        self.assert_outcome(self.resolver().resolve_task(tracker.tasks['01.02']),'not_applicable','no_override',None)
        self.assertEqual(before,{p.name:p.read_bytes() for p in self.project.iterdir() if p.is_file()})

    def test_standalone_context_uses_separate_approval(self):
        self.approve()
        cfg=resolve_provider_configuration(environment=self.env,invocation={'discovery':{
            'include_user':False,'include_entry_points':False,'directories':[str(self.plugins)]}})
        store=UserTrustStore(self.user/'state')
        resolver=ProviderResolver(cfg,store)
        self.assert_outcome(resolver.resolve(PAIR),'unvalidated','provider_untrusted')
        candidate=next(c for c in cfg.registry(cfg.discover()).candidates if c.provider_id=='example')
        store.approve(capture_artifact(candidate))
        self.assert_outcome(resolver.resolve(PAIR),'valid',None)

    def test_repeated_calls_do_not_cache_or_persist_results(self):
        self.approve();real=AuthorizedArtifact.execute
        calls=[]
        def run(handle,**kw):calls.append(kw['model_override'].copy());return real(handle,**kw)
        before=self.store.snapshot()
        with patch.object(AuthorizedArtifact,'execute',run):
            a=self.resolver().resolve(PAIR);b=self.resolver().resolve(PAIR)
        self.assertEqual(calls,[PAIR,PAIR]);self.assertEqual(a.resolution.to_dict(),b.resolution.to_dict())
        self.assertEqual(self.store.snapshot(),before)

    def test_user_directory_policy_provenance_is_distinct_from_pinned_trust(self):
        managed=self.user/'providers';path=self.write(managed/'example.py',SOURCE)
        self.provider.unlink()
        cfg=self.config(invocation={'discovery':{'directories':[str(managed)]}})
        self.store.trust_directory(managed)
        result=self.resolver(cfg).resolve(PAIR)
        self.assert_outcome(result,'valid',None)
        self.assertEqual(result.provenance['authorization']['scope'],'user_directory')
        self.assertEqual(result.provenance['authorization']['policy_path'],str(managed))
        self.assertEqual(result.provenance['artifact']['identity']['root'],str(managed))

    def test_bound_worker_rejection_cannot_use_second_trusted_implementation(self):
        self.write(self.provider,SOURCE.replace('provider_id="example"','provider_id="wrong"'))
        self.approve()
        other=self.root/'other';path=self.write(other/'example.py',SOURCE)
        cfg=self.config(invocation={'discovery':{'directories':[str(other)]},
                                     'bindings':{'example':self.candidate().candidate_id}})
        self.approve(cfg,path)
        real=AuthorizedArtifact.execute;seen=[]
        def execute(handle,**kw):
            seen.append(handle.artifact.identity['root']);return real(handle,**kw)
        with patch.object(AuthorizedArtifact,'execute',execute):r=self.resolver(cfg).resolve(PAIR)
        self.assert_outcome(r,'plugin_error','provider_identity_mismatch')
        self.assertEqual(seen,[str(self.plugins)])

    def test_competitor_capture_failure_cannot_establish_automatic_uniqueness(self):
        self.approve()
        other=self.root/'other';path=self.write(other/'example.py',SOURCE)
        cfg=self.config(invocation={'discovery':{'directories':[str(other)]}})
        self.approve(cfg,path)
        self.write(other/'example.provider.json','invalid json')
        with patch.object(AuthorizedArtifact,'execute',side_effect=AssertionError('fallback')):
            r=self.resolver(cfg).resolve(PAIR)
        self.assert_outcome(r,'plugin_error','provider_artifact_error')
        self.assertEqual(r.provenance['failure']['code'],'invalid_artifact_declaration')

    def test_unavailable_resolution_still_checks_final_configuration_generation(self):
        path=self.write(self.project/'queuetie.toml','schema=1\n[providers.discovery]\ninclude_user=false\ninclude_entry_points=false\ndirectories=["plugins"]\n')
        cfg=capture_provider_configuration(project=Config.load(self.project),load_user=False)
        real=type(cfg).discover
        def changed(c):
            r=real(c);path.write_text(path.read_text()+'# changed');return r
        with patch.object(type(cfg),'discover',changed):r=self.resolver(cfg).resolve({'provider':'missing','spec':'raw'})
        self.assert_outcome(r,'plugin_error','configuration_changed',{'provider':'missing','spec':'raw'})
        self.assertEqual(r.provenance['selection']['reason'],'provider_missing')

    def test_real_cancellation_during_parser_propagates_and_reaps(self):
        entered=self.root/'parser-entered'
        source=SOURCE.replace('return ModelSpecResult({"raw":raw_spec, "settings":dict(config)})',
            'from pathlib import Path; import time\n  Path('+repr(str(entered))+').write_text("entered")\n  time.sleep(30)\n  return ModelSpecResult({})')
        self.write(self.provider,source);self.approve()
        token=CancellationToken();seen=[];stop=threading.Event()
        def cancel():
            while not stop.wait(0.01):
                if entered.exists():seen.append(True);token.cancel();return
        thread=threading.Thread(target=cancel);thread.start()
        try:r=self.resolver().resolve(PAIR,cancellation=token)
        finally:stop.set();thread.join(timeout=5)
        self.assertFalse(thread.is_alive());self.assertTrue(seen)
        self.assert_outcome(r,'plugin_error','worker_cancelled')
        self.assertTrue(r.provenance['worker']['cleanup']['leader_reaped'])

    def test_real_source_change_during_parser_discards_interpretation(self):
        entered=self.root/'parser-entered';release=self.root/'parser-release'
        source=SOURCE.replace('return ModelSpecResult({"raw":raw_spec, "settings":dict(config)})',
            'from pathlib import Path; import time\n  Path('+repr(str(entered))+').write_text("entered")\n  while not Path('+repr(str(release))+').exists(): time.sleep(0.01)\n  return ModelSpecResult({"would_be":"valid"})')
        self.write(self.provider,source);self.approve()
        stop=threading.Event();seen=[]
        def change():
            while not stop.wait(0.01):
                if entered.exists():
                    self.provider.write_text(source+'# new generation\n');release.write_text('release');seen.append(True);return
        thread=threading.Thread(target=change);thread.start()
        try:r=self.resolver().resolve(PAIR)
        finally:stop.set();release.touch();thread.join(timeout=5)
        self.assertFalse(thread.is_alive());self.assertTrue(seen)
        self.assert_outcome(r,'plugin_error','provider_trust_error')
        self.assertEqual(r.provenance['failure']['code'],'artifact_changed')
        self.assertNotIn('would_be',json.dumps(r.to_dict()))

    def test_tight_output_limit_is_enforced_by_selected_worker(self):
        self.write(self.provider,SOURCE.replace('return ModelSpecResult({"raw":raw_spec, "settings":dict(config)})',
            'return ModelSpecResult({"data":"x"*4096})'))
        self.approve();cfg=self.config(invocation={'limits':{'result_max_bytes':1024}})
        r=self.resolver(cfg).resolve(PAIR)
        self.assert_outcome(r,'plugin_error','worker_output_limit')
        self.assertTrue(r.provenance['worker']['cleanup']['leader_reaped'])

    def test_no_authorization_objects_or_code_bytes_in_json_report(self):
        self.approve();r=self.resolver().resolve(PAIR)
        data=json.dumps(r.to_dict())
        self.assertNotIn(SOURCE,data)
        self.assertNotIn('provider-trust.json',data)
        self.assertNotIn('"token"',data)
        self.assertEqual(r.provenance['artifact']['dependency_scope'],'declared_files_only')
        self.assertEqual(r.provenance['artifact']['runtime_scope'],'running_python_stdlib_and_queuetie')

    def test_unapproved_malformed_lookalike_cannot_hide_trusted_provider(self):
        self.approve()
        other=self.root/'other';path=self.write(other/'example.py','broken source')
        self.write(other/'example.provider.json','invalid declaration')
        cfg=self.config(invocation={'discovery':{'directories':[str(other)]}})
        real=module.capture_artifact
        def guarded(candidate,**kw):
            self.assertNotEqual(candidate.as_dict()['candidate']['path'],str(path))
            return real(candidate,**kw)
        with patch.object(module,'capture_artifact',side_effect=guarded):
            self.assert_outcome(self.resolver(cfg).resolve(PAIR),'valid',None)

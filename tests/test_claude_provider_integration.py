"""18.02 bundled discovery, real captured workers and public conformance checks."""
from collections import Counter
from copy import deepcopy
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from claude_provider_support import ROOT, FIXTURES, CASES, SUITES, spec, WORKER_GUARD, GUARD_RECEIPT
from queuetie.provider_artifacts import ArtifactError, capture_artifact, recheck_artifact
from queuetie.provider_configuration import resolve_provider_configuration
from queuetie.provider_conformance import check_provider, read_suite
from queuetie.provider_discovery import bundled_provider_directory
from queuetie.provider_limits import CancellationToken
from queuetie.provider_resolution import ProviderResolver
from queuetie.provider_trust import UserTrustStore, AuthorizedArtifact
from queuetie import provider_worker
from path_fixtures import installation_directory
from model_cli_workflow_support import harness_timeout


class ClaudeProviderIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='qt claude provider ')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name); self.root.chmod(0o700)
        self.store = UserTrustStore(self.root/'trust')

    def resolver(self, **settings):
        layer = {'discovery':{'include_user':False,'include_entry_points':False}}
        layer.update(settings)
        cfg = resolve_provider_configuration(invocation=layer)
        return ProviderResolver(cfg, self.store)

    def resolve(self, raw='claude-opus-4-6', config=None, resolver=None):
        service = resolver or self.resolver(settings={'claude':{} if config is None else config})
        return service.resolve({'provider':'claude','spec':raw})

    def auth(self):
        return self.resolver().prepare_provider('claude')[1]

    def copied_package(self):
        package = installation_directory(self.root/'installation'); package.mkdir()
        shutil.copytree(bundled_provider_directory(), package/'provider_plugins')
        return package

    def cli(self, *args, expected=0):
        home = self.root/'home'; home.mkdir(exist_ok=True, mode=0o700)
        env = dict(os.environ, PYTHONPATH=str(ROOT/'src'), HOME=str(home),
                   XDG_CONFIG_HOME=str(home/'config'), XDG_STATE_HOME=str(home/'state'),
                   PYTHONDONTWRITEBYTECODE='1', PIP_NO_INDEX='1')
        result = subprocess.run([sys.executable,'-B','-m','queuetie',*map(str,args),'--json'],
                                cwd=self.root,env=env,capture_output=True,text=True,
                                timeout=harness_timeout(args, default=180))
        self.assertEqual(result.returncode,expected,result.stdout+result.stderr)
        self.assertEqual(result.stderr if expected==0 else result.stdout,'')
        return json.loads(result.stdout if expected==0 else result.stderr)

    def test_bundled_discovery_is_metadata_only_and_has_no_helper_candidates(self):
        cfg = self.resolver().configuration
        with patch('builtins.__import__', wraps=__import__) as imports, \
             patch('queuetie.provider_artifacts.read_relative', side_effect=AssertionError('source read')):
            discovered = cfg.discover()
        candidates = [c for c in discovered.candidates if c.provider_id=='claude']
        self.assertEqual(len(candidates),1)
        self.assertEqual(candidates[0].source,'bundled')
        self.assertEqual(Path(candidates[0].path), bundled_provider_directory()/'claude.py')
        self.assertFalse(any(c.provider_id.startswith('claude_') for c in discovered.candidates))
        self.assertFalse(any('provider_plugins' in str(c.args[0]) or c.args[0]=='claude' for c in imports.call_args_list))
        self.assertFalse(self.store.directory.exists())

    def test_capture_includes_declaration_and_all_revisioned_data(self):
        auth = self.auth(); artifact = auth.artifact
        self.assertEqual(artifact.identity['source'],'bundled')
        self.assertEqual({f.path for f in artifact.files}, {
            'claude.py','claude.provider.json','claude_data/capabilities.json',
            'claude_data/description-schema.json','claude_data/sources.json'})
        self.assertEqual(auth.decision.scope,'bundled_installation')
        self.assertEqual(recheck_artifact(artifact).fingerprint, artifact.fingerprint)
        self.assertFalse(self.store.directory.exists())

    def test_real_bundled_worker_raw_provenance_silence_and_cleanup(self):
        raw = ' \r\n'+spec(effort='high')+'\t'
        result = self.resolve(raw)
        self.assertEqual(result.resolution.status,'valid')
        self.assertEqual(result.resolution.description['raw_spec'],raw)
        self.assertEqual(result.resolution.model_override,{'provider':'claude','spec':raw})
        self.assertEqual(result.provenance['source'],'bundled')
        self.assertEqual(result.provenance['authorization']['scope'],'bundled_installation')
        worker = result.provenance['worker']
        self.assertIs(type(worker['pid']),int); self.assertNotEqual(worker['pid'],os.getpid())
        self.assertEqual(worker['returncode'],0); self.assertEqual(worker['phase'],'parse')
        self.assertTrue(worker['cleanup']['leader_reaped']); self.assertEqual(worker['cleanup']['errors'],[])
        self.assertEqual(result.stdout,b''); self.assertEqual(result.stderr,b'')
        self.assertFalse(self.store.directory.exists())

    def test_loaded_interface_uses_real_worker_without_model_request(self):
        result = self.auth().inspect()
        self.assertEqual(result.inspection.status,'loaded')
        self.assertEqual(result.inspection.plugin.plugin_version,'1.0.0')
        self.assertEqual(result.inspection.plugin.description_schema,'queuetie.claude.model.v1')
        self.assertEqual(result.phase,'inspect'); self.assertNotEqual(result.pid,os.getpid())
        self.assertEqual((result.stdout,result.stderr),(b'',b''))

    def test_every_worker_eligible_fixture_through_public_conformance_twice(self):
        authorization = self.auth(); ids = []; pids = []
        for path in SUITES:
            report = check_provider(authorization,read_suite(path),repeats=2,timeout_seconds=300).to_dict()
            with self.subTest(suite=path.name):
                self.assertTrue(report['passed'],report)
                self.assertTrue(report['complete']); self.assertIsNone(report['stopped_reason'])
                self.assertEqual(report['executed_attempts'],2*report['expected_cases'])
                for case in report['cases']:
                    ids.append(case['id'])
                    self.assertTrue(case['passed']); self.assertEqual(case['issues'],[])
                    self.assertEqual(len({run['result_sha256'] for run in case['runs']}),1)
                    for run in case['runs']:
                        pids.append(run['worker_pid'])
                        self.assertEqual((run['stdout_bytes'],run['stderr_bytes']),(0,0))
                        self.assertEqual(run['worker_returncode'],0)
        index = json.loads((FIXTURES/'conformance-index.json').read_text())
        self.assertEqual(Counter(ids),Counter(row['case_id'] for row in index['mapped']))
        self.assertEqual(len(ids),348); self.assertEqual(len(pids),696)
        self.assertTrue(all(type(pid) is int and pid!=os.getpid() for pid in pids))
        self.assertEqual(len(set(pids)),696)
        self.assertFalse(self.store.directory.exists())

    def test_invalid_spec_and_configuration_keep_distinct_worker_outcomes(self):
        for raw, config, status, reason, code in [
            ('{"model":"claude-opus-4-6","effort":"xhigh"}',{},'invalid','invalid_model_spec','claude.unsupported_effort'),
            ('bad!', {'unknown_model_policy':'no'},'plugin_error','invalid_provider_config','claude.config_value'),
            ('future-model',{'unknown_model_policy':'reject'},'invalid','invalid_model_spec','claude.unknown_model'),
        ]:
            result = self.resolve(raw,config)
            self.assertEqual((result.resolution.status,result.resolution.reason),(status,reason))
            self.assertIsNone(result.resolution.description)
            self.assertEqual([d.code for d in result.resolution.diagnostics],[reason,code])
            self.assertEqual(result.provenance['worker']['returncode'],0)

    def test_worker_ignores_poisoned_environment_and_local_client_files(self):
        home = self.root/'poison'; (home/'.claude').mkdir(parents=True)
        (home/'.claude/settings.json').write_text('model = "do-not-use"\nnot valid toml\n')
        (home/'.claude/credentials.json').write_text('SYNTHETIC-DO-NOT-READ')
        (self.root/'.claude').mkdir(); (self.root/'.claude/settings.json').write_text('bad')
        env = {'HOME':str(home),'CLAUDE_CONFIG_DIR':str(home/'.claude'),'CLAUDE_CODE_MODEL':'do-not-use',
               'ANTHROPIC_MODEL':'do-not-use','ANTHROPIC_API_KEY':'SYNTHETIC-UNUSED',
               'CLAUDE_CODE_EFFORT_LEVEL':'none'}
        service = self.resolver(); raw = spec(effort='high')
        with patch.dict(os.environ,env), patch.object(provider_worker.subprocess,'Popen',wraps=subprocess.Popen) as launches:
            result = self.resolve(raw,resolver=service)
        self.assertEqual(result.resolution.status,'valid')
        self.assertEqual(result.resolution.description['requested']['model'],'claude-opus-4-6')
        actual = launches.call_args.kwargs['env']
        self.assertEqual(set(actual),{'HOME','TMPDIR','PATH','LANG'})
        self.assertNotEqual(actual['HOME'], str(home))
        self.assertNotIn('SYNTHETIC',json.dumps(result.to_dict()))

    def test_import_and_parse_under_positive_controlled_offline_worker_guards(self):
        command = provider_worker._worker_command
        def guarded(*args):
            argv = command(*args)
            i = argv.index('-c') + 1
            marker = 'from queuetie.provider_worker_process import main\n'
            self.assertIn(marker,argv[i])
            argv[i] = argv[i].replace(marker, marker + WORKER_GUARD + '\n')
            return argv
        with patch.object(provider_worker,'_worker_command',side_effect=guarded):
            for raw, config, status in [
                (spec(effort='high'),{},'valid'),
                ('future/model',{},'valid'),
                ('bad!',{},'invalid'),
                ('claude-opus-4-6',{'unknown_model_policy':'bad'},'plugin_error'),
            ]:
                with self.subTest(raw=raw,config=config):
                    result = self.resolve(raw,config)
                    self.assertEqual(result.resolution.status,status,result.to_dict())
                    self.assertEqual(result.stderr,GUARD_RECEIPT)
                    self.assertEqual(result.stdout,b'')
                    self.assertEqual(result.provenance['worker']['returncode'],0)

    def test_damaged_packaged_table_is_plugin_failure_not_request_rejection(self):
        package = self.copied_package()
        (package/'provider_plugins/claude_data/capabilities.json').write_text('{}')
        with patch('queuetie.provider_discovery._PACKAGE_DIRECTORY',package):
            result = self.resolve()
        self.assertEqual((result.resolution.status,result.resolution.reason),('plugin_error','import_failed'))
        self.assertIsNone(result.resolution.description)

    def test_missing_declaration_entry_cannot_fall_back_to_live_package_data(self):
        package = self.copied_package()
        declaration = package/'provider_plugins/claude.provider.json'
        data = json.loads(declaration.read_text()); data['files'].remove('claude_data/capabilities.json')
        declaration.write_text(json.dumps(data))
        self.assertTrue((package/'provider_plugins/claude_data/capabilities.json').exists())
        with patch('queuetie.provider_discovery._PACKAGE_DIRECTORY',package):
            result = self.resolve()
        self.assertEqual((result.resolution.status,result.resolution.reason),('plugin_error','import_failed'))
        self.assertIsNone(result.resolution.description)

    def test_revisioned_data_change_invalidates_captured_artifact(self):
        package = self.copied_package()
        with patch('queuetie.provider_discovery._PACKAGE_DIRECTORY',package):
            artifact = self.auth().artifact
            path = package/'provider_plugins/claude_data/capabilities.json'
            path.write_bytes(path.read_bytes()+b'\n')
            with self.assertRaises(ArtifactError) as raised: recheck_artifact(artifact)
            self.assertEqual(raised.exception.code,'artifact_changed')

    def test_symlinked_capability_data_is_rejected_before_worker_launch(self):
        package = self.copied_package(); path = package/'provider_plugins/claude_data/capabilities.json'
        data = self.root/'other.json'; data.write_bytes(path.read_bytes()); path.unlink(); path.symlink_to(data)
        with patch('queuetie.provider_discovery._PACKAGE_DIRECTORY',package), \
             patch.object(AuthorizedArtifact,'execute',side_effect=AssertionError('executed')):
            result = self.resolve()
        self.assertEqual(result.resolution.status,'plugin_error')
        self.assertEqual(result.resolution.reason,'provider_artifact_error')
        self.assertIsNone(result.provenance['worker'])

    def test_disabled_provider_and_unrequested_resolution_never_load_plugin(self):
        candidate = next(c for c in self.resolver().configuration.discover().candidates if c.provider_id=='claude')
        resolver = self.resolver(disabled_candidates=[candidate.candidate_id])
        with patch.object(AuthorizedArtifact,'execute',side_effect=AssertionError('executed')):
            result = self.resolve(resolver=resolver)
            self.assertEqual((result.resolution.status,result.resolution.reason),('unvalidated','provider_disabled'))
            for mode in ('skip','inspect'):
                result = self.resolver().resolve({'provider':'claude','spec':'bad!'},mode=mode)
                self.assertEqual(result.resolution.status,'unchecked'); self.assertIsNone(result.provenance)

    def test_cancel_before_worker_is_not_a_valid_description(self):
        token = CancellationToken(); token.cancel()
        with patch.object(provider_worker.subprocess,'Popen',side_effect=AssertionError('launched')):
            result = self.resolver().resolve({'provider':'claude','spec':'claude-opus-4-6'},cancellation=token)
        self.assertEqual(result.resolution.reason,'worker_cancelled'); self.assertIsNone(result.resolution.description)

    def test_untrusted_project_lookalike_cannot_replace_bundled_claude(self):
        external = self.root/'external'; external.mkdir()
        (external/'claude.py').write_text('raise RuntimeError("must not import")\n')
        resolver = self.resolver(discovery={'directories':[str(external)],'include_user':False,'include_entry_points':False})
        result = self.resolve(resolver=resolver)
        self.assertEqual(result.resolution.status,'valid')
        self.assertEqual(result.provenance['source'],'bundled')
        self.assertFalse(result.provenance['selection']['explicit_external_replacement'])
        self.assertFalse(self.store.directory.exists())

    def test_public_standalone_valid_warning_and_strict_failure(self):
        result = self.cli('model','describe','--provider','claude','--spec','claude-opus-4-6')
        self.assertEqual(result['data']['model_resolution']['status'],'valid')
        warning = self.cli('model','describe','--provider','claude','--spec','future/model','--strict')
        self.assertEqual(warning['data']['model_resolution']['diagnostics'][0]['code'],'claude.unknown_model')
        rejected = self.cli('model','describe','--provider','claude','--spec','bad!','--strict',expected=2)
        self.assertEqual(rejected['error']['code'],'model_validation_failed')
        self.assertFalse((self.root/'TASKS.md').exists())

    def test_public_providers_conformance_cli_with_real_bundled_provider(self):
        result = self.cli('providers','--no-project','--no-user-config','--no-user-directory',
                          '--no-entry-points','--trust-store',self.store.directory,
                          'check','claude','--suite',SUITES[0],'--timeout','300')
        self.assertTrue(result['data']['conformance']['passed'])
        self.assertEqual(result['data']['conformance']['executed_attempts'],116)
        self.assertFalse(self.store.directory.exists())

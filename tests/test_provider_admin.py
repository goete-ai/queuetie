"""15.07 public administration: real CLI, no implicit execution or trust writes."""
from __future__ import annotations

from contextlib import redirect_stdout, redirect_stderr
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from queuetie.cli import main, build_parser, PROVIDER_ACTIONS
from queuetie.config import Config, DEFAULT_FILES
from queuetie.provider_admin import ProviderAdministration
from queuetie.provider_configuration import capture_provider_configuration
from queuetie.provider_discovery import bundled_provider_directory
from queuetie.provider_trust import UserTrustStore, ProviderTrustError
from queuetie.shell_completion import suggest
from path_fixtures import installation_directory, reported

ROOT = Path(__file__).resolve().parents[1]
SOURCE = '''from queuetie.provider_api import ModelSpecResult, InvalidModelSpecError
class Plugin:
 api_version=1
 provider_id="demo_admin"
 plugin_version="1.0.0"
 description_schema="demo_admin.model.v1"
 def parse_model_spec(self, raw_spec, *, config):
  if raw_spec == 'bad': raise InvalidModelSpecError('bad specification')
  return ModelSpecResult({'raw':raw_spec})
plugin=Plugin()
'''


def corpus():
    return {'schema_version':1,'provider':'demo_admin','identity':{
        'api_version':1,'provider_id':'demo_admin','plugin_version':'1.0.0','description_schema':'demo_admin.model.v1'},
        'cases':[{'id':'positive','spec':'ok','config':{},'expect':{
            'status':'valid','reason':None,'description':{'raw':'ok'},'diagnostics':[]}},
            {'id':'negative','spec':'bad','config':{},'expect':{
                'status':'invalid','reason':'invalid_model_spec','description':None,'diagnostics':[
                    {'code':'invalid_model_spec','message':'bad specification','severity':'error'}]}}]}


class ProviderAdminTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='qt provider admin ')
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name); self.base.chmod(0o700)
        self.project = self.base/'project'; self.project.mkdir(mode=0o700)
        self.plugins = self.project/'plugins'; self.plugins.mkdir(mode=0o700)
        self.home = self.base/'home'; self.home.mkdir(mode=0o700)
        self.trust = self.home/'trust'
        self.file = self.plugins/'demo_admin.py'; self.file.write_text(SOURCE)
        self.marker = self.base/'IMPORTED'
        self.write_config()
        self.environment = patch.dict(os.environ, {'HOME':str(self.home), 'XDG_CONFIG_HOME':str(self.home/'config'),
                                                    'XDG_STATE_HOME':str(self.home/'state')})
        self.environment.start(); self.addCleanup(self.environment.stop)

    def write_config(self, **settings):
        values = {'discovery':{'directories':['plugins'], 'include_user':False, 'include_entry_points':False}}
        values.update(settings)
        config = Config(self.project, dict(DEFAULT_FILES), providers=values)
        config.config_file.write_text(config.text())

    def call(self, *args, code=0, raw=False, root=True, user=True, human=False, trust=True):
        argv = ['--root',str(self.project)] if root else []
        argv += ['providers']
        if trust: argv += ['--trust-store',str(self.trust)]
        if user: argv += ['--no-user-config']
        argv += list(map(str,args))
        if not human: argv += ['--json']
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            try: actual = main(argv)
            except SystemExit as error: actual = error.code
        self.assertEqual(actual,code,out.getvalue()+err.getvalue())
        self.assertEqual(err.getvalue() if code==0 else out.getvalue(),'')
        if human or raw: return out.getvalue(),err.getvalue()
        doc = json.loads(out.getvalue() if code==0 else err.getvalue())
        self.assertEqual(doc['schema_version'],1);self.assertEqual(doc['command'],'providers')
        self.assertEqual(doc['ok'],code==0);self.assertEqual(doc['exit_code'],code)
        return doc['data'] if code==0 else doc['error']

    def review(self):
        return self.call('show','demo_admin','--review')['artifact']

    def approve(self):
        a=self.review()
        return self.call('approve','demo_admin','--candidate',a['identity']['candidate_id'],
                         '--fingerprint',a['fingerprint'])

    def tree(self, path):
        return {str(p.relative_to(path)):p.read_bytes() for p in path.rglob('*') if p.is_file()}

    def test_list_never_reads_source_or_imports_or_creates_state(self):
        self.file.write_text('open('+repr(str(self.marker))+',"w").write("imported")\ninvalid syntax !!!')
        before=self.tree(self.project)
        with patch('queuetie.provider_admin.capture_artifact',side_effect=AssertionError('source read')):
            report=self.call('list')
        self.assertFalse(self.marker.exists());self.assertFalse(self.trust.exists())
        self.assertEqual(self.tree(self.project),before)
        self.assertTrue(report['metadata_only']);self.assertFalse(report['trust_verified'])
        self.assertEqual(next(row for row in report['candidates'] if row['candidate']['provider_id']=='demo_admin')['trust_observation']['state'],'untrusted')
        self.assertEqual(report['interpreter']['executable'],sys.executable)

    def test_empty_standalone_inventory_needs_no_tracker(self):
        self.file.unlink()
        # 17.02 ships Codex: retain the empty-inventory case with an actually empty install.
        package=installation_directory(self.base/'empty-install');(package/'provider_plugins').mkdir(parents=True)
        with patch('queuetie.provider_discovery._PACKAGE_DIRECTORY',package):
            report=self.call('list','--no-project','--no-user-directory','--no-entry-points',root=False)
        self.assertEqual(report['candidates'],[]);self.assertFalse(self.trust.exists())
        self.assertIsNone(report['project_root']);self.assertEqual(len(report['discovery']['roots']),1)

    def test_metadata_only_approved_pin_is_explicitly_not_verified(self):
        pin=self.approve();before=self.tree(self.trust)
        self.file.write_text('UNREADABLE SYNTAX !!!')
        with patch('queuetie.provider_artifacts.read_relative',side_effect=AssertionError('source read')):
            report=self.call('list')
        row=next(row for row in report['candidates'] if row['candidate']['provider_id']=='demo_admin')
        self.assertTrue(row['selected_preview']);self.assertEqual(row['trust_observation']['verification'],'not_checked')
        self.assertEqual(row['trust_observation']['approval_key'],pin['result']['key'])
        self.assertEqual(before,self.tree(self.trust))
        self.assertEqual(self.call('show','demo_admin','--load',code=2)['details']['reason'],'artifact_changed')

    def test_unknown_show_is_inspection_but_load_and_check_fail(self):
        data=self.call('show','absent')
        self.assertEqual(data['providers']['absent']['reason'],'provider_missing')
        for action,extra in [('show',['--load']),('check',[])]:
            with self.subTest(action=action):
                error=self.call(action,'absent',*extra,code=2)
                self.assertEqual(error['details']['reason'],'provider_missing')
        self.assertFalse(self.trust.exists())

    def test_review_names_exact_source_helper_scope_without_executing(self):
        (self.plugins/'helper.py').write_text('CONST=1')
        (self.plugins/'demo_admin.provider.json').write_text(json.dumps({'schema_version':1,'files':['helper.py']}))
        self.file.write_text('open('+repr(str(self.marker))+',"w").write("BAD")\n'+SOURCE)
        artifact=self.review()
        self.assertEqual({f['path'] for f in artifact['files']},{'demo_admin.py','helper.py','demo_admin.provider.json'})
        self.assertFalse(self.marker.exists());self.assertFalse(self.trust.exists())
        self.assertEqual(artifact['identity']['project_root'],reported(self.project))

    def test_approval_requires_complete_explicit_scope_and_fingerprint(self):
        cid=self.review()['identity']['candidate_id']
        for options in [[],['demo_admin'],['demo_admin','--candidate',cid],
                        ['demo_admin','--candidate',cid,'--fingerprint','invalid']]:
            with self.subTest(options=options):
                self.assertEqual(self.call('approve',*options,code=2)['code'],'invalid_arguments')
        self.assertFalse(self.trust.exists())

    def test_changed_review_fingerprint_publishes_no_approval(self):
        a=self.review();self.file.write_text(SOURCE+'\n# changed\n')
        error=self.call('approve','demo_admin','--candidate',a['identity']['candidate_id'],
                        '--fingerprint',a['fingerprint'],code=2)
        self.assertEqual(error['code'],'conflict');self.assertFalse(self.trust.exists())

    def test_approval_changes_only_user_state_and_is_idempotent(self):
        before=self.tree(self.project);first=self.approve();second=self.approve()
        self.assertTrue(first['result']['changed']);self.assertFalse(second['result']['changed'])
        self.assertEqual(self.tree(self.project),before)
        self.assertEqual(first['artifact'],second['artifact'])
        self.assertEqual((self.trust/'provider-trust.json').stat().st_mode&0o777,0o600)

    def test_unapproved_load_and_binding_do_not_authorize(self):
        cid=self.review()['identity']['candidate_id']
        self.file.write_text('open('+repr(str(self.marker))+',"w").write("BAD")\n'+SOURCE)
        error=self.call('show','demo_admin','--load','--candidate',cid,code=2)
        self.assertEqual(error['details']['reason'],'binding_untrusted')
        self.assertFalse(self.marker.exists());self.assertFalse(self.trust.exists())

    def test_loaded_show_never_parses_and_output_stays_separate(self):
        self.file.write_text('print("INCIDENTAL-ONLY")\n'+SOURCE.replace("  if raw_spec",'  open('+repr(str(self.marker))+',"w").write("PARSED")\n  if raw_spec'))
        self.approve();before=self.tree(self.trust)
        report=self.call('show','demo_admin','--load')
        self.assertEqual(report['inspection']['status'],'loaded');self.assertFalse(report['inspection']['parser_called'])
        self.assertFalse(self.marker.exists());self.assertGreater(report['worker']['stdout']['bytes'],0)
        self.assertNotIn('INCIDENTAL-ONLY',json.dumps(report));self.assertEqual(self.tree(self.trust),before)
        self.assertNotIn('model_override',report['inspection']);self.assertIsNone(report['conformance'])

    def test_interface_check_and_conformance_have_distinct_claims(self):
        self.approve();report=self.call('check','demo_admin')
        self.assertTrue(report['passed']);self.assertEqual(report['check_scope'],'interface_only')
        path=self.base/'suite.json';path.write_text(json.dumps(corpus()))
        report=self.call('check','demo_admin','--suite',path)
        self.assertEqual(report['check_scope'],'conformance');self.assertTrue(report['conformance']['passed'])
        self.assertEqual(report['conformance']['executed_attempts'],4)

    def test_failed_conformance_is_one_error_document_with_complete_report(self):
        self.approve();data=corpus();data['cases'][0]['expect']['description']={'raw':'wrong'}
        path=self.base/'suite.json';path.write_text(json.dumps(data))
        error=self.call('check','demo_admin','--suite',path,code=2)
        self.assertEqual(error['details']['reason'],'provider_check_failed')
        report=error['details']['report']['conformance'];self.assertTrue(report['complete']);self.assertFalse(report['passed'])
        self.assertEqual(report['executed_attempts'],4)

    def test_bad_or_wrong_provider_corpus_never_starts_worker(self):
        path=self.base/'suite.json';path.write_text('{}')
        with patch('queuetie.provider_trust.AuthorizedArtifact.inspect',side_effect=AssertionError('load')), \
             patch('queuetie.provider_conformance.check_provider',side_effect=AssertionError('parse')):
            self.call('check','demo_admin','--suite',path,code=2)
            data=corpus();data['provider']='other';data['identity']['provider_id']='other'
            path.write_text(json.dumps(data))
            self.assertEqual(self.call('check','demo_admin','--suite',path,code=2)['details']['reason'],'suite_provider_mismatch')
        self.assertFalse(self.trust.exists())

    def test_malformed_interface_and_import_error_are_structured(self):
        for source,reason in [('raise RuntimeError("DO NOT ECHO ME")','import_failed'),
                              (SOURCE.replace('api_version=1','api_version=2'),'unsupported_api_version'),
                              (SOURCE.replace('*, config','config=None'),'invalid_plugin_interface')]:
            self.file.write_text(source);self.approve()
            error=self.call('show','demo_admin','--load',code=2)
            self.assertEqual(error['details']['report']['inspection']['reason'],reason)
            self.assertNotIn('DO NOT ECHO ME',json.dumps(error))

    def test_revocation_blocks_future_load_and_never_reapproves(self):
        pin=self.approve()
        self.call('revoke','--approval',pin['result']['key'],user=False)
        self.assertEqual(self.call('list','--provider','demo_admin')['candidates'][0]['trust_observation']['state'],'revoked')
        self.assertEqual(self.call('show','demo_admin','--load',code=2)['details']['reason'],'provider_untrusted')
        self.assertFalse(self.call('revoke','--approval',pin['result']['key'],user=False)['result']['changed'])

    def test_revoke_record_survives_missing_source_and_invalid_project_toml(self):
        pin=self.approve();shutil.rmtree(self.plugins);(self.project/'queuetie.toml').write_text('INVALID[')
        result=self.call('revoke','--approval',pin['result']['key'],user=False)
        self.assertTrue(result['result']['changed']);self.assertEqual(result['artifact'],pin['artifact'])

    def test_revoke_by_candidate_uses_stored_scope_not_current_files(self):
        pin=self.approve();self.file.unlink()
        result=self.call('revoke','demo_admin','--candidate',pin['artifact']['identity']['candidate_id'],user=False)
        self.assertTrue(result['result']['changed'])

    def test_unknown_revoke_key_does_not_create_store(self):
        error=self.call('revoke','--approval','0'*64,user=False,code=2)
        self.assertEqual(error['details']['reason'],'approval_missing');self.assertFalse(self.trust.exists())

    def test_revoke_key_rejects_wrong_project_without_writing(self):
        pin=self.approve();before=self.tree(self.trust)
        error=self.call('revoke','--approval',pin['result']['key'],'--no-project',root=False,user=False,code=2)
        self.assertEqual(error['details']['reason'],'approval_project_mismatch');self.assertEqual(before,self.tree(self.trust))

    def test_directory_policy_is_separate_explicit_scope(self):
        directory=self.base/'user_plugins';directory.mkdir(mode=0o700)
        result=self.call('approve','--trust-directory',directory,user=False)
        self.assertEqual(result['scope'],'user_directory');self.assertTrue(result['result']['changed'])
        listing=self.call('list');self.assertEqual(listing['directory_policies'][0]['path'],reported(directory))
        self.call('revoke','--trust-directory',directory,user=False)
        self.assertTrue(self.call('list')['directory_policies'][0]['revoked'])

    def test_project_directory_and_mixed_scope_operations_rejected(self):
        self.call('approve','--trust-directory',self.plugins,user=False,code=2)
        for action in ('approve','revoke'):
            self.assertEqual(self.call(action,'demo_admin','--trust-directory',self.home,user=False,code=2)['code'],'invalid_arguments')
        self.assertFalse(self.trust.exists())

    def test_two_approved_candidates_are_ambiguous_until_explicitly_bound(self):
        first=self.approve();other=self.project/'other';other.mkdir();(other/self.file.name).write_text(SOURCE)
        self.write_config(discovery={'directories':['plugins','other'],'include_user':False,'include_entry_points':False})
        rows=self.call('list')['candidates'];cid=next(r['candidate']['candidate_id'] for r in rows if r['candidate']['root']==reported(other))
        a=self.call('show','demo_admin','--review','--candidate',cid)['artifact']
        self.call('approve','demo_admin','--candidate',cid,'--fingerprint',a['fingerprint'])
        self.assertEqual(self.call('show','demo_admin')['providers']['demo_admin']['reason'],'provider_ambiguous')
        self.assertEqual(self.call('show','demo_admin','--load',code=2)['details']['reason'],'provider_ambiguous')
        result=self.call('show','demo_admin','--load','--candidate',first['artifact']['identity']['candidate_id'])
        self.assertEqual(result['selection']['reason'],'explicit_binding')

    def test_disabled_and_stale_bindings_never_fall_back(self):
        pin=self.approve();cid=pin['artifact']['identity']['candidate_id']
        self.write_config(disabled_candidates=[cid])
        row=self.call('show','demo_admin')['candidates'][0];self.assertTrue(row['disabled']);self.assertFalse(row['selected_preview'])
        self.assertEqual(self.call('show','demo_admin','--load','--candidate',cid,code=2)['details']['reason'],'binding_disabled')
        self.assertEqual(self.call('show','demo_admin','--load','--candidate','file:'+'0'*64,code=2)['details']['reason'],'binding_stale')

    def test_bundled_candidates_cannot_be_externally_approved(self):
        package=installation_directory(self.base/'installation');bundle=package/'provider_plugins';bundle.mkdir(parents=True)
        (bundle/'demo_admin.py').write_text(SOURCE)
        with patch('queuetie.provider_discovery._PACKAGE_DIRECTORY',package):
            data=self.call('list');row=next(r for r in data['candidates'] if r['candidate']['source']=='bundled')
            self.assertEqual(row['trust_observation']['state'],'bundled_installation')
            cid=row['candidate']['candidate_id'];a=self.call('show','demo_admin','--review','--candidate',cid)['artifact']
            error=self.call('approve','demo_admin','--candidate',cid,'--fingerprint',a['fingerprint'],code=2)
            self.assertEqual(error['details']['reason'],'bundled_approval_not_applicable')
        self.assertFalse(self.trust.exists())

    def test_trust_store_cannot_be_in_project_and_malformed_store_is_not_reset(self):
        error=self.call('list','--trust-store',self.project/'trust',trust=False,code=2)
        self.assertEqual(error['details']['reason'],'project_controlled_trust_store')
        self.approve();path=self.trust/'provider-trust.json';path.write_bytes(b'invalid')
        self.call('list',code=2);self.assertEqual(path.read_bytes(),b'invalid')

    def test_human_metadata_escapes_terminal_and_bidi_paths(self):
        weird=self.project/'escape\x1b[31m\u202e';weird.mkdir();(weird/'strange.py').write_text('BROKEN')
        # Existing configuration forbids control-containing discovery paths, so
        # inject a bounded captured discovery observation to test the renderer.
        from queuetie.provider_admin import _human
        data=self.call('list');data['discovery']['roots'][0]['path']=str(weird)
        out=io.StringIO()
        with redirect_stdout(out): _human(data)
        self.assertNotIn('\x1b',out.getvalue());self.assertNotIn('\u202e',out.getvalue())
        self.assertIn('\\u001b',out.getvalue());self.assertIn('\\u202e',out.getvalue())

    def test_help_and_completion_never_discover_or_read_state(self):
        with patch('queuetie.provider_admin._operate',side_effect=AssertionError('operation')):
            for action in ('',*PROVIDER_ACTIONS):
                with self.subTest(action=action),redirect_stdout(io.StringIO()),self.assertRaises(SystemExit) as e:
                    main(['providers',*([action] if action else []),'--help'])
                self.assertEqual(e.exception.code,0)
        with patch('queuetie.shell_completion.Tracker',side_effect=AssertionError('tracker')):
            self.assertEqual(set(suggest(['providers',''])),set(PROVIDER_ACTIONS))
            self.assertIn('--load',suggest(['providers','show','--']))
            self.assertEqual(suggest(['providers','show','demo_admin','']),[])
            self.assertEqual(suggest(['providers','check','demo_admin','--repeats','']),['2','3','4','5'])
        self.assertFalse(self.trust.exists())

    def test_fresh_process_help_and_completion_import_no_provider_modules(self):
        script = '''import sys
class Guard:
 def find_spec(self,fullname,path=None,target=None):
  if fullname.startswith('queuetie.provider_'): raise RuntimeError('provider module imported')
sys.meta_path.insert(0,Guard())
from queuetie.shell_completion import suggest
assert 'check' in suggest(['providers',''])
from queuetie.cli import main
main(['providers','show','--help'])
'''
        process=subprocess.run([sys.executable,'-B','-c',script],env=dict(os.environ,PYTHONPATH=str(ROOT/'src')),
                               text=True,capture_output=True,timeout=20)
        self.assertEqual(process.returncode,0,process.stderr)

    def test_invalid_mode_combinations_fail_before_reading_configuration(self):
        cases=[('show','demo_admin','--load','--review'),('check','demo_admin','--timeout','1'),
               ('check','demo_admin','--suite','absent','--timeout','nan'),('list','--include-optional'),
               ('list','--provider','Bad/Name'),('revoke','--approval','0'*64,'--provider-directory','/tmp')]
        with patch('queuetie.provider_admin._configuration',side_effect=AssertionError('config read')):
            for args in cases:
                with self.subTest(args=args):self.assertEqual(self.call(*args,code=2)['code'],'invalid_arguments')
        self.assertFalse(self.trust.exists())

    def test_repeated_candidate_and_fingerprint_options_are_not_last_wins(self):
        cid=self.review()['identity']['candidate_id']
        self.assertEqual(self.call('show','demo_admin','--candidate',cid,'--candidate',cid,code=2)['code'],'invalid_arguments')
        self.assertEqual(self.call('approve','demo_admin','--candidate',cid,'--fingerprint','0'*64,'--fingerprint','0'*64,code=2)['code'],'invalid_arguments')

    def test_user_config_and_invocation_directories_load_without_a_project(self):
        config=self.home/'config.toml'
        config.write_text('schema=1\n[providers.discovery]\ninclude_user=false\ninclude_entry_points=false\ndirectories=['+json.dumps(str(self.plugins))+']\n')
        data=self.call('list','--no-project','--user-config',config,root=False,user=False)
        self.assertEqual({row['candidate']['provider_id'] for row in data['candidates']},{'claude','codex','deepseek','demo_admin','grok','kimi'});self.assertIsNone(data['project_root'])
        config.write_text('schema=1\n[providers]\ntrust_store="/bad"\n')
        self.call('list','--no-project','--user-config',config,root=False,user=False,code=2)

    def test_provider_commands_leave_existing_tracker_bytes_unchanged(self):
        with redirect_stdout(io.StringIO()):
            self.assertEqual(main(['--root',str(self.project),'init']),0)
            self.assertEqual(main(['--root',str(self.project),'add','--title','raw','--model-provider','missing','--model-spec','opaque']),0)
        before=self.tree(self.project)
        pin=self.approve();self.call('list');self.call('show','demo_admin','--load');self.call('check','demo_admin')
        self.call('revoke','--approval',pin['result']['key'],user=False)
        self.assertEqual(self.tree(self.project),before)

    def test_late_configuration_change_discards_loaded_result(self):
        self.approve()
        from queuetie.provider_trust import AuthorizedArtifact
        original=AuthorizedArtifact.inspect
        def changed(handle,**options):
            result=original(handle,**options)
            path=self.project/'queuetie.toml';path.write_text(path.read_text()+'\n# changed\n')
            return result
        with patch.object(AuthorizedArtifact,'inspect',changed):
            error=self.call('show','demo_admin','--load',code=2)
        self.assertEqual(error['code'],'conflict');self.assertEqual(error['details']['reason'],'configuration_changed')

    def test_late_revocation_discards_loaded_result(self):
        pin=self.approve()
        from queuetie.provider_trust import AuthorizedArtifact
        original=AuthorizedArtifact.inspect
        def changed(handle,**options):
            result=original(handle,**options)
            handle._store.revoke_approval(pin['result']['key'])
            return result
        with patch.object(AuthorizedArtifact,'inspect',changed):
            error=self.call('show','demo_admin','--load',code=2)
        self.assertEqual(error['details']['reason'],'approval_revoked')

    def test_loaded_checks_follow_effective_user_worker_limits(self):
        self.file.write_text('import time\ntime.sleep(30)\n'+SOURCE);self.approve()
        self.write_config(limits={'timeout_seconds':0.15})
        error=self.call('show','demo_admin','--load',code=2)
        self.assertEqual(error['details']['report']['inspection']['reason'],'worker_timeout')
        self.assertTrue(error['details']['report']['worker']['cleanup']['leader_reaped'])

    def test_reports_are_detached_and_bounded(self):
        cfg=capture_provider_configuration(project=Config.load(self.project),load_user=False)
        admin=ProviderAdministration(cfg,UserTrustStore(self.trust,self.project))
        data=admin.metadata();data['candidates'].clear()
        self.assertEqual({row['candidate']['provider_id'] for row in admin.metadata()['candidates']},{'claude','codex','deepseek','demo_admin','grok','kimi'})
        with patch('queuetie.provider_admin.ADMIN_MAX_BYTES',10):
            error=self.call('list',code=2)
        self.assertEqual(error['details']['reason'],'json_too_large')

    def test_interrupt_and_output_pipe_use_existing_cli_contract(self):
        with patch('queuetie.provider_admin._operate',side_effect=KeyboardInterrupt):
            error=self.call('list',code=130)
        self.assertEqual(error['code'],'interrupted')
        with patch('queuetie.provider_admin._human',side_effect=BrokenPipeError):
            self.assertEqual(self.call('list',human=True),('',''))

    def test_directory_revocation_cannot_claim_to_revoke_bundled_installation(self):
        error=self.call('revoke','--trust-directory',bundled_provider_directory(),user=False,code=2)
        self.assertEqual(error['details']['reason'],'bundled_approval_not_applicable')
        self.assertFalse(self.trust.exists())

    def test_directories_before_and_after_action_are_both_retained(self):
        other=self.base/'other';other.mkdir(mode=0o700)
        (other/'other.py').write_text('unread source')
        # Clear project locations so both candidates must come from CLI options.
        self.write_config(discovery={'directories':[], 'include_user':False, 'include_entry_points':False})
        report=self.call('--provider-directory',self.plugins,'list','--provider-directory',other)
        self.assertEqual({row['candidate']['provider_id'] for row in report['candidates']},{'claude','codex','deepseek','demo_admin','grok','kimi','other'})
        self.assertFalse(self.trust.exists())

    def test_repeated_authority_selectors_are_rejected_across_action_boundary(self):
        for flag in ('--trust-store','--user-config'):
            for args in [(flag,self.trust,flag,self.trust,'list'),(flag,self.trust,'list',flag,self.trust)]:
                with self.subTest(flag=flag,args=args),patch('queuetie.provider_admin._configuration',side_effect=AssertionError('read')):
                    error=self.call(*args,user=False,trust=False,code=2)
                    self.assertEqual(error['code'],'invalid_arguments')
        self.assertFalse(self.trust.exists())

    def test_unknown_directory_revocation_does_not_create_store(self):
        directory=self.base/'missing-policy'
        report=self.call('revoke','--trust-directory',directory,user=False)
        self.assertFalse(report['result']['changed']);self.assertFalse(self.trust.exists())

    def test_malformed_record_identity_has_structured_error_not_type_crash(self):
        self.approve()
        from queuetie.provider_trust import _json,_hash
        path=self.trust/'provider-trust.json';state=json.loads(path.read_text())
        pin=next(iter(state['approvals'].values()));identity=pin['artifact']['identity']
        identity['candidate_id']=[]
        pin['artifact']['fingerprint']=_hash(_json({'identity':identity,'files':pin['artifact']['files']}))
        key=_hash(_json({k:identity[k] for k in ('provider','candidate_id','project_root')}))
        state['approvals']={key:pin};path.write_text(json.dumps(state));before=path.read_bytes()
        error=self.call('list',code=2)
        self.assertEqual(error['details']['reason'],'invalid_trust_state')
        self.assertEqual(path.read_bytes(),before)

    def test_revocation_receipt_cannot_name_a_different_concurrent_approval(self):
        pin=self.approve();store=UserTrustStore(self.trust,self.project)
        cfg=capture_provider_configuration(project=Config.load(self.project),load_user=False)
        admin=ProviderAdministration(cfg,store);original=UserTrustStore.revoke_approval
        def changed(store_,key,**options):
            self.file.write_text(SOURCE+'\n# new reviewed generation\n')
            store.approve(admin.review('demo_admin',None))
            return original(store_,key,**options)
        with patch.object(UserTrustStore,'revoke_approval',changed):
            error=self.call('revoke','--approval',pin['result']['key'],user=False,code=2)
        self.assertEqual(error['details']['reason'],'approval_changed')
        current=store.snapshot()['approvals'][pin['result']['key']]
        self.assertFalse(current['revoked'])
        self.assertNotEqual(current['artifact']['fingerprint'],pin['artifact']['fingerprint'])

"""16.02: optional model interpretation on captured, already-decided reports."""
from contextlib import redirect_stdout, redirect_stderr
import fcntl
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from queuetie.cli import main
from queuetie.config import Config
from queuetie.model_inspection import resolve_model_report
from queuetie.operations import initialize, add_task, edit_task, done_task, change_state
from queuetie.removal import remove_tasks
from queuetie.provider_artifacts import capture_artifact
from queuetie.provider_configuration import capture_provider_configuration
from queuetie.provider_invocation import ProviderInvocation
from queuetie.provider_trust import UserTrustStore, AuthorizedArtifact
from queuetie.sequence_ops import change_sequence
from queuetie.shell_completion import suggest
from queuetie.tracker import Tracker

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = '''from queuetie.provider_api import ModelSpecResult, Diagnostic, InvalidModelSpecError, InvalidProviderConfigError
print("IMPORT CHATTER")
class Plugin:
 api_version=1
 provider_id="example"
 plugin_version="1.0"
 description_schema="example.inspection.v1"
 def parse_model_spec(self, raw_spec, *, config):
  print("PARSER CHATTER")
  if config.get("bad"): raise InvalidProviderConfigError("bad configuration")
  if raw_spec == "invalid": raise InvalidModelSpecError("bad specification")
  if raw_spec == "crash": raise RuntimeError("private failure")
  if raw_spec == "badresult": return object()
  if raw_spec == "hang":
   import time
   time.sleep(30)
  return ModelSpecResult({"raw": raw_spec, "decoy": {"model_override": {"provider": "not_a_request", "spec": "x"}}},
   diagnostics=(Diagnostic("notice", "unsafe \\x1b[31m\\u202e", "warning"),))
plugin=Plugin()
'''


def strip_resolutions(value):
    if isinstance(value, dict):
        return {k: strip_resolutions(v) for k, v in value.items() if k != 'model_resolution'}
    if isinstance(value, list):
        return [strip_resolutions(v) for v in value]
    return value


class ModelInspectionTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='qt model inspection ')
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.project = self.base/'project'; self.project.mkdir(mode=0o700)
        self.home = self.base/'home'; self.home.mkdir(mode=0o700)
        env = dict(HOME=str(self.home), XDG_CONFIG_HOME=str(self.home/'config'), XDG_STATE_HOME=str(self.home/'state'))
        patched = patch.dict(os.environ, env); patched.start(); self.addCleanup(patched.stop)
        initialize(self.project)
        add_task(self.project, '01.01', title='First', aliases=['first'])
        add_task(self.project, '01.02', title='Second')
        self.plugins = self.project/'plugins'; self.plugins.mkdir(mode=0o700)
        self.plugin = self.plugins/'example.py'; self.plugin.write_text(PLUGIN)
        self.configure()
        self.store = UserTrustStore.from_user_environment(project_root=self.project)

    def configure(self, extra='', tail=''):
        path = self.project/'queuetie.toml'
        text = path.read_text().split('\n[providers]')[0]
        path.write_text(text + '\n[providers]\n' + extra + '\n[providers.discovery]\n'
            'include_user=false\ninclude_entry_points=false\ndirectories=["plugins"]\n' + tail)
        change_state(self.project, 'sync')

    def request(self, ident='01.01', spec='model', provider='example', **changes):
        edit_task(self.project, ident, changes=dict(model_override=dict(provider=provider, spec=spec), **changes))

    def approve(self):
        cfg = capture_provider_configuration(project=Config.load(self.project))
        candidate = next(c for c in cfg.registry(cfg.discover()).candidates if c.provider_id == 'example')
        self.store.approve(capture_artifact(candidate, project_root=self.project))
        return candidate

    def snapshot(self):
        return {str(p.relative_to(self.base)): (p.read_bytes(), p.stat().st_mtime_ns, p.stat().st_mode)
                for p in self.base.rglob('*') if p.is_file() and p.name != '.task-state.lock'}

    def cli(self, *args, expected=0, human=False):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            try: code = main(['--root', str(self.project), *args, *([] if human else ['--json'])])
            except SystemExit as error: code = error.code
        self.assertEqual(code, expected, out.getvalue()+err.getvalue())
        if human: return out.getvalue(), err.getvalue()
        self.assertEqual(err.getvalue() if code == 0 else out.getvalue(), '')
        value = json.loads(out.getvalue() if code == 0 else err.getvalue())
        self.assertEqual(value['exit_code'], expected)
        self.assertEqual(value['ok'], code == 0)
        return value['data'] if code == 0 else value['error']

    def test_addressed_status_exact_request_description_and_provenance(self):
        raw = '\ufeff  caf\u00e9\r\n\\u1234\t${HOME}  '
        self.request(spec=raw); self.approve()
        original = self.cli('status', 'first')
        before = self.snapshot()
        data = self.cli('status', 'first', '--resolve-model')
        self.assertEqual(strip_resolutions(data), original)
        self.assertEqual(data['metadata'], original['metadata'])
        self.assertEqual(data['model_override'], dict(provider='example', spec=raw))
        resolved = data['model_resolution']
        self.assertEqual(resolved['status'], 'valid')
        self.assertEqual(resolved['description']['raw'], raw)
        self.assertEqual(resolved['description_schema'], 'example.inspection.v1')
        self.assertEqual(resolved['plugin']['provider'], 'example')
        self.assertEqual(resolved['provenance']['source'], 'file')
        self.assertIn('artifact', resolved['provenance'])
        self.assertEqual(self.snapshot(), before)

    def test_absent_requests_do_not_capture_optional_configuration_or_trust(self):
        with patch('queuetie.provider_configuration.capture_provider_configuration', side_effect=AssertionError('capture')):
            for argv in [('status','01.01'), ('status','--all'), ('status','--context','01.01'),
                         ('status','--tree'), ('plan',), ('plan','--ready'), ('next',)]:
                with self.subTest(argv=argv):
                    data = self.cli(*argv, '--resolve-model')
                    if isinstance(data, dict) and 'model_override' in data:
                        self.assertEqual(data['model_resolution']['status'], 'not_applicable')
        self.assertFalse(self.store.directory.exists())

    def test_no_provider_modules_imported_for_resolved_absence(self):
        script = '''import sys, importlib.abc
class Guard(importlib.abc.MetaPathFinder):
 def find_spec(self, fullname, path=None, target=None):
  if fullname.startswith("queuetie.provider_"): raise AssertionError(fullname)
sys.meta_path.insert(0,Guard())
from queuetie.cli import main
raise SystemExit(main(sys.argv[1:]))
'''
        env = dict(os.environ, PYTHONPATH=str(ROOT/'src'))
        for args in [('status','01.01','--resolve-model'), ('status','01.01'), ('next','--id'), ('plan','--id')]:
            result = subprocess.run([sys.executable,'-B','-c',script,'--root',str(self.project),*args],
                                    env=env,capture_output=True,text=True,timeout=30)
            self.assertEqual(result.returncode, 0, result.stdout+result.stderr)
        # The same import guard is live for a request requiring provider work.
        self.request()
        result = subprocess.run([sys.executable,'-B','-c',script,'--root',str(self.project),
            'status','01.01','--resolve-model'],env=env,capture_output=True,text=True,timeout=30)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('AssertionError: queuetie.provider_configuration', result.stderr)

    def test_missing_and_untrusted_are_inspection_data_not_errors(self):
        for provider, reason in [('missing', 'provider_missing'), ('example', 'provider_untrusted')]:
            self.request(provider=provider)
            with patch.object(AuthorizedArtifact, 'execute', side_effect=AssertionError('execute')):
                data = self.cli('status','01.01','--resolve-model')
            self.assertEqual(data['model_resolution']['status'], 'unvalidated')
            self.assertEqual(data['model_resolution']['reason'], reason)
            self.assertIsNone(data['model_resolution']['description'])

    def test_disabled_candidate_does_not_execute(self):
        self.request(); candidate = self.approve()
        self.configure('disabled_candidates=' + json.dumps([candidate.candidate_id]) + '\n')
        with patch.object(AuthorizedArtifact, 'execute', side_effect=AssertionError('execute')):
            data = self.cli('status','01.01','--resolve-model')
        self.assertEqual(data['model_resolution']['reason'], 'provider_disabled')

    def test_invalid_and_worker_failures_are_successful_inspection(self):
        self.approve()
        for spec, status in [('invalid','invalid'), ('crash','plugin_error'), ('badresult','plugin_error')]:
            self.request(spec=spec); before=self.snapshot()
            result = self.cli('status','01.01','--resolve-model')
            self.assertEqual(result['model_resolution']['status'], status)
            self.assertIsNone(result['model_resolution']['description'])
            self.assertEqual(result['model_override']['spec'], spec)
            self.assertEqual(self.snapshot(),before)

    def test_plugin_configuration_rejection_is_data(self):
        self.request(); self.configure(tail='\n[providers.settings.example]\nbad=true\n'); self.approve()
        data = self.cli('status','01.01','--resolve-model')
        self.assertEqual(data['model_resolution']['status'], 'plugin_error')
        self.assertEqual(data['model_resolution']['reason'], 'invalid_provider_config')

    def test_timeout_does_not_select_fallback(self):
        self.request(spec='hang'); self.configure(tail='\n[providers.limits]\ntimeout_seconds=0.5\n'); self.approve()
        baseline = self.cli('next')
        data = self.cli('next','--resolve-model')
        self.assertEqual(strip_resolutions(data), baseline)
        self.assertEqual(data['model_resolution']['reason'], 'worker_timeout')
        self.assertEqual(data['task'], '01.01')

    def test_authoring_skip_and_required_do_not_change_inspection(self):
        self.request(spec='invalid'); self.approve()
        for policy in ['auto','skip','required']:
            self.configure(f'authoring_policy="{policy}"\n')
            result = self.cli('status','01.01','--resolve-model')
            self.assertEqual(result['model_resolution']['status'], 'invalid')
        self.assertEqual(self.cli('status','01.01')['model_override']['spec'], 'invalid')

    def test_malformed_optional_user_configuration_is_typed_data(self):
        self.request()
        cfg = self.home/'config/queuetie/queuetie.toml'; cfg.parent.mkdir(parents=True)
        cfg.write_text('not toml ['); cfg.chmod(0o600)
        data = self.cli('status','--all','--resolve-model')
        self.assertEqual(data['items'][0]['model_resolution']['reason'], 'invalid_provider_config')
        self.assertEqual(data['items'][1]['model_resolution']['status'], 'not_applicable')
        self.assertNotIn('not toml', json.dumps(data))

    def test_unsafe_authority_setup_is_data_and_does_not_repair_store(self):
        self.request()
        from queuetie.provider_trust import ProviderTrustError
        with patch.object(UserTrustStore,'from_user_environment',side_effect=ProviderTrustError('unsafe_store')):
            data = self.cli('status','01.01','--resolve-model')
        self.assertEqual(data['model_resolution']['reason'], 'provider_trust_error')
        self.assertFalse(self.store.directory.exists())

    def test_empty_filtered_page_does_not_resolve_hidden_requests(self):
        self.request(spec='crash'); self.approve()
        with patch.object(ProviderInvocation,'resolve',side_effect=AssertionError('hidden request')):
            data = self.cli('status','--all','--offset','50','--resolve-model')
        self.assertEqual(data['items'], [])
        self.assertEqual(data['matched'], 2)

    def test_filters_sort_and_pagination_precede_resolution(self):
        self.request(spec='model'); self.request('01.02',spec='crash'); self.approve()
        seen=[]; original=ProviderInvocation.resolve
        def call(instance, raw, **kwargs):
            seen.append(raw.copy()); return original(instance,raw,**kwargs)
        with patch.object(ProviderInvocation,'resolve',call):
            data=self.cli('status','--all','--sort','id','--limit','1','--model-provider','example','--resolve-model')
        self.assertEqual([r['task'] for r in data['items']], ['01.01'])
        self.assertEqual([p['spec'] for p in seen], ['model'])
        self.assertEqual(data['matched'], 2)
        self.assertEqual(data['next_offset'], 1)

    def test_conflicting_unit_keeps_all_members_and_no_aggregate_choice(self):
        self.request(spec='model',unit='joint'); self.request('01.02',spec='invalid',unit='joint'); self.approve()
        original = self.cli('status','first','--context')
        data=self.cli('status','first','--context','--resolve-model')
        self.assertEqual(strip_resolutions(data),original)
        self.assertEqual(data['unit_model']['status'],'conflict')
        self.assertIsNone(data['unit_model']['model_resolution'])
        self.assertEqual([r['model_resolution']['status'] for r in data['unit_model']['members']],['valid','invalid'])
        self.assertEqual([r['task'] for r in data['members']], ['01.01','01.02'])

    def test_mixed_and_delegate_aggregate_do_not_invent_a_common_request(self):
        edit_task(self.project,'01.01',changes={'unit':'joint'})
        edit_task(self.project,'01.02',changes={'unit':'joint'})
        self.assertEqual(self.cli('status','01.01','--resolve-model')['unit_model']['status'],'delegate')
        self.request(unit='joint'); self.approve()
        data=self.cli('status','01.01','--resolve-model')['unit_model']
        self.assertEqual(data['status'],'mixed'); self.assertIsNone(data['model_override'])
        self.assertIsNone(data['model_resolution'])
        self.assertEqual(data['members'][1]['model_resolution']['status'],'not_applicable')

    def test_uniform_requests_share_one_worker_but_not_mutable_results(self):
        self.request(unit='joint'); self.request('01.02',unit='joint'); self.approve()
        executions=[]; original=AuthorizedArtifact.execute
        def execute(instance, **kwargs):
            executions.append(kwargs['model_override']);return original(instance,**kwargs)
        with patch.object(AuthorizedArtifact,'execute',execute):
            data=self.cli('status','01.01','--context','--resolve-model')
        self.assertEqual(len(executions),1)
        unit=data['unit_model'];self.assertEqual(unit['status'],'uniform')
        self.assertEqual(unit['model_resolution']['status'],'valid')
        data['model_resolution']['description']['raw']='changed'
        self.assertEqual(unit['model_resolution']['description']['raw'],'model')
        unit['members'][0]['model_override']['spec']='changed'
        self.assertEqual(data['members'][0]['model_override']['spec'],'model')

    def test_completed_unit_members_remain_visible_but_pending_lists_unchanged(self):
        self.request(unit='joint'); self.request('01.02',spec='invalid',unit='joint'); self.approve()
        done_task(self.project,'01.01',message='Independently completed')
        data=self.cli('plan','--next','1','--resolve-model')
        row=data['forecast'][0]
        self.assertEqual(row['tasks'],['01.02'])
        self.assertTrue(row['unit_model']['members'][0]['complete'])
        self.assertEqual(row['unit_model']['status'],'conflict')
        self.assertEqual(row['unit_model']['members'][0]['model_resolution']['status'],'valid')

    def test_plans_current_ready_and_forecast_preserve_decisions(self):
        self.request(spec='invalid'); self.approve()
        change_state(self.project,'select',ident='01.01')
        for args in [('plan',),('plan','--ready')]:
            baseline=self.cli(*args);before=self.snapshot()
            enriched=self.cli(*args,'--resolve-model')
            self.assertEqual(strip_resolutions(enriched),baseline)
            self.assertEqual(self.snapshot(),before)
        self.assertEqual(enriched[0]['unit_model']['members'][0]['model_resolution']['status'],'invalid')

    def test_select_commits_choice_before_unlocked_inspection_and_keeps_it(self):
        self.request(spec='invalid'); self.approve()
        original=AuthorizedArtifact.execute; observations=[]
        def execute(instance, **kwargs):
            observations.append(Tracker(self.project).state['current']['task'])
            with (self.project/'.task-state.lock').open('r') as f:
                fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB);fcntl.flock(f,fcntl.LOCK_UN)
            return original(instance,**kwargs)
        with patch.object(AuthorizedArtifact,'execute',execute):
            data=self.cli('select','first','--resolve-model')
        self.assertEqual(observations,['01.01'])
        self.assertEqual(data['current']['task'],'01.01')
        self.assertEqual(data['model_resolution']['status'],'invalid')
        self.assertEqual(Tracker(self.project).state['current']['task'],'01.01')
        self.assertNotIn('model_resolution',(self.project/'task-state.json').read_text())

    def test_invalid_selection_or_unknown_task_fails_before_provider_work(self):
        edit_task(self.project,'01.01',changes={'requires':['01.02']});self.request()
        with patch.object(ProviderInvocation,'resolve',side_effect=AssertionError('resolved')):
            for args in [('select','01.01'), ('next',), ('status','99.99')]:
                error=self.cli(*args,'--resolve-model',expected=2)
                self.assertIn(error['code'],['unmet_prerequisites','unknown_identity'])
        self.assertIsNone(Tracker(self.project).state['current'])

    def test_history_uses_each_captured_request_not_latest_pair(self):
        self.request(spec='invalid');self.approve()
        remove_tasks(self.project,['01.01'])
        self.cli('restore','01.01')
        self.request(spec='new')
        data=self.cli('status','01.01','--history','--resolve-model')
        old=next(r for r in data['history'] if r['operation']=='remove')
        self.assertEqual(old['model_override']['spec'],'invalid')
        self.assertEqual(old['model_resolution']['status'],'invalid')
        self.assertEqual(data['model_resolution']['description']['raw'],'new')
        self.assertNotIn('model_resolution',(self.project/'DONE.md').read_text())

    def test_archived_status_and_inventory_resolve_without_recreating_unit(self):
        self.request();self.approve();remove_tasks(self.project,['01.01'])
        data=self.cli('status','first','--resolve-model')
        self.assertIsNone(data['unit_model'])
        self.assertEqual(data['model_resolution']['status'],'valid')
        rows=self.cli('status','--state','removed','--resolve-model')['items']
        self.assertEqual([r['task'] for r in rows],['01.01'])
        self.assertEqual(rows[0]['model_resolution']['description']['raw'],'model')

    def test_tree_sequence_dependencies_and_impact_use_same_enrichment(self):
        self.request();self.request('01.02',spec='invalid',parent='01.01');self.approve()
        change_sequence(self.project,'add','delivery',title='Delivery',items=['01.01','01.02'])
        for args in [('status','--tree'),('status','--sequence'),('status','--sequence','delivery'),
                     ('status','01.01','--dependencies')]:
            with self.subTest(args=args):
                raw=self.cli(*args);data=self.cli(*args,'--resolve-model')
                self.assertEqual(strip_resolutions(data),raw)
                self.assertIn('model_resolution',json.dumps(data))
        done_task(self.project,'01.01',message='One');done_task(self.project,'01.02',message='Two')
        raw=self.cli('status','01.01','--impact')
        data=self.cli('status','01.01','--impact','--resolve-model')
        self.assertEqual(strip_resolutions(data),raw)
        self.assertEqual(data['affected'][0]['model_resolution']['status'],'invalid')

    def test_context_gate_request_is_explicit_not_inherited(self):
        self.request();self.approve()
        add_task(self.project,'G01.1',title='Accept')
        self.request('G01.1',spec='invalid')
        change_sequence(self.project,'add','release',title='Release',items=['01.01','G01.1'])
        data=self.cli('status','01.01','--context','--resolve-model')
        self.assertEqual(data['model_resolution']['status'],'valid')
        self.assertEqual(data['sequence_context']['gate']['model_resolution']['status'],'invalid')

    def test_detached_callable_does_not_mutate_input_or_tracker(self):
        self.request();self.approve();tracker=Tracker(self.project)
        raw=tracker.status('01.01');before=json.dumps(raw,sort_keys=True)
        data=resolve_model_report(tracker,raw)
        self.assertEqual(json.dumps(raw,sort_keys=True),before)
        data['model_override']['spec']='changed'
        self.assertEqual(tracker.tasks['01.01'].model_override['spec'],'model')
        self.assertEqual(raw['model_override']['spec'],'model')
        self.assertNotIn('model_resolution',data['model_resolution']['description']['decoy'])

    def test_fresh_command_runs_again_instead_of_persisting_interpretations(self):
        self.request();self.approve();seen=[];original=AuthorizedArtifact.execute
        def execute(instance,**kwargs):seen.append(1);return original(instance,**kwargs)
        with patch.object(AuthorizedArtifact,'execute',execute):
            self.cli('status','01.01','--resolve-model');self.cli('status','01.01','--resolve-model')
        self.assertEqual(len(seen),2)

    def test_changed_configuration_before_final_report_discards_success(self):
        self.request();self.approve();original=ProviderInvocation.resolve; changed=[]
        def call(instance,raw,**kwargs):
            value=original(instance,raw,**kwargs)
            if not changed:
                changed.append(1)
                with (self.project/'queuetie.toml').open('a') as stream:stream.write('\n# changed\n')
            return value
        with patch.object(ProviderInvocation,'resolve',call):
            data=self.cli('status','--all','--resolve-model')
        self.assertEqual(data['items'][0]['model_resolution']['reason'],'configuration_changed')
        self.assertIsNone(data['items'][0]['model_resolution']['description'])
        self.assertTrue(data['items'][0]['model_resolution']['provenance']['execution_requested'])
        self.assertIsNotNone(data['items'][0]['model_resolution']['provenance']['worker']['pid'])
        self.assertEqual(data['items'][0]['model_resolution']['plugin']['provider'], 'example')
        self.assertEqual(data['items'][1]['model_resolution']['status'],'not_applicable')

    def test_human_output_escapes_diagnostics_and_prints_exact_json_description(self):
        self.request(spec='\u202e\x1b\\u1234');self.approve()
        views=[('status','01.01'),('status','01.01','--context'),('status','01.01','--history'),
               ('status','--all'),('status','--tree'),('plan',),('plan','--ready'),('next',),('select','01.01')]
        for args in views:
            with self.subTest(args=args):
                text,err=self.cli(*args,'--resolve-model',human=True)
                self.assertEqual(err,'');self.assertIn('Description:',text)
                self.assertIn('example.inspection.v1',text);self.assertIn('Provenance source:',text)
                self.assertNotIn('\u202e',text);self.assertNotIn('\x1b',text)
                self.assertIn('\\u202e',text);self.assertNotIn('PARSER CHATTER',text);self.assertNotIn('IMPORT CHATTER',text)

    def test_opt_in_flag_constraints_fail_before_mutation_or_resolution(self):
        before=self.snapshot()
        arguments=[('status',),('plan','--id'),('next','--id'),('select','--clear'),
                   ('status','01.01','--resolve-model'),('edit','01.01','--title','No'),
                   ('done','01.01','-m','No'),('check',)]
        with patch.object(ProviderInvocation,'resolve',side_effect=AssertionError('resolved')):
            for args in arguments:
                with self.subTest(args=args):
                    error=self.cli(*args,'--resolve-model',expected=2)
                    self.assertEqual(error['code'],'invalid_arguments')
        self.assertEqual(self.snapshot(),before)

    def test_id_only_plain_and_json_modes_remain_unchanged_and_provider_free(self):
        self.request(spec='hang')
        with patch('queuetie.provider_configuration.capture_provider_configuration',side_effect=AssertionError('capture')):
            for args in [('next','--id'),('plan','--id')]:
                out,err=self.cli(*args,human=True)
                self.assertEqual(out,'01.01\n');self.assertEqual(err,'')
                data=self.cli(*args)
                self.assertNotIn('model_resolution',json.dumps(data))
                out,err=self.cli(*args,'--resolve-model',human=True,expected=2)
                self.assertEqual(out,'')

    def test_raw_views_leave_unchecked_requests_unadorned(self):
        self.request(spec='hang')
        with patch('queuetie.provider_configuration.capture_provider_configuration',side_effect=AssertionError('capture')):
            for args in [('status','01.01'),('status','--all'),('status','01.01','--context'),
                         ('status','--tree'),('plan',),('plan','--ready'),('next',),('select','01.01')]:
                data=self.cli(*args)
                self.assertNotIn('model_resolution',json.dumps(data))

    def test_static_completion_exposes_flag_without_providers(self):
        with patch('queuetie.provider_configuration.capture_provider_configuration',side_effect=AssertionError('capture')):
            for cmd in ['status','plan','next','select']:
                self.assertIn('--resolve-model',suggest([cmd,'--res']))
            self.assertNotIn('--resolve-model',suggest(['plan','--id','--res']))
            self.assertNotIn('--resolve-model',suggest(['select','--clear','--res']))
            self.assertNotIn('--id',suggest(['next','--resolve-model','--']))
            self.assertIn('--resolve-model',suggest(['status','--sequence','--res']))

    def test_interrupted_post_selection_inspection_does_not_undo_selection(self):
        self.request();self.approve()
        with patch.object(ProviderInvocation,'resolve',side_effect=KeyboardInterrupt):
            error=self.cli('select','01.01','--resolve-model',expected=130)
        self.assertEqual(error['code'],'interrupted')
        self.assertEqual(Tracker(self.project).state['current']['task'],'01.01')

    def test_completed_queue_retains_exact_no_task_and_absent_resolution(self):
        done_task(self.project,'01.01',message='One');done_task(self.project,'01.02',message='Two')
        self.assertEqual(self.cli('next','--id',human=True),('no_task\n',''))
        data=self.cli('next','--resolve-model')
        self.assertIsNone(data['task']);self.assertIsNone(data['unit_model'])
        self.assertEqual(data['model_resolution']['status'],'not_applicable')
        self.assertEqual(self.cli('plan','--resolve-model')['forecast'],[])

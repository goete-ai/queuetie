"""16.04: complete opt-in model check reports and independent unit policy."""
from contextlib import redirect_stdout, redirect_stderr
from copy import deepcopy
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
from queuetie.errors import TaskError
from queuetie.model_checks import check_model_requests, validate_check_options
from queuetie.operations import initialize, add_task, edit_task, done_task, change_state
from queuetie.provider_artifacts import capture_artifact
from queuetie.provider_configuration import capture_provider_configuration
from queuetie.provider_invocation import ProviderInvocation
from queuetie.provider_trust import UserTrustStore, AuthorizedArtifact, ProviderTrustError
from queuetie.removal import remove_tasks
from queuetie.sequence_ops import change_sequence
from queuetie.shell_completion import suggest
from queuetie.tracker import Tracker
from queuetie.validation import check_project

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = '''from queuetie.provider_api import ModelSpecResult, Diagnostic, InvalidModelSpecError
print("IMPORT CHATTER")
class Plugin:
 api_version=1
 provider_id="example"
 plugin_version="1.0"
 description_schema="example.check.v1"
 def parse_model_spec(self, raw_spec, *, config):
  print("PARSE CHATTER")
  if raw_spec == "invalid":
   raise InvalidModelSpecError("bad \\x1b[31m\\u202e spec", diagnostics=(
    Diagnostic("detail", "bad span", "error", 0, 1),))
  if raw_spec == "crash": raise RuntimeError("PRIVATE FAILURE MUST NOT LEAK")
  if raw_spec == "badresult": return object()
  if raw_spec == "hang":
   import time
   time.sleep(30)
  return ModelSpecResult({"model": raw_spec.strip() if config.get("trim") else raw_spec},
   diagnostics=(Diagnostic("notice", "local \\x1b[31m\\u202e warning", "warning"),))
plugin=Plugin()
'''


class ModelCheckTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='qt model checks ')
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.project = self.base/'project'; self.project.mkdir(mode=0o700)
        self.home = self.base/'home'; self.home.mkdir(mode=0o700)
        env = dict(HOME=str(self.home), XDG_CONFIG_HOME=str(self.home/'config'),
                   XDG_STATE_HOME=str(self.home/'state'), PYTHONDONTWRITEBYTECODE='1')
        patches = patch.dict(os.environ, env); patches.start(); self.addCleanup(patches.stop)
        initialize(self.project)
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

    def add(self, ident, spec=None, provider='example', **kwargs):
        raw = None if spec is None else dict(provider=provider, spec=spec)
        add_task(self.project, ident, title='Task ' + ident, model_override=raw, **kwargs)

    def approve(self):
        config = capture_provider_configuration(project=Config.load(self.project))
        candidate = next(c for c in config.registry(config.discover()).candidates if c.provider_id == 'example')
        self.store.approve(capture_artifact(candidate, project_root=self.project))
        return candidate

    def snapshot(self):
        # Existing advisory lock inode is intentionally excluded: reads may open
        # it but do not mutate tracker/config/plugin/trust data or their modes.
        return {str(p.relative_to(self.base)): (p.read_bytes(), p.stat().st_mtime_ns, p.stat().st_mode)
                for p in self.base.rglob('*') if p.is_file() and p.name != '.task-state.lock'}

    def cli(self, *args, expected=0, human=False):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            try:
                code = main(['--root', str(self.project), *args, *([] if human else ['--json'])])
            except SystemExit as error:
                code = error.code
        self.assertEqual(code, expected, out.getvalue() + err.getvalue())
        self.assertEqual(err.getvalue() if code == 0 else out.getvalue(), '')
        text = out.getvalue() if code == 0 else err.getvalue()
        if human:
            return text
        result = json.loads(text)
        self.assertEqual(result['command'], args[0])
        self.assertEqual(result['exit_code'], expected)
        self.assertEqual(result['ok'], code == 0)
        return result['data'] if code == 0 else result['error']

    def check(self, *args, expected=0):
        result = self.cli('check', *args, expected=expected)
        if expected:
            self.assertEqual(result['code'], 'model_validation_failed')
            result = result['details']['check']
        return result['model_check']

    def test_empty_live_archived_all_scopes_are_complete(self):
        for scope in ('live', 'archived', 'all'):
            report = self.check('--strict-models', '--model-scope', scope, '--single-model-units')
            self.assertEqual(report['scope']['tasks'], scope)
            self.assertEqual(report['scope']['units'], 'live')
            self.assertEqual(report['tasks'], [])
            self.assertEqual(report['units'], [])
            self.assertEqual(report['issues'], [])
            self.assertEqual(sum(report['counts']['resolutions'].values()), 0)
            self.assertEqual(report['counts']['errors'], 0)
        self.assertFalse(self.store.directory.exists())

    def test_absent_overrides_succeed_strictly_without_provider_setup(self):
        self.add('01.01'); self.add('01.02')
        done_task(self.project, '01.01', message='done')
        with patch('queuetie.provider_configuration.capture_provider_configuration', side_effect=AssertionError('capture')):
            report = self.check('--strict-models')
        self.assertEqual(report['counts']['resolutions']['not_applicable'], 2)
        self.assertEqual(report['counts']['live_completed'], 1)
        self.assertEqual(report['counts']['overrides'], 0)
        self.assertTrue(all(row['model_override'] is None for row in report['tasks']))
        self.assertFalse(self.store.directory.exists())

    def test_ordinary_check_keeps_the_existing_contract(self):
        self.add('01.01', 'invalid'); self.approve()
        before = self.snapshot()
        with patch('queuetie.provider_configuration.capture_provider_configuration', side_effect=AssertionError('capture')):
            report = self.cli('check', '--generated', '--strict-evidence')
        self.assertEqual(set(report), {'result','tasks','work_units','sequences','head','cycles','journal','warnings','strict_evidence'})
        self.assertEqual(report['result'], 'ok')
        self.assertEqual(self.snapshot(), before)

    def test_missing_is_warning_and_strict_implies_models(self):
        self.add('01.01', 'opaque', 'absent')
        report = self.check('--models')
        self.assertEqual(report['result'], 'ok')
        self.assertEqual(report['counts']['warnings'], 1)
        self.assertEqual(report['issues'], [dict(code='model_unvalidated', severity='warning', scope='live',
            task='01.01', status='unvalidated', reason='provider_missing')])
        strict = self.check('--strict-models', expected=2)
        self.assertTrue(strict['policies']['models'])
        self.assertEqual(strict['counts']['errors'], 1)
        self.assertEqual(strict['counts']['warnings'], 0)
        self.assertEqual(strict['issues'][0]['severity'], 'error')
        self.assertEqual(strict['tasks'][0]['model_override'], report['tasks'][0]['model_override'])

    def test_untrusted_and_disabled_warn_without_executing(self):
        self.add('01.01', 'opaque')
        with patch.object(AuthorizedArtifact, 'execute', side_effect=AssertionError('execute')):
            report = self.check('--models')
        self.assertEqual(report['issues'][0]['reason'], 'provider_untrusted')
        candidate = self.approve()
        self.configure('disabled_candidates=' + json.dumps([candidate.candidate_id]) + '\n')
        with patch.object(AuthorizedArtifact, 'execute', side_effect=AssertionError('execute')):
            report = self.check('--strict-models', expected=2)
        self.assertEqual(report['issues'][0]['reason'], 'provider_disabled')

    def test_multiple_failures_are_not_short_circuited_and_rows_keep_catalogue_order(self):
        self.add('01.20', 'invalid'); self.add('01.03', 'crash'); self.add('01.11', 'opaque','missing')
        self.add('01.02', 'good'); self.add('01.04'); self.add('01.07', 'badresult')
        self.approve()
        report = self.check('--models', expected=2)
        self.assertEqual([r['task'] for r in report['tasks']], ['01.20','01.03','01.11','01.02','01.04','01.07'])
        self.assertEqual([r['task'] for r in report['issues']], ['01.20','01.03','01.11','01.07'])
        self.assertEqual(report['counts']['resolutions'], dict(not_applicable=1,valid=1,invalid=1,unvalidated=1,plugin_error=2))
        self.assertEqual(report['counts']['errors'], 3)
        self.assertEqual(report['counts']['warnings'], 1)
        self.assertEqual(report['tasks'][0]['model_resolution']['diagnostics'][1]['start'], 0)
        self.assertEqual(report['tasks'][0]['model_resolution']['diagnostics'][1]['end'], 1)
        self.assertNotIn('PRIVATE FAILURE', json.dumps(report))
        self.assertNotIn('CHATTER', json.dumps(report))
        self.assertEqual(self.check('--models', expected=2)['issues'], report['issues'])

    def test_all_completed_live_tasks_are_checked(self):
        self.add('01.01', 'invalid'); self.add('01.02', 'crash')
        done_task(self.project,'01.01',message='done before current interpretation')
        done_task(self.project,'01.02',message='done before current interpretation')
        self.approve()
        report = self.check('--models', expected=2)
        self.assertEqual(report['counts']['live_completed'], 2)
        self.assertEqual(report['counts']['errors'], 2)
        self.assertTrue(all(r['complete'] for r in report['tasks']))

    def test_exact_utf8_pair_descriptions_diagnostics_and_provenance_survive(self):
        raw = '\ufeff café\r\n\t${HOME}\\u1234  '
        self.add('01.01', raw); self.approve()
        before = self.snapshot()
        report = self.check('--strict-models')
        row = report['tasks'][0]
        self.assertEqual(row['model_override'], dict(provider='example',spec=raw))
        resolved = row['model_resolution']
        self.assertEqual(resolved['description']['model'], raw)
        self.assertEqual(resolved['description_schema'],'example.check.v1')
        self.assertEqual(resolved['plugin']['provider'],'example')
        self.assertEqual(resolved['provenance']['source'],'file')
        self.assertEqual(resolved['diagnostics'][0]['message'], 'local \x1b[31m\u202e warning')
        self.assertEqual(report['counts']['diagnostics']['warning'], 1)
        self.assertEqual(report['issues'], [])
        self.assertEqual(self.snapshot(), before)

    def test_archive_is_explicit_and_current_interpretation_preserves_removed_completion(self):
        self.add('01.01','invalid'); done_task(self.project,'01.01',message='historical completion')
        remove_tasks(self.project,['01.01'],allow_done=True)
        self.add('01.02','good'); self.approve()
        live = self.check('--models')
        self.assertEqual([r['task'] for r in live['tasks']], ['01.02'])
        for scope in ('archived','all'):
            report = self.check('--models','--model-scope',scope,expected=2)
            self.assertEqual(report['counts']['archived_tasks'], 1)
            self.assertEqual(report['counts']['archived_completed'], 1)
            self.assertEqual(report['scope']['interpretation'], 'current_local')
            archived = next(r for r in report['tasks'] if r['scope']=='archived')
            self.assertTrue(archived['complete']); self.assertTrue(archived['archive']['complete'])
            self.assertEqual(archived['model_override']['spec'], 'invalid')
            self.assertEqual(archived['model_resolution']['status'], 'invalid')
        self.assertEqual(report['counts']['tasks'], 2)

    def test_archive_only_excludes_live_errors_and_natural_id_breaks_time_ties(self):
        self.add('01.10','good'); self.add('01.2','good'); self.add('01.03','invalid')
        remove_tasks(self.project,['01.10','01.2'])
        self.approve()
        report = self.check('--strict-models','--model-scope','archived')
        self.assertEqual([r['task'] for r in report['tasks']], ['01.2','01.10'])
        self.assertEqual(report['counts']['live_tasks'], 0)
        self.assertEqual(report['counts']['archived_completed'], 0)
        self.assertEqual(report['counts']['distinct_requests'], 1)
        self.assertEqual(report['counts']['overrides'], 2)

    def test_shared_live_and_archived_pairs_use_one_worker_and_detached_rows(self):
        self.add('01.01','same'); remove_tasks(self.project,['01.01'])
        self.add('01.02','same'); self.add('01.03','same'); self.approve()
        executions=[]; original=AuthorizedArtifact.execute
        def execute(instance, **kwargs):
            executions.append(kwargs['model_override']); return original(instance,**kwargs)
        tracker=Tracker(self.project)
        with patch.object(AuthorizedArtifact,'execute',execute):
            report=check_model_requests(tracker,models=True,model_scope='all')
        self.assertEqual(len(executions),1)
        self.assertEqual(report['counts']['distinct_requests'],1)
        report['tasks'][0]['model_resolution']['description']['model']='mutated'
        report['tasks'][0]['model_override']['spec']='mutated'
        self.assertEqual(report['tasks'][1]['model_resolution']['description']['model'],'same')
        self.assertEqual(tracker.tasks['01.02'].model_override['spec'],'same')
        self.assertEqual(report['tasks'][2]['model_override']['spec'],'same')

    def test_repeated_invalid_pairs_keep_each_task_issue(self):
        for ident in ('01.01','01.02','01.03'): self.add(ident,'invalid')
        self.approve(); executions=[]; original=AuthorizedArtifact.execute
        def execute(instance,**kwargs):
            executions.append(kwargs); return original(instance,**kwargs)
        with patch.object(AuthorizedArtifact,'execute',execute):
            report=self.check('--models',expected=2)
        self.assertEqual(len(executions),1)
        self.assertEqual(report['counts']['errors'],3)
        self.assertEqual(len(report['issues']),3)
        self.assertEqual(report['counts']['distinct_requests'],1)

    def test_unit_only_aggregates_all_four_states_without_provider_services(self):
        for number,unit,spec in [('01','delegating',None),('02','delegating',None),
            ('03','uniform','same'),('04','uniform','same'),('05','mixed','same'),('06','mixed',None),
            ('07','conflict','left'),('08','conflict','right')]:
            self.add('01.'+number,spec,unit=unit)
        before=self.snapshot()
        with patch('queuetie.provider_configuration.capture_provider_configuration',side_effect=AssertionError('capture')):
            report=self.check('--single-model-units',expected=2)
        self.assertEqual(report['scope']['tasks'],None)
        self.assertEqual(report['tasks'],[])
        self.assertFalse(report['policies']['models'])
        self.assertEqual(report['counts']['unit_states'],dict(delegate=1,uniform=1,mixed=1,conflict=1))
        self.assertEqual([i['status'] for i in report['issues']],['mixed','conflict'])
        self.assertTrue(all(len(u['unit_model']['members'])==2 for u in report['units']))
        self.assertEqual(self.snapshot(),before)

    def test_models_alone_do_not_reject_mixed_or_conflicting_units(self):
        self.add('01.01','good',unit='joint'); self.add('01.02',None,unit='joint')
        self.approve()
        report=self.check('--strict-models')
        self.assertEqual(report['units'],[])
        self.assertEqual(report['scope']['units'],None)
        self.assertEqual(self.check('--strict-models','--single-model-units',expected=2)['issues'][0]['status'],'mixed')
        edit_task(self.project,'01.02',changes={'model_override':dict(provider='example',spec='different')})
        self.check('--strict-models')
        self.assertEqual(self.check('--strict-models','--single-model-units',expected=2)['issues'][0]['status'],'conflict')

    def test_equal_descriptions_do_not_satisfy_exact_single_model_policy(self):
        self.configure(tail='\n[providers.settings.example]\ntrim=true\n')
        self.add('01.01','model',unit='joint'); self.add('01.02',' model ',unit='joint'); self.approve()
        report=self.check('--strict-models','--single-model-units',expected=2)
        self.assertEqual(report['counts']['resolutions']['valid'],2)
        self.assertEqual([r['model_resolution']['description'] for r in report['tasks']], [{'model':'model'}]*2)
        self.assertEqual(report['units'][0]['unit_model']['status'],'conflict')
        self.assertEqual(report['counts']['distinct_requests'],2)

    def test_completed_members_are_retained_in_unit_policy(self):
        self.add('01.01','one',unit='joint'); self.add('01.02','two',unit='joint')
        done_task(self.project,'01.01',message='independent work')
        report=self.check('--single-model-units',expected=2)
        self.assertEqual([r['complete'] for r in report['units'][0]['unit_model']['members']],[True,False])
        done_task(self.project,'01.02',message='independent work')
        report=self.check('--single-model-units',expected=2)
        self.assertEqual([r['complete'] for r in report['units'][0]['unit_model']['members']],[True,True])

    def test_archived_namesake_is_not_a_member_of_current_unit(self):
        self.add('01.01','old',unit='joint'); remove_tasks(self.project,['01.01'])
        self.add('01.02','new',unit='joint'); self.approve()
        for scope in ('live','archived','all'):
            report=self.check('--strict-models','--model-scope',scope,'--single-model-units')
            self.assertEqual(report['scope']['units'],'live')
            self.assertEqual(report['counts']['units'],1)
            members=report['units'][0]['unit_model']['members']
            self.assertEqual([m['task'] for m in members],['01.02'])
            self.assertEqual(members[0]['model_override']['spec'],'new')

    def test_optional_excluded_parents_children_gates_and_sequences_are_all_covered(self):
        self.add('90.01','missing','absent'); self.add('90.02',None,parent='90.01')
        self.add('G90.1','missing','absent')
        change_sequence(self.project,'add','branch',title='Optional branch',items=['90.01','90.02'])
        # Group 90 is optional by the default native policy.
        before=self.cli('plan')
        report=self.check('--models')
        self.assertEqual([r['task'] for r in report['tasks']],['90.01','90.02','G90.1'])
        self.assertEqual(report['counts']['resolutions']['not_applicable'],1)
        self.assertEqual(report['counts']['warnings'],2)
        self.assertEqual(self.cli('plan'),before)
        other=self.cli('check','--models','--include-optional')['model_check']
        self.assertEqual(other['counts'],report['counts'])
        self.assertEqual(other['issues'],report['issues'])

    def test_combined_failures_keep_structural_report_and_order_task_then_unit_issues(self):
        self.add('01.01','invalid',unit='joint'); self.add('01.02',None,unit='joint');self.approve()
        error=self.cli('check','--models','--single-model-units','--generated',expected=2)
        check=error['details']['check']
        self.assertEqual(check['result'],'failed')
        self.assertEqual(check['tasks'],2); self.assertIn('journal',check)
        report=check['model_check']
        self.assertEqual([i['code'] for i in report['issues']],['model_invalid','single_model_unit_mixed'])
        self.assertEqual(report['counts']['errors'],2)
        self.assertEqual(len(report['tasks']),2); self.assertEqual(len(report['units']),1)

    def test_all_check_paths_preserve_plans_selection_deferrals_and_files(self):
        self.add('01.01','invalid',unit='joint');self.add('01.02',None,unit='joint');self.approve()
        change_state(self.project,'select',ident='01.01')
        # Selection and deferral are not model-check scope filters.
        self.add('01.03','elsewhere','missing')
        change_state(self.project,'defer',ident='01.03',reason='later',indefinite=True)
        baseline=[self.cli('plan'),self.cli('next'),self.cli('status','--all')]
        before=self.snapshot()
        self.cli('check');self.check('--models',expected=2);self.check('--strict-models',expected=2)
        self.check('--single-model-units',expected=2)
        self.check('--models','--model-scope','all','--single-model-units',expected=2)
        self.assertEqual([self.cli('plan'),self.cli('next'),self.cli('status','--all')],baseline)
        self.assertEqual(self.snapshot(),before)

    def test_model_scope_usage_errors_before_project_capture(self):
        for argv in [('check','--model-scope','all'),('check','--single-model-units','--model-scope','live'),
                     ('check','--models','--model-scope','wrong'),
                     ('check','--models','--model-scope','live','--model-scope','all')]:
            with self.subTest(argv=argv),patch('queuetie.cli.Tracker',side_effect=AssertionError('tracker')):
                self.assertEqual(self.cli(*argv,expected=2)['code'],'invalid_arguments')

    def test_python_api_validates_policy_types_and_scope(self):
        for values in [dict(models='yes'),dict(strict_models=1),dict(single_model_units=[]),
                       dict(model_scope='all'),dict(models=True,model_scope=[]),dict(models=True,model_scope='bad')]:
            opts=dict(models=False,strict_models=False,model_scope=None,single_model_units=False);opts.update(values)
            with self.subTest(values=values),self.assertRaises(TaskError) as error:
                validate_check_options(**opts)
            self.assertEqual(error.exception.code,'invalid_arguments')

    def test_invalid_user_config_fails_each_explicit_request_but_not_absences(self):
        self.add('01.01','x'); self.add('01.02','y'); self.add('01.03')
        path=self.home/'config/queuetie/queuetie.toml';path.parent.mkdir(parents=True)
        path.write_text('not toml [');path.chmod(0o600)
        report=self.check('--models',expected=2)
        self.assertEqual(report['counts']['resolutions']['plugin_error'],2)
        self.assertEqual(report['counts']['resolutions']['not_applicable'],1)
        self.assertTrue(all(i['reason']=='invalid_provider_config' for i in report['issues']))
        self.assertNotIn('not toml [',json.dumps(report))

    def test_trust_setup_failure_keeps_every_result(self):
        self.add('01.01','x');self.add('01.02','x')
        with patch.object(UserTrustStore,'from_user_environment',side_effect=ProviderTrustError('unsafe_store')):
            report=self.check('--models',expected=2)
        self.assertEqual(report['counts']['errors'],2)
        self.assertTrue(all(i['reason']=='provider_trust_error' for i in report['issues']))
        self.assertFalse(self.store.directory.exists())

    def test_late_configuration_change_discards_success_without_losing_worker_evidence(self):
        self.add('01.01','good');self.add('01.02','good');self.approve()
        original=ProviderInvocation.resolve;changed=False
        def resolve(instance,raw):
            nonlocal changed
            value=original(instance,raw)
            if not changed:
                changed=True
                with (self.project/'queuetie.toml').open('a') as stream:stream.write('\n# changed\n')
            return value
        with patch.object(ProviderInvocation,'resolve',resolve):
            report=self.check('--models',expected=2)
        self.assertEqual(report['counts']['errors'],2)
        self.assertTrue(all(r['model_resolution']['description'] is None for r in report['tasks']))
        self.assertTrue(all(i['reason']=='configuration_changed' for i in report['issues']))
        first=report['tasks'][0]['model_resolution']['provenance']
        self.assertTrue(first['execution_requested'])
        self.assertEqual(first['failure']['stage'],'configuration')

    def test_resolution_runs_without_project_writer_lock_and_uses_captured_rows(self):
        self.add('01.01','good');self.add('01.02','good');self.approve()
        original=ProviderInvocation.resolve;visited=[]
        def resolve(instance,raw):
            lock=self.project/'.task-state.lock'
            with lock.open('a') as stream:
                fcntl.flock(stream.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
                fcntl.flock(stream.fileno(),fcntl.LOCK_UN)
            if not visited:
                edit_task(self.project,'01.02',changes={'model_override':dict(provider='example',spec='later')})
            visited.append(raw['spec'])
            return original(instance,raw)
        with patch.object(ProviderInvocation,'resolve',resolve):
            report=self.check('--strict-models')
        self.assertEqual(visited,['good','good'])
        self.assertEqual([r['model_override']['spec'] for r in report['tasks']],['good','good'])
        self.assertEqual(Tracker(self.project).tasks['01.02'].model_override['spec'],'later')

    def test_timeout_is_a_failure_and_remaining_requests_are_reported(self):
        self.add('01.01','hang');self.add('01.02','opaque','missing')
        self.configure(tail='\n[providers.limits]\ntimeout_seconds=0.5\n');self.approve()
        report=self.check('--models',expected=2)
        self.assertEqual(report['issues'][0]['reason'],'worker_timeout')
        self.assertEqual(report['issues'][1]['reason'],'provider_missing')
        self.assertEqual(len(report['tasks']),2)

    def test_structural_failures_precede_optional_execution(self):
        self.add('01.01','good');self.approve()
        (self.project/'TODO.md').write_text('stale')
        with patch('queuetie.provider_configuration.capture_provider_configuration',side_effect=AssertionError('capture')):
            error=self.cli('check','--models','--generated',expected=2)
        self.assertEqual(error['code'],'invalid_data')
        self.assertNotIn('check',error['details'])

    def test_strict_evidence_failure_precedes_provider_execution(self):
        self.add('01.01','good');self.approve()
        path=self.project/'TASKS.md';path.write_text(path.read_text().replace('- [ ]','- [x]'))
        with patch('queuetie.provider_configuration.capture_provider_configuration',side_effect=AssertionError('capture')):
            error=self.cli('check','--strict-evidence','--models',expected=2)
        self.assertEqual(error['code'],'invalid_data')
        report=self.cli('check','--models')
        self.assertEqual(len(report['warnings']),1)
        self.assertEqual(report['model_check']['counts']['live_completed'],1)

    def test_human_success_and_failure_include_exact_safe_raw_requests_and_diagnostics(self):
        self.add('01.01','model\x1b[31m\u202e\nend',unit='joint');self.add('01.02',None,unit='joint');self.approve()
        for argv,code in [(('check','--models'),0),(('check','--models','--single-model-units'),2),
                          (('check','--single-model-units'),2)]:
            output=self.cli(*argv,expected=code,human=True)
            self.assertNotIn('\x1b',output);self.assertNotIn('\u202e',output)
            self.assertIn('\\u001b',output);self.assertIn('\\u202e',output)
            self.assertIn('01.01',output);self.assertIn('01.02',output)
            self.assertIn('Counts:',output)
        edit_task(self.project,'01.01',changes={'model_override':dict(provider='example',spec='invalid')})
        output=self.cli('check','--models',expected=2,human=True)
        self.assertIn('detail',output);self.assertNotIn('\x1b',output)

    def test_interrupt_does_not_publish_or_emit_partial_success(self):
        self.add('01.01','x');before=self.snapshot()
        with patch.object(ProviderInvocation,'resolve',side_effect=KeyboardInterrupt):
            error=self.cli('check','--models',expected=130)
        self.assertEqual(error['code'],'interrupted')
        self.assertEqual(self.snapshot(),before)

    def test_static_help_and_completion_and_unit_only_paths_never_import_providers(self):
        self.add('01.01','x',unit='joint');self.add('01.02',None,unit='joint')
        script='''import sys, importlib.abc
class Guard(importlib.abc.MetaPathFinder):
 def find_spec(self, fullname, path=None, target=None):
  if fullname.startswith("queuetie.provider_"): raise AssertionError(fullname)
sys.meta_path.insert(0,Guard())
from queuetie.cli import main
raise SystemExit(main(sys.argv[1:]))
'''
        for args,code in [(('check',),0),(('check','--help'),0),(('--version',),0),
                          (('check','--single-model-units','--json'),2)]:
            proc=subprocess.run([sys.executable,'-B','-c',script,'--root',str(self.project),*args],
                 env=dict(os.environ,PYTHONPATH=str(ROOT/'src')),capture_output=True,text=True,timeout=30)
            self.assertEqual(proc.returncode,code,proc.stdout+proc.stderr)
            self.assertNotIn('AssertionError',proc.stdout+proc.stderr)
        for flag in ('--models','--strict-models','--model-scope','--single-model-units'):
            self.assertIn(flag,suggest(['check','--']))
        self.assertEqual(suggest(['check','--model-scope','']),['live','archived','all'])
        self.assertEqual(suggest(['check','--model-scope=a']),['--model-scope=archived','--model-scope=all'])

    def test_absent_explicit_checks_never_import_providers_in_a_fresh_process(self):
        self.add('01.01')
        script='''import sys, importlib.abc
class Guard(importlib.abc.MetaPathFinder):
 def find_spec(self, fullname, path=None, target=None):
  if fullname.startswith("queuetie.provider_"): raise AssertionError(fullname)
sys.meta_path.insert(0,Guard())
from queuetie.cli import main
raise SystemExit(main(sys.argv[1:]))
'''
        proc=subprocess.run([sys.executable,'-B','-c',script,'--root',str(self.project),
            'check','--strict-models','--single-model-units','--json'],
            env=dict(os.environ,PYTHONPATH=str(ROOT/'src')),capture_output=True,text=True,timeout=30)
        self.assertEqual(proc.returncode,0,proc.stdout+proc.stderr)
        self.assertEqual(json.loads(proc.stdout)['data']['model_check']['counts']['resolutions']['not_applicable'],1)

    def test_python_check_project_error_contains_full_detached_report(self):
        self.add('01.01','x','missing');tracker=Tracker(self.project)
        state=deepcopy(tracker.state)
        with self.assertRaises(TaskError) as error:check_project(tracker,strict_models=True)
        check=error.exception.details['check']
        self.assertEqual(check['tasks'],1)
        check['model_check']['tasks'][0]['model_override']['spec']='changed'
        self.assertEqual(tracker.tasks['01.01'].model_override['spec'],'x')
        self.assertEqual(tracker.state,state)

    def test_ambiguous_trusted_providers_fail_without_executing_either(self):
        self.add('01.01','x');self.add('01.02')
        other=self.project/'other';other.mkdir(mode=0o700);(other/'example.py').write_text(PLUGIN)
        path=self.project/'queuetie.toml'
        path.write_text(path.read_text().replace('directories=["plugins"]','directories=["plugins","other"]'))
        change_state(self.project,'sync')
        config=capture_provider_configuration(project=Config.load(self.project))
        for candidate in config.registry(config.discover()).candidates:
            if candidate.provider_id=='example':self.store.approve(capture_artifact(candidate,project_root=self.project))
        with patch.object(AuthorizedArtifact,'execute',side_effect=AssertionError('execute')):
            report=self.check('--models',expected=2)
        self.assertEqual(report['issues'][0]['reason'],'provider_ambiguous')
        self.assertEqual(report['counts']['resolutions']['not_applicable'],1)

    def test_uniform_missing_provider_satisfies_unit_only_policy(self):
        self.add('01.01','x','missing',unit='uniform');self.add('01.02','x','missing',unit='uniform')
        self.add('01.03')
        with patch('queuetie.provider_configuration.capture_provider_configuration',side_effect=AssertionError('capture')):
            report=self.check('--single-model-units')
        self.assertEqual(report['counts']['unit_states'],dict(delegate=1,uniform=1,mixed=0,conflict=0))
        self.assertEqual(report['issues'],[])
        self.assertEqual(report['tasks'],[])

    def test_more_than_default_forecast_length_is_checked_without_page_limits(self):
        for index in range(1,25):
            self.add(f'01.{index:02}', 'opaque', 'missing')
        report=self.check('--strict-models',expected=2)
        self.assertEqual(report['counts']['tasks'],24)
        self.assertEqual(report['counts']['errors'],24)
        self.assertEqual([r['task'] for r in report['issues']],[f'01.{i:02}' for i in range(1,25)])
        self.assertEqual(report['counts']['distinct_requests'],1)

"""16.01: authoring policies on real proposals, workers and CLI boundaries."""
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

from queuetie.cli import main, build_parser
from queuetie.config import Config
from queuetie.errors import TaskError
from queuetie.model_validation import ModelAuthoringValidation, accepts
from queuetie.model_publication import ModelProposal
from queuetie.operations import initialize, add_task, edit_task, change_state
from queuetie.provider_artifacts import capture_artifact
from queuetie.provider_configuration import capture_provider_configuration
from queuetie.provider_invocation import ProviderInvocation
from queuetie.provider_resolution import ProviderResolver
from queuetie.provider_trust import UserTrustStore, AuthorizedArtifact
from queuetie.shell_completion import suggest
from queuetie.tracker import Tracker

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = '''from queuetie.provider_api import ModelSpecResult, Diagnostic, InvalidModelSpecError, InvalidProviderConfigError
print("IMPORT CHATTER")
class Plugin:
 api_version=1
 provider_id="example"
 plugin_version="1.0"
 description_schema="example.authoring.v1"
 def parse_model_spec(self, raw_spec, *, config):
  print("PARSER CHATTER")
  if config.get("bad"): raise InvalidProviderConfigError("bad option")
  if raw_spec == "invalid": raise InvalidModelSpecError("bad specification")
  if raw_spec == "crash": raise RuntimeError("private exception")
  if raw_spec == "badresult": return object()
  if raw_spec == "exit": raise SystemExit(7)
  return ModelSpecResult({"raw": raw_spec}, diagnostics=(Diagnostic("warning_code", "warning \\x1b[31m\\u202e", "warning"),))
plugin=Plugin()
'''


class ModelValidationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='qt model policy ')
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name).resolve()
        self.project = self.base / 'project'; self.project.mkdir(mode=0o700)
        self.home = self.base / 'home'; self.home.mkdir(mode=0o700)
        self.environment = dict(HOME=str(self.home), XDG_CONFIG_HOME=str(self.home / 'config'),
                                XDG_STATE_HOME=str(self.home / 'state'))
        self.env_patch = patch.dict(os.environ, self.environment); self.env_patch.start()
        self.addCleanup(self.env_patch.stop)
        initialize(self.project)
        add_task(self.project, '01.01', title='One', aliases=['first'])
        add_task(self.project, '01.02', title='Two', aliases=['second'])
        self.plugins = self.project / 'plugins'; self.plugins.mkdir(mode=0o700)
        self.plugin = self.plugins / 'example.py'; self.plugin.write_text(PLUGIN)
        self.configure()
        self.store = UserTrustStore.from_user_environment(project_root=self.project)

    def configure(self, policy=None, extra=''):
        path = self.project / 'queuetie.toml'
        base = path.read_text().split('\n[providers]')[0]
        text = '\n[providers]\n' + (f'authoring_policy = "{policy}"\n' if policy else '')
        text += extra + '\n[providers.discovery]\ninclude_user = false\ninclude_entry_points = false\ndirectories = ["plugins"]\n'
        path.write_text(base + text)
        change_state(self.project, 'sync')

    def user_config(self, text):
        path = self.home / 'config/queuetie/queuetie.toml'
        path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        path.write_text(text); path.chmod(0o600)
        return path

    def approve(self, path=None):
        cfg = capture_provider_configuration(project=Config.load(self.project))
        choices = cfg.registry(cfg.discover()).candidates
        candidate = next(c for c in choices if c.provider_id == 'example' and
                         c.as_dict()['candidate']['path'] == str(path or self.plugin))
        artifact = capture_artifact(candidate, project_root=self.project)
        self.store.approve(artifact)
        return candidate

    def files(self):
        return {str(p.relative_to(self.project)): (p.read_bytes(), p.stat().st_mtime_ns, p.stat().st_mode)
                for p in self.project.rglob('*') if p.is_file() and p.name != '.task-state.lock'}

    def cli(self, *args, expected=0, stdin='', human=False):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err), patch('sys.stdin', io.StringIO(stdin)):
            try:
                code = main(['--root', str(self.project), *args, *([] if human else ['--json'])])
            except SystemExit as error:
                code = error.code
        self.assertEqual(code, expected, out.getvalue() + err.getvalue())
        self.assertNotIn('Traceback', err.getvalue())
        if human:
            return out.getvalue(), err.getvalue()
        stream = out.getvalue() if not code else err.getvalue()
        self.assertEqual(err.getvalue() if not code else out.getvalue(), '')
        value = json.loads(stream)
        self.assertEqual(value['exit_code'], expected)
        self.assertEqual(value['ok'], expected == 0)
        return value['data'] if not code else value['error']

    def author(self, spec='model', *, policy=None, expected=0, extra=(), provider='example', **kwargs):
        return self.cli('edit', 'first', '--model-provider', provider, '--model-spec', spec,
                        *([] if policy is None else ['--model-validation', policy]), *extra,
                        expected=expected, **kwargs)

    def outcome(self, data, *, error=False):
        return (data['details'] if error else data)['model_validation']['results'][0]['model_resolution']

    def test_policy_table_covers_all_statuses_and_fails_closed(self):
        states = [('valid', None), ('unchecked', 'validation_skipped'), ('unchecked', 'not_requested'),
                  ('not_applicable', 'no_override'), ('invalid', 'invalid_specification'),
                  ('plugin_error', 'plugin_exception'), ('unvalidated', 'provider_missing'),
                  ('unvalidated', 'provider_disabled'), ('unvalidated', 'provider_untrusted'),
                  ('unvalidated', 'unknown_reason'), ('future_status', None)]
        for policy in ('auto', 'required', 'skip'):
            for state, reason in states:
                with self.subTest(policy=policy, state=state, reason=reason):
                    expected = ((state == 'valid' or state == 'unvalidated' and reason in
                        ('provider_missing', 'provider_disabled', 'provider_untrusted')) if policy == 'auto'
                        else state == 'valid' if policy == 'required'
                        else state == 'unchecked' and reason == 'validation_skipped')
                    self.assertEqual(accepts(policy, state, reason), expected)
        for policy in ('', 'AUTO', 1, None):
            with self.assertRaises(TaskError): accepts(policy, 'valid', None)

    def test_auto_missing_is_explicitly_unvalidated_and_warns(self):
        data = self.author(provider='absent')
        self.assertEqual(data['model_validation']['policy_source'], 'built_in')
        self.assertEqual(self.outcome(data)['reason'], 'provider_missing')
        self.assertTrue(data['model_validation']['accepted'])
        out, err = self.author(provider='absent', human=True)
        self.assertIn('Warning:', out); self.assertIn('unvalidated', out); self.assertEqual(err, '')
        self.assertFalse(self.store.directory.exists())

    def test_required_missing_rejects_without_publication_or_lock_creation(self):
        (self.project / '.task-state.lock').unlink()
        before = self.files()
        error = self.author(provider='absent', policy='required', expected=2)
        self.assertEqual(error['code'], 'model_validation_failed')
        self.assertEqual(error['details']['publication'], 'not-started')
        self.assertEqual(self.files(), before)
        self.assertFalse((self.project / '.task-state.lock').exists())

    def test_auto_untrusted_and_required_untrusted_never_import(self):
        self.plugin.write_text('raise AssertionError("never import")')
        with patch.object(AuthorizedArtifact, 'execute', side_effect=AssertionError('executed')):
            self.assertEqual(self.outcome(self.author())['reason'], 'provider_untrusted')
            before = self.files()
            self.assertEqual(self.outcome(self.author(policy='required', expected=2), error=True)['reason'], 'provider_untrusted')
            self.assertEqual(self.files(), before)

    def test_disabled_auto_and_required_do_not_execute(self):
        candidate = self.approve()
        self.configure(extra='disabled_candidates = [' + json.dumps(candidate.candidate_id) + ']\n')
        with patch.object(AuthorizedArtifact, 'execute', side_effect=AssertionError('executed')):
            self.assertEqual(self.outcome(self.author())['reason'], 'provider_disabled')
            before = self.files()
            self.assertEqual(self.outcome(self.author(policy='required', expected=2), error=True)['reason'], 'provider_disabled')
            self.assertEqual(before, self.files())

    def test_trusted_auto_and_required_accept_exact_description_without_chatter(self):
        self.approve(); spec = '\ufeff  café\r\n${HOME}\x01\u202e '
        for policy in ('auto', 'required'):
            data = self.author(spec, policy=policy)
            out = self.outcome(data)
            self.assertEqual(out['status'], 'valid')
            self.assertEqual(out['description'], {'raw': spec})
            self.assertEqual(data['model_override'], {'provider': 'example', 'spec': spec})
            self.assertEqual(out['diagnostics'][0]['severity'], 'warning')
            self.assertGreater(out['provenance']['worker']['stdout']['retained_bytes'], 0)

    def test_invalid_specification_rejects_auto_and_required_not_skip(self):
        self.approve()
        for policy in ('auto', 'required'):
            before = self.files(); error = self.author('invalid', policy=policy, expected=2)
            self.assertEqual(self.outcome(error, error=True)['status'], 'invalid')
            self.assertEqual(self.files(), before)
        self.assertEqual(self.outcome(self.author('invalid', policy='skip'))['status'], 'unchecked')

    def test_unexpected_exit_crash_and_bad_results_reject_without_mutation(self):
        self.approve()
        for spec in ('crash', 'badresult', 'exit'):
            for policy in ('auto', 'required'):
                before = self.files(); error = self.author(spec, policy=policy, expected=2)
                self.assertEqual(self.outcome(error, error=True)['status'], 'plugin_error')
                self.assertEqual(self.files(), before)

    def test_invalid_plugin_configuration_is_distinct_from_invalid_spec(self):
        self.approve()
        with (self.project / 'queuetie.toml').open('a') as f:
            f.write('\n[providers.settings.example]\nbad = true\n')
        before = self.files()
        error = self.author(expected=2)
        self.assertEqual(self.outcome(error, error=True)['reason'], 'invalid_provider_config')
        self.assertEqual(self.files(), before)

    def test_malformed_trusted_interface_rejects_auto(self):
        self.plugin.write_text('plugin = object()\n'); self.approve()
        before = self.files(); result = self.author(expected=2)
        self.assertEqual(self.outcome(result, error=True)['status'], 'plugin_error')
        self.assertEqual(before, self.files())

    def test_ambiguity_does_not_select_an_arbitrary_approved_plugin(self):
        other = self.project / 'other'; other.mkdir()
        (other / 'example.py').write_text(PLUGIN)
        p = self.project / 'queuetie.toml'
        p.write_text(p.read_text().replace('["plugins"]', '["plugins", "other"]'))
        self.approve(); self.approve(other / 'example.py')
        before = self.files()
        with patch.object(AuthorizedArtifact, 'execute', side_effect=AssertionError('executed')):
            for policy in ('auto', 'required'):
                error = self.author(policy=policy, expected=2)
                self.assertEqual(self.outcome(error, error=True)['reason'], 'provider_ambiguous')
        self.assertEqual(before, self.files())

    def test_stale_binding_cannot_fall_back_to_auto_missing(self):
        self.configure(extra='[providers.bindings]\nexample = "file:' + '0'*64 + '"\n')
        before = self.files(); error = self.author(expected=2)
        self.assertEqual(self.outcome(error, error=True)['status'], 'plugin_error')
        self.assertEqual(before, self.files())

    def test_explicit_skip_and_project_skip_do_no_provider_imports(self):
        guard = '''import sys
from queuetie.cli import main
def guard(name, *args):
 if name == 'import' and (args[0][0].startswith('queuetie.provider_')):
  raise AssertionError('provider service imported: ' + args[0][0])
sys.addaudithook(guard)
raise SystemExit(main(sys.argv[1:]))
'''
        for policy in ('explicit', 'project'):
            self.configure('skip' if policy == 'project' else 'required')
            argv = [sys.executable, '-B', '-c', guard, '--root', str(self.project), 'edit', 'first',
                    '--model-provider', 'example', '--model-spec', 'invalid', '--json']
            if policy == 'explicit': argv += ['--model-validation', 'skip']
            env = dict(os.environ, PYTHONPATH=str(ROOT / 'src'), XDG_CONFIG_HOME='/nonexistent/irrelevant')
            r = subprocess.run(argv, env=env, capture_output=True, text=True, timeout=30)
            self.assertEqual(r.returncode, 0, r.stdout+r.stderr)
            self.assertEqual(self.outcome(json.loads(r.stdout)['data'])['status'], 'unchecked')

    def test_user_default_skip_never_discovers_or_opens_trust(self):
        self.user_config('schema=1\n[providers]\nauthoring_policy="skip"\n')
        with patch('queuetie.provider_configuration.ProviderConfiguration.discover', side_effect=AssertionError('discovery')), \
             patch.object(UserTrustStore, 'snapshot', side_effect=AssertionError('trust')):
            data = self.author()
        self.assertEqual(data['model_validation']['policy_source'], 'user')
        self.assertEqual(self.outcome(data)['status'], 'unchecked')

    def test_user_project_and_invocation_policy_precedence(self):
        self.user_config('schema=1\n[providers]\nauthoring_policy="required"\n')
        self.assertEqual(self.author(provider='absent', expected=2)['details']['model_validation']['policy_source'], 'user')
        self.configure('auto')
        self.assertEqual(self.author(provider='absent')['model_validation']['policy_source'], 'project')
        data = self.author(provider='absent', policy='required', expected=2)
        self.assertEqual(data['details']['model_validation']['policy_source'], 'invocation')
        self.configure('required')
        self.assertEqual(self.outcome(self.author(policy='skip'))['status'], 'unchecked')

    def test_malformed_user_configuration_fails_before_publication_except_skip(self):
        self.user_config('broken=[ ')
        before = self.files(); error = self.author(expected=2)
        self.assertEqual(error['details']['category'], 'provider_configuration')
        self.assertEqual(before, self.files())
        self.assertEqual(self.outcome(self.author(policy='skip'))['status'], 'unchecked')

    def test_unsafe_trust_context_is_not_automatic_unvalidated_storage(self):
        with patch.dict(os.environ, {'XDG_STATE_HOME': str(self.project / 'state')}):
            before = self.files(); error = self.author(expected=2)
            self.assertEqual(self.outcome(error, error=True)['reason'], 'provider_trust_error')
            self.assertEqual(before, self.files())

    def test_batch_validates_shared_pair_once_and_preserves_input_order(self):
        self.approve(); original = AuthorizedArtifact.execute; calls = []
        def execute(handle, **kwargs):
            calls.append(kwargs['model_override']); return original(handle, **kwargs)
        with patch.object(AuthorizedArtifact, 'execute', execute):
            data = self.cli('edit', 'second', '--also', 'first', '--model-provider', 'example', '--model-spec', 'good')
        self.assertEqual(len(calls), 1)
        self.assertEqual(data['model_validation']['results'][0]['tasks'], ['01.02', '01.01'])
        self.assertEqual([i['model_override'] for i in data['items']], [{'provider':'example','spec':'good'}]*2)
        self.assertNotIn('model_validation', self.cli('status', 'first'))
        self.assertNotIn('description_schema', (self.project / 'TASKS.md').read_text())

    def test_batch_rejection_leaves_all_fields_and_targets_unchanged(self):
        self.approve(); before = self.files()
        data = self.author('invalid', extra=['--also', 'second', '--title', 'Do not publish'], expected=2)
        self.assertEqual(data['details']['model_validation']['results'][0]['tasks'], ['01.01', '01.02'])
        self.assertEqual(self.files(), before)

    def test_unknown_duplicate_target_or_invalid_graph_never_invokes_validation(self):
        with patch.object(ModelAuthoringValidation, '__call__', side_effect=AssertionError('validation')):
            for extra in (['--also','99.99'], ['--also','01.01'], ['--requires','01.01']):
                before = self.files(); self.author(extra=extra, expected=2)
                self.assertEqual(self.files(), before)

    def test_same_pair_revalidates_but_success_does_not_rewrite_files(self):
        self.approve(); self.author()
        before = self.files(); original = AuthorizedArtifact.execute; calls = []
        def execute(handle, **kwargs): calls.append(1); return original(handle, **kwargs)
        with patch.object(AuthorizedArtifact, 'execute', execute): self.author(policy='required')
        self.assertEqual(calls, [1]); self.assertEqual(self.files(), before)

    def test_identical_invalid_pair_is_not_excused_as_noop(self):
        self.approve(); self.author('invalid', policy='skip'); before = self.files()
        self.author('invalid', expected=2); self.assertEqual(self.files(), before)

    def test_clear_title_description_and_lifecycle_ignore_required_default(self):
        self.author(policy='skip'); self.configure('required')
        with patch.object(ModelAuthoringValidation, '__call__', side_effect=AssertionError('validation')):
            for args in [('edit','first','--title','Retained'), ('edit','first','--description','Prose'),
                         ('edit','first','--clear-model'), ('add','01.03','--title','Default'),
                         ('done','first','-m','Completed'), ('reopen','first','--reason','More work'),
                         ('remove','first'), ('restore','first','--reason','Restore')]:
                data = self.cli(*args); self.assertNotIn('model_validation', data)

    def test_file_and_stdin_specs_preserve_exact_bytes_and_validate(self):
        self.approve(); raw = '\ufeff \u03a9\r\nline\r\t '
        path = self.base / 'spec.txt'; path.write_bytes(raw.encode())
        for source in (str(path), '-'):
            data = self.cli('edit','first','--model-provider','example','--model-spec-file',source,
                            '--model-validation','required', stdin=raw)
            self.assertEqual(self.outcome(data)['description'], {'raw': raw})

    def test_preview_validates_without_writing_and_rejects_invalid(self):
        self.approve(); (self.project / '.task-state.lock').unlink(); before = self.files()
        data = self.author(extra=['--dry-run'])
        self.assertEqual(self.outcome(data)['status'], 'valid')
        self.assertEqual(data['operation'], 'edit')
        self.author('invalid', extra=['--dry-run'], expected=2)
        self.assertEqual(before, self.files()); self.assertFalse((self.project / '.task-state.lock').exists())

    def test_add_preview_explicit_auto_id_and_rejected_add(self):
        self.approve(); before = self.files()
        data = self.cli('add','--title','Preview','--model-provider','example','--model-spec','good','--dry-run')
        self.assertEqual(data['candidate_id'], '01.03')
        self.assertEqual(data['model_validation']['results'][0]['tasks'], ['01.03'])
        self.cli('add','--title','Rejected','--model-provider','example','--model-spec','invalid',expected=2)
        self.assertEqual(before, self.files())
        data = self.cli('add','--title','New','--model-provider','example','--model-spec','good')
        self.assertEqual(data['task'], '01.03'); self.assertEqual(self.outcome(data)['status'], 'valid')

    def test_real_worker_executes_without_writer_or_reader_lock(self):
        self.approve(); original = AuthorizedArtifact.execute; seen = []
        def execute(handle, **kwargs):
            fd = os.open(self.project / '.task-state.lock', os.O_RDWR)
            try: fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            finally: os.close(fd)
            seen.append(True); return original(handle, **kwargs)
        with patch.object(AuthorizedArtifact, 'execute', execute): self.author()
        self.assertEqual(seen, [True])

    def test_independent_edit_during_worker_is_preserved(self):
        self.approve(); original = AuthorizedArtifact.execute
        def execute(handle, **kwargs):
            edit_task(self.project, '01.01', changes={'title':'Concurrent title'})
            return original(handle, **kwargs)
        with patch.object(AuthorizedArtifact, 'execute', execute): data = self.author()
        self.assertEqual(data['title'], 'Concurrent title')

    def test_same_field_edit_during_validation_causes_conflict(self):
        self.approve(); original = AuthorizedArtifact.execute
        def execute(handle, **kwargs):
            edit_task(self.project,'01.01', changes={'model_override':{'provider':'other','spec':'newer'}})
            return original(handle, **kwargs)
        with patch.object(AuthorizedArtifact, 'execute', execute): error = self.author(expected=2)
        self.assertEqual(error['code'], 'conflict')
        self.assertEqual(Tracker(self.project).tasks['01.01'].model_override, {'provider':'other','spec':'newer'})

    def test_interruption_rejects_without_publishing(self):
        before = self.files()
        with patch.object(ProviderInvocation, 'resolve', side_effect=KeyboardInterrupt):
            data = self.author(expected=130)
        self.assertEqual(data['code'], 'interrupted'); self.assertEqual(self.files(), before)

    def test_returned_hook_reports_are_detached_and_hook_is_single_use(self):
        hook = ModelAuthoringValidation('skip')
        edit_task(self.project,'first',changes={'model_override':{'provider':'example','spec':'x'}},_model_validator=hook)
        report = hook.report; report['results'][0]['model_override']['spec'] = 'tampered'
        self.assertEqual(hook.report['results'][0]['model_override']['spec'], 'x')
        with self.assertRaises(TaskError):
            edit_task(self.project,'first',changes={'model_override':{'provider':'example','spec':'x'}},_model_validator=hook)

    def test_invalid_flag_combinations_and_repeat_options_fail_before_stdin(self):
        for args in [('edit','first','--model-validation','required'),
                     ('edit','first','--clear-model','--model-validation','skip'),
                     ('edit','--sequence','sequence','--title','x','--model-validation','skip'),
                     ('edit','first','--model-provider','example','--model-spec-file','-',
                      '--model-validation','auto','--model-validation','skip'),
                     ('edit','first','--model-provider','example','--model-spec-file','-',
                      '--model-validation','invalid')]:
            before = self.files(); self.cli(*args, expected=2); self.assertEqual(before, self.files())

    def test_help_and_completion_are_static_and_hide_sequence_option(self):
        with patch.object(ProviderResolver, 'resolve', side_effect=AssertionError('provider')):
            self.assertEqual(suggest(['edit','first','--model-validation','']), ['auto','required','skip'])
            self.assertNotIn('--model-validation', suggest(['edit','--sequence','seq','--']))
            self.assertIn('--model-validation', suggest(['add','--']))
            self.assertIn('model-validation', build_parser()._subparsers._group_actions[0].choices['edit'].format_help())

    def test_human_diagnostics_escape_terminal_sequences(self):
        self.approve(); out, err = self.author(human=True)
        self.assertNotIn('\x1b', out); self.assertNotIn('\u202e', out)
        self.assertIn('\\u001b', out); self.assertIn('\\u202e', out)
        self.assertEqual(err, '')
        out, err = self.author('invalid', expected=2, human=True)
        self.assertEqual(out, ''); self.assertIn('invalid', err)

    def test_editor_composes_and_validation_failure_retains_draft(self):
        import shlex
        self.approve()
        case = self.base / 'editor.json'; case.write_text(json.dumps({'text':'Edited prose.'}))
        env = dict(os.environ, EDITOR=shlex.join([sys.executable, str(ROOT/'tests/fake_editor.py'), str(case)]),
                   PYTHONPATH=str(ROOT/'src'))
        env.pop('VISUAL', None)
        def run(spec):
            return subprocess.run([sys.executable,'-B','-m','queuetie','--root',str(self.project),
                'edit','first','--editor','--model-provider','example','--model-spec',spec,'--json'],
                env=env,capture_output=True,text=True,timeout=40)
        good = run('good'); self.assertEqual(good.returncode,0,good.stderr)
        self.assertEqual(Tracker(self.project).tasks['01.01'].description,'Edited prose.')
        before = {k:v for k,v in self.files().items() if not k.startswith('.queuetie/')}
        case.write_text(json.dumps({'text':'Rejected draft.'}))
        bad = run('invalid'); self.assertEqual(bad.returncode,2,bad.stdout+bad.stderr)
        self.assertEqual(bad.stdout,'')
        error = json.loads(bad.stderr)['error']; self.assertEqual(error['code'],'model_validation_failed')
        self.assertEqual(Path(error['details']['draft_path']).read_text(),'Rejected draft.')
        for path, value in before.items(): self.assertEqual(self.files()[path],value)

    def test_timeout_is_failed_validation_not_unavailable_storage(self):
        self.plugin.write_text(PLUGIN.replace('  print("PARSER CHATTER")', '  import time; time.sleep(10)'))
        self.approve()
        with (self.project/'queuetie.toml').open('a') as f:
            f.write('\n[providers.limits]\ntimeout_seconds=0.3\n')
        before = self.files(); error = self.author(expected=2)
        value = self.outcome(error,error=True)
        self.assertEqual((value['status'],value['reason']),('plugin_error','worker_timeout'))
        self.assertTrue(value['provenance']['worker']['cleanup']['leader_reaped'])
        self.assertEqual(self.files(),before)

    def test_invalid_structure_cannot_be_bypassed_by_skip(self):
        for spec in ('', ' ', '\0', 'x'*16385):
            before = self.files(); error = self.author(spec,policy='skip',expected=2)
            self.assertEqual(error['code'],'invalid_data'); self.assertEqual(self.files(),before)

    def test_archived_unvalidated_pair_restores_under_required_policy(self):
        self.author('invalid',policy='skip'); self.configure('required')
        with patch.object(ModelAuthoringValidation,'__call__',side_effect=AssertionError('validation')):
            self.cli('done','first','-m','Actual executor evidence')
            self.cli('reopen','first','--reason','Repeat work')
            self.cli('remove','first'); self.cli('restore','first','--reason','Keep original request')
        self.assertEqual(Tracker(self.project).tasks['01.01'].model_override,{'provider':'example','spec':'invalid'})

    def test_skip_shape_matches_runtime_typed_outcome(self):
        from queuetie.provider_results import ModelResolution
        from queuetie.provider_resolution import ProviderResolution
        row = self.outcome(self.author('invalid',policy='skip'))
        wanted = ProviderResolution(ModelResolution(model_override={'provider':'example','spec':'invalid'},
            status='unchecked',reason='validation_skipped')).to_dict()['model_resolution']
        self.assertEqual(row,wanted)

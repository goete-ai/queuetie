"""16.03 standalone parsing, explicit scope, shared outcomes and strict no-write reads."""
from contextlib import redirect_stdout, redirect_stderr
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
from queuetie.configuration_schema import ProviderConfigurationError
from queuetie.model_inspection import resolve_model_report
from queuetie.operations import initialize, add_task
from queuetie.provider_artifacts import capture_artifact
from queuetie.provider_configuration import capture_provider_configuration
from queuetie.provider_invocation import ProviderInvocation
from queuetie.provider_trust import UserTrustStore, AuthorizedArtifact, ProviderTrustError
from queuetie.shell_completion import suggest
from queuetie.tracker import Tracker
from model_describe_scenario import PLUGIN, snapshot

ROOT = Path(__file__).resolve().parents[1]


class StandaloneModelDescriptionTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='qt standalone Ω ')
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.home = self.base/'home'; self.home.mkdir(mode=0o700)
        self.cwd = self.base/'cwd'; self.cwd.mkdir(mode=0o700)
        self.project = self.base/'project'; self.project.mkdir(mode=0o700)
        self.plugins = self.home/'config/queuetie/providers'; self.plugins.mkdir(parents=True, mode=0o700)
        self.plugin = self.plugins/'example.py'; self.plugin.write_text(PLUGIN)
        self.user_config = self.plugins.parent/'queuetie.toml'
        self.configure_user()
        env = dict(HOME=str(self.home), XDG_CONFIG_HOME=str(self.home/'config'), XDG_STATE_HOME=str(self.home/'state'))
        patched = patch.dict(os.environ, env); patched.start(); self.addCleanup(patched.stop)
        cwd = Path.cwd(); os.chdir(self.cwd); self.addCleanup(os.chdir, cwd)

    def configure_user(self, extra='', tail=''):
        self.user_config.write_text('schema=1\n[providers]\n'+extra+
            '\n[providers.discovery]\ninclude_entry_points=false\n'+tail)

    def approve(self, *, project=None, directory=None):
        cfg = capture_provider_configuration(project=Config.load(project) if project else None,
            invocation=None if directory is None else {'discovery': {'directories':[str(directory)]}})
        candidates = [c for c in cfg.registry(cfg.discover()).candidates if c.provider_id == 'example']
        if directory is not None:
            candidates = [c for c in candidates if Path(c.as_dict()['candidate']['root']) == directory]
        self.assertEqual(len(candidates),1)
        store = UserTrustStore.from_user_environment(project_root=project)
        store.approve(capture_artifact(candidates[0], project_root=project))
        return candidates[0]

    def cli(self, *args, expected=0, human=False, raw=False, stdin=None):
        out, err = io.StringIO(), io.StringIO()
        before = snapshot(self.base)
        with redirect_stdout(out), redirect_stderr(err), patch('sys.stdin', stdin or io.StringIO('')):
            try:
                code = main([*args, *([] if human else ['--json'])])
            except SystemExit as error:
                code = error.code
        self.assertEqual(code,expected,out.getvalue()+err.getvalue())
        self.assertEqual(self.base_snapshot(),before,'read-only operation changed files')
        self.assertEqual(err.getvalue() if expected == 0 else out.getvalue(),'')
        text = out.getvalue() if expected == 0 else err.getvalue()
        self.assertTrue(text.endswith('\n'))
        self.assertFalse(text.endswith('\n\n'))
        self.assertNotIn('\x1b',text); self.assertNotIn('\u202e',text)
        if human: return text
        envelope=json.loads(text)
        self.assertEqual(envelope['schema_version'],1)
        self.assertEqual(envelope['command'],'model')
        self.assertEqual(envelope['exit_code'],expected)
        self.assertEqual(envelope['ok'],expected==0)
        if raw:return envelope
        return envelope['data'] if expected==0 else envelope['error']

    def base_snapshot(self):return snapshot(self.base)

    def describe(self, *args, **kwargs):
        return self.cli('model','describe','--provider','example',*args,**kwargs)

    def test_missing_provider_returns_typed_data_without_tracker_or_trust(self):
        data=self.cli('model','describe','--provider','absent','--spec','opaque')
        self.assertEqual(set(data),{'model_override','model_resolution'})
        self.assertEqual(data['model_resolution']['status'],'unvalidated')
        self.assertEqual(data['model_resolution']['reason'],'provider_missing')
        self.assertFalse((self.home/'state').exists())
        self.assertEqual(list(self.cwd.iterdir()),[])

    def test_strict_missing_provider_keeps_exact_pair_and_resolution_in_error(self):
        value=self.cli('model','describe','--provider','absent','--spec','opaque','--strict',expected=2)
        self.assertEqual(value['code'],'model_validation_failed')
        self.assertEqual(value['details']['model_override'],{'provider':'absent','spec':'opaque'})
        self.assertEqual(value['details']['model_resolution']['reason'],'provider_missing')
        self.assertEqual(value['details']['required_status'],'valid')

    def test_exact_inline_file_and_stdin_utf8_including_bom_crlf_whitespace(self):
        self.approve()
        raw='\ufeff  café\r\n${HOME}\\u1234\t  '
        path=self.cwd/'spec';path.write_bytes(raw.encode())
        for source,stream in [(('--spec',raw),None),(('--spec-file',str(path)),None),
                              (('--spec-file','-'),io.TextIOWrapper(io.BytesIO(raw.encode()),encoding='ascii'))]:
            with self.subTest(source=source):
                data=self.describe(*source,stdin=stream)
                self.assertEqual(data['model_override'],{'provider':'example','spec':raw})
                self.assertEqual(data['model_resolution']['description'],{'raw':raw,'mode':None})

    def test_literal_dash_file_is_not_stdin(self):
        self.approve();(self.cwd/'-').write_text('file contents')
        data=self.describe('--spec-file','./-',stdin=io.StringIO('NOT THE FILE'))
        self.assertEqual(data['model_override']['spec'],'file contents')

    def test_strict_valid_warning_does_not_fail_and_is_shared_task_structure(self):
        self.approve(project=self.project)
        initialize(self.project);add_task(self.project,'01.01',title='comparison',
            model_override={'provider':'example','spec':'model'})
        data=self.describe('--root',str(self.project),'--spec','model','--strict')
        tracker=Tracker(self.project)
        other=resolve_model_report(tracker,{'model_override':data['model_override']})
        self.assertEqual(set(other),set(data))
        for key in ('status','reason','validation_scope','plugin','description_schema','description','diagnostics'):
            self.assertEqual(data['model_resolution'][key],other['model_resolution'][key])
        self.assertEqual(data['model_resolution']['provenance']['source'],other['model_resolution']['provenance']['source'])

    def test_untrusted_is_never_implicitly_approved_or_executed(self):
        with patch.object(AuthorizedArtifact,'execute',side_effect=AssertionError('execute')):
            data=self.describe('--spec','model')
            self.assertEqual(data['model_resolution']['reason'],'provider_untrusted')
            error=self.describe('--spec','model','--strict',expected=2)
            self.assertEqual(error['code'],'model_validation_failed')
        self.assertFalse((self.home/'state').exists())

    def test_invalid_spec_and_plugin_errors_are_data_unless_strict(self):
        self.approve()
        for raw,status in [('invalid','invalid'),('crash','plugin_error'),('badresult','plugin_error')]:
            with self.subTest(raw=raw):
                data=self.describe('--spec',raw)
                self.assertEqual(data['model_resolution']['status'],status)
                self.assertIsNone(data['model_resolution']['description'])
                error=self.describe('--spec',raw,'--strict',expected=2)
                self.assertEqual(error['details']['model_resolution']['status'],status)
                self.assertNotIn('DO NOT EXPOSE PRIVATE CRASH TEXT',json.dumps(error))

    def test_disabled_is_data_and_does_not_load(self):
        candidate=self.approve()
        self.configure_user('disabled_candidates='+json.dumps([candidate.candidate_id])+'\n')
        with patch.object(AuthorizedArtifact,'execute',side_effect=AssertionError('execute')):
            self.assertEqual(self.describe('--spec','x')['model_resolution']['reason'],'provider_disabled')
            self.assertEqual(self.describe('--spec','x','--strict',expected=2)['code'],'model_validation_failed')

    def test_worker_timeout_obeys_configured_limit_and_never_falls_back(self):
        self.configure_user(tail='\n[providers.limits]\ntimeout_seconds=0.5\n');self.approve()
        error=self.describe('--spec','hang','--strict',expected=2)
        self.assertEqual(error['details']['model_resolution']['reason'],'worker_timeout')
        self.assertIsNone(error['details']['model_resolution']['description'])

    def test_reduced_spec_execution_limit_is_not_bypassed_by_standalone_path(self):
        self.configure_user(tail='\n[providers.limits]\nspec_max_bytes=8\n');self.approve()
        data=self.describe('--spec','x'*9)
        self.assertEqual(data['model_resolution']['status'],'plugin_error')
        self.assertIsNone(data['model_resolution']['description'])
        self.assertEqual(self.describe('--spec','x'*8,'--strict')['model_resolution']['status'],'valid')

    def test_bundled_source_remains_available_with_external_sources_disabled(self):
        from queuetie import provider_discovery
        package=self.base/'installation/queuetie';(package/'provider_plugins').mkdir(parents=True)
        (package/'provider_plugins/example.py').write_text(PLUGIN)
        with patch.object(provider_discovery,'_PACKAGE_DIRECTORY',package):
            data=self.describe('--spec','model','--no-user-config','--no-user-directory','--no-entry-points','--strict')
        self.assertEqual(data['model_resolution']['provenance']['source'],'bundled')
        self.assertFalse((self.home/'state').exists())

    def test_no_ambient_project_discovery_or_tracker_read(self):
        self.approve()
        (self.cwd/'queuetie.toml').write_text('invalid TOML !')
        (self.cwd/'TASKS.md').write_bytes(b'\xff')
        with patch('queuetie.cli.discover_root',side_effect=AssertionError('discovery')),\
             patch('queuetie.config.Config.load',side_effect=AssertionError('config load')),\
             patch.object(Tracker,'__init__',side_effect=AssertionError('tracker')):
            self.assertEqual(self.describe('--spec','model','--strict')['model_resolution']['status'],'valid')

    def test_explicit_bare_directory_requires_no_initialization_or_tracker_read(self):
        self.approve(project=self.project)
        with patch.object(Tracker,'__init__',side_effect=AssertionError('tracker')):
            self.assertEqual(self.describe('--root',str(self.project),'--spec','model')['model_resolution']['status'],'valid')
        self.assertEqual(list(self.project.iterdir()),[])

    def test_project_config_is_used_only_with_root_and_scoped_approval(self):
        self.configure_user(tail='\n[providers.settings.example]\nmode="user"\n')
        (self.project/'queuetie.toml').write_text('schema=1\n[providers.settings.example]\nmode="project"\n')
        self.approve()
        self.assertEqual(self.describe('--root',str(self.project),'--spec','model')['model_resolution']['reason'],'provider_untrusted')
        self.approve(project=self.project)
        data=self.describe('--root',str(self.project),'--spec','model','--strict')
        self.assertEqual(data['model_resolution']['description']['mode'],'project')
        self.assertEqual(self.describe('--spec','model')['model_resolution']['description']['mode'],'user')

    def test_explicit_project_tracker_contents_are_not_read(self):
        (self.project/'TASKS.md').write_bytes(b'\xff malformed tracker')
        (self.project/'task-state.json').write_text('not json')
        self.approve(project=self.project)
        self.assertEqual(self.describe('--root',str(self.project),'--spec','model','--strict')['model_resolution']['status'],'valid')

    def test_explicit_configuration_flags_work_before_and_after_action(self):
        self.approve()
        store=UserTrustStore.from_user_environment().directory
        for args in [('model','--user-config',str(self.user_config),'--trust-store',str(store),'describe'),
                     ('model','describe','--user-config',str(self.user_config),'--trust-store',str(store))]:
            with self.subTest(args=args):
                data=self.cli(*args,'--provider','example','--spec','model','--strict')
                self.assertEqual(data['model_resolution']['status'],'valid')

    def test_ambiguous_sources_and_explicit_candidate_have_no_implicit_fallback(self):
        first=self.approve()
        external=self.base/'external';external.mkdir();(external/'example.py').write_text(PLUGIN)
        second=self.approve(directory=external)
        data=self.describe('--provider-directory',str(external),'--spec','model')
        self.assertEqual(data['model_resolution']['reason'],'provider_ambiguous')
        data=self.describe('--provider-directory',str(external),'--candidate',second.candidate_id,'--spec','model','--strict')
        self.assertEqual(data['model_resolution']['status'],'valid')
        self.assertNotEqual(first.candidate_id,second.candidate_id)

    def test_relative_invocation_directory_is_reported_as_config_failure(self):
        data=self.describe('--provider-directory','relative','--spec','model')
        self.assertEqual(data['model_resolution']['reason'],'invalid_provider_config')
        self.assertEqual(self.describe('--provider-directory','relative','--spec','model','--strict',expected=2)['code'],'model_validation_failed')

    def test_native_config_setup_failure_uses_shared_resolution_observation(self):
        self.user_config.write_text('invalid = !')
        data=self.describe('--spec','model')
        self.assertEqual(data['model_resolution']['reason'],'invalid_provider_config')
        self.assertFalse(data['model_resolution']['provenance']['execution_requested'])
        self.assertEqual(self.describe('--spec','model','--strict',expected=2)['code'],'model_validation_failed')

    def test_trust_setup_failure_remains_typed_data_with_strict_failure(self):
        with patch.object(UserTrustStore,'from_user_environment',side_effect=ProviderTrustError('unsafe_trust_directory')):
            data=self.describe('--spec','model')
            self.assertEqual(data['model_resolution']['reason'],'provider_trust_error')
            self.assertEqual(self.describe('--spec','model','--strict',expected=2)['code'],'model_validation_failed')

    def test_no_credentials_or_external_sdk_configuration_inference(self):
        self.approve()
        with patch.dict(os.environ,{'OPENAI_API_KEY':'DO-NOT-CAPTURE','ANTHROPIC_API_KEY':'DO-NOT-CAPTURE',
                                   'CODEX_HOME':'DO-NOT-CAPTURE','QUEUETIE_MODEL':'DO-NOT-CAPTURE'}):
            data=self.describe('--spec','opaque','--strict')
            self.assertNotIn('DO-NOT-CAPTURE',json.dumps(data))
            self.assertIsNone(data['model_resolution']['description']['mode'])

    def test_strict_no_project_and_empty_sources_do_not_create_any_files(self):
        self.plugin.unlink();self.user_config.unlink()
        data=self.cli('--json','model','--no-project','describe','--provider','absent','--spec','x',raw=True)
        self.assertTrue(data['ok'])
        self.assertFalse((self.home/'state').exists())

    def test_invalid_identifiers_flags_and_repeated_inputs_fail_before_read_or_resolution(self):
        class Unreadable:
            def read(self,*args):raise AssertionError('stdin consumed')
        variants=[[],['--spec','x'],['--provider','example'],
                  ['--provider','Example','--spec-file','-'],
                  ['--provider','example','--spec','x','--spec-file','-'],
                  ['--provider','example','--spec','x','--spec','y'],
                  ['--provider','example','--provider','other','--spec','x'],
                  ['--provider','example','--spec-file','-','--spec-file','-'],
                  ['--provider','example','--spec','x','--strict','--strict'],
                  ['--provider','example','--spec-file','-','--include-optional'],
                  ['--provider','example','--spec-file','-','--root',str(self.project),'--no-project'],
                  ['--provider','example','--spec-file','-','--no-user-config','--user-config',str(self.user_config)],
                  ['--provider','example','--spec-file','-','--candidate','invalid']]
        with patch.object(ProviderInvocation,'resolve',side_effect=AssertionError('resolve')):
            for args in variants:
                with self.subTest(args=args):
                    error=self.cli('model','describe',*args,expected=2,stdin=Unreadable())
                    self.assertEqual(error['code'],'invalid_arguments')

    def test_duplicate_parent_child_config_options_are_not_last_wins(self):
        for flag,path in [('--user-config',self.user_config),('--trust-store',self.base/'store')]:
            self.assertEqual(self.cli('model',flag,str(path),'describe',flag,str(path),
                '--provider','example','--spec','x',expected=2)['code'],'invalid_arguments')

    def test_empty_nul_surrogate_and_multibyte_oversize_are_structural_errors(self):
        for raw in ['', ' \t\r\n','x\x00y','\ud800','é'*8193]:
            with self.subTest(raw=repr(raw)), patch.object(ProviderInvocation,'resolve',side_effect=AssertionError('resolve')):
                self.assertEqual(self.describe('--spec',raw,expected=2)['code'],'invalid_data')

    def test_utf8_byte_boundary_exact_and_over_limit(self):
        self.approve()
        self.assertEqual(self.describe('--spec','é'*8192,'--strict')['model_resolution']['status'],'valid')
        self.assertEqual(self.describe('--spec','x'*16385,expected=2)['code'],'invalid_data')

    def test_stdin_is_one_bounded_capture_with_short_reads(self):
        class ShortStream:
            def __init__(self,data):self.data=data;self.total=0
            def read(self,n):
                chunk=self.data[:min(3,n)];self.data=self.data[len(chunk):];self.total+=len(chunk);return chunk
        self.approve();stream=ShortStream(b'line\r\nsecond')
        data=self.describe('--spec-file','-',stdin=stream)
        self.assertEqual(data['model_override']['spec'],'line\r\nsecond')
        self.assertEqual(stream.total,12)
        stream=ShortStream(b'x'*20000)
        self.assertEqual(self.describe('--spec-file','-',stdin=stream,expected=2)['code'],'invalid_data')
        self.assertEqual(stream.total,16385)

    def test_bad_utf8_file_stdin_missing_file_and_directory_are_clean_errors(self):
        path=self.cwd/'bad';path.write_bytes(b'\xff')
        for args,stdin,code in [(('--spec-file',str(path)),None,'invalid_data'),
                (('--spec-file','-'),io.BytesIO(b'\xff'),'invalid_data'),
                (('--spec-file',str(self.cwd/'missing')),None,'io_error'),
                (('--spec-file',str(self.cwd)),None,'invalid_data')]:
            with self.subTest(args=args):
                self.assertEqual(self.describe(*args,stdin=stdin,expected=2)['code'],code)

    def test_fifo_rejected_without_blocking_and_without_provider_capture(self):
        path=self.cwd/'fifo';os.mkfifo(path)
        # The generic snapshot deliberately reads ordinary files only, so no FIFO read.
        with patch.object(ProviderInvocation,'resolve',side_effect=AssertionError('resolve')):
            self.assertEqual(self.describe('--spec-file',str(path),expected=2)['code'],'invalid_data')

    def test_spec_file_may_be_named_like_tracker_file_without_loading_a_tracker(self):
        self.approve();path=self.cwd/'TASKS.md';path.write_text('opaque')
        with patch('queuetie.config.Config.load',side_effect=AssertionError('config')):
            self.assertEqual(self.describe('--spec-file',str(path),'--strict')['model_override']['spec'],'opaque')

    def test_missing_project_path_fails_without_consuming_stdin(self):
        class Unreadable:
            def read(self,*args):raise AssertionError('stdin')
        error=self.describe('--root',str(self.base/'missing'),'--spec-file','-',stdin=Unreadable(),expected=2)
        self.assertEqual(error['code'],'invalid_arguments')

    def test_human_valid_and_strict_invalid_output_escape_untrusted_strings(self):
        self.approve()
        text=self.describe('--spec','line\n\x1b[31m\u202e','--strict',human=True)
        self.assertIn('Description schema:',text);self.assertIn('\\u001b',text);self.assertIn('\\u202e',text)
        error=self.describe('--spec','invalid','--strict',expected=2,human=True)
        self.assertIn('invalid_model_spec',error);self.assertIn('Request:',error)

    def test_interruption_has_one_clean_error_without_partial_success(self):
        with patch.object(ProviderInvocation,'resolve',side_effect=KeyboardInterrupt):
            error=self.describe('--spec','model',expected=130)
        self.assertEqual(error['code'],'interrupted')

    def test_late_configuration_change_discards_result_preserving_actual_provenance(self):
        self.approve()
        original=ProviderInvocation.resolve
        def resolve(invocation,request):
            result=original(invocation,request)
            # Simulate a failed late generation check without changing test inputs.
            current=invocation._resolver.configuration
            patcher=patch.object(type(current),'assert_current',side_effect=ProviderConfigurationError('configuration_changed',conflict=True))
            patcher.start();self.addCleanup(patcher.stop)
            return result
        with patch.object(ProviderInvocation,'resolve',resolve):
            error=self.describe('--spec','model','--strict',expected=2)
        resolution=error['details']['model_resolution']
        self.assertEqual(resolution['reason'],'configuration_changed')
        self.assertIsNone(resolution['description'])
        self.assertTrue(resolution['provenance']['execution_requested'])
        self.assertEqual(resolution['plugin']['provider'],'example')

    def test_help_version_completion_do_not_import_optional_services_or_read_project(self):
        script='''import sys, importlib.abc
class Guard(importlib.abc.MetaPathFinder):
 def find_spec(self,fullname,path=None,target=None):
  if fullname.startswith(("queuetie.provider_", "queuetie.model_describe")): raise AssertionError(fullname)
sys.meta_path.insert(0,Guard())
from queuetie.cli import main
from queuetie.shell_completion import suggest
assert suggest(["model", ""]) == ["describe"]
assert "--strict" in suggest(["model","describe","--"])
assert suggest(["model","describe","--prov"]) == ["--provider", "--provider-directory"]
raise SystemExit(main(sys.argv[1:]))
'''
        for args in [('--version',),('model','--help'),('model','describe','--help')]:
            env=dict(os.environ,PYTHONPATH=str(ROOT/'src'),PYTHONDONTWRITEBYTECODE='1')
            p=subprocess.run([sys.executable,'-B','-c',script,*args],cwd=self.cwd,env=env,capture_output=True,text=True,timeout=30)
            self.assertEqual(p.returncode,0,p.stdout+p.stderr)
        self.assertIn('describe',suggest(['model','']))
        self.assertIn('--spec-file',suggest(['model','describe','--s']))

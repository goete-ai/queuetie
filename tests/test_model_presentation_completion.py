"""16.05: metadata-only suggestions and safe, lossless model presentation."""
from contextlib import redirect_stdout, redirect_stderr
import argparse
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from queuetie.cli import main as cli_main, build_parser, PROVIDER_ACTIONS, MODEL_ACTIONS
from queuetie.contract import report_error, write_json
from queuetie.errors import TaskError
from queuetie.model_presentation import diagnostic_text, model_text, model_indicator
from queuetie.operations import initialize, add_task, done_task, change_state
from queuetie.removal import remove_tasks
from queuetie.shell_completion import suggest, main as completion_main
from queuetie.tracker import Tracker

ROOT = Path(__file__).resolve().parents[1]
ASSET = ROOT/'src/queuetie/shell/queuetie.bash'
RAW = '  café\r\n\t\x1b[31m\x85\u202e\u2028$(touch NEVER) `**[x](y)` ' + 'x'*130


class PresentationCase(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='qt presentation ')
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name).resolve()
        self.root = self.base/'project'; self.root.mkdir(mode=0o700)
        self.home = self.base/'home'; self.home.mkdir(mode=0o700)
        self.environment = dict(HOME=str(self.home), XDG_CONFIG_HOME=str(self.home/'config'),
                                XDG_STATE_HOME=str(self.home/'state'), PYTHONDONTWRITEBYTECODE='1')
        env_patch = patch.dict(os.environ, self.environment); env_patch.start(); self.addCleanup(env_patch.stop)
        initialize(self.root)
        self.plugins = self.root/'plugins'; self.plugins.mkdir(mode=0o700)
        self.sentinel = self.base/'MUST-NOT-EXECUTE'
        self.plugin_source = f'from pathlib import Path\nPath({str(self.sentinel)!r}).write_text("executed")\nraise RuntimeError("secret-plugin-text")\n'
        for name in ('zeta', 'alpha', 'disabled'):
            (self.plugins/(name+'.py')).write_text(self.plugin_source)
        self.config = self.root/'queuetie.toml'
        with self.config.open('a') as f:
            f.write('\n[providers]\n[providers.discovery]\ninclude_user=false\ninclude_entry_points=false\ndirectories=["plugins"]\n')
        change_state(self.root,'sync')

    def snapshot(self):
        return {str(p.relative_to(self.base)): (p.read_bytes() if p.is_file() else None,
                p.lstat().st_mtime_ns, p.lstat().st_mode) for p in [self.base,*self.base.rglob('*')]}

    def words(self, *args):
        before = self.snapshot()
        result = suggest(['--root',str(self.root),*args])
        self.assertEqual(self.snapshot(),before); self.assertFalse(self.sentinel.exists())
        return result

    def cli(self, *args, expected=0, human=False):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            try:
                code = cli_main(['--root',str(self.root),*args,*([] if human else ['--json'])])
            except SystemExit as error:
                code = error.code
        self.assertEqual(code,expected,out.getvalue()+err.getvalue())
        self.assertEqual(err.getvalue() if code == 0 else out.getvalue(),'')
        text = out.getvalue() if code == 0 else err.getvalue()
        self.assertNotIn('\x1b',text); self.assertNotIn('\x85',text); self.assertNotIn('\u202e',text)
        return text if human else json.loads(text)['data' if code == 0 else 'error']

    def bash(self,*args):
        script='source "$1"; shift; COMP_WORDS=("$@"); COMP_CWORD=$((${#COMP_WORDS[@]}-1)); _queuetie_complete; printf "%s\\0" "${COMPREPLY[@]}"'
        env = dict(os.environ, QUEUETIE_COMPLETION_PYTHON=sys.executable)
        env.pop('BASH_ENV',None); env.pop('ENV',None)
        before = self.snapshot()
        p = subprocess.run(['bash','--noprofile','--norc','-c',script,'qt-test',str(ASSET),'queuetie',
                            '--root',str(self.root),*args],cwd=self.root,env=env,capture_output=True,timeout=30)
        self.assertEqual(p.returncode,0,p.stderr); self.assertEqual(p.stderr,b'')
        self.assertEqual(before,self.snapshot()); self.assertFalse(self.sentinel.exists())
        return [word.decode() for word in p.stdout.split(b'\0') if word]


class ProviderCompletionTests(PresentationCase):
    def test_provider_names_for_all_supported_operands_and_flags(self):
        for args in [('providers','show',''),('providers','check',''),('providers','approve',''),
                     ('providers','revoke',''),('providers','list','--provider',''),
                     ('model','describe','--provider',''),('add','--model-provider',''),
                     ('edit','01.01','--model-provider','')]:
            with self.subTest(args=args): self.assertEqual(self.words(*args),['alpha','claude','codex','deepseek','disabled','grok','kimi','zeta'])

    def test_disabled_untrusted_conflicting_names_are_advisory_and_deduplicated(self):
        from queuetie.provider_configuration import capture_provider_configuration
        from queuetie.config import Config
        cfg = capture_provider_configuration(project=Config.load(self.root))
        disabled = next(c.candidate_id for c in cfg.discover().candidates if c.provider_id == 'disabled')
        self.config.write_text(self.config.read_text().replace('[providers]','[providers]\ndisabled_candidates=["'+disabled+'"]'))
        second=self.root/'second';second.mkdir();(second/'alpha.py').write_text('BROKEN')
        self.config.write_text(self.config.read_text().replace('["plugins"]','["plugins","second"]'))
        self.assertEqual(self.words('providers','show',''),['alpha','claude','codex','deepseek','disabled','grok','kimi','zeta'])
        self.assertFalse((self.home/'state').exists())

    def test_candidate_ids_are_exact_metadata_only_names_for_requested_provider(self):
        for args in [('providers','show','alpha','--candidate',''),
                     ('providers','check','alpha','--candidate',''),
                     ('model','describe','--provider','alpha','--candidate','')]:
            values=self.words(*args)
            self.assertEqual(len(values),1);self.assertRegex(values[0],r'^file:[0-9a-f]{64}$')
        self.assertEqual(self.words('model','describe','--candidate',''),[])
        self.assertEqual(self.words('providers','show','unknown','--candidate',''),[])

    def test_current_prefix_and_equals_keep_valid_shell_tokens(self):
        self.assertEqual(self.words('add','--model-provider=a'),['--model-provider=alpha'])
        self.assertEqual(self.words('providers','list','--provider','z'),['zeta'])
        self.assertEqual(self.words('model','describe','--provider=a'),['--provider=alpha'])
        self.assertEqual(self.words('providers','show','alpha','--candidate=f'),
                         ['--candidate='+v for v in self.words('providers','show','alpha','--candidate','f')])

    def test_repeat_directories_survive_both_sides_of_subcommand_and_equals(self):
        paths=[]
        for index in range(4):
            path=self.base/f'additional {index}';path.mkdir();(path/f'extra{index}.py').write_text(self.plugin_source);paths.append(str(path))
        names=self.words('providers','--provider-directory',paths[0],'--provider-directory='+paths[1],
            'show','--provider-directory',paths[2],'--provider-directory='+paths[3],'')
        self.assertEqual(names,['alpha','claude','codex','deepseek','disabled','extra0','extra1','extra2','extra3','grok','kimi','zeta'])

    def test_standalone_describe_ignores_ambient_project_but_honors_explicit_root(self):
        before=self.snapshot()
        with patch('queuetie.provider_completion.discover_root',side_effect=AssertionError('ambient project discovery')):
            self.assertEqual(suggest(['model','describe','--no-user-config','--no-user-directory','--no-entry-points','--provider','']),['claude','codex','deepseek','grok','kimi'])
            self.assertEqual(self.words('model','describe','--provider','a'),['alpha'])
        self.assertEqual(self.snapshot(),before)

    def test_no_project_omits_project_configuration_without_creating_tracker(self):
        with patch('queuetie.provider_completion.discover_root',side_effect=AssertionError('project discovery')):
            self.assertEqual(suggest(['providers','--no-project','--no-user-config','--no-user-directory','--no-entry-points','show','']),['claude','codex','deepseek','grok','kimi'])
        self.assertFalse(self.sentinel.exists())

    def test_user_config_and_directory_are_native_metadata_not_credentials(self):
        path=self.home/'config/queuetie';path.mkdir(parents=True)
        plugins=path/'providers';plugins.mkdir();(plugins/'user_provider.py').write_text(self.plugin_source)
        cfg=path/'queuetie.toml';cfg.write_text('schema=1\n[providers.discovery]\ninclude_entry_points=false\n')
        with patch('queuetie.provider_completion.discover_root',side_effect=AssertionError('project discovery')):
            self.assertEqual(suggest(['model','--user-config',str(cfg),'describe','--provider','']),['claude','codex','deepseek','grok','kimi','user_provider'])
            self.assertEqual(suggest(['model','describe','--user-config='+str(cfg),'--provider','']),['claude','codex','deepseek','grok','kimi','user_provider'])
        self.assertFalse(self.sentinel.exists())

    def test_help_flags_choices_and_version_do_not_even_discover_metadata(self):
        with (patch('queuetie.provider_completion.capture_provider_configuration',side_effect=AssertionError('discovery')),
              patch('queuetie.shell_completion.Tracker',side_effect=AssertionError('tracker'))):
            self.assertEqual(self.words('model',''),list(MODEL_ACTIONS))
            self.assertEqual(set(self.words('providers','')),set(PROVIDER_ACTIONS))
            self.assertEqual(self.words('edit','01.01','--model-validation',''),['auto','required','skip'])
            self.assertEqual(self.words('check','--model-scope',''),['live','archived','all'])
            for args in [('--version',),('--help',),('model','describe','--help'),('status','--help'),('providers','show','--help')]:
                self.cli(*args,human=True)

    def test_completion_never_captures_artifacts_reads_trust_or_dispatches_workers(self):
        with (patch('queuetie.provider_artifacts.capture_artifact',side_effect=AssertionError('source capture')),
              patch('queuetie.provider_trust.UserTrustStore.snapshot',side_effect=AssertionError('trust read')),
              patch('queuetie.provider_resolution.ProviderResolver.invocation',side_effect=AssertionError('worker'))):
            self.assertEqual(self.words('providers','show','a'),['alpha'])
            self.assertEqual(self.words('model','describe','--provider','a'),['alpha'])

    def test_malicious_plugin_sentinel_is_armed_but_not_executed_by_completion(self):
        p=subprocess.run([sys.executable,'-I','-B',str(self.plugins/'alpha.py')],capture_output=True,timeout=20)
        self.assertNotEqual(p.returncode,0);self.assertEqual(self.sentinel.read_text(),'executed');self.sentinel.unlink()
        self.assertEqual(self.words('providers','show','a'),['alpha'])
        self.assertFalse(self.sentinel.exists())

    def test_installed_entry_point_metadata_suggestions_do_not_import_package(self):
        dist=self.base/'distribution';dist.mkdir();meta=dist/'sentinel_demo-1.0.dist-info';meta.mkdir()
        (meta/'METADATA').write_text('Metadata-Version: 2.1\nName: sentinel-demo\nVersion: 1.0\n')
        (meta/'entry_points.txt').write_text('[queuetie.providers]\nentry_demo = poison_package:plugin\n')
        package=dist/'poison_package';package.mkdir();(package/'__init__.py').write_text(self.plugin_source)
        self.config.write_text(self.config.read_text().replace('include_entry_points=false','include_entry_points=true'))
        with patch.object(sys,'path',[*sys.path,str(dist)]):
            self.assertIn('entry_demo',self.words('providers','show',''))
            self.assertRegex(self.words('providers','show','entry_demo','--candidate','')[0],r'^entry_point:')
        self.assertNotIn('poison_package',sys.modules)

    def test_invalid_metadata_names_are_never_sent_to_shell(self):
        for name in ['BAD.py','a;touch x.py','evil\u202e.py','evil\nname.py']:
            (self.plugins/name).write_text(self.plugin_source)
        self.assertEqual(self.words('providers','show',''),['alpha','claude','codex','deepseek','disabled','grok','kimi','zeta'])

    def test_corrupt_config_and_invalid_modes_fail_quietly_without_writes(self):
        variants=[['--root',str(self.root),'model','describe','--no-project','--provider',''],
                  ['model','describe','--no-user-config','--user-config','/missing','--provider','']]
        for words in variants:
            before=self.snapshot()
            with redirect_stdout(io.StringIO()) as out,redirect_stderr(io.StringIO()) as err:
                self.assertEqual(completion_main(words),0)
            self.assertEqual(out.getvalue()+err.getvalue(),'');self.assertEqual(before,self.snapshot())
        self.config.write_text('BROKEN=\n'); before=self.snapshot()
        with redirect_stdout(io.StringIO()) as out:
            self.assertEqual(completion_main(['--root',str(self.root),'providers','show','']),0)
        self.assertEqual(out.getvalue(),'');self.assertEqual(before,self.snapshot())
        self.assertIn('--provider',suggest(['model','describe','--']))

    def test_no_provider_operands_for_directory_policy_or_consumed_operands(self):
        self.assertEqual(self.words('providers','approve','--trust-directory',str(self.home),''),[])
        self.assertEqual(self.words('providers','show','alpha',''),[])
        self.assertEqual(self.words('model','describe','--provider','alpha',''),[])
        self.assertEqual(self.words('add','--sequence','delivery','--model-provider',''),[])
        self.assertEqual(self.words('model','describe','--spec',''),[])

    def test_bash_provider_values_and_file_paths_with_spaces_and_equals(self):
        self.assertEqual(self.bash('providers','show','a'),['alpha'])
        self.assertEqual(self.bash('model','describe','--provider=a'),['--provider=alpha'])
        (self.root/'spec with spaces.txt').write_text(' raw\r\n')
        self.assertEqual(self.bash('model','describe','--spec-file','spec '),['spec with spaces.txt'])
        self.assertEqual(self.bash('model','describe','--spec-file=spec '),['--spec-file=spec with spaces.txt'])
        self.assertEqual(self.bash('edit','01.01','--model-spec-file','spec '),['spec with spaces.txt'])


class ModelPresentationTests(PresentationCase):
    def fixture(self):
        add_task(self.root,'01.01',title='Parent',labels=['core'],model_override={'provider':'zeta','spec':RAW})
        add_task(self.root,'01.02',title='Child',parent='01.01',labels=['core'],model_override={'provider':'alpha','spec':'child'})
        add_task(self.root,'01.03',title='Delegates',labels=['core'])
        add_task(self.root,'02.01',title='Archived',model_override={'provider':'missing','spec':'old'})
        remove_tasks(self.root,['02.01'])
        done_task(self.root,'01.01',no_message=True)

    def test_provider_and_presence_filters_compose_with_labels_and_pages(self):
        self.fixture();before=self.snapshot();forecast=Tracker(self.root).plan()
        first=self.cli('status','--has-model','--label','core','--model-provider','alpha','--model-provider','zeta','--sort','id','--limit','1')
        second=self.cli('status','--has-model','--label','core','--model-provider','zeta','--model-provider','alpha','--sort','id','--limit','1','--offset','1')
        self.assertEqual((first['matched'],first['displayed'],first['next_offset']),(2,1,1))
        self.assertEqual(first['items'][0]['task'],'01.01'); self.assertEqual(second['items'][0]['task'],'01.02')
        self.assertEqual(first['items'][0]['model_override']['spec'],RAW)
        self.assertEqual([r['task'] for r in self.cli('status','--no-model','--label','core')['items']],['01.03'])
        self.assertEqual(self.cli('status','--model-provider','missing','--state','removed')['matched'],1)
        self.assertEqual(self.cli('status','--model-provider','unknown')['matched'],0)
        self.assertEqual(Tracker(self.root).plan(),forecast);self.assertEqual(self.snapshot(),before)

    def test_tree_retains_ancestry_and_indicators_but_rejects_inventory_filters(self):
        self.fixture();before=self.snapshot()
        rows=self.cli('status','--tree')['items']
        self.assertEqual([r['task'] for r in rows],['01.01','01.02','01.03'])
        text=self.cli('status','--tree',human=True)
        self.assertIn(model_indicator({'provider':'zeta','spec':RAW}),text)
        for flag in ('--has-model','--no-model'):
            self.assertEqual(self.cli('status','--tree',flag,expected=2)['code'],'invalid_arguments')
        self.assertEqual(self.snapshot(),before)

    def test_status_completion_includes_uninstalled_archived_stored_providers(self):
        self.fixture()
        self.assertEqual(self.words('status','--model-provider',''),['alpha','claude','codex','deepseek','disabled','grok','kimi','missing','zeta'])
        self.assertEqual(self.words('status','--model-provider','alpha','--model-provider=m'),['--model-provider=missing'])
        self.assertNotIn('alpha',self.words('status','--model-provider','alpha','--model-provider',''))
        self.assertEqual(self.words('status','--no-model','--model-provider',''),[])
        self.assertNotIn('--model-provider',self.words('status','--no-model','--'))
        self.assertNotIn('--no-model',self.words('status','--has-model','--'))
        self.assertNotIn('--no-model',self.words('status','--model-provider','zeta','--'))

    def test_raw_human_full_details_escape_every_scalar_without_truncating(self):
        self.fixture()
        full=model_text({'provider':'zeta','spec':RAW})
        text=self.cli('status','01.01',human=True)
        self.assertIn(full,text);self.assertEqual(json.loads(full.split(' ',1)[1]),RAW)
        self.assertIn('(truncated)',self.cli('status','--has-model',human=True))
        self.assertIn(full,self.cli('status','01.01','--context',human=True))
        self.assertNotIn('Model resolution',text)

    def test_json_escape_lexically_safe_but_raw_decoded_data_remains_exact(self):
        value={'spec':RAW,'diagnostics':[{'message':'C1\x9b bidi\u2066 paragraph\u2029'}]}
        out=io.StringIO()
        with redirect_stdout(out):write_json(value)
        self.assertEqual(json.loads(out.getvalue()),value)
        self.assertNotIn('\u2066',out.getvalue());self.assertNotIn('\x9b',out.getvalue())

    def test_human_error_escapes_controls_line_forgery_and_surrogates(self):
        text='bad\r\nforged\t\x1b[31m\x85\u202e\u2028\u2029\ud800 café'
        err=io.StringIO()
        with redirect_stderr(err):report_error('model',TaskError(text))
        self.assertEqual(err.getvalue(),'queuetie: '+diagnostic_text(text)+'\n')
        self.assertEqual(len(err.getvalue().splitlines()),1)
        self.assertIn('café',err.getvalue());self.assertIn('\\ud800',err.getvalue())

    def test_parser_error_does_not_echo_terminal_controls(self):
        for args in [('status','--bad=\x1b[31m\u202e\rforged'),('model','describe','--bad=\x1b[31m\u202e')]:
            self.cli(*args,expected=2,human=True)
            self.cli(*args,expected=2)

    def test_invalid_model_input_diagnostics_do_not_echo_credential_environment(self):
        secret='PRIVATE-CREDENTIAL-NEVER-PRINT'
        with patch.dict(os.environ,{'OPENAI_API_KEY':secret,'ANTHROPIC_API_KEY':secret,'SECRET_TOKEN':secret}):
            text=self.cli('status','--model-provider','Bad/Name',expected=2,human=True)
            self.assertNotIn(secret,text)
            self.config.write_text(self.config.read_text()+'\n[providers.settings.alpha]\napi_key="'+secret+'"\n')
            text=self.cli('status',expected=2,human=True); self.assertNotIn(secret,text)
            data=self.cli('status',expected=2);self.assertNotIn(secret,json.dumps(data))

    def test_model_help_documents_raw_resolution_statuses_and_offline_boundary(self):
        text=self.cli('model','describe','--help',human=True)
        for status in ('not_applicable','unchecked','unvalidated','valid','invalid','plugin_error'):
            self.assertIn(status,text)
        self.assertIn('credentials',text)
        text=self.cli('status','--help',human=True)
        for flag in ('--model-provider','--has-model','--no-model','--resolve-model'):
            self.assertIn(flag,text)
        self.assertIn('execution evidence',text)


if __name__ == '__main__':unittest.main()

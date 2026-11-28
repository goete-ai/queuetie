"""The focused qualifier must preserve failed/partial evidence and platform scope."""
from __future__ import annotations
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

SOURCE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(SOURCE/'scripts'))
import verify_model_cli as runner
import model_cli_workflow_scenario as scenario
from model_cli_workflow_support import offline_environment

IDENTITY=dict(python='3.13.5',system='Linux',machine='x86_64')
from first_execution import setUpModule  # first executions get the scan allowance (44.09)


class ModelCLIWorkflowRunnerTests(unittest.TestCase):
    def test_existing_evidence_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as directory:
            output=Path(directory)/'evidence';output.mkdir()
            (output/'result.json').write_text('original')
            with self.assertRaises(FileExistsError):runner.verify(output,root=SOURCE)
            self.assertEqual((output/'result.json').read_text(),'original')

    def test_invalid_mode_or_source_destination_fails_before_creating_output(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            with self.assertRaises(ValueError):runner.verify(root/'output',mode='invalid',root=root)
            with self.assertRaises(ValueError):runner.verify(root/'src/evidence',root=root)
            self.assertEqual(list(root.iterdir()),[])

    def test_symlink_output_cannot_alias_a_source_input_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            base=Path(directory);root=base/'source';root.mkdir();(root/'src').mkdir()
            alias=base/'alias';alias.symlink_to(root/'src',target_is_directory=True)
            with self.assertRaises(ValueError):runner.verify(alias/'evidence',root=root)
            self.assertFalse((root/'src/evidence').exists())

    def test_missing_prerequisite_is_setup_error_not_pass_or_skip(self):
        with tempfile.TemporaryDirectory() as directory:
            output=Path(directory)/'evidence'
            with patch.object(runner,'preflight',return_value=(IDENTITY,['missing build backend'])), \
                 patch.object(runner,'qualify_mode') as qualify:
                report=runner.verify(output,root=SOURCE)
            self.assertFalse(report['passed']);self.assertEqual(report['status'],'setup_error')
            self.assertEqual(report['runs'],{});qualify.assert_not_called()
            self.assertEqual(json.loads((output/'result.json').read_text()),report)

    def test_only_wheel_mode_requires_the_build_backend(self):
        # 44.14: source and wrapper build no package; wheel and all still need
        # requirements-dev.txt, and the real platform probe is unchanged.
        import verify_platform
        missing='Missing prerequisite module: setuptools. See requirements-dev.txt and docs/PLATFORMS.md.'
        def probe(identity):
            identity['build_dependencies']={}
            return [missing]
        for mode,required in (('source',False),('wrapper',False),('wheel',True),('all',True)):
            with self.subTest(mode=mode),tempfile.TemporaryDirectory() as directory, \
                 patch.object(verify_platform,'build_dependency_problems',side_effect=probe) as called, \
                 patch.object(runner,'qualify_mode',return_value=dict(passed=True)) as qualify:
                report=runner.verify(Path(directory)/'evidence',mode=mode,root=SOURCE)
                self.assertEqual(called.called,required)
                if required:
                    self.assertEqual(report['status'],'setup_error');self.assertIn(missing,report['setup_errors'])
                    qualify.assert_not_called()
                else:
                    self.assertNotIn(missing,report['setup_errors'])
                    self.assertIs(report['environment']['build_dependencies_required'],False)
                    self.assertEqual(report['status'],'passed' if not report['setup_errors'] else 'setup_error')

    def test_mode_failure_is_saved_without_relabeling_earlier_work_as_full_success(self):
        with tempfile.TemporaryDirectory() as directory:
            output=Path(directory)/'evidence'
            with patch.object(runner,'preflight',return_value=(IDENTITY,[])), \
                 patch.object(runner,'qualify_mode',side_effect=ValueError('test failure')):
                report=runner.verify(output,mode='source',root=SOURCE)
            self.assertFalse(report['passed']);self.assertEqual(report['status'],'failed')
            self.assertTrue(report['source_inputs_unchanged'])
            self.assertIn('test failure',report['traceback'])
            self.assertEqual(json.loads((output/'result.json').read_text()),report)

    def test_interrupted_qualification_is_not_complete(self):
        with tempfile.TemporaryDirectory() as directory:
            output=Path(directory)/'evidence'
            with patch.object(runner,'preflight',return_value=(IDENTITY,[])), \
                 patch.object(runner,'qualify_mode',side_effect=KeyboardInterrupt):
                report=runner.verify(output,root=SOURCE)
            self.assertFalse(report['passed']);self.assertEqual(report['status'],'interrupted')
            self.assertTrue(report['source_inputs_unchanged'])

    def test_changed_source_invalidates_an_otherwise_successful_mode(self):
        with tempfile.TemporaryDirectory() as directory:
            base=Path(directory);root=base/'source';root.mkdir();(root/'ci').mkdir()
            (root/'ci/platforms.json').write_bytes((SOURCE/'ci/platforms.json').read_bytes())
            (root/'README.md').write_text('original')
            def changed(*args,**kwargs):
                (root/'README.md').write_text('concurrent source change')
                return dict(passed=True)
            with patch.object(runner,'preflight',return_value=(IDENTITY,[])), \
                 patch.object(runner,'qualify_mode',side_effect=changed):
                report=runner.verify(base/'output',mode='source',root=root)
            self.assertFalse(report['passed']);self.assertFalse(report['source_inputs_unchanged'])
            self.assertEqual(report['status'],'failed')
            self.assertTrue(all(r['local_result']!='passed' for r in report['platform_rows']))

    def test_platform_rows_do_not_claim_unexecuted_ci_or_other_interpreters(self):
        rows=runner.platform_rows(SOURCE,IDENTITY,local_passed=True)
        self.assertEqual(len(rows),4)
        self.assertTrue(all(row['ci_status']=='not_run' for row in rows))
        self.assertEqual([r['id'] for r in rows if r['matches_local_runtime']],['linux-newer'])
        self.assertTrue(all(row['local_result']=='unavailable' for row in rows if not row['matches_local_runtime']))
        self.assertTrue(all(row['local_result']!='passed' for row in runner.platform_rows(SOURCE,IDENTITY)))

    def setup_fixture(self, base, *, hook=True):
        audit=base/'audit';audit.mkdir();output=base/'output';output.mkdir()
        if hook:(audit/'sitecustomize.py').write_text(runner.SETUP_GUARD)
        return audit,output,dict(offline_environment(),HOME=str(base))

    def test_setup_network_control_is_denied_and_bound_to_the_actual_pid(self):
        with tempfile.TemporaryDirectory() as directory:
            base=Path(directory);audit,output,env=self.setup_fixture(base)
            rows=[]
            row=runner.setup_command('control',[sys.executable,'-B','-c',
                'import socket;socket.getaddrinfo("localhost",80)'],cwd=base,env=env,audit=audit,output=output,
                records=rows,expected=1,control=True)
            self.assertEqual(row['pid'],row['guard']['pid'])
            self.assertEqual(row['attempts'][0]['kind'],'network')
            self.assertEqual(json.loads((output/'setup-commands.json').read_text()),rows)

    def test_catching_a_blocked_network_attempt_does_not_turn_setup_into_a_pass(self):
        with tempfile.TemporaryDirectory() as directory:
            base=Path(directory);audit,output,env=self.setup_fixture(base)
            code='import socket\ntry: socket.getaddrinfo("localhost",80)\nexcept RuntimeError: pass'
            with self.assertRaisesRegex(ValueError,'attempted network'):
                runner.setup_command('caught',[sys.executable,'-B','-c',code],cwd=base,env=env,
                    audit=audit,output=output,records=[])
            self.assertEqual(json.loads((output/'setup-commands.json').read_text())[0]['exit_code'],0)

    def test_loopback_capability_probe_is_recorded_and_denied_before_binding(self):
        with tempfile.TemporaryDirectory() as directory:
            base=Path(directory);audit,output,env=self.setup_fixture(base)
            code=("import socket\ns=socket.socket()\n"
                  "try: s.bind(('127.0.0.1',0))\n"
                  "except OSError: pass\nelse: raise AssertionError('bind was allowed')\n"
                  "assert s.getsockname()==('0.0.0.0',0)")
            row=runner.setup_command('capability',[sys.executable,'-B','-c',code],cwd=base,env=env,
                                     audit=audit,output=output,records=[])
            self.assertEqual(len(row['attempts']),1)
            self.assertEqual(row['attempts'][0],dict(pid=row['pid'],token=row['guard']['token'],
                kind='local_capability_denied',event='socket.bind',address=['127.0.0.1',0]))

    def test_wildcard_bind_cannot_be_mislabeled_as_local_capability(self):
        with tempfile.TemporaryDirectory() as directory:
            base=Path(directory);audit,output,env=self.setup_fixture(base)
            code="import socket\ntry: socket.socket().bind(('0.0.0.0',0))\nexcept RuntimeError: pass"
            with self.assertRaisesRegex(ValueError,'attempted network'):
                runner.setup_command('wildcard',[sys.executable,'-B','-c',code],cwd=base,env=env,
                                     audit=audit,output=output,records=[])
            row=json.loads((output/'setup-commands.json').read_text())[0]
            self.assertEqual(row['attempts'][0]['kind'],'network')
            self.assertEqual(row['attempts'][0]['event'],'socket.bind')

    def test_missing_setup_guard_is_failure_even_when_command_returns_zero(self):
        with tempfile.TemporaryDirectory() as directory:
            base=Path(directory);audit,output,env=self.setup_fixture(base,hook=False)
            with self.assertRaisesRegex(ValueError,'guard missing'):
                runner.setup_command('missing',[sys.executable,'-B','-c','pass'],cwd=base,env=env,
                    audit=audit,output=output,records=[])

    def test_unexpected_setup_exit_is_retained_in_the_command_log(self):
        with tempfile.TemporaryDirectory() as directory:
            base=Path(directory);audit,output,env=self.setup_fixture(base)
            with self.assertRaisesRegex(ValueError,'setup command failed'):
                runner.setup_command('bad',[sys.executable,'-B','-c','raise SystemExit(2)'],cwd=base,env=env,
                    audit=audit,output=output,records=[])
            self.assertEqual(json.loads((output/'setup-commands.json').read_text())[0]['exit_code'],2)

    def test_scenario_failure_removes_hook_and_retains_partial_status(self):
        with tempfile.TemporaryDirectory() as directory:
            base=Path(directory);startup=base/'startup';startup.mkdir();report=base/'report.json'
            with patch.object(scenario.Workflow,'run',side_effect=ValueError('injected test failure')):
                with self.assertRaisesRegex(ValueError,'injected test failure'):
                    scenario.run_scenario(['not-executed'],base/'scenario',startup_directory=startup,report_path=report)
            saved=json.loads(report.read_text())
            self.assertFalse(saved['passed']);self.assertEqual(saved['status'],'failed')
            self.assertTrue(saved['guard_removed']);self.assertFalse((startup/'sitecustomize.py').exists())
            self.assertFalse(scenario.scenario_passed(saved))

"""22.03 qualifier safety and failure receipts, without repeating CLI scenarios.

These deliberately mocked phases test the developer runner's admission and
accounting only. Real scenario coverage belongs to the other five-provider tests.
"""
from __future__ import annotations

from contextlib import ExitStack
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

SOURCE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SOURCE / 'scripts'))
import verify_five_provider_lifecycle as runner


class FiveProviderQualificationTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='qt lifecycle runner ')
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name).resolve()
        self.source = self.base / 'source'
        (self.source / 'src/queuetie').mkdir(parents=True)
        (self.source / 'README.md').write_text('Retained source.\n', encoding='utf-8')
        (self.source / 'src/queuetie/__init__.py').write_text(
            '# Never executed by these runner tests.\n', encoding='utf-8')
        (self.source / 'queuetie').write_text('#!/bin/sh\nexit 99\n', encoding='utf-8')
        (self.source / 'queuetie').chmod(0o755)
        self.before = runner.manifest(self.source)
        self.output = self.base / 'evidence'
        self.work = self.base / 'work'
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.stack.enter_context(patch.object(runner, 'ROOT', self.source))
        self.allocate = self.stack.enter_context(patch.object(
            runner.tempfile, 'mkdtemp', side_effect=self.make_work))
        self.lifecycle = self.stack.enter_context(patch.object(
            runner, 'run_lifecycle', return_value={'passed': True, 'complete': True}))
        self.concurrency = self.stack.enter_context(patch.object(
            runner, 'run_concurrency', return_value={'passed': True, 'complete': True}))
        self.lifecycle_check = self.stack.enter_context(patch.object(
            runner, 'lifecycle_passed', side_effect=lambda value: value.get('complete') is True))
        self.concurrency_check = self.stack.enter_context(patch.object(
            runner, 'concurrency_passed', side_effect=lambda value: value.get('complete') is True))

    def make_work(self, **kwargs):
        self.work.mkdir(mode=0o700)
        return str(self.work)

    def saved(self):
        return json.loads((self.output / 'report.json').read_text(encoding='utf-8'))

    def assert_failed(self, message):
        saved = self.saved()
        self.assertIs(saved['passed'], False)
        self.assertEqual(saved['status'], 'failed')
        self.assertIn(message, saved['error'])
        self.assertIn(message, saved['traceback'])
        self.assertTrue(saved['finished_at'])
        return saved

    def test_existing_evidence_is_never_overwritten(self):
        self.output.mkdir()
        report = self.output / 'report.json'
        report.write_bytes(b'previous evidence\n')
        with self.assertRaises(FileExistsError):
            runner.qualify(self.output)
        self.assertEqual(report.read_bytes(), b'previous evidence\n')
        self.allocate.assert_not_called()
        self.lifecycle.assert_not_called()

    def test_source_destination_and_symlink_alias_fail_before_creation(self):
        alias = self.base / 'source-alias'
        alias.symlink_to(self.source / 'src', target_is_directory=True)
        paths = (self.source, self.source / 'evidence', alias / 'evidence',
                 self.base / 'unused/../source/evidence')
        for path in paths:
            with self.subTest(path=path):
                with self.assertRaisesRegex(ValueError, 'outside the source tree'):
                    runner.qualify(path)
        self.assertEqual(runner.manifest(self.source), self.before)
        self.assertFalse((self.source / 'src/evidence').exists())
        self.assertFalse((self.source / 'evidence').exists())
        self.allocate.assert_not_called()

    def test_aliased_source_spelling_is_compared_canonically(self):
        # The source root reached through a symlink (on macOS also the default
        # unresolved /var/... temporary spelling) still contains the output.
        alias = self.base / 'root-alias'
        alias.symlink_to(self.base, target_is_directory=True)
        unresolved = Path(tempfile.gettempdir()) / self.base.relative_to(Path(tempfile.gettempdir()).resolve())
        snapshot = self.stack.enter_context(patch.object(runner, 'manifest', side_effect=AssertionError('snapshot')))
        for root in (alias / 'source', unresolved / 'source'):
            for path in (root / 'evidence', self.source / 'evidence', root):
                with self.subTest(root=root, path=path), patch.object(runner, 'ROOT', root):
                    with self.assertRaisesRegex(ValueError, 'outside the source tree'):
                        runner.qualify(path)
        snapshot.assert_not_called()
        self.allocate.assert_not_called()
        self.assertFalse((self.source / 'evidence').exists())

    def test_snapshot_failure_has_failed_receipt_without_a_work_directory(self):
        with patch.object(runner, 'manifest', side_effect=OSError('snapshot unavailable')):
            with self.assertRaisesRegex(OSError, 'snapshot unavailable'):
                runner.qualify(self.output)
        saved = self.assert_failed('snapshot unavailable')
        self.assertIsNone(saved['work_directory'])
        self.assertEqual(saved['environment']['temporary_root']['canonical'],
                         os.path.realpath(tempfile.gettempdir()))
        self.assertEqual(saved['phases'], [])
        self.allocate.assert_not_called()
        self.lifecycle.assert_not_called()

    def test_copy_mismatch_prevents_any_scenario_and_preserves_failure_directory(self):
        with patch.object(runner, 'copy_sources', return_value={}):
            with self.assertRaisesRegex(ValueError, 'source changed before qualification'):
                runner.qualify(self.output)
        saved = self.assert_failed('source changed before qualification')
        self.assertEqual(saved['work_directory'], str(self.work))
        self.assertTrue(self.work.exists())
        self.lifecycle.assert_not_called()
        self.concurrency.assert_not_called()

    def test_lifecycle_passed_label_cannot_replace_complete_phase_evidence(self):
        self.lifecycle.return_value = {'passed': True, 'complete': False}
        with self.assertRaisesRegex(ValueError, 'lifecycle coverage'):
            runner.qualify(self.output)
        saved = self.assert_failed('lifecycle coverage')
        self.assertEqual(saved['phases'], [])
        self.lifecycle_check.assert_called_once_with(self.lifecycle.return_value)
        self.concurrency.assert_not_called()
        self.assertTrue(self.work.exists())

    def test_concurrency_failure_retains_earlier_phase_without_claiming_completion(self):
        self.concurrency.return_value = {'passed': True, 'complete': False}
        with self.assertRaisesRegex(ValueError, 'concurrency coverage'):
            runner.qualify(self.output)
        saved = self.assert_failed('concurrency coverage')
        self.assertEqual(saved['phases'], [dict(name='lifecycle', passed=True,
                                               report='lifecycle.json')])
        self.concurrency_check.assert_called_once_with(self.concurrency.return_value)
        self.assertTrue(self.work.exists())

    def test_phase_exception_keeps_its_partial_report_and_real_diagnostic(self):
        partial = {'passed': False, 'commands': [{'argv': ['not executed by unit test']}],
                   'error': 'synthetic phase diagnostic'}

        def failing(*args, **kwargs):
            runner.save_json(kwargs['report_path'], partial)
            raise ValueError('synthetic phase diagnostic')

        self.lifecycle.side_effect = failing
        with self.assertRaisesRegex(ValueError, 'synthetic phase diagnostic'):
            runner.qualify(self.output)
        self.assert_failed('synthetic phase diagnostic')
        self.assertEqual(json.loads((self.output / 'lifecycle.json').read_text()), partial)
        self.concurrency.assert_not_called()
        self.assertTrue(self.work.exists())

    def test_original_or_disposable_source_change_invalidates_both_passed_phases(self):
        for original in (False, True):
            with self.subTest(original=original):
                self.output = self.base / ('changed-original' if original else 'changed-copy')
                self.work = self.base / ('work-original' if original else 'work-copy')

                def change(*args, **kwargs):
                    root = self.source if original else kwargs['fixture_root']
                    (root / 'README.md').write_text('Concurrent change.\n', encoding='utf-8')
                    return {'passed': True, 'complete': True}

                self.concurrency.side_effect = change
                with self.assertRaisesRegex(ValueError, 'qualification changed source inputs'):
                    runner.qualify(self.output)
                saved = self.assert_failed('qualification changed source inputs')
                self.assertEqual([row['name'] for row in saved['phases']],
                                 ['lifecycle', 'concurrency'])
                self.assertTrue(self.work.exists())
                self.assertNotIn('source_unchanged', saved)

    def test_cleanup_failure_is_not_a_successful_report(self):
        with patch.object(runner.shutil, 'rmtree', side_effect=OSError('cleanup failed')):
            with self.assertRaisesRegex(OSError, 'cleanup failed'):
                runner.qualify(self.output)
        saved = self.assert_failed('cleanup failed')
        self.assertTrue(self.work.exists())
        self.assertEqual(saved['work_directory'], str(self.work))

    def test_keyboard_interrupt_remains_failed_and_cli_uses_exit_130(self):
        self.lifecycle.side_effect = KeyboardInterrupt
        self.assertEqual(runner.main(['--output', str(self.output)]), 130)
        saved = self.saved()
        self.assertIs(saved['passed'], False)
        self.assertEqual(saved['status'], 'failed')
        self.assertIn('KeyboardInterrupt', saved['traceback'])
        self.assertTrue(self.work.exists())
        self.concurrency.assert_not_called()

    def test_exact_copy_and_credential_free_environment_are_shared_by_both_phases(self):
        observations = []

        def phase(command, root, **kwargs):
            self.assertEqual(runner.manifest(kwargs['fixture_root']), self.before)
            self.assertEqual(command, [sys.executable, '-B', '-m', 'queuetie'])
            self.assertEqual(kwargs['package_directory'], self.work / 'source/src/queuetie')
            self.assertEqual(kwargs['startup_directory'], self.work / 'source/src')
            self.assertEqual(kwargs['env']['PYTHONPATH'], str(self.work / 'source/src'))
            self.assertEqual(kwargs['env']['PIP_NO_INDEX'], '1')
            self.assertNotIn('OPENAI_API_KEY', kwargs['env'])
            self.assertNotIn('ANTHROPIC_API_KEY', kwargs['env'])
            self.assertNotIn('SSH_AUTH_SOCK', kwargs['env'])
            self.assertNotIn('HOME', kwargs['env'])
            observations.append(kwargs['fixture_root'])
            return {'passed': True, 'complete': True}

        self.lifecycle.side_effect = phase
        self.concurrency.side_effect = phase
        with patch.dict(os.environ, {'OPENAI_API_KEY': 'synthetic-secret',
                                     'ANTHROPIC_API_KEY': 'synthetic-secret',
                                     'SSH_AUTH_SOCK': '/synthetic/agent'}):
            result = runner.qualify(self.output)
        self.assertIs(result['passed'], True)
        self.assertEqual(result['status'], 'passed')
        self.assertEqual(self.saved(), result)
        self.assertEqual(observations, [self.work / 'source', self.work / 'source'])
        self.assertEqual(json.loads((self.output / 'source-manifest.json').read_text()), self.before)
        self.assertEqual(result['source_manifest_sha256'], runner.source_identity(self.before))
        self.assertEqual(runner.manifest(self.source), self.before)
        self.assertFalse(self.work.exists())


if __name__ == '__main__':
    unittest.main()

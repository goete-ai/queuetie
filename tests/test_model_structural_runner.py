"""Qualification evidence cannot turn missing phases or failed commands into a pass."""
from __future__ import annotations

import io
import json
from pathlib import Path
import sys
import subprocess
import tarfile
import tempfile
import unittest
from unittest.mock import patch

SOURCE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SOURCE/'scripts'))
from release_support import digest
import verify_model_metadata as runner
from first_execution import setUpModule  # first executions get the scan allowance (44.09)


def complete_report():
    return dict(passed=True, phases=list(runner.PHASES), provider_guard_active=True,
                candidates_unchanged=True, commands=[
                    dict(phase=phase, pid=index, argv=['queuetie','status'], exit_code=0, expected=0,
                         guard=dict(active=True,pid=index,token=str(index)))
                    for index, phase in enumerate(runner.PHASES, 1)])


class ModelStructuralRunnerTests(unittest.TestCase):
    def test_complete_observed_report_and_expected_error_commands_are_accepted(self):
        report = complete_report()
        self.assertTrue(runner.scenario_passed(report))
        report['commands'][0].update(exit_code=2, expected=2)
        self.assertTrue(runner.scenario_passed(report))

    def test_empty_partial_or_reordered_phases_are_not_complete(self):
        for phases in ([], list(runner.PHASES[:-1]), list(reversed(runner.PHASES))):
            value = complete_report(); value['phases'] = phases
            with self.subTest(phases=phases):
                self.assertFalse(runner.scenario_passed(value))

    def test_declared_phases_without_actual_commands_are_not_complete(self):
        for commands in ([], complete_report()['commands'][:-1]):
            value = complete_report(); value['commands'] = commands
            self.assertFalse(runner.scenario_passed(value))

    def test_unexpected_exit_code_is_rejected_even_with_passed_marker(self):
        value = complete_report(); value['commands'][0]['exit_code'] = 2
        self.assertFalse(runner.scenario_passed(value))

    def test_missing_or_stale_guard_receipt_invalidates_evidence(self):
        for guard in (None, {}, dict(active=False,pid=1,token='1'),
                      dict(active=True,pid=999,token='1'), dict(active=True,pid=1)):
            value = complete_report(); value['commands'][0]['guard'] = guard
            with self.subTest(guard=guard):
                self.assertFalse(runner.scenario_passed(value))

    def test_changed_candidates_or_missing_overall_success_are_rejected(self):
        for key in ('passed','provider_guard_active','candidates_unchanged'):
            for bad in (False, None, 1):
                value = complete_report(); value[key] = bad
                self.assertFalse(runner.scenario_passed(value), (key,bad))

    def test_existing_evidence_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); output = root/'evidence'; output.mkdir()
            marker = output/'result.json'; marker.write_text('previous result\n')
            with self.assertRaises(FileExistsError):
                runner.verify(output, root=SOURCE)
            self.assertEqual(marker.read_text(), 'previous result\n')

    def test_invalid_mode_and_source_input_destinations_are_refused(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaises(ValueError):
                runner.verify(root/'output', mode='imaginary', root=root)
            self.assertFalse((root/'output').exists())
            with self.assertRaises(ValueError):
                runner.verify(root/'src/new-output', root=root)
            self.assertFalse((root/'src').exists())

    def test_unavailable_prerequisite_is_setup_error_not_skipped_success(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)/'evidence'
            with patch.object(runner, 'preflight', return_value=({'python':'test'}, ['missing backend'])), \
                 patch.object(runner, 'run_scenario') as scenario:
                report = runner.verify(output, root=SOURCE)
            self.assertEqual(report['status'], 'setup_error')
            self.assertFalse(report['passed'])
            self.assertEqual(report['runs'], {})
            scenario.assert_not_called()
            self.assertEqual(json.loads((output/'result.json').read_text()), report)

    def test_scenario_timeout_retains_a_failed_report(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)/'evidence'
            with patch.object(runner, 'preflight', return_value=({'python':'test'}, [])), \
                 patch.object(runner, 'run_scenario', side_effect=subprocess.TimeoutExpired('test command', 1)):
                report = runner.verify(output, mode='source', root=SOURCE)
            self.assertEqual(report['status'], 'failed')
            self.assertFalse(report['passed'])
            self.assertTrue(report['source_inputs_unchanged'])
            self.assertIn('TimeoutExpired', report['traceback'])
            self.assertEqual(json.loads((output/'result.json').read_text()), report)

    def _tar(self, base, members):
        archive = base/'test.tar.gz'
        with tarfile.open(archive, 'w:gz') as bundle:
            for name, data, kind in members:
                info = tarfile.TarInfo(name); info.mode = 0o644
                if kind == 'symlink':
                    info.type = tarfile.SYMTYPE; info.linkname = '../../outside'
                    bundle.addfile(info)
                else:
                    info.size = len(data); bundle.addfile(info, io.BytesIO(data))
        return archive

    def test_sdist_source_hash_and_modes_are_verified(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory); content = b'original source\n'
            archive = self._tar(base, [('queuetie-test/file.py', content, 'file')])
            entry = dict(sha256=digest(content),size=len(content),mode=0o644)
            source = runner.extract_sdist(archive, base/'good', {'file.py':entry})
            self.assertEqual((source/'file.py').read_bytes(), content)
            for label, change in [('hash',dict(sha256='0'*64)),('mode',dict(mode=0o600)),('size',dict(size=100))]:
                with self.subTest(label=label), self.assertRaises(ValueError):
                    runner.extract_sdist(archive, base/label, {'file.py':dict(entry,**change)})

    def test_sdist_rejects_traversal_duplicates_links_and_multiple_roots(self):
        cases = [
            [('../outside',b'x','file')], [('/absolute',b'x','file')],
            [('root/a',b'x','file'),('root/a',b'y','file')],
            [('root/a',b'','symlink')], [('one/a',b'x','file'),('two/a',b'x','file')],
        ]
        for members in cases:
            with self.subTest(members=members), tempfile.TemporaryDirectory() as directory:
                base = Path(directory); archive = self._tar(base,members)
                with self.assertRaises(ValueError):
                    runner.extract_sdist(archive,base/'unpack',{})
                self.assertEqual(list((base/'unpack').iterdir()), [])

    def test_sdist_requires_every_maintained_input(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory); archive = self._tar(base,[('root/a',b'x','file')])
            with self.assertRaises(KeyError):
                runner.extract_sdist(archive,base/'unpack',{'missing':dict(sha256='0'*64,size=0,mode=0o644)})

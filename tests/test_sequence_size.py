"""30.01 project settings, readable diagnostics and final-count decisions."""
from copy import deepcopy
from dataclasses import replace
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from queuetie.api import Project
from queuetie.config import Config, DEFAULT_FILES
from queuetie.errors import TaskError
from queuetie.lifecycle import reopen_task
from queuetie.operations import initialize, add_task, done_task, change_state
from queuetie.sequence_ops import change_sequence
from queuetie.sequence_size import DEFAULTS, assess_change
from queuetie.sequences import replace_items
from queuetie.storage import atomic_write
from queuetie.tracker import Tracker
from queuetie.validation import check_project

SOURCE = Path(__file__).resolve().parents[1]


def files(root):
    return {str(p.relative_to(root)): (p.read_bytes(), p.stat().st_mtime_ns, p.stat().st_mode & 0o777)
            for p in root.rglob('*') if p.is_file() and p.name != '.task-state.lock'}


class SequenceSizeTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='qt sequence size ')
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()

    def configure(self, **settings):
        config = replace(Config.load(self.root), sequence_size=settings)
        config.config_file.write_text(config.text(), encoding='utf-8')

    def foundation(self):
        initialize(self.root)
        for ident in ('01.01', '01.02', '01.03', 'G42.1'):
            add_task(self.root, ident, title=ident, labels=['independent'])
        change_sequence(self.root, 'add', 'steps', title='Steps', items=['01.01', '01.02', 'G42.1'])

    def candidate(self, before, *, items=None, **settings):
        text = before.catalogue_text if items is None else replace_items(before.catalogue_text, 'steps', items)
        config = before.config if not settings else replace(before.config, sequence_size=settings)
        return Tracker(self.root, catalogue_text=text, state=deepcopy(before.state), config=config,
                       policy=(before.optional_policy, before.policy_bytes),
                       _head=before.head, _today=before.today)

    def cli(self, *args, expected=0):
        result = subprocess.run([sys.executable, '-B', '-m', 'queuetie', '--root', str(self.root), *args],
            env=dict(os.environ, PYTHONPATH=str(SOURCE/'src')), text=True, capture_output=True, timeout=30)
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        self.assertNotIn('Traceback', result.stderr)
        return result

    def test_missing_empty_and_threshold_free_settings_are_disabled(self):
        self.assertEqual(Config.load(self.root).sequence_size, DEFAULTS)
        for table in ('', '\n[sequence_size]\n', '\n[sequence_size]\nmode="enforce"\nbasis="total"\n'):
            (self.root/'queuetie.toml').write_text('schema=1\n'+table, encoding='utf-8')
            config = Config.load(self.root)
            self.assertIsNone(config.sequence_size['max_members'])
            (self.root/'queuetie.toml').write_text(config.text(), encoding='utf-8')
            self.assertEqual(Config.load(self.root).sequence_size, config.sequence_size)
        self.configure()
        self.assertNotIn('[sequence_size]', Config.load(self.root).text())
        self.foundation()
        before = Tracker(self.root)
        self.assertNotIn('size_policy', before.sequence_status('steps'))
        self.assertEqual(check_project(before, generated=True)['warnings'], [])
        result = assess_change(before, self.candidate(before, items=['01.01', '01.02', '01.03', 'G42.1']))
        self.assertTrue(result['can_apply']); self.assertEqual(result['sequences'], [])

    def test_round_trip_init_and_detachment_preserve_other_project_settings(self):
        (self.root/'queuetie.toml').write_text('schema=1\n[files]\ntodo="queue.md"\n'
            '[defaults]\npriority=7\n[views]\npending="PENDING.md"\n'
            '[providers]\nauthoring_policy="skip"\n[delivery]\nownership="report"\n'
            '[sequence_size]\nmax_members=10\nmode="enforce"\nbasis="total"\n', encoding='utf-8')
        original = Config.load(self.root)
        initialize(self.root)
        before = files(self.root); initialize(self.root)
        self.assertEqual(files(self.root), before)
        original.config_file.write_text(original.text(), encoding='utf-8')
        config = Config.load(self.root)
        for field in ('names', 'defaults', 'views', 'providers', 'delivery', 'sequence_size'):
            self.assertEqual(getattr(config, field), getattr(original, field))
        settings = {'max_members': 2}
        detached = Config(self.root, dict(DEFAULT_FILES), sequence_size=settings)
        settings['max_members'] = 99
        self.assertEqual(detached.sequence_size, dict(DEFAULTS, max_members=2))

    def test_malformed_settings_are_refused_before_writes(self):
        self.foundation()
        invalid = ['sequence_size=1', 'sequence_size=[]', '[sequence_size]\nunknown=1',
            '[sequence_size]\nmax_members=0', '[sequence_size]\nmax_members=-1',
            '[sequence_size]\nmax_members=true', '[sequence_size]\nmax_members=1.5',
            '[sequence_size]\nmax_members="2"', '[sequence_size]\nmax_members=[]',
            '[sequence_size]\nmode="off"', '[sequence_size]\nmode=true',
            '[sequence_size]\nbasis="pending"', '[sequence_size]\nbasis=[]',
            '[sequence_size]\nmax_members =']
        for text in invalid:
            with self.subTest(text=text):
                (self.root/'queuetie.toml').write_text('schema=1\n'+text, encoding='utf-8')
                before = files(self.root)
                with self.assertRaises(TaskError): Config.load(self.root)
                self.assertEqual(files(self.root), before)
        error = json.loads(self.cli('status', '--json', expected=2).stderr)['error']
        self.assertEqual(error['code'], 'invalid_data')
        self.assertEqual(files(self.root), before)

    def test_user_provider_settings_cannot_silently_override_project_policy(self):
        self.foundation(); self.configure(max_members=1)
        folder = tempfile.TemporaryDirectory(prefix='qt independent user ')
        self.addCleanup(folder.cleanup)
        user = Path(folder.name).resolve()/'user.toml'
        user.write_text('schema=1\n[sequence_size]\nmax_members=99\nmode="enforce"\n', encoding='utf-8')
        from queuetie.provider_configuration import capture_provider_configuration
        with self.assertRaises(TaskError) as error:
            capture_provider_configuration(project=Config.load(self.root), user_config_path=user)
        self.assertEqual(error.exception.details['reason'], 'invalid_user_configuration_schema')
        self.assertEqual(Config.load(self.root).sequence_size['max_members'], 1)

    def test_both_bases_count_gate_members_and_retain_completed_history(self):
        self.foundation(); done_task(self.root, '01.01', message='Original retained evidence.')
        original = Tracker(self.root).status('01.01', history=True)['history']
        journal = (self.root/'DONE.md').read_bytes()
        for basis, count in (('unfinished', 2), ('total', 3)):
            self.configure(max_members=1, basis=basis)
            tracker = Tracker(self.root); before = files(self.root)
            row = tracker.sequence_status('steps')['size_policy']
            self.assertEqual((row['total'], row['unfinished'], row['count']), (3, 2, count))
            self.assertEqual(row['mode'], 'warn'); self.assertTrue(row['over_limit'])
            self.assertEqual(row['excess'], count-1)
            self.assertEqual(tracker.status('01.01', history=True)['history'], original)
            self.assertEqual((self.root/'DONE.md').read_bytes(), journal)
            self.assertEqual(files(self.root), before)
        self.configure(max_members=1)
        done_task(self.root, '01.02', message='Second evidence.')
        done_task(self.root, 'G42.1', message='Gate evidence.')
        self.assertEqual(Tracker(self.root).sequence_status('steps')['size_policy']['count'], 0)
        self.configure(max_members=1, basis='total')
        self.assertEqual(Tracker(self.root).sequence_status('steps')['size_policy']['count'], 3)
        self.assertEqual(Tracker(self.root).status('01.01', history=True)['history'], original)

    def test_current_oversize_is_readable_in_both_modes_with_cli_python_parity(self):
        self.foundation()
        for mode in ('warn', 'enforce'):
            self.configure(max_members=2, mode=mode)
            before = files(self.root)
            native = Tracker(self.root).sequence_status('steps')
            snapshot = Project(self.root).capture()
            self.assertEqual(snapshot.sequence_status('steps').data, native)
            cli = json.loads(self.cli('status', '--sequence', 'steps', '--json').stdout)['data']
            self.assertEqual(cli, native)
            human = self.cli('status', '--sequence', 'steps').stdout
            self.assertIn('3 unfinished members; maximum 2; mode '+mode+'; over limit', human)
            check = snapshot.check(strict_evidence=True).data
            warning, = check['warnings']
            self.assertEqual(warning['code'], 'sequence-size')
            self.assertEqual(warning['basis'], 'unfinished'); self.assertEqual(warning['mode'], mode)
            self.assertEqual(warning['count'], 3); self.assertEqual(check['result'], 'ok')
            self.assertEqual(json.loads(self.cli('check', '--json', '--strict-evidence').stdout)['data'], check)
            self.assertEqual(files(self.root), before)
            cli['size_policy']['count'] = 999
            self.assertEqual(snapshot.sequence_status('steps').data['size_policy']['count'], 3)

    def test_final_growth_at_boundary_warning_and_explicit_enforcement_contract(self):
        self.foundation(); before = Tracker(self.root); saved = files(self.root)
        for mode, expected in (('warn', True), ('enforce', False)):
            after = self.candidate(before, items=['01.01', '01.02', '01.03', 'G42.1'],
                                   max_members=3, mode=mode)
            report = assess_change(before, after)
            self.assertEqual(report['can_apply'], expected)
            row, = report['sequences']
            self.assertEqual((row['before_count'], row['count'], row['excess']), (3, 4, 1))
            self.assertTrue(row['growth']); self.assertEqual(row['refused'], not expected)
            at_cap = self.candidate(before, max_members=3, mode=mode)
            self.assertTrue(assess_change(before, at_cap)['can_apply'])
        self.assertEqual(files(self.root), saved)

    def test_lowered_cap_no_growth_replacement_reduction_and_new_sequence(self):
        self.foundation(); before = Tracker(self.root)
        for items in (None, ['01.01', '01.03', 'G42.1'], ['01.01', 'G42.1'], []):
            after = self.candidate(before, items=items, max_members=1, mode='enforce')
            self.assertTrue(assess_change(before, after)['can_apply'])
        after = self.candidate(before, max_members=1, mode='enforce', basis='total')
        # Changing basis or lowering a cap compares both generations on the new basis.
        self.assertTrue(assess_change(before, after)['can_apply'])
        empty = self.candidate(before, items=[])
        report = assess_change(empty, after)
        self.assertFalse(report['can_apply'])
        self.assertEqual(report['sequences'][0]['before_count'], 0)
        # A genuinely absent container is also a zero-count baseline.
        from queuetie.operations import _updated
        absent = _updated(before, catalogue=before.catalogue_text[:before.sequences['steps'].start])
        self.assertFalse(assess_change(absent, after)['can_apply'])

    def test_empty_sequences_and_nonmembers_do_not_inflate_count(self):
        self.foundation(); self.configure(max_members=3)
        change_sequence(self.root, 'add', 'empty', title='Empty', items=[])
        tracker = Tracker(self.root)
        self.assertEqual(tracker.sequence_status('empty')['size_policy']['count'], 0)
        self.assertEqual(tracker.sequence_status('steps')['size_policy']['count'], 3)
        self.assertEqual(check_project(tracker)['warnings'], [])
        self.assertEqual(len(tracker.sequence_status()['sequences']), 2)

    def test_completion_truthful_reopen_and_recovery_are_not_authoring_growth(self):
        self.foundation(); self.configure(max_members=1, mode='enforce')
        pending = Tracker(self.root)
        done_task(self.root, '01.01', message='Verified before correction.')
        completed = Tracker(self.root)
        self.assertTrue(assess_change(pending, completed, kind='completion')['can_apply'])
        retained = completed.status('01.01', history=True)['history']
        reopen_task(self.root, '01.01', reason='Truthful correction.')
        reopened = Tracker(self.root)
        self.assertFalse(assess_change(completed, reopened)['can_apply'])
        for kind in ('read', 'correction', 'recovery'):
            report = assess_change(completed, reopened, kind=kind)
            self.assertTrue(report['can_apply']); self.assertTrue(report['sequences'][0]['over_limit'])
        self.assertEqual(reopened.state['completions'], completed.state['completions'])
        self.assertIn(retained[0]['message'], (self.root/'DONE.md').read_text())
        with self.assertRaises(TaskError): assess_change(completed, reopened, kind='arbitrary-workflow')

    def test_interrupted_completion_sync_preserves_original_event_under_lowered_cap(self):
        self.foundation(); self.configure(max_members=1, mode='enforce')
        target = (self.root/'TASKS.md').resolve()
        def fail(path, text):
            if Path(path).resolve() == target: raise OSError('injected catalogue interruption')
            atomic_write(path, text)
        with mock.patch('queuetie.operations.atomic_write', side_effect=fail):
            with self.assertRaises(OSError):
                done_task(self.root, '01.01', message='Interrupted but retained evidence.')
        with self.assertRaises(TaskError) as caught: Tracker(self.root)
        self.assertEqual(caught.exception.code, 'recovery_pending')
        change_state(self.root, 'sync')
        settled = Tracker(self.root)
        cycle, = settled.status('01.01', history=True)['history']
        self.assertEqual(cycle['message'], 'Interrupted but retained evidence.\n')
        journal = (self.root/'DONE.md').read_bytes()
        done_task(self.root, '01.01', message='Interrupted but retained evidence.')
        self.assertEqual((self.root/'DONE.md').read_bytes(), journal)
        self.assertEqual(Tracker(self.root).status('01.01', history=True)['history'], [cycle])
        self.assertEqual(check_project(Tracker(self.root), generated=True, strict_evidence=True)['result'], 'ok')

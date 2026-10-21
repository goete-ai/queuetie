"""Compact planning evidence through native publication, reads and recovery."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from queuetie.commitments import disposition_tasks
from queuetie.errors import TaskError
from queuetie.operations import add_task, change_state, done_task, initialize
from queuetie.sequence_transfer_operations import transfer_tasks
from queuetie.state_storage import decode_state
from queuetie.storage import atomic_write
from queuetie.tracker import Tracker
from queuetie.validation import check_project
from disposition_storage_support import PATHS, managed
from sequence_transfer_composition_support import rich, withdrawal


KEY = 'storage:promote-nine-gates'
REASON = 'Commit the retained idea; preserve café and earlier evidence.'


def large_group(root, group='01', count=240):
    """Load a realistic catalogue fixture once; transitions use native APIs."""
    tracker = Tracker(root)
    definitions = []
    for ident in [*(f'{group}.{i:03}' for i in range(10, count + 10)),
                  *(f'G{group}.{i}' for i in range(1, 10))]:
        metadata = dict(requires=[], after=[], priority=100, unit=None)
        definitions.append(f'<a id="todo-{ident.lower().replace(".", "-")}"></a>\n\n'
                           f'- [ ] **{ident} — Retained scope {ident}**\n\n'
                           f'<!-- task: {json.dumps(metadata)} -->\n\n'
                           '  - Preserve the complete operation and its evidence.\n\n')
    atomic_write(tracker.config.tasks, tracker.catalogue_text + '\n' + ''.join(definitions))
    change_state(root, 'sync')
    return Tracker(root)


class StateStorageIntegrationTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='queuetie state storage ')
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def create(self):
        initialize(self.root, paths=PATHS)
        add_task(self.root, '02.01', title='Historical success')
        done_task(self.root, '02.01', message='Actual retained successful completion.')
        add_task(self.root, '01.999', title='Retained idea', disposition='unplanned',
                 reason='Not committed before this review.')
        large_group(self.root)
        change_state(self.root, 'select', ident='01.010')
        return Tracker(self.root)

    def promote(self, **options):
        request = dict(reason=REASON, request_id=KEY, group_only=True,
                       actions=dict(acknowledge_gates=[f'G01.{i}' for i in range(1, 10)]))
        request.update(options)
        return disposition_tasks(self.root, ['01.999'], 'planned', **request)

    def raw(self, path):
        return decode_state(path.read_bytes(), str(path))

    def interrupt_catalogue(self, call, catalogue, *, after=False):
        def write(path, text):
            if path == catalogue and not after:
                raise OSError('injected compact publication boundary')
            atomic_write(path, text)
            if path == catalogue and after:
                raise OSError('injected compact publication boundary')
        with mock.patch('queuetie.operations.atomic_write', side_effect=write):
            with self.assertRaisesRegex(OSError, 'compact publication boundary'):
                call()

    def refusal_preserves_files(self, call):
        before = managed(self.root)
        with self.assertRaises(TaskError) as caught:
            call()
        self.assertEqual(managed(self.root), before)
        return caught.exception

    def test_nine_gate_promotion_compacts_without_changing_decision_or_retry(self):
        before = self.create()
        done = before.config.done.read_bytes()
        selections = deepcopy(before.state['selections'])
        tracker, report = self.promote()
        compact = tracker.config.state.read_bytes()
        expanded = json.dumps(tracker.state, ensure_ascii=False, indent=2).encode()
        self.assertGreater(len(expanded), 64 * 1024)
        self.assertIn('planning_evidence', json.loads(compact))
        self.assertLess(len(compact), len(expanded) * 0.6)
        self.assertEqual(self.raw(tracker.config.state), tracker.state)
        self.assertEqual(tracker.state['planning_events'][-1], report['event'])
        self.assertEqual(report['event']['targets'], ['01.999'])
        self.assertEqual(set(report['event']['actions']['effects']['acknowledge_gates']),
                         {f'G01.{i}' for i in range(1, 10)})
        self.assertEqual(tracker.state['selections'], selections)
        self.assertEqual(tracker.state['current'], before.state['current'])
        self.assertEqual(tracker.config.done.read_bytes(), done)
        check_project(tracker, generated=True, strict_evidence=True)
        settled = managed(self.root)
        repeated, retry = self.promote()
        self.assertTrue(retry['already_applied'])
        self.assertEqual(repeated.state, tracker.state)
        self.assertEqual(retry['event'], report['event'])
        self.assertEqual(managed(self.root), settled)

    def test_old_expanded_state_reads_do_not_rewrite_and_sync_preserves_meaning(self):
        self.create()
        tracker, _ = self.promote()
        expected = deepcopy(tracker.state)
        # This is a previously valid on-disk representation, not a new event.
        atomic_write(tracker.config.state, json.dumps(expected, ensure_ascii=False, indent=2) + '\n')
        tracker.config.state.chmod(0o640)
        old = managed(self.root)
        loaded = Tracker(self.root)
        self.assertEqual(loaded.state, expected)
        loaded.markdown()
        check_project(loaded, generated=True, strict_evidence=True)
        self.promote(dry_run=True)
        self.assertEqual(managed(self.root), old)
        change_state(self.root, 'sync')
        fresh = Tracker(self.root)
        self.assertEqual(fresh.state, expected)
        self.assertIn('planning_evidence', json.loads(fresh.config.state.read_bytes()))
        self.assertEqual(fresh.config.state.stat().st_mode & 0o777, 0o640)
        new = managed(self.root)
        state_name = str(fresh.config.state.relative_to(fresh.config.root))
        self.assertEqual({k: v for k, v in new.items() if k != state_name},
                         {k: v for k, v in old.items() if k != state_name})
        check_project(fresh, generated=True, strict_evidence=True)
        change_state(self.root, 'sync')
        self.assertEqual(managed(self.root), new)

    def test_sync_rewrites_an_older_layout_once_and_reads_never_do(self):
        from queuetie.state_storage import dumps_state, layout
        self.create()
        tracker, _ = self.promote()
        expected = deepcopy(tracker.state)
        # The same compact storage written with the layout before 43.06.
        encoded = json.loads(tracker.config.state.read_bytes())
        atomic_write(tracker.config.state, json.dumps(encoded, ensure_ascii=False, indent=2) + '\n')
        old = managed(self.root)
        loaded = Tracker(self.root)
        self.assertEqual(loaded.state, expected)
        check_project(loaded, generated=True, strict_evidence=True)
        self.promote(dry_run=True)
        self.assertEqual(managed(self.root), old)
        change_state(self.root, 'sync')
        text = tracker.config.state.read_text()
        self.assertEqual(text, layout(encoded))
        self.assertEqual(text, dumps_state(expected))
        self.assertEqual(Tracker(self.root).state, expected)
        self.assertLess(len(text.splitlines()), len((json.dumps(encoded, indent=2) + '\n').splitlines()))
        rewritten = managed(self.root)
        change_state(self.root, 'sync')
        self.assertEqual(managed(self.root), rewritten)

    def test_compact_planning_intent_survives_interruption_before_and_after_catalogue(self):
        for after in (False, True):
            with self.subTest(after_catalogue=after), tempfile.TemporaryDirectory() as folder:
                previous = self.root
                self.root = Path(folder)
                try:
                    before = self.create()
                    done = before.config.done.read_bytes()
                    self.interrupt_catalogue(self.promote, before.config.tasks, after=after)
                    pending_state = self.raw(before.config.state)
                    event = deepcopy(pending_state['pending_planning']['event'])
                    self.assertIn('planning_evidence', json.loads(before.config.state.read_bytes()))
                    self.refusal_preserves_files(lambda: Tracker(self.root))
                    if after:
                        self.promote()
                    else:
                        change_state(self.root, 'sync')
                    final = Tracker(self.root)
                    self.assertIsNone(final.state['pending_planning'])
                    self.assertEqual(final.state['planning_events'][-1], event)
                    self.assertEqual(len(final.state['planning_events']),
                                     len(before.state['planning_events']) + 1)
                    self.assertEqual(final.state['current'], before.state['current'])
                    self.assertEqual(final.state['selections'], before.state['selections'])
                    self.assertEqual(final.config.done.read_bytes(), done)
                    check_project(final, generated=True, strict_evidence=True)
                finally:
                    self.root = previous

    def test_stale_retry_is_rejected_after_compaction(self):
        self.create()
        self.promote()
        error = self.refusal_preserves_files(lambda: self.promote(reason='Different decision.'))
        self.assertEqual(error.code, 'conflict')
        self.assertEqual(error.details['reason'], 'stale_retry')

    def test_invalid_pending_receipt_is_not_compacted_or_recovered(self):
        before = self.create()
        self.interrupt_catalogue(self.promote, before.config.tasks)
        state = self.raw(before.config.state)
        state['pending_planning']['intent_sha256'] = '0' * 64
        atomic_write(before.config.state, json.dumps(state, ensure_ascii=False, indent=2) + '\n')
        self.refusal_preserves_files(lambda: change_state(self.root, 'sync'))

    def test_compound_transfer_recovery_retains_exact_linked_planning_decision(self):
        before = rich(self.root, custom=True)
        for name in ('Full Pending.md', 'Full Complete.md'):
            self.assertTrue((self.root / name).is_file())
        # A companion withdrawal changes nine additional pending gate scopes.
        before = large_group(self.root, group='03')
        request = withdrawal(before)
        request['actions']['acknowledge_gates'].extend(f'G03.{i}' for i in range(1, 10))
        done = before.config.done.read_bytes()
        self.interrupt_catalogue(lambda: transfer_tasks(self.root, request), before.config.tasks)
        pending = self.raw(before.config.state)['pending_transfer']
        expected = deepcopy(pending['event'])
        self.assertIn('planning_evidence', json.loads(before.config.state.read_bytes()))
        self.refusal_preserves_files(lambda: Tracker(self.root))
        change_state(self.root, 'sync')
        final = Tracker(self.root)
        self.assertIn('planning_evidence', json.loads(final.config.state.read_bytes()))
        self.assertEqual(self.raw(final.config.state), final.state)
        self.assertIsNone(final.state['pending_transfer'])
        self.assertIsNone(final.state['pending_planning'])
        self.assertEqual(final.state['sequence_transfers'][-1], expected)
        self.assertEqual(final.state['planning_events'][-1], expected['composition']['planning_event'])
        self.assertEqual(final.state['lifecycle'][-1], expected['composition']['correction_event'])
        self.assertEqual(final.state['completions'], before.state['completions'])
        self.assertEqual(final.state['selections'], before.state['selections'])
        self.assertEqual(final.config.done.read_bytes(), done)
        check_project(final, generated=True, strict_evidence=True)
        settled = managed(self.root)
        _, retry = transfer_tasks(self.root, request)
        self.assertTrue(retry['already_applied'])
        self.assertEqual(managed(self.root), settled)

"""Compatibility tests against the four exact user-supplied Plymux data files.

These verify queuetie behavior, not the implementation claims in the journal.
"""
from __future__ import annotations
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from queuetie.catalogue import read_tasks
from queuetie.operations import done_task, edit_task, initialize
from queuetie.tracker import Tracker
from queuetie.removal import remove_tasks

FIXTURE = Path(__file__).parent / 'fixtures/plymux'


class PlymuxCompatibilityTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='queuetie-plymux-')
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        for name in ('TASKS.md', 'TODO.md', 'DONE.md', 'task-state.json'):
            shutil.copyfile(FIXTURE / name, self.root / name)

    def test_full_catalogue_parses_with_all_ids_and_completion_states(self):
        tasks = read_tasks(self.root / 'TASKS.md')
        self.assertEqual(len(tasks), 391)
        self.assertEqual(sum(t.done for t in tasks.values()), 174)
        self.assertEqual(sum(not t.done for t in tasks.values()), 217)
        self.assertEqual(tasks['06.99'].metadata['priority'], 5)
        self.assertIn('08.31.1', tasks)
        self.assertIn('G12.6', tasks)

    def test_adoption_preserves_definitions_notes_and_entire_selection_history(self):
        originals = {name: (self.root / name).read_bytes() for name in ('TASKS.md', 'DONE.md', 'task-state.json')}
        tracker = initialize(self.root)
        for name, value in originals.items():
            self.assertEqual((self.root / name).read_bytes(), value)
        self.assertEqual(tracker.active()['task'], '06.99')
        self.assertEqual(tracker.state, json.loads(originals['task-state.json']))
        self.assertEqual(tracker.plan()['pending_tasks'], 217)
        self.assertFalse((self.root / 'task-policy.json').exists())
        self.assertFalse((self.root / '.git').exists())

    def test_explicit_optional_group_restores_211_required_pending_without_prose_inference(self):
        tracker = initialize(self.root, optional_groups=['13'])
        plan = tracker.plan()
        self.assertEqual(plan['pending_tasks'], 211)
        self.assertEqual(plan['optional_excluded_pending'], 6)
        self.assertEqual(plan['forecast'][0]['tasks'], ['06.99'])
        self.assertEqual(plan['forecast'][1]['tasks'], ['06.100'])
        self.assertNotIn('Projector', tracker.markdown())
        before = (self.root / 'DONE.md').read_bytes()
        initialize(self.root, optional_groups=['13'])
        self.assertEqual((self.root / 'DONE.md').read_bytes(), before)

    def test_real_title_and_priority_edits_preserve_every_other_task_and_journal(self):
        initialize(self.root, optional_groups=['13'])
        previous = Tracker(self.root)
        before_catalogue = (self.root / 'TASKS.md').read_bytes()
        before_done = (self.root / 'DONE.md').read_bytes()
        before_state = (self.root / 'task-state.json').read_bytes()
        task = previous.tasks['06.99']
        updated = edit_task(self.root, '06.99', changes={'title': 'Test-fixture focus repair', 'priority': 4})
        for ident, other in previous.tasks.items():
            if ident != '06.99':
                self.assertEqual(updated.tasks[ident].body, other.body)
        original = before_catalogue.decode('utf-8')
        expected = original[:task.metadata_start] + json.dumps({**task.metadata, 'priority': 4}) + original[task.metadata_end:]
        expected = expected[:task.title_start] + 'Test-fixture focus repair' + expected[task.title_end:]
        self.assertEqual((self.root / 'TASKS.md').read_bytes(), expected.encode('utf-8'))
        self.assertEqual((self.root / 'DONE.md').read_bytes(), before_done)
        self.assertEqual((self.root / 'task-state.json').read_bytes(), before_state)
        self.assertEqual(updated.active()['task'], '06.99')

    def test_real_description_edit_preserves_all_other_definitions_and_group_prose(self):
        initialize(self.root)
        previous = Tracker(self.root)
        selected = previous.tasks['06.99']
        original = previous.catalogue_text
        updated = edit_task(self.root, '06.99', changes={'description': '## Fixture criteria\n\n- Exercise queuetie only.'})
        self.assertTrue(updated.catalogue_text.startswith(original[:selected.start]))
        self.assertTrue(updated.catalogue_text.endswith(original[selected.end:]))
        self.assertEqual(set(previous.tasks), set(updated.tasks))
        for ident, task in previous.tasks.items():
            if ident != '06.99':
                self.assertEqual(updated.tasks[ident].body, task.body)

    def test_fixture_completion_preserves_existing_journal_and_only_flips_requested_checkbox(self):
        initialize(self.root, optional_groups=['13'])
        before = (self.root / 'TASKS.md').read_bytes()
        done_before = (self.root / 'DONE.md').read_bytes()
        state_before = json.loads((self.root / 'task-state.json').read_text())
        # This deliberately marks only a disposable fixture copy, never the supplied original.
        updated = done_task(self.root, '06.99', message='Queuetie compatibility test only; no Plymux implementation claim.')
        self.assertEqual((self.root / 'TASKS.md').read_bytes(),
                         before.replace(b'- [ ] **06.99', b'- [x] **06.99', 1))
        self.assertTrue((self.root / 'DONE.md').read_bytes().startswith(done_before))
        self.assertEqual(updated.state['selections'], state_before['selections'])
        self.assertIsNone(updated.state['current'])
        self.assertEqual(updated.plan()['pending_tasks'], 210)
        once = (self.root / 'DONE.md').read_bytes()
        done_task(self.root, '06.99', message='Queuetie compatibility test only; no Plymux implementation claim.')
        self.assertEqual((self.root / 'DONE.md').read_bytes(), once)

    def test_removal_of_real_selected_item_preserves_other_definitions_journal_and_history(self):
        initialize(self.root, optional_groups=['13'])
        before = Tracker(self.root)
        journal = (self.root / 'DONE.md').read_bytes()
        updated, report = remove_tasks(self.root, ['06.99'])
        self.assertEqual(report['removed'], ['06.99'])
        self.assertEqual(len(updated.tasks), 390)
        self.assertIsNone(updated.active())
        self.assertEqual(updated.state['selections'], before.state['selections'])
        self.assertEqual((self.root / 'DONE.md').read_bytes(), journal)
        self.assertIn(before.tasks['06.99'].body, updated.state['removed']['06.99']['block'])
        for ident, task in updated.tasks.items():
            self.assertEqual(task.body, before.tasks[ident].body)
        self.assertEqual(updated.plan()['pending_tasks'], 210)
        self.assertEqual(updated.status('06.99')['status'], 'removed')
        self.assertEqual((self.root / 'TODO.md').read_text(), updated.markdown())

    def test_real_inventory_search_and_gate_explanation_preserve_all_inputs(self):
        initialize(self.root, optional_groups=['13'])
        before = {p.name: (p.read_bytes(), p.stat().st_mtime_ns) for p in self.root.iterdir() if p.is_file()}
        tracker = Tracker(self.root)
        all_rows = tracker.inventory()
        self.assertEqual(all_rows['total'], 391)
        self.assertEqual(all_rows['totals'], dict(pending=217, done=174, removed=0))
        matches = tracker.inventory(search='pane-focus recoloring', states=['pending'], groups=['06'])
        self.assertIn('06.99', [row['task'] for row in matches['items']])
        optional = tracker.inventory(groups=['13'])
        self.assertEqual(optional['matched'], 6)
        self.assertTrue(all(row['optional'] and not row['enabled'] for row in optional['items']))
        report = tracker.status('06.99', dependencies=True)
        # Completing this one repair cannot close the whole unfinished Group 06.
        gate = next(row for row in report['dependants'] if row['task'] == 'G06.1')
        self.assertFalse(gate['prerequisite_ready_after'])
        self.assertTrue(gate['blockers_after'])
        self.assertEqual({p.name: (p.read_bytes(), p.stat().st_mtime_ns) for p in self.root.iterdir() if p.is_file()}, before)


if __name__ == '__main__':
    unittest.main()

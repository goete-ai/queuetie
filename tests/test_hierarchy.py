"""Organizational trees: unbounded depth, safe mutation and no scheduling edges."""
from __future__ import annotations
from contextlib import redirect_stdout, redirect_stderr
import io
import json
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile
from unittest import mock
from queuetie.authoring import EditorRevision, _signature
from queuetie.catalogue import read_tasks
from queuetie.comparison import compare_catalogues
from queuetie.errors import TaskError
from queuetie.hierarchy import index_parents
from queuetie.lifecycle import reopen_task, restore_task
from queuetie.operations import initialize, add_task, edit_task, done_task, change_state
from queuetie.removal import remove_tasks
from queuetie.sequence_ops import change_sequence
from queuetie.shell_completion import suggest
from queuetie.storage import atomic_write
from queuetie.tracker import Tracker, empty_state
from queuetie.validation import check_project
from test_native_workflow import NativeCase

ROOT = Path(__file__).resolve().parents[1]


def catalogue(parents, order=None, newline='\n'):
    parts = ['# Task catalogue\n\n']
    for ident in parents if order is None else order:
        metadata = dict(requires=[], after=[], priority=100, unit=None)
        if parents[ident] != 'absent':
            metadata['parent'] = parents[ident]
        parts.append(f'<a id="todo-{ident.lower().replace(".", "-")}"></a>\n\n'
                     f'- [ ] **{ident} — Task {ident} café 雪**\n\n'
                     '<!-- task: ' + json.dumps(metadata, ensure_ascii=False) + ' -->\n\n'
                     'Unchanged prose.\n\n')
    return ''.join(parts).replace('\n', newline)


class HierarchyTests(NativeCase):
    def basic(self):
        initialize(self.root)
        for ident in ('01.01', '01.02', '01.03', '02.01'):
            self.add(ident)
        return Tracker(self.root)

    def staged(self, parents, **kw):
        return Tracker(self.root, state=empty_state(), catalogue_text=catalogue(parents, **kw), _head=None)

    def test_legacy_dotted_ids_are_roots_not_inferred_parentage(self):
        tracker = self.staged({'01.01': 'absent', '01.01.02': 'absent', '01.01.02.3': 'absent'})
        self.assertEqual(list(tracker.parents.values()), [None] * 3)
        self.assertEqual([r['depth'] for r in tracker.tree()['items']], [0] * 3)
        self.assertNotIn('Organizational hierarchy', tracker.markdown())

    def test_null_and_absent_parent_have_identical_meaning(self):
        a = self.staged({'01.01': None})
        b = self.staged({'01.01': 'absent'})
        self.assertEqual(a.parents, b.parents)
        self.assertEqual(a.tree(), b.tree())

    def test_metadata_type_and_identity_validation(self):
        for parent in (True, 0, [], {}, ['01.01'], '', '01', 'alias', '01.01\n', '０１.01'):
            with self.subTest(parent=parent), self.assertRaisesRegex(TaskError, 'parent must be'):
                self.staged({'01.02': parent})

    def test_unknown_parent_in_manual_catalogue_is_rejected(self):
        with self.assertRaisesRegex(TaskError, 'unknown or removed parent 01.99'):
            self.staged({'01.01': '01.99'})

    def test_self_parent_is_rejected_with_cycle_witness(self):
        with self.assertRaises(TaskError) as caught:
            self.staged({'01.01': '01.01'})
        self.assertEqual(caught.exception.details['cycle'], ['01.01', '01.01'])
        self.assertEqual(caught.exception.details['relationship'], 'parent')

    def test_longer_cycle_witness_excludes_noncyclic_prefix(self):
        with self.assertRaises(TaskError) as caught:
            self.staged({'01.01': '01.02', '01.02': '01.03', '01.03': '01.04', '01.04': '01.02'})
        self.assertEqual(caught.exception.details['cycle'], ['01.02', '01.03', '01.04', '01.02'])

    def test_deep_child_first_tree_and_json_exceed_python_recursion_limit(self):
        count = max(2501, sys.getrecursionlimit() + 101)
        parents = {f'01.{i}': None if i == 0 else f'01.{i-1}' for i in range(count)}
        tracker = self.staged(parents, order=list(reversed(parents)))
        tree = tracker.tree()
        self.assertEqual(len(tree['items']), count)
        self.assertEqual(tree['items'][-1]['depth'], count - 1)
        self.assertEqual(tracker.depths[f'01.{count-1}'], count - 1)
        self.assertEqual(json.loads(json.dumps(tree)), tree)
        self.assertEqual(tracker.tree(f'01.{count-2}')['items'][-1]['depth'], 1)
        self.assertEqual(sum(map(len, tracker.edges.values())), 0)

    def test_deep_cycle_returns_task_error_not_recursion_error(self):
        count = 2501
        parents = {f'01.{i}': f'01.{(i+1) % count}' for i in range(count)}
        with self.assertRaises(TaskError) as caught:
            self.staged(parents)
        self.assertEqual(len(caught.exception.details['cycle']), count + 1)

    def test_deep_dot_components_remain_valid_stable_ids(self):
        nested = '01.01' + '.01' * 1100
        tracker = self.staged({'01.01': None, nested: '01.01'})
        self.assertEqual(tracker.parents[nested], '01.01')
        self.assertEqual(tracker.depths[nested], 1)

    def test_randomized_parent_forests_match_independent_ancestor_walk(self):
        rng = random.Random(1729)
        for size in (1, 2, 30, 200):
            ids = [f'01.{i}' for i in range(size)]
            parents = {ident: rng.choice([None, *ids[:i]]) for i, ident in enumerate(ids)}
            rng.shuffle(ids)
            tracker = self.staged(parents, order=ids)
            for ident, parent in parents.items():
                depth = 0
                while parent is not None:
                    depth += 1
                    parent = parents[parent]
                self.assertEqual(tracker.depths[ident], depth)
            self.assertEqual({r['task'] for r in tracker.tree()['items']}, set(ids))

    def test_auto_add_persists_parent_but_no_dependency(self):
        self.basic()
        row = self.cli('add', '--parent', '01.01', '--title', 'Child')
        self.assertEqual((row['task'], row['parent']), ('01.01.01', '01.01'))
        self.assertEqual(row['dependencies'], [])
        self.assertEqual(Tracker(self.root).tasks['01.01.01'].parent, '01.01')

    def test_explicit_id_parent_can_cross_numbered_groups(self):
        self.basic()
        row = self.cli('add', '42.99', '--parent', '01.02', '--title', 'Unrelated ID')
        self.assertEqual(row['parent'], '01.02')
        self.assertEqual(row['depth'], 1)
        self.assertTrue(row['selectable'])

    def test_alias_parent_resolves_to_canonical_id_in_add_and_edit(self):
        self.basic()
        edit_task(self.root, '01.01', changes={'aliases': ['ROOT']})
        row = self.cli('add', '--parent', 'ROOT', '--title', 'Child')
        self.assertEqual(row['metadata']['parent'], '01.01')
        row = self.cli('edit', '01.02', '--parent', 'ROOT')
        self.assertEqual(row['parent'], '01.01')
        self.assertEqual(self.cli('status', 'ROOT', '--tree')['root'], '01.01')

    def test_reparent_moves_entire_subtree_without_renaming(self):
        self.basic()
        edit_task(self.root, '01.02', changes={'parent': '01.01'})
        edit_task(self.root, '01.03', changes={'parent': '01.02'})
        tracker = edit_task(self.root, '01.02', changes={'parent': '02.01'})
        self.assertEqual(set(tracker.tasks), {'01.01', '01.02', '01.03', '02.01'})
        self.assertEqual(tracker.children['01.01'], [])
        self.assertEqual([r['task'] for r in tracker.tree('02.01')['items']], ['02.01', '01.02', '01.03'])
        self.assertEqual(tracker.tasks['01.03'].parent, '01.02')

    def test_clear_parent_preserves_descendants_and_dependencies(self):
        self.basic()
        edit_task(self.root, '01.02', changes={'parent': '01.01', 'requires': ['02.01']})
        edit_task(self.root, '01.03', changes={'parent': '01.02'})
        row = self.cli('edit', '01.02', '--clear-parent')
        self.assertIsNone(row['parent'])
        self.assertNotIn('parent', row['metadata'])
        self.assertEqual(row['metadata']['requires'], ['02.01'])
        self.assertEqual(row['children'], ['01.03'])
        before = self.files()
        self.cli('edit', '01.02', '--clear-parent')
        self.assertEqual(before, self.files())

    def test_parent_only_edit_preserves_state_journal_plan_and_edges(self):
        tracker = self.basic()
        before = self.files()
        plan, ready, next_ = tracker.plan(), tracker.ready_units(), tracker.next_task()
        after = edit_task(self.root, '01.02', changes={'parent': '02.01'})
        self.assertEqual(tracker.edges, after.edges)
        self.assertEqual(plan, after.plan())
        self.assertEqual(ready, after.ready_units())
        self.assertEqual(next_, after.next_task())
        for path in ('task-state.json', 'DONE.md'):
            self.assertEqual(before[path], self.files()[path])

    def test_opposing_parent_and_dependency_directions_do_not_form_a_cycle(self):
        self.basic()
        edit_task(self.root, '01.01', changes={'parent': '01.02'})
        tracker = edit_task(self.root, '01.02', changes={'requires': ['01.01']})
        self.assertEqual(tracker.edges['01.01'], {})
        self.assertEqual(tracker.edges['01.02'], {'01.01': ['requires']})
        self.assertEqual(tracker.parents['01.01'], '01.02')
        self.assertEqual(tracker.parents['01.02'], None)

    def test_parent_does_not_hide_real_dependency_cycle(self):
        self.basic()
        edit_task(self.root, '01.01', changes={'parent': '01.02', 'after': ['01.02']})
        before = self.files()
        with self.assertRaisesRegex(TaskError, 'dependency cycle'):
            edit_task(self.root, '01.02', changes={'requires': ['01.01']})
        self.assertEqual(before, self.files())

    def test_dependency_does_not_hide_real_parent_cycle(self):
        self.basic()
        edit_task(self.root, '01.01', changes={'parent': '01.02', 'requires': ['01.02']})
        before = self.files()
        error = self.cli('edit', '01.02', '--parent', '01.01', code=2)
        self.assertEqual(error['details']['relationship'], 'parent')
        self.assertEqual(before, self.files())

    def test_parent_completion_does_not_complete_or_require_children(self):
        self.basic()
        edit_task(self.root, '01.02', changes={'parent': '01.01'})
        done_task(self.root, '01.01', message='Parent work independently verified.')
        tracker = Tracker(self.root)
        self.assertTrue(tracker.tasks['01.01'].done)
        self.assertFalse(tracker.tasks['01.02'].done)
        self.assertTrue(tracker.status('01.02')['selectable'])

    def test_child_completion_does_not_complete_or_require_parent(self):
        self.basic()
        edit_task(self.root, '01.02', changes={'parent': '01.01'})
        done_task(self.root, '01.02', message='Child independently verified.')
        tracker = Tracker(self.root)
        self.assertFalse(tracker.tasks['01.01'].done)
        self.assertTrue(tracker.tasks['01.02'].done)
        self.assertEqual(tracker.reopen_impact('01.02')['required_also'], [])

    def test_reopening_parent_does_not_reopen_completed_child(self):
        self.basic()
        edit_task(self.root, '01.02', changes={'parent': '01.01'})
        for ident in ('01.01', '01.02'):
            done_task(self.root, ident, message='Independent evidence.')
        tracker, _ = reopen_task(self.root, '01.01', reason='Review parent only.')
        self.assertTrue(tracker.tasks['01.02'].done)
        self.assertEqual(tracker.parents['01.02'], '01.01')

    def test_deferral_selection_and_optional_policy_do_not_inherit(self):
        initialize(self.root, optional_groups=['90'])
        self.add('90.01')
        self.add('01.01', parent='90.01')
        tracker = change_state(self.root, 'defer', ident='90.01', reason='Later', include_optional=True)
        self.assertTrue(tracker.status('01.01')['selectable'])
        change_state(self.root, 'select', ident='01.01')
        tracker = Tracker(self.root)
        self.assertFalse(tracker.status('90.01')['enabled'])
        self.assertEqual(tracker.active()['task'], '01.01')

    def test_joint_units_and_sequence_order_stay_independent(self):
        self.basic()
        edit_task(self.root, '01.01', also=['01.02'], changes={'unit': 'pair'})
        before = Tracker(self.root)
        after = edit_task(self.root, '01.01', changes={'parent': '01.02'})
        self.assertEqual(before.units, after.units)
        self.assertEqual(before.plan(), after.plan())
        change_sequence(self.root, 'add', 'ordered', title='Order', items=['02.01', '01.03'])
        before = Tracker(self.root)
        after = edit_task(self.root, '02.01', changes={'parent': '01.03'})
        self.assertEqual(before.edges, after.edges)
        self.assertEqual(before.next_task(), after.next_task())

    def test_gate_can_be_organizational_parent_with_explicit_id(self):
        self.basic()
        self.add('G01.1')
        before = Tracker(self.root)
        after = edit_task(self.root, '02.01', changes={'parent': 'G01.1'})
        self.assertEqual(before.edges, after.edges)
        row = self.cli('add', '03.01', '--parent', 'G01.1', '--title', 'Child in another group')
        self.assertTrue(row['selectable'])
        self.assertNotIn('03.01', Tracker(self.root).edges['G01.1'])

    def test_batch_reparent_and_clear_are_one_validated_edit(self):
        self.basic()
        row = self.cli('edit', '01.02', '--also', '01.03', '--parent', '02.01')
        self.assertEqual({r['parent'] for r in row['items']}, {'02.01'})
        self.cli('edit', '01.02', '--also', '01.03', '--clear-parent')
        self.assertEqual(Tracker(self.root).children['02.01'], [])

    def test_invalid_batch_cycle_does_not_publish_successful_subset(self):
        self.basic()
        before = self.files()
        self.cli('edit', '01.01', '--also', '01.02', '--parent', '01.02', code=2)
        self.assertEqual(before, self.files())

    def test_unknown_removed_and_self_parent_fail_without_writes(self):
        self.basic()
        remove_tasks(self.root, ['01.03'])
        for parent in ('01.99', '01.03', '01.02', 'unknown-alias'):
            with self.subTest(parent=parent):
                before = self.files()
                self.cli('edit', '01.02', '--parent', parent, code=2)
                self.assertEqual(before, self.files())

    def test_dry_run_parent_edit_has_no_dependency_or_eligibility_delta(self):
        self.basic()
        before = self.files()
        preview = self.cli('edit', '01.02', '--parent', '01.01', '--dry-run')
        self.assertEqual(preview['fields']['01.02']['parent'], {'before': None, 'after': '01.01'})
        self.assertEqual(preview['dependencies'], {'added': [], 'removed': []})
        self.assertEqual(preview['eligibility_changes'], [])
        self.assertEqual(before, self.files())

    def test_dry_run_cycle_is_also_rejected_without_writes(self):
        self.basic()
        edit_task(self.root, '01.02', changes={'parent': '01.01'})
        before = self.files()
        self.cli('edit', '01.01', '--parent', '01.02', '--dry-run', code=2)
        self.assertEqual(before, self.files())

    def test_dry_run_auto_child_does_not_reserve_id(self):
        self.basic()
        before = self.files()
        preview = self.cli('add', '--parent', '01.01', '--title', 'Child', '--dry-run')
        self.assertEqual(preview['candidate_id'], '01.01.01')
        self.assertEqual(preview['fields']['01.01.01']['parent']['after'], '01.01')
        self.assertEqual(before, self.files())
        self.assertEqual(add_task(self.root, title='Real', parent='01.01').added_task, '01.01.01')

    def test_parent_removal_requires_explicit_child_decision(self):
        self.basic()
        edit_task(self.root, '01.02', changes={'parent': '01.01'})
        before = self.files()
        for dry_run in (False, True):
            with self.assertRaisesRegex(TaskError, 'orphan children'):
                remove_tasks(self.root, ['01.01'], dry_run=dry_run)
        self.assertEqual(before, self.files())
        edit_task(self.root, '01.02', changes={'parent': None})
        remove_tasks(self.root, ['01.01'])
        self.assertIn('01.02', Tracker(self.root).tasks)

    def test_subtree_removal_preserves_archived_parent_and_parent_first_restore(self):
        self.basic()
        edit_task(self.root, '01.02', changes={'parent': '01.01'})
        remove_tasks(self.root, ['01.01', '01.02'])
        tracker = Tracker(self.root)
        self.assertEqual(tracker.status('01.02')['parent'], '01.01')
        self.assertEqual(tracker.status('01.02')['children'], [])
        before = self.files()
        with self.assertRaisesRegex(TaskError, 'unknown or removed parent'):
            restore_task(self.root, '01.02')
        self.assertEqual(before, self.files())
        restore_task(self.root, '01.01')
        restored, _ = restore_task(self.root, '01.02')
        self.assertEqual(restored.parents['01.02'], '01.01')
        check_project(restored, generated=True, strict_evidence=True)

    def test_manual_cycle_is_rejected_by_check_sync_and_init_without_writes(self):
        initialize(self.root)
        (self.root / 'TASKS.md').write_text(catalogue({'01.01': '01.02', '01.02': '01.01'}))
        before = self.files()
        for op in ('check', 'sync', 'init', 'status'):
            error = self.cli(op, code=2)
            self.assertIn('parenthood cycle', error['message'])
            self.assertEqual(before, self.files())

    def test_tree_preorder_is_catalogue_stable_with_child_before_parent(self):
        tracker = self.staged({'01.02': '01.01', '01.04': '01.02', '01.03': '01.01', '01.01': None, '02.01': None})
        self.assertEqual([r['task'] for r in tracker.tree()['items']], ['01.01', '01.02', '01.04', '01.03', '02.01'])
        self.assertEqual([r['depth'] for r in tracker.tree()['items']], [0, 1, 2, 1, 0])
        self.assertEqual(tracker.tree('01.02')['roots'], ['01.02'])
        self.assertEqual(tracker.tree('01.02')['items'][0]['parent'], '01.01')

    def test_tree_status_inventory_context_are_readonly_detached(self):
        self.basic()
        edit_task(self.root, '01.02', changes={'parent': '01.01'})
        before = self.files()
        tracker = Tracker(self.root)
        for row in (tracker.status('01.01'), tracker.status('01.01', context=True), tracker.tree()['items'][0]):
            row['children'].clear()
        self.assertEqual(tracker.children['01.01'], ['01.02'])
        self.assertEqual(self.cli('status', '01.02')['parent'], '01.01')
        self.assertEqual(self.cli('status', '01.02', '--context')['parent'], '01.01')
        self.assertEqual(self.cli('status', '--all')['items'][1]['parent'], '01.01')
        self.cli('status', '--tree')
        self.assertEqual(before, self.files())

    def test_human_tree_is_indented_and_not_dependency_order(self):
        self.basic()
        edit_task(self.root, '01.02', changes={'parent': '01.01'})
        text = self.cli('status', '--tree', json_mode=False)
        self.assertIn('not dependency or execution order', text)
        self.assertIn('\n  01.02 — ', text)
        status = self.cli('status', '01.02', json_mode=False)
        self.assertIn('Parent: 01.01 (organization only)', status)

    def test_tree_includes_done_optional_and_no_archived_tasks(self):
        initialize(self.root, optional_groups=['90'])
        self.add('01.01')
        self.add('90.01', parent='01.01')
        done_task(self.root, '01.01', message='Root complete.')
        rows = self.cli('status', '--tree')['items']
        self.assertEqual(rows[0]['state'], 'done')
        self.assertTrue(rows[1]['optional'])
        remove_tasks(self.root, ['90.01'])
        self.assertEqual(self.cli('status', '--tree')['total'], 1)

    def test_tree_invalid_combinations_and_unknown_root_are_readonly(self):
        self.basic()
        before = self.files()
        for args in (('--tree', '--all'), ('--tree', '--state', 'pending'), ('--tree', '--dependencies'),
                     ('--tree', '--sequence'), ('--tree', '01.99')):
            with self.subTest(args=args):
                self.cli('status', *args, code=2)
                self.assertEqual(before, self.files())
        self.cli('edit', '01.02', '--parent', '01.01', '--clear-parent', code=2)
        self.cli('edit', '--sequence', 'missing', '--clear-parent', code=2)
        self.assertEqual(before, self.files())

    def test_generated_todo_contains_hierarchy_without_reordering_forecast(self):
        tracker = self.basic()
        before = tracker.plan()
        edit_task(self.root, '01.01', changes={'parent': '01.03'})
        tracker = Tracker(self.root)
        self.assertEqual(before, tracker.plan())
        todo = (self.root / 'TODO.md').read_text()
        self.assertIn('## Organizational hierarchy', todo)
        self.assertIn('  - [01.01]', todo)
        self.cli('check', '--generated')

    def test_parent_edit_preserves_crlf_unicode_and_unmodified_task_prose(self):
        initialize(self.root)
        (self.root / 'TASKS.md').write_bytes(catalogue({'01.01': 'absent', '01.02': 'absent'}, newline='\r\n').encode())
        change_state(self.root, 'sync')
        before = Tracker(self.root).tasks['01.01'].body
        edit_task(self.root, '01.02', changes={'parent': '01.01'})
        raw = (self.root / 'TASKS.md').read_bytes()
        self.assertNotIn(b'\n', raw.replace(b'\r\n', b''))
        self.assertEqual(Tracker(self.root).tasks['01.01'].body, before)
        self.assertIn('café 雪'.encode(), raw)

    def test_compare_reports_parent_changes_and_normalizes_missing_null(self):
        self.basic()
        incoming = self.root / 'incoming.md'
        incoming.write_text(Tracker(self.root).catalogue_text)
        edit_task(self.root, '01.02', changes={'parent': '01.01'})
        diff = compare_catalogues(Tracker(self.root), incoming)
        self.assertEqual(diff['metadata_changes'], [{'task': '01.02', 'fields': {'parent': {'local': '01.01', 'incoming': None}}}])
        self.assertEqual(diff['definition_changes'], [])
        edit_task(self.root, '01.02', changes={'parent': None})
        text = incoming.read_text().replace('"unit": null', '"unit": null, "parent": null')
        incoming.write_text(text)
        self.assertFalse(any(compare_catalogues(Tracker(self.root), incoming).values()))

    def test_compare_refuses_incoming_parent_cycle_without_mutating_inputs(self):
        self.basic()
        incoming = self.root / 'incoming.md'
        incoming.write_text(catalogue({'01.01': '01.02', '01.02': '01.01'}))
        before = self.files()
        with self.assertRaisesRegex(TaskError, 'parenthood cycle'):
            compare_catalogues(Tracker(self.root), incoming)
        self.assertEqual(before, self.files())

    def test_parent_change_invalidates_outstanding_editor_revision(self):
        tracker = self.basic()
        revision = EditorRevision(tracker.root, 'edit', '01.02', False, tracker.config.raw,
                                  tracker.policy_bytes, _signature(tracker, '01.02', False))
        edit_task(self.root, '01.02', changes={'parent': '01.01'})
        before = self.files()
        with self.assertRaisesRegex(TaskError, 'target changed'):
            edit_task(self.root, '01.02', changes={'description': 'Stale edit'}, expected_revision=revision)
        self.assertEqual(before, self.files())

    def test_failed_derived_write_keeps_parent_and_sync_repairs_tree(self):
        self.basic()
        def writer(path, text):
            if path.name == 'TODO.md':
                raise OSError('injected TODO failure')
            atomic_write(path, text)
        with mock.patch('queuetie.operations.atomic_write', side_effect=writer):
            with self.assertRaisesRegex(OSError, 'injected'):
                edit_task(self.root, '01.02', changes={'parent': '01.01'})
        self.assertEqual(Tracker(self.root).parents['01.02'], '01.01')
        change_state(self.root, 'sync')
        self.cli('check', '--generated')

    def test_concurrent_opposite_reparents_cannot_commit_a_cycle(self):
        self.basic()
        env = dict(os.environ, PYTHONPATH=str(ROOT / 'src'))
        children = [subprocess.Popen([sys.executable, '-m', 'queuetie', '--root', str(self.root),
            'edit', task, '--parent', parent, '--json'], env=env, text=True,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE) for task, parent in [('01.01', '01.02'), ('01.02', '01.01')]]
        try:
            results = [(child, *child.communicate(timeout=30)) for child in children]
            self.assertEqual(sorted(c.returncode for c, _, _ in results), [0, 2])
            rejected = next(json.loads(err) for c, out, err in results if c.returncode)
            self.assertEqual(rejected['error']['details']['relationship'], 'parent')
        finally:
            for child in children:
                if child.poll() is None:
                    child.kill()
                child.communicate()
        tracker = Tracker(self.root)
        self.assertEqual(sum(p is not None for p in tracker.parents.values()), 1)
        self.cli('check', '--generated')

    def test_shell_parent_completion_excludes_self_descendants_and_batch_targets(self):
        self.basic()
        edit_task(self.root, '01.02', changes={'parent': '01.01'})
        edit_task(self.root, '01.03', changes={'parent': '01.02'})
        def words(*args):
            return suggest(['--root', str(self.root), *args])
        self.assertEqual(words('edit', '01.01', '--parent', ''), ['02.01'])
        self.assertEqual(words('edit', '01.01', '--also', '02.01', '--parent', ''), [])
        self.assertIn('--clear-parent', words('edit', '01.01', '--clear-p'))
        self.assertNotIn('--clear-parent', words('edit', '--sequence', 'name', '--'))

    def test_deep_public_cli_edit_and_generated_view_have_no_depth_cap(self):
        initialize(self.root)
        count = 1301
        (self.root / 'TASKS.md').write_text(catalogue({f'01.{i}': None if i == 0 else f'01.{i-1}' for i in range(count)}))
        self.cli('sync')
        self.assertEqual(self.cli('status', '--tree')['items'][-1]['depth'], count - 1)
        before = self.files()
        self.cli('edit', '01.0', '--parent', f'01.{count-1}', code=2)
        self.assertEqual(before, self.files())
        self.cli('edit', f'01.{count-1}', '--parent', '01.0')
        self.assertEqual(self.cli('status', f'01.{count-1}')['depth'], 1)
        self.cli('check', '--generated', '--strict-evidence')

    def test_roadmap_views_show_canonical_parent_links_without_membership_inheritance(self):
        self.views()
        self.add('01.01')
        self.add('01.02', parent='01.01')
        self.add('90.01', parent='01.02')
        done_task(self.root, '01.01', message='Only parent complete.')
        pending = (self.root / 'TODO.md').read_text()
        deferred = (self.root / 'DEFERRED.md').read_text()
        self.assertIn('Organizational parent: [01.01](TASKS.md#todo-01-01)', pending)
        self.assertIn('Organizational parent: [01.02](TASKS.md#todo-01-02)', deferred)
        self.assertNotIn('**90.01', pending)
        self.assertNotIn('**01.02', (self.root / 'DONE.md').read_text())
        self.checked()

    def test_shared_source_cli_acceptance(self):
        from hierarchy_scenario import run_scenario
        env = dict(os.environ, PYTHONPATH=str(ROOT / 'src'))
        result = run_scenario([sys.executable, '-m', 'queuetie'], self.root / 'scenario', env=env)
        self.assertTrue(result['passed'])

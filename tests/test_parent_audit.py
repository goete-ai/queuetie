"""Parent-edge audit: retained defect reproductions and operation-count guards.

The model has no depth limit. Presentation and edit construction must not expand
quadratically, and an editor must not silently follow a retargeted parent alias.
"""
from __future__ import annotations
from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
import random
import shlex
import shutil
import subprocess
import sys
from unittest import mock

import queuetie
from queuetie.authoring import prepare_editor
from queuetie.cli import _human_status
from queuetie.errors import TaskError
from queuetie.operations import (initialize, add_task, edit_task, done_task,
                                change_state, _edited_catalogue)
from queuetie.removal import remove_tasks
from queuetie.tracker import Tracker, empty_state
from test_hierarchy import catalogue
from test_native_workflow import NativeCase

ROOT = Path(__file__).resolve().parents[1]
SOURCE = Path(queuetie.__file__).resolve().parents[1]


class MeteredText(str):
    """Count copied characters, not noisy wall time, in catalogue assembly."""
    copied = 0

    def __getitem__(self, key):
        result = super().__getitem__(key)
        if isinstance(key, slice):
            type(self).copied += len(result)
            return type(self)(result)
        return result

    def __add__(self, other):
        result = super().__add__(other)
        type(self).copied += len(result)
        return type(self)(result)

    def __radd__(self, other):
        result = str(other) + str(self)
        type(self).copied += len(result)
        return type(self)(result)


class ParentAuditTests(NativeCase):
    def basic(self):
        initialize(self.root)
        for ident in ('01.01', '01.02', '01.03', '01.04'):
            self.add(ident)
        edit_task(self.root, '01.01', changes={'aliases': ['bucket']})

    def draft(self, operation='edit', ident='01.03', parent='bucket'):
        case = self.root / 'editor-case.json'
        case.write_text(json.dumps({'text': 'Reviewed description café.'}))
        env = {'VISUAL': '', 'EDITOR': shlex.join([sys.executable,
               str(ROOT / 'tests/fake_editor.py'), str(case)])}
        with mock.patch.dict(os.environ, env):
            draft = prepare_editor(self.root, operation, ident, parent=parent)
        self.addCleanup(shutil.rmtree, draft.path.parent, True)
        return draft

    def retarget_alias(self):
        edit_task(self.root, '01.01', changes={'aliases': []})
        edit_task(self.root, '01.02', changes={'aliases': ['bucket']})

    def test_editor_parent_alias_retarget_rejects_edit_without_writes(self):
        self.basic()
        draft = self.draft()
        self.retarget_alias()
        before = self.files()
        with self.assertRaises(TaskError) as caught:
            edit_task(self.root, '01.03', changes={'parent': 'bucket', 'description': draft.text},
                      expected_revision=draft.revision)
        self.assertEqual(caught.exception.code, 'conflict')
        self.assertEqual(caught.exception.details['relationship'], 'parent')
        self.assertEqual(before, self.files())

    def test_editor_parent_alias_retarget_rejects_explicit_add(self):
        self.basic()
        draft = self.draft('add', '01.05')
        self.retarget_alias()
        before = self.files()
        with self.assertRaises(TaskError) as caught:
            add_task(self.root, '01.05', title='New', parent='bucket',
                     description=draft.text, expected_revision=draft.revision)
        self.assertEqual(caught.exception.code, 'conflict')
        self.assertEqual(before, self.files())

    def test_editor_parent_alias_retarget_rejects_automatic_add(self):
        self.basic()
        draft = self.draft('add', None)
        self.retarget_alias()
        before = self.files()
        with self.assertRaises(TaskError) as caught:
            add_task(self.root, title='New', parent='bucket',
                     description=draft.text, expected_revision=draft.revision)
        self.assertEqual(caught.exception.code, 'conflict')
        self.assertEqual(before, self.files())
        self.assertEqual(add_task(self.root, title='Later', parent='bucket').added_task, '01.02.01')

    def test_editor_removed_parent_is_an_explicit_conflict(self):
        self.basic()
        draft = self.draft(parent='01.01')
        remove_tasks(self.root, ['01.01'])
        before = self.files()
        with self.assertRaises(TaskError) as caught:
            edit_task(self.root, '01.03', changes={'parent': '01.01', 'description': draft.text},
                      expected_revision=draft.revision)
        self.assertEqual(caught.exception.code, 'conflict')
        self.assertEqual(before, self.files())

    def test_editor_disappearing_parent_alias_is_an_explicit_conflict(self):
        self.basic()
        draft = self.draft()
        edit_task(self.root, '01.01', changes={'aliases': []})
        before = self.files()
        with self.assertRaises(TaskError) as caught:
            edit_task(self.root, '01.03', changes={'parent': 'bucket', 'description': draft.text},
                      expected_revision=draft.revision)
        self.assertEqual(caught.exception.code, 'conflict')
        self.assertEqual(before, self.files())

    def test_editor_parent_description_change_does_not_overinvalidate(self):
        self.basic()
        draft = self.draft()
        edit_task(self.root, '01.01', changes={'description': 'Unrelated parent prose.'})
        result = edit_task(self.root, '01.03', changes={'parent': 'bucket', 'description': draft.text},
                           expected_revision=draft.revision)
        self.assertEqual(result.parents['01.03'], '01.01')
        self.assertEqual(result.tasks['01.03'].description, draft.text)
        self.assertEqual(result.tasks['01.01'].description, 'Unrelated parent prose.')

    def test_editor_still_validates_current_forest_for_cycles(self):
        self.basic()
        draft = self.draft()
        edit_task(self.root, '01.01', changes={'parent': '01.03'})
        before = self.files()
        with self.assertRaisesRegex(TaskError, 'parenthood cycle'):
            edit_task(self.root, '01.03', changes={'parent': 'bucket', 'description': draft.text},
                      expected_revision=draft.revision)
        self.assertEqual(before, self.files())

    def test_real_cli_editor_retarget_retains_draft_without_parent_publication(self):
        self.basic()
        original = Tracker(self.root).tasks['01.03'].body
        argv = [sys.executable, '-m', 'queuetie', '--root', str(self.root)]
        case = self.root / 'real-editor.json'
        case.write_text(json.dumps({'text': 'Do not lose this reviewed draft.', 'commands': [
            [*argv, 'edit', '01.01', '--aliases'],
            [*argv, 'edit', '01.02', '--aliases', 'bucket']]}))
        env = dict(os.environ, PYTHONPATH=str(SOURCE), VISUAL='', EDITOR=shlex.join([
            sys.executable, str(ROOT / 'tests/fake_editor.py'), str(case)]))
        state = (self.root / 'task-state.json').read_bytes()
        journal = (self.root / 'DONE.md').read_bytes()
        result = subprocess.run([*argv, '--json', 'edit', '01.03', '--parent', 'bucket', '--editor'],
                                env=env, text=True, capture_output=True, timeout=30)
        if result.returncode:
            details = json.loads(result.stderr)['error']['details']
            self.addCleanup(shutil.rmtree, Path(details['draft_path']).parent, True)
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        error = json.loads(result.stderr)['error']
        self.assertEqual(error['code'], 'conflict')
        self.assertEqual(error['details']['relationship'], 'parent')
        self.assertEqual(Path(error['details']['draft_path']).read_text(), 'Do not lose this reviewed draft.')
        self.assertEqual(Tracker(self.root).tasks['01.03'].body, original)
        self.assertEqual((self.root / 'task-state.json').read_bytes(), state)
        self.assertEqual((self.root / 'DONE.md').read_bytes(), journal)
        self.checked()

    def test_parent_only_completed_edit_does_not_rescan_completion_dependencies(self):
        self.basic()
        done_task(self.root, '01.03', message='Independent complete work.')
        before = self.files()
        with mock.patch('queuetie.impact.effective_dependencies',
                        side_effect=AssertionError('organization must not rescan completion edges')):
            updated = edit_task(self.root, '01.03', changes={'parent': 'bucket'})
        self.assertEqual(updated.parents['01.03'], '01.01')
        for name in ('task-state.json', 'DONE.md'):
            self.assertEqual(before[name], self.files()[name])

    def test_mixed_parent_and_dependency_edit_cannot_invalidate_completion(self):
        self.basic()
        done_task(self.root, '01.03', message='Independent completion.')
        before = self.files()
        with self.assertRaises(TaskError) as caught:
            edit_task(self.root, '01.03', changes={'parent': '01.01', 'requires': ['01.04']})
        self.assertEqual(caught.exception.code, 'unmet_prerequisites')
        self.assertEqual(before, self.files())

    def test_mixed_parent_unit_edit_checks_unnamed_completed_peer(self):
        self.basic()
        edit_task(self.root, '01.03', changes={'unit': 'pair'})
        done_task(self.root, '01.03', message='Independent completion.')
        before = self.files()
        with self.assertRaises(TaskError) as caught:
            edit_task(self.root, '01.02', changes={'parent': '01.01', 'unit': 'pair', 'requires': ['01.04']})
        self.assertEqual(caught.exception.code, 'unmet_prerequisites')
        self.assertEqual(before, self.files())

    def test_batch_replacement_copies_catalogue_only_linearly(self):
        parents = {f'01.{i}': None for i in range(500)}
        tracker = Tracker(self.root, catalogue_text=catalogue(parents), state=empty_state(), _head=None)
        tracker.catalogue_text = MeteredText(tracker.catalogue_text)
        MeteredText.copied = 0
        result = _edited_catalogue(tracker, list(parents)[1:], {'parent': '01.0', 'title': 'Edited 雪'})
        copied = MeteredText.copied
        self.assertLess(copied, 3 * (len(tracker.catalogue_text) + len(result)))
        proposed = Tracker(self.root, catalogue_text=result, state=empty_state(), _head=None)
        self.assertEqual(proposed.children['01.0'], list(parents)[1:])

    def test_batch_splice_preserves_crlf_unicode_and_untouched_spans(self):
        self.basic()
        text = (self.root / 'TASKS.md').read_text().replace('\n', '\r\n')
        (self.root / 'TASKS.md').write_bytes(text.encode())
        change_state(self.root, 'sync')
        tracker = Tracker(self.root)
        changes = {'parent': '01.01', 'title': 'Edited café 雪', 'description': 'First.\n\nSecond.\n'}
        actual = _edited_catalogue(tracker, ['01.04', '01.02'], changes)
        expected = tracker
        for ident in ('01.02', '01.04'):
            result = _edited_catalogue(expected, [ident], changes)
            expected = Tracker(self.root, catalogue_text=result, state=empty_state(), _head=None)
        self.assertEqual(actual, expected.catalogue_text)
        self.assertNotIn('\n', actual.replace('\r\n', ''))
        self.assertEqual(expected.tasks['01.03'].body, tracker.tasks['01.03'].body)
        self.assertEqual(expected.tasks['01.01'].body, tracker.tasks['01.01'].body)

    def test_empty_batch_replacement_returns_original_text(self):
        self.basic()
        tracker = Tracker(self.root)
        self.assertIs(_edited_catalogue(tracker, ['01.03'], {'parent': None}), tracker.catalogue_text)

    def deep(self, count=2501):
        return Tracker(self.root, catalogue_text=catalogue({f'01.{i}': f'01.{i-1}' if i else None
                       for i in range(count)}), state=empty_state(), _head=None)

    def test_deep_generated_hierarchy_has_bounded_indentation_and_all_nodes(self):
        tracker = self.deep()
        text = tracker.markdown()
        self.assertLess(len(text), 2501 * 450)
        section = text.split('## Organizational hierarchy')[1].split('## All remaining')[0]
        self.assertEqual(section.count('- [01.'), 2501)
        self.assertIn('depth 2500; parent 01.2499', section)
        self.assertLessEqual(max(len(line) - len(line.lstrip(' ')) for line in section.splitlines()), 32)

    def test_deep_human_tree_is_compact_without_truncation_or_loss_of_depth(self):
        tracker = self.deep()
        with redirect_stdout(io.StringIO()) as output:
            _human_status(tracker.tree())
        text = output.getvalue()
        self.assertLess(len(text), 2501 * 300)
        self.assertIn('depth 2500; parent 01.2499', text)
        self.assertEqual(text.count(' — Task '), 2501)
        self.assertLessEqual(max(len(line) - len(line.lstrip(' ')) for line in text.splitlines()), 32)
        rows = tracker.tree()['items']
        self.assertEqual(rows[-1]['depth'], 2500)
        self.assertEqual(rows[-1]['parent'], '01.2499')
        self.assertEqual(json.loads(json.dumps(rows)), rows)

    def test_compact_tree_annotations_disambiguate_siblings_and_ancestors(self):
        parents = {f'01.{i}': f'01.{i-1}' if i else None for i in range(22)}
        parents['02.1'] = '01.18'
        parents['02.2'] = '01.17'
        tracker = Tracker(self.root, catalogue_text=catalogue(parents), state=empty_state(), _head=None)
        with redirect_stdout(io.StringIO()) as output:
            _human_status(tracker.tree())
        lines = output.getvalue().splitlines()
        self.assertTrue(any('02.1 —' in line and 'depth 19; parent 01.18' in line for line in lines))
        self.assertTrue(any('02.2 —' in line and 'depth 18; parent 01.17' in line for line in lines))

    def test_indentation_boundary_preserves_shallow_output_and_exact_deep_labels(self):
        tracker = self.deep(18)
        with redirect_stdout(io.StringIO()) as output:
            _human_status(tracker.tree())
        lines = output.getvalue().splitlines()
        shallow = next(line for line in lines if line.lstrip().startswith('01.16 —'))
        deep = next(line for line in lines if line.lstrip().startswith('01.17 —'))
        self.assertTrue(shallow.startswith(' ' * 32 + '01.16'))
        self.assertNotIn('(depth', shallow)
        self.assertTrue(deep.startswith(' ' * 32 + '01.17'))
        self.assertIn('(depth 17; parent 01.16)', deep)

    def test_subtree_compaction_uses_relative_depth_and_real_parent(self):
        tracker = self.deep(70)
        with redirect_stdout(io.StringIO()) as output:
            _human_status(tracker.tree('01.20'))
        text = output.getvalue()
        self.assertIn('\n01.20 —', text)
        self.assertIn('depth 49; parent 01.68', text)
        self.assertNotIn('depth 69;', text)

    def test_remove_parent_edge_preserves_explicit_dependency_on_same_item(self):
        self.basic()
        edit_task(self.root, '01.03', changes={'parent': '01.01', 'requires': ['01.01']})
        before = Tracker(self.root)
        self.cli('edit', '01.03', '--clear-parent')
        after = Tracker(self.root)
        self.assertEqual(after.edges, before.edges)
        self.assertIsNone(after.parents['01.03'])
        self.assertFalse(after.status('01.03')['selectable'])
        done_task(self.root, '01.01', message='Real prerequisite delivered.')
        self.assertTrue(Tracker(self.root).status('01.03')['selectable'])

    def test_detach_ancestor_moves_only_one_edge_and_updates_descendant_depths(self):
        self.basic()
        self.cli('edit', '01.02', '--parent', '01.01')
        self.cli('edit', '01.03', '--parent', '01.02')
        self.cli('edit', '01.04', '--parent', '01.03')
        self.cli('edit', '01.02', '--clear-parent')
        tracker = Tracker(self.root)
        self.assertIsNone(tracker.parents['01.02'])
        self.assertEqual(tracker.parents['01.03'], '01.02')
        self.assertEqual(tracker.parents['01.04'], '01.03')
        self.assertEqual(tracker.depths['01.04'], 2)
        self.checked()

    def test_parent_edge_retry_is_a_byte_and_mtime_noop(self):
        self.basic()
        for parent in ('01.01', None):
            edit_task(self.root, '01.03', changes={'parent': parent})
            before = self.files()
            edit_task(self.root, '01.03', changes={'parent': parent})
            self.assertEqual(before, self.files())

    def test_alias_parent_cycle_reports_canonical_witness_and_publishes_nothing(self):
        self.basic()
        edit_task(self.root, '01.01', changes={'parent': '01.02'})
        edit_task(self.root, '01.02', changes={'parent': '01.03'})
        before = self.files()
        error = self.cli('edit', '01.03', '--parent', 'bucket', code=2)
        cycle = error['details']['cycle']
        self.assertEqual(cycle[0], cycle[-1])
        self.assertEqual(set(cycle), {'01.01', '01.02', '01.03'})
        self.assertEqual(error['details']['relationship'], 'parent')
        self.assertEqual(before, self.files())

    def test_randomized_edge_changes_match_independent_cycle_model(self):
        initialize(self.root)
        ids = [f'01.{i}' for i in range(18)]
        parents = dict.fromkeys(ids)
        text = catalogue(parents)
        # Deliberately put dependencies in a different, fixed DAG. Parenthood
        # may point in the opposite direction; cross-graph cycles do not count.
        tracker = Tracker(self.root, catalogue_text=text, state=empty_state(), _head=None)
        for n, ident in enumerate(ids[:-1]):
            text = _edited_catalogue(tracker, [ident], {'requires': [ids[n+1]]})
            tracker = Tracker(self.root, catalogue_text=text, state=empty_state(), _head=None)
        (self.root / 'TASKS.md').write_text(text)
        change_state(self.root, 'sync')
        edges = Tracker(self.root).edges
        rng = random.Random(20260919)
        rejected = 0
        for _ in range(90):
            ident, parent = rng.choice(ids), rng.choice([None, *ids])
            cursor, cyclic = parent, False
            while cursor is not None:
                if cursor == ident:
                    cyclic = True
                    break
                cursor = parents[cursor]
            before = self.files()
            if cyclic:
                rejected += 1
                for dry_run in (True, False):
                    with self.assertRaisesRegex(TaskError, 'parenthood cycle'):
                        edit_task(self.root, ident, changes={'parent': parent}, dry_run=dry_run)
                    self.assertEqual(before, self.files())
            else:
                edit_task(self.root, ident, changes={'parent': parent}, dry_run=True)
                self.assertEqual(before, self.files())
                parents[ident] = parent
                after = edit_task(self.root, ident, changes={'parent': parent})
                self.assertEqual(after.parents, parents)
                self.assertEqual(after.edges, edges)
        self.assertGreater(rejected, 5)
        self.checked()

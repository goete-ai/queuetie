"""Label sets classify existing work without changing identity or scheduling."""
from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest import mock

from queuetie.catalogue import META, read_tasks
from queuetie.comparison import compare_catalogues
from queuetie.errors import TaskError
from queuetie.labels import normalize_labels
from queuetie.lifecycle import reopen_task, restore_task
from queuetie.operations import add_task, change_state, done_task, edit_task, initialize
from queuetie.removal import remove_tasks
from queuetie.sequence_ops import change_sequence
from queuetie.shell_completion import suggest
from queuetie.storage import atomic_write
from queuetie.tracker import Tracker
from disposition_storage_support import without_scope_history
from queuetie.scope_history import replay, tracker_membership
from test_product import ProductCase, ROOT


class LabelTests(ProductCase):
    def ids(self, **filters):
        return [r['task'] for r in Tracker(self.root).inventory(**filters)['items']]

    def metadata(self, ident, change):
        path = self.root / 'TASKS.md'
        task = Tracker(self.root).tasks[ident]
        value = deepcopy(task.metadata)
        change(value)
        text = path.read_text()
        path.write_text(text[:task.metadata_start] + json.dumps(value, ensure_ascii=False) + text[task.metadata_end:])

    def test_normalization_unicode_casefold_duplicates_and_input_ownership(self):
        values = [' Bug ', 'bug', 'BUG', 'Cafe\u0301', 'CAFÉ', 'Straße', 'STRASSE', '東京', 'दस्तावेज़']
        original = values.copy()
        self.assertEqual(normalize_labels(values), sorted({'bug', 'café', 'strasse', '東京', 'दस्तावेज़'}))
        self.assertEqual(values, original)
        self.assertEqual(normalize_labels(['İ', 'i\u0307']), ['i\u0307'])
        self.assertEqual(normalize_labels(['01', 'api.v2', 'needs_review', 'needs-review']),
                         ['01', 'api.v2', 'needs-review', 'needs_review'])

    def test_canonical_equivalence_is_preserved_before_casefold_expands_marks(self):
        # The Greek ypogegrammeni expands to an iota on casefold. Normalize
        # first so a following accent remains attached to alpha, not the iota.
        self.assertEqual(normalize_labels(['Α\u0345\u0301', 'ᾴ']), ['άι'])

    def test_invalid_types_and_unsafe_tokens_are_not_label_syntax(self):
        for values in ('bug', {'bug'}, {'labels': []}, None, 1, [1], [True], [None], [['bug']],
                       [''], [' '], ['two words'], ['\0'], ['a\nline'], ['../path'], ['a/b'],
                       ['<tag>'], ['a|b'], ['--bad'], ['.hidden'], ['\u0301a'], ['a\u200bb'], ['\ud800']):
            with self.subTest(values=repr(values)), self.assertRaises(TaskError) as caught:
                normalize_labels(values)
            self.assertEqual(caught.exception.code, 'invalid_arguments')

    def test_omitted_labels_and_empty_set_have_no_schema_or_source_migration(self):
        self.setup_tasks()
        before = self.files()
        self.assertEqual(Tracker(self.root).status('01.01')['labels'], [])
        self.assertNotIn('labels', Tracker(self.root).tasks['01.01'].metadata)
        self.assertEqual(before, self.files())
        incoming = self.root / 'incoming.md'
        incoming.write_text((self.root / 'TASKS.md').read_text().replace('"unit": null', '"unit": null, "labels": []'))
        self.assertFalse(any(compare_catalogues(Tracker(self.root), incoming).values()))

    def test_manual_label_sets_normalize_only_in_memory(self):
        self.setup_tasks()
        self.metadata('01.01', lambda m: m.update(labels=['BUG', ' Cafe\u0301 ', 'bug']))
        before = self.files()
        task = Tracker(self.root).tasks['01.01']
        self.assertEqual(task.labels, ['bug', 'café'])
        task.labels.append('caller-edit')
        self.assertEqual(task.labels, ['bug', 'café'])
        self.cli('check', '--generated')
        self.assertEqual(self.ids(labels=['BUG']), ['01.01'])
        self.assertEqual(before, self.files())

    def test_invalid_on_disk_metadata_fails_cleanly_and_retains_bytes(self):
        self.setup_tasks()
        initial = (self.root / 'TASKS.md').read_bytes()
        for value in ('bug', None, [3], ['bad label']):
            with self.subTest(value=value):
                (self.root / 'TASKS.md').write_bytes(initial)
                self.metadata('01.01', lambda m: m.update(labels=value))
                before = self.files()
                out = self.cli('status', '--all', '--json', expected=2)
                self.assertEqual(json.loads(out.stderr)['error']['code'], 'invalid_data')
                self.assertEqual(before, self.files())
        (self.root / 'TASKS.md').write_bytes(initial)
        self.metadata('01.01', lambda m: m.update(assignee='nobody'))
        self.cli('check', expected=2)

    def test_add_labels_with_automatic_child_and_sequence_ids_without_inheritance(self):
        initialize(self.root)
        change_sequence(self.root, 'add', 'work', title='Ordered')
        parent = add_task(self.root, title='Parent', group='04', labels=['Parent'], in_sequence='work').added_task
        child = add_task(self.root, title='Child', parent=parent, labels=['Child'], in_sequence='work').added_task
        unlabelled = add_task(self.root, title='Plain', parent=parent).added_task
        tracker = Tracker(self.root)
        self.assertEqual(tracker.status(parent)['labels'], ['parent'])
        self.assertEqual(tracker.status(child)['labels'], ['child'])
        self.assertEqual(tracker.status(unlabelled)['labels'], [])
        self.assertEqual(tracker.sequence_status('work')['items'], [parent, child])
        self.assertEqual(tracker.status(child)['blockers'][0]['task'], parent)

    def test_public_add_json_and_human_inspection_show_normalized_labels(self):
        self.cli('init')
        result = self.cli('add', '--title', 'First', '--labels', 'Bug', 'CAFÉ', 'bug', '--json')
        row = json.loads(result.stdout)['data']
        self.assertEqual(row['labels'], ['bug', 'café'])
        self.assertIn('Labels: bug, café', self.cli('status', row['task']).stdout)
        self.assertIn('labels bug, café', self.cli('status', '--label', 'BUG').stdout)
        context = json.loads(self.cli('status', row['task'], '--context', '--json').stdout)['data']
        definition = context['members'][0]['definition']
        # The native metadata writer uses ASCII JSON for every field. This is
        # encoding only: normalized Unicode labels and human output stay intact.
        self.assertIn(r'"labels": ["bug", "caf\u00e9"]', definition)
        raw_metadata = META.search(definition).group(1)
        self.assertTrue(raw_metadata.isascii())
        self.assertEqual(json.loads(raw_metadata)['labels'], ['bug', 'café'])
        self.assertEqual(definition, Tracker(self.root).tasks[row['task']].body)

    def test_replace_omit_and_clear_preserve_unaddressed_crlf_definitions_and_history(self):
        self.setup_tasks()
        path = self.root / 'TASKS.md'
        path.write_bytes(path.read_bytes().replace(b'\n', b'\r\n'))
        original = self.files()
        second = Tracker(self.root).tasks['01.02'].body
        edit_task(self.root, '01.01', changes={'labels': ['Bug', 'docs']})
        self.cli('edit', '01.01', '--priority', '2')
        self.assertEqual(Tracker(self.root).tasks['01.01'].labels, ['bug', 'docs'])
        self.cli('edit', '01.01', '--labels', 'review')
        self.assertEqual(Tracker(self.root).tasks['01.01'].labels, ['review'])
        self.cli('edit', '01.01', '--labels')
        tracker = Tracker(self.root)
        self.assertNotIn('labels', tracker.tasks['01.01'].metadata)
        self.assertEqual(tracker.tasks['01.02'].body, second)
        self.assertNotIn(b'\n', path.read_bytes().replace(b'\r\n', b''))
        self.assertEqual(self.files()['DONE.md'], original['DONE.md'])
        # Label changes are recorded only by scope history (38.02).
        self.assertEqual(without_scope_history(self.files()['task-state.json'][0]),
                         without_scope_history(original['task-state.json'][0]))

    def test_equivalent_label_edit_is_an_exact_byte_and_mtime_noop(self):
        self.setup_tasks()
        edit_task(self.root, '01.01', changes={'labels': ['bug', 'café']})
        before = self.files()
        self.cli('edit', '01.01', '--labels', 'CAFÉ', 'bug', 'Bug')
        self.assertEqual(before, self.files())

    def test_explicit_batch_replaces_sets_and_rejects_whole_invalid_request(self):
        self.setup_tasks()
        self.cli('edit', '01.01', '--also', '01.02', '--labels', 'review', 'BUG')
        self.assertEqual(self.ids(labels=['bug']), ['01.01', '01.02'])
        before = self.files()
        self.cli('edit', '01.01', '--also', '99.99', '--labels', 'new', expected=2)
        self.cli('edit', '01.01', '--also', '01.02', '--labels', 'bad label', expected=2)
        self.assertEqual(before, self.files())
        self.cli('edit', '01.01', '--also', '01.02', '--labels')
        self.assertEqual(self.ids(labels=['bug']), [])

    def test_label_preview_describes_sets_but_not_scheduling_or_file_side_effects(self):
        self.setup_tasks()
        (self.root / '.task-state.lock').unlink()
        before = self.files()
        result = edit_task(self.root, '01.01', changes={'labels': ['BUG']}, dry_run=True).preview
        self.assertEqual(result['fields']['01.01']['labels'], {'before': [], 'after': ['bug']})
        self.assertEqual(result['dependencies'], {'added': [], 'removed': []})
        self.assertEqual(result['eligibility_changes'], [])
        self.assertEqual([r['path'] for r in result['files'] if r['changed']], ['TASKS.md'])
        self.assertEqual(before, self.files())
        self.assertFalse((self.root / '.task-state.lock').exists())
        created = add_task(self.root, title='Candidate', labels=['bug'], dry_run=True)
        self.assertEqual(created.tasks[created.added_task].labels, ['bug'])
        self.assertEqual(before, self.files())

    def test_label_filters_are_exact_union_with_other_categories_intersected(self):
        self.setup_tasks()
        add_task(self.root, '02.01', title='Third', description='First other group', labels=['bug'], priority=3)
        edit_task(self.root, '01.01', changes={'labels': ['bug'], 'priority': 2})
        edit_task(self.root, '01.02', changes={'labels': ['documentation'], 'priority': 7})
        done_task(self.root, '01.02', message='Verified.')
        rows = json.loads(self.cli('status', '--label', 'Bug', '--label', 'Documentation', '--group', '01',
                                   '--state', 'pending', '--search', 'First', '--max-priority', '3', '--json').stdout)['data']
        self.assertEqual([r['task'] for r in rows['items']], ['01.01'])
        self.assertEqual(rows['filters']['labels'], ['bug', 'documentation'])
        self.assertEqual(rows['total'], 3)
        self.assertEqual(self.ids(labels=['bug', 'documentation']), ['01.01', '01.02', '02.01'])
        self.assertEqual(self.ids(labels=['bu']), [])

    def test_label_inventory_pagination_and_unknown_label_empty_result(self):
        self.setup_tasks()
        edit_task(self.root, '01.01', also=['01.02'], changes={'labels': ['review']})
        row = Tracker(self.root).inventory(labels=['REVIEW'], limit=1)
        self.assertEqual((row['total'], row['matched'], row['displayed'], row['next_offset']), (2, 2, 1, 1))
        self.assertEqual(self.ids(labels=['review'], offset=1), ['01.02'])
        row = json.loads(self.cli('status', '--label', 'not-created-yet', '--json').stdout)['data']
        self.assertEqual((row['matched'], row['displayed']), (0, 0))

    def test_inventory_labels_are_detached_and_reads_never_create_a_lock(self):
        self.setup_tasks()
        edit_task(self.root, '01.01', changes={'labels': ['review']})
        (self.root / '.task-state.lock').unlink()
        before = self.files()
        tracker = Tracker(self.root)
        row = tracker.inventory(labels=['review'])['items'][0]
        row['labels'].append('caller-owned')
        row['metadata']['labels'].append('caller-owned')
        self.assertEqual(tracker.status('01.01')['labels'], ['review'])
        self.cli('status', '--label', 'review', '--json')
        self.assertEqual(before, self.files())
        self.assertFalse((self.root / '.task-state.lock').exists())

    def test_remove_restore_preserve_labels_in_archived_definition_and_inventory(self):
        self.setup_tasks()
        edit_task(self.root, '01.01', changes={'labels': ['BUG', '東京']})
        done_task(self.root, '01.01', message='Verified.')
        journal = (self.root / 'DONE.md').read_bytes()
        remove_tasks(self.root, ['01.01'], allow_done=True)
        removed = Tracker(self.root).status('01.01')
        self.assertEqual(removed['labels'], ['bug', '東京'])
        self.assertEqual(self.ids(labels=['BUG'], states=['removed']), ['01.01'])
        self.assertEqual(removed['state'], 'removed')
        self.assertTrue(removed['complete'])
        self.assertIn('Labels: bug, 東京', self.cli('status', '01.01').stdout)
        restore_task(self.root, '01.01')
        self.assertEqual(Tracker(self.root).status('01.01')['labels'], ['bug', '東京'])
        self.assertEqual((self.root / 'DONE.md').read_bytes(), journal)
        self.cli('check', '--generated', '--strict-evidence')

    def test_completed_label_edits_and_reopening_never_manufacture_evidence(self):
        self.setup_tasks()
        done_task(self.root, '01.01', message='Verified actual work.')
        journal = (self.root / 'DONE.md').read_bytes()
        edit_task(self.root, '01.01', changes={'labels': ['complete', 'verified']})
        reopen_task(self.root, '01.01', reason='Investigate again')
        self.assertEqual(Tracker(self.root).status('01.01')['labels'], ['complete', 'verified'])
        self.assertFalse(Tracker(self.root).tasks['01.01'].done)
        self.assertEqual((self.root / 'DONE.md').read_bytes(), journal)
        self.cli('check', '--generated', '--strict-evidence')

    def test_labels_do_not_change_selection_deferrals_edges_or_forecast(self):
        self.setup_tasks()
        edit_task(self.root, '01.02', changes={'requires': ['01.01']})
        change_state(self.root, 'select', ident='01.01')
        change_state(self.root, 'defer', ident='01.02', reason='Wait for review')
        tracker = Tracker(self.root)
        before = self.files()
        edit_task(self.root, '01.01', also=['01.02'], changes={'labels': ['urgent', 'ready']})
        updated = Tracker(self.root)
        self.assertEqual(tracker.plan(), updated.plan())
        self.assertEqual(tracker.edges, updated.edges)
        self.assertEqual(tracker.markdown(), updated.markdown())
        self.assertEqual(without_scope_history(tracker.state), without_scope_history(updated.state))
        for name in ('TODO.md', 'DONE.md'):
            self.assertEqual(before[name], self.files()[name])
        self.assertFalse(updated.status('01.02')['selectable'])

    def test_label_only_comparison_and_semantic_set_equivalence(self):
        self.setup_tasks()
        original = (self.root / 'TASKS.md').read_text()
        edit_task(self.root, '01.01', changes={'labels': ['bug', 'café']})
        other = self.root / 'other.md'
        other.write_text(original)
        result = json.loads(self.cli('compare', str(other), '--json', expected=1).stdout)['data']
        self.assertEqual(result['metadata_changes'], [{'task': '01.01', 'fields': {
            'labels': {'local': ['bug', 'café'], 'incoming': []}}}])
        self.assertEqual(result['definition_changes'], [])
        other.write_text((self.root / 'TASKS.md').read_text().replace('["bug", "café"]', '["CAFÉ", "BUG", "bug"]'))
        self.cli('compare', str(other))

    def test_labels_cannot_bypass_completed_gate_dependency_validation(self):
        self.setup_tasks()
        add_task(self.root, 'G01.1', title='Gate')
        edit_task(self.root, 'G01.1', changes={'labels': ['ready']})
        self.cli('done', 'G01.1', '--no-message', expected=2)
        self.assertFalse(Tracker(self.root).tasks['G01.1'].done)
        self.assertEqual(Tracker(self.root).status('G01.1')['labels'], ['ready'])

    def test_invalid_filter_and_sequence_mixing_reject_before_access(self):
        missing = self.root / 'missing'
        for args in [('add', '--sequence', 'seq', '--title', 'S', '--labels', 'x'),
                     ('edit', '--sequence', 'seq', '--labels'),
                     ('status', '--sequence', '--label', 'x'),
                     ('status', '01.01', '--label', 'x'),
                     ('status', '--context', '--label', 'x'),
                     ('done', '01.01', '--no-message', '--labels', 'x')]:
            with self.subTest(args=args):
                result = self.cli('--root', str(missing), *args, '--json', expected=2)
                self.assertEqual(json.loads(result.stderr)['error']['code'], 'invalid_arguments')
                self.assertFalse(missing.exists())
        self.setup_tasks()
        before = self.files()
        result = self.cli('status', '--label', 'bad label', '--json', expected=2)
        self.assertEqual(json.loads(result.stderr)['error']['code'], 'invalid_arguments')
        self.assertEqual(before, self.files())

    def test_concurrent_label_and_title_updates_preserve_both_fields(self):
        self.setup_tasks()
        env = dict(os.environ, PYTHONPATH=str(ROOT / 'src'))
        commands = [('edit', '01.01', '--labels', 'review'), ('edit', '01.01', '--title', 'New title')]
        children = [subprocess.Popen([sys.executable, '-m', 'queuetie', '--root', str(self.root), *c],
                      env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for c in commands]
        try:
            for child in children:
                out, err = child.communicate(timeout=30)
                self.assertEqual(child.returncode, 0, out + err)
        finally:
            for child in children:
                if child.poll() is None:
                    child.kill()
                child.communicate()
        item = Tracker(self.root).tasks['01.01']
        self.assertEqual(item.title, 'New title')
        self.assertEqual(item.labels, ['review'])
        self.cli('check', '--generated')

    def test_interrupted_edits_keep_whole_label_set_and_sync_repairs_only_todo(self):
        for boundary in ('TASKS.md', 'TODO.md'):
            for after in (False, True):
                with self.subTest(boundary=boundary, after=after), tempfile.TemporaryDirectory() as d:
                    root = Path(d)
                    initialize(root)
                    add_task(root, '01.01', title='Original')
                    add_task(root, '01.02', title='Other')
                    journal, state = [(root / n).read_bytes() for n in ('DONE.md', 'task-state.json')]
                    def write(path, text):
                        if path.name == boundary and not after:
                            raise OSError('before publication')
                        atomic_write(path, text)
                        if path.name == boundary and after:
                            raise OSError('after publication')
                    with mock.patch('queuetie.operations.atomic_write', side_effect=write):
                        with self.assertRaises(OSError):
                            edit_task(root, '01.01', also=['01.02'], changes={'labels': ['review'], 'title': 'Shared'})
                    applied = boundary != 'TASKS.md' or after
                    for task in Tracker(root).tasks.values():
                        self.assertEqual(task.labels, ['review'] if applied else [])
                    change_state(root, 'sync')
                    self.assertEqual(Tracker(root).markdown(), (root / 'TODO.md').read_text())
                    self.assertEqual((root / 'DONE.md').read_bytes(), journal)
                    # Only scope history changes, and it matches the published labels (38.02).
                    self.assertEqual(without_scope_history((root / 'task-state.json').read_bytes()),
                                     without_scope_history(state))
                    tracker = Tracker(root)
                    self.assertEqual(replay(tracker.state['scope_history']), tracker_membership(tracker))

    def test_external_change_during_preparation_is_not_overwritten(self):
        self.setup_tasks()
        from queuetie.operations import _updated
        def concurrent(tracker, **kwargs):
            result = _updated(tracker, **kwargs)
            path = self.root / 'TASKS.md'
            path.write_text(path.read_text().replace('First', 'Independent', 1))
            return result
        with mock.patch('queuetie.operations._updated', side_effect=concurrent):
            with self.assertRaises(TaskError) as caught:
                edit_task(self.root, '01.01', changes={'labels': ['review']})
        self.assertEqual(caught.exception.code, 'conflict')
        self.assertEqual(Tracker(self.root).tasks['01.01'].labels, [])
        self.assertEqual(Tracker(self.root).tasks['01.01'].title, 'Independent')

    def test_shell_completion_offers_live_and_archived_labels_without_mutation(self):
        self.setup_tasks()
        edit_task(self.root, '01.01', changes={'labels': ['bug', 'café']})
        edit_task(self.root, '01.02', changes={'labels': ['review']})
        remove_tasks(self.root, ['01.02'])
        before = self.files()
        prefix = ['--root', str(self.root)]
        self.assertEqual(suggest([*prefix, 'status', '--label', '']), ['bug', 'café', 'review'])
        self.assertEqual(suggest([*prefix, 'edit', '01.01', '--labels', 'b']), ['bug'])
        self.assertEqual(suggest([*prefix, 'edit', '01.01', '--labels', 'bug', '']), ['café', 'review'])
        self.assertEqual(suggest([*prefix, 'status', '--label=r']), ['--label=review'])
        self.assertNotIn('--labels', suggest([*prefix, 'add', '--sequence', 'new', '--']))
        self.assertNotIn('--label', suggest([*prefix, 'status', '--sequence', '--']))
        self.assertEqual(before, self.files())

    def test_labelled_archive_corruption_is_detected_without_history_rewrite(self):
        self.setup_tasks()
        edit_task(self.root, '01.01', changes={'labels': ['bug']})
        remove_tasks(self.root, ['01.01'])
        path = self.root / 'task-state.json'
        state = json.loads(path.read_text())
        state['removed']['01.01']['block'] = state['removed']['01.01']['block'].replace('["bug"]', '[123]')
        path.write_text(json.dumps(state))
        before = self.files()
        self.cli('status', '--label', 'bug', '--json', expected=2)
        self.assertEqual(before, self.files())

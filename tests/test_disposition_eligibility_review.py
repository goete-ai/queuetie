"""24.04 shell recommendations obey commitment while catalogue lookup stays broad."""
from __future__ import annotations

from queuetie.disposition_operations import transition_tasks
from queuetie.operations import add_task, initialize
from queuetie.sequence_ops import change_sequence
from queuetie.shell_completion import suggest
from disposition_storage_support import forbid_providers, managed
from test_product import ProductCase


class DispositionShellSuggestionTests(ProductCase):
    def setUp(self):
        super().setUp()
        initialize(self.root, optional_groups=['90'])
        for group in ('01', '90'):
            for suffix in ('01', '02', '03'):
                ident = group + '.' + suffix
                add_task(self.root, ident, title=ident)
            transition_tasks(self.root, [group + '.01'], 'unplanned', reason='Needs a planning decision')
            transition_tasks(self.root, [group + '.02'], 'rejected', reason='Decision against implementation')

    def words(self, *args):
        before = managed(self.root)
        with forbid_providers():
            result = suggest(['--root', str(self.root), *args])
        self.assertEqual(managed(self.root), before)
        return result

    def test_execution_suggestions_exclude_offplan_even_with_optional_inclusion(self):
        for command in ('select', 'done', 'defer'):
            with self.subTest(command=command):
                self.assertEqual(self.words(command, ''), ['01.03'])
                self.assertEqual(self.words(command, '--include-optional', ''), ['01.03', '90.03'])

    def test_sequence_membership_suggestions_exclude_offplan_items(self):
        change_sequence(self.root, 'add', 'delivery', title='Empty delivery', items=[])
        self.assertEqual(self.words('edit', '--sequence', 'delivery', '--items', ''), ['01.03', '90.03'])
        self.assertEqual(self.words('add', '--sequence', 'fresh', '--items', ''), ['01.03', '90.03'])

    def test_status_edit_and_organizational_parent_lookup_keep_offplan_discoverable(self):
        all_ids = ['01.01', '01.02', '01.03', '90.01', '90.02', '90.03']
        self.assertEqual(self.words('status', ''), all_ids)
        self.assertEqual(self.words('edit', ''), all_ids)
        self.assertEqual(self.words('add', '--parent', ''), all_ids)

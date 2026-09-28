"""Strict request-shape and all-or-nothing invalid batch cases."""
from copy import deepcopy
from unittest import mock

from queuetie.errors import TaskError
from queuetie.operations import add_task
from queuetie.removal import remove_tasks
from queuetie.sequence_ops import change_sequence
from queuetie.sequence_transfer_operations import transfer_tasks
from test_product import ProductCase
from sequence_transfer_support import create, move, managed

# Literal independently specified failures: no computed production oracle.
CASES = [
    ('empty_targets', {'targets': []}, 'invalid_request', 'invalid_arguments'),
    ('string_targets', {'targets': '01.02'}, 'invalid_request', 'invalid_arguments'),
    ('unordered_targets', {'targets': {'01.02'}}, 'invalid_request', 'invalid_arguments'),
    ('bad_target_type', {'targets': [True]}, 'invalid_request', 'invalid_arguments'),
    ('duplicate_target', {'targets': ['01.02', '01.02']}, 'duplicate_target', 'invalid_arguments'),
    ('duplicate_alias', {'targets': ['01.02', 'alias-01.02']}, 'duplicate_target', 'invalid_arguments'),
    ('unknown_batch_member', {'targets': ['01.02', '99.99']}, 'unknown_identity', 'unknown_identity'),
    ('unknown_alias', {'targets': ['missing-alias']}, 'unknown_identity', 'unknown_identity'),
    ('null_source', {'source': None}, 'invalid_source', 'invalid_arguments'),
    ('empty_source', {'source': {}}, 'invalid_source', 'invalid_arguments'),
    ('extra_source', {'source': {'01.02': None, '01.04': None}}, 'invalid_source', 'invalid_arguments'),
    ('duplicate_source_alias', {'source': {'01.02': None, 'alias-01.02': None}}, 'invalid_source', 'invalid_arguments'),
    ('unknown_source_sequence', {'source': {'01.02': {'sequence': 'absent', 'position': 1}}}, 'unknown_identity', 'unknown_identity'),
    ('missing_source_position', {'source': {'01.02': {'sequence': 'alpha'}}}, 'invalid_source', 'invalid_arguments'),
    ('boolean_source_position', {'source': {'01.02': {'sequence': 'alpha', 'position': True}}}, 'invalid_source', 'invalid_arguments'),
    ('negative_source_position', {'source': {'01.02': {'sequence': 'alpha', 'position': -1}}}, 'invalid_source', 'invalid_arguments'),
    ('extra_source_field', {'source': {'01.02': {'sequence': 'alpha', 'position': 1, 'extra': 0}}}, 'invalid_source', 'invalid_arguments'),
    ('stale_source_position', {'source': {'01.02': {'sequence': 'alpha', 'position': 0}}}, 'stale_source', 'conflict'),
    ('stale_source_sequence', {'source': {'01.02': {'sequence': 'beta', 'position': 0}}}, 'stale_source', 'conflict'),
    ('stale_unsequenced_source', {'source': {'01.02': None}}, 'stale_source', 'conflict'),
    ('unknown_destination', {'destination': 'absent'}, 'unknown_identity', 'unknown_identity'),
    ('blank_destination', {'destination': ''}, 'invalid_destination', 'invalid_arguments'),
    ('bad_destination_type', {'destination': []}, 'invalid_destination', 'invalid_arguments'),
    ('detach_with_position', {'destination': None, 'position': 0}, 'invalid_position', 'invalid_arguments'),
    ('null_insert_position', {'position': None}, 'invalid_position', 'invalid_arguments'),
    ('boolean_position', {'position': False}, 'invalid_position', 'invalid_arguments'),
    ('negative_position', {'position': -1}, 'invalid_position', 'invalid_arguments'),
    ('fractional_position', {'position': 0.5}, 'invalid_position', 'invalid_arguments'),
    ('out_of_range_position', {'position': 2}, 'invalid_position', 'invalid_arguments'),
    ('blank_optional_reason', {'reason': ' \r\n '}, 'invalid_reason', 'invalid_arguments'),
    ('nul_reason', {'reason': 'not\0text'}, 'invalid_reason', 'invalid_arguments'),
    ('surrogate_reason', {'reason': '\ud800'}, 'invalid_reason', 'invalid_arguments'),
    ('nontext_reason', {'reason': 1}, 'invalid_reason', 'invalid_arguments'),
    ('unknown_action', {'actions': {'force': []}}, 'invalid_actions', 'invalid_arguments'),
    ('action_not_array', {'actions': {'reopen': '01.02'}}, 'invalid_actions', 'invalid_arguments'),
    ('action_not_object', {'actions': []}, 'invalid_actions', 'invalid_arguments'),
    ('duplicate_action_alias', {'actions': {'clear_selection': ['01.02', 'alias-01.02']}}, 'duplicate_action', 'invalid_arguments'),
    ('empty_planning', {'planning': {}}, 'invalid_request', 'invalid_arguments'),
    ('empty_key', {'request_id': ''}, 'invalid_request_id', 'invalid_arguments'),
    ('unicode_key', {'request_id': 'café'}, 'invalid_request_id', 'invalid_arguments'),
    ('nonboolean_optional', {'include_optional': 1}, 'invalid_request', 'invalid_arguments'),
    ('bad_revision', {'expected_revision': 'not-a-token'}, 'invalid_request', 'invalid_arguments'),
    ('extra_request_field', {'extra': 1}, 'invalid_request', 'invalid_arguments'),
]


class SequenceTransferInputTests(ProductCase):
    def setUp(self):
        super().setUp()
        create(self.root)

    def test_missing_required_fields_are_not_inferred(self):
        for field, reason in (('targets', 'invalid_request'), ('source', 'invalid_source'),
                              ('destination', 'invalid_destination'), ('position', 'invalid_position')):
            request = move(); del request[field]
            self.refuse(request, reason, 'invalid_arguments')

    def refuse(self, request, reason, code):
        before = managed(self.root)
        original = deepcopy(request)
        with mock.patch('queuetie.operations.atomic_write', side_effect=AssertionError('invalid request wrote bytes')):
            for dry_run in (False, True):
                with self.assertRaises(TaskError) as caught:
                    transfer_tasks(self.root, request, dry_run=dry_run)
                self.assertEqual((caught.exception.details.get('reason'), caught.exception.code), (reason, code))
                self.assertEqual(managed(self.root), before)
                self.assertEqual(request, original)

    def test_retired_target_refused_without_restoration(self):
        remove_tasks(self.root, ['01.04'])
        self.refuse(move(targets=['alias-01.04'], source={'01.04': None}), 'retired_target', 'conflict')

    def test_gate_target_refused_even_for_same_position_noop(self):
        add_task(self.root, 'G01.1', title='Acceptance gate')
        self.refuse(move(targets=['G01.1'], source={'G01.1': None}, destination=None, position=None), 'gate_target', 'conflict')

    def test_cannot_insert_after_retained_closing_gate(self):
        add_task(self.root, 'G02.1', title='Acceptance gate')
        change_sequence(self.root, 'edit', 'beta', items=['02.01', 'G02.1'])
        self.refuse(move(position=2), 'closing_gate_position', 'conflict')


for name, patch, reason, code in CASES:
    def bind(patch=patch, reason=reason, code=code):
        def test(self):
            self.refuse(move(**deepcopy(patch)), reason, code)
        return test
    setattr(SequenceTransferInputTests, 'test_' + name, bind())

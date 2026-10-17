"""Lossless planning evidence storage, without changing historical semantics."""
from copy import deepcopy
import json
import unittest

from queuetie.errors import TaskError
from queuetie.state_storage import decode_state, dumps_state, encode_state, expand_state


def edge(owner, prerequisite, *, member=None, kinds=None):
    return dict(task=owner, prerequisite=prerequisite,
                member=owner if member is None else member,
                kinds=['group implementation'] if kinds is None else kinds)


def event(count=616, gates=9):
    members = [f'06.{index:03}' for index in range(count)]
    scopes, dependencies = {}, {}
    for number in range(1, gates + 1):
        owner = f'G06.{number}'
        old = list(members)
        if number == gates:
            old.extend(f'G06.{index}' for index in range(1, number))
        new = [*old[:count], '06.650', *old[count:]]
        scopes[owner] = dict(before=old, after=new)
        dependencies[owner] = dict(before=[edge(owner, ident) for ident in old],
                                   after=[edge(owner, ident) for ident in new])
    return dict(operation_id='preserved-operation', reason='決定 café\r\nreason',
                actions=dict(effects=dict(acknowledge_gates=deepcopy(scopes))),
                source_context=dict(request=dict(unaltered={'payload': ['06.650']}),
                                    impact=dict(gates=scopes, dependency_changes=dependencies,
                                                targets={'06.650': {
                                                    'before': {'effective_dependencies': []},
                                                    'after': {'effective_dependencies': []}}})))


def state(value=None):
    return dict(schema=9, planning_events=[event() if value is None else value],
                pending_planning=None, sequence_transfers=[], pending_transfer=None,
                notes=[{'message': 'Unrelated historical evidence stays intact.'}])


def reference_state(table, reference=None, *, kind='members'):
    reference = {'$planning_sequence': 0} if reference is None else reference
    impact = ({'gates': {'G06.1': {'before': reference}}} if kind == 'members' else
              {'dependency_changes': {'G06.1': {'before': reference}}})
    return {'schema': 9, 'planning_events': [{'source_context': {'impact': impact}}],
            'planning_evidence': table}


class StateStorageTests(unittest.TestCase):
    def test_nine_gate_evidence_shrinks_more_than_ninety_percent(self):
        original = state()
        untouched = deepcopy(original)
        compact = encode_state(original)
        expanded_text = json.dumps(original, indent=2, ensure_ascii=False) + '\n'
        text = dumps_state(original)
        self.assertLess(len(text.encode()), len(expanded_text.encode()) / 10)
        self.assertEqual(compact['planning_evidence']['schema'], 1)
        self.assertEqual(expand_state(compact), original)
        self.assertEqual(decode_state(text.encode(), 'test state'), original)
        self.assertEqual(original, untouched)
        self.assertEqual(dumps_state(compact), text)
        self.assertTrue(text.endswith('\n'))

    def test_empty_and_small_states_remain_expanded(self):
        for value in (None, [], {}, {'schema': 9, 'planning_events': []}, state(event(1, 1))):
            with self.subTest(value=value):
                self.assertIs(expand_state(value), value)
                self.assertEqual(encode_state(value), value)
                self.assertEqual(decode_state(dumps_state(value), 'small'), value)

    def test_all_pending_and_compound_children_share_without_aliasing(self):
        original = state(event(80, 2))
        child = original['planning_events'][0]
        original['pending_planning'] = {'event': deepcopy(child), 'intent_sha256': 'untouched'}
        transfer = {'composition': {'planning_event': deepcopy(child),
                                    'actions': {'not_a_planning_list': ['leave', 'alone']}}}
        original['sequence_transfers'] = [transfer]
        original['pending_transfer'] = {'event': deepcopy(transfer)}
        compact = encode_state(original)
        restored = expand_state(compact)
        self.assertEqual(restored, original)
        history = restored['planning_events'][0]
        history['actions']['effects']['acknowledge_gates']['G06.1']['before'].append('changed')
        self.assertEqual(restored['pending_planning']['event'], original['pending_planning']['event'])
        self.assertEqual(restored['pending_transfer'], original['pending_transfer'])
        self.assertEqual(restored['sequence_transfers'], original['sequence_transfers'])
        self.assertEqual(history['source_context']['impact'], original['planning_events'][0]['source_context']['impact'])
        self.assertEqual(expand_state(compact), original)

    def test_ordered_edges_preserve_owner_exceptions_kinds_and_key_order(self):
        original = state(event(30, 3))
        changes = original['planning_events'][0]['source_context']['impact']['dependency_changes']
        rows = changes['G06.1']['after']
        rows[3] = edge('another-task', '06.777', member='another-member', kinds=['after', 'requires'])
        rows[4] = dict(kinds=['requires', 'after'], member='G06.1', prerequisite='06.004', task='G06.1')
        rows[5:7] = reversed(rows[5:7])
        targets = original['planning_events'][0]['source_context']['impact']['targets']
        targets['G06.1'] = {'before': {'effective_dependencies': deepcopy(changes['G06.1']['before'])},
                            'after': {'effective_dependencies': deepcopy(rows)}}
        restored = decode_state(dumps_state(original), 'ordered')
        self.assertEqual(restored, original)
        actual = restored['planning_events'][0]['source_context']['impact']['dependency_changes']['G06.1']['after']
        self.assertEqual(list(actual[4]), list(rows[4]))
        actual[3]['kinds'].append('mutated')
        self.assertEqual(rows[3]['kinds'], ['after', 'requires'])
        self.assertEqual(restored['planning_events'][0]['source_context']['impact']['targets']['G06.1']['after']['effective_dependencies'], rows)

    def test_prefix_suffix_delta_keeps_insertion_deletion_and_reorder(self):
        original = state(event(100, 1))
        scopes = original['planning_events'][0]['actions']['effects']['acknowledge_gates']
        old = scopes['G06.1']['before']
        scopes['G06.1']['after'] = [*old[:20], 'inserted', old[21], old[20], *old[24:]]
        compact = encode_state(original)
        deltas = [entry for entry in compact['planning_evidence']['sequences'] if 'base' in entry]
        self.assertTrue(any(entry['prefix'] and entry['suffix'] and entry['items'] for entry in deltas))
        self.assertEqual(expand_state(compact), original)

    def test_marker_like_arbitrary_data_is_never_interpreted(self):
        original = state(event(20, 2))
        unrelated = {'$planning_sequence': 999, 'planning_evidence': {'schema': 'unrelated'}}
        original['notes'].append(deepcopy(unrelated))
        original['planning_events'][0]['source_context']['request']['data'] = deepcopy(unrelated)
        self.assertEqual(expand_state(encode_state(original)), original)

    def test_malformed_legacy_rows_are_not_repaired_by_owner_factoring(self):
        original = state(event(20, 2))
        rows = original['planning_events'][0]['source_context']['impact']['dependency_changes']['G06.1']['before']
        rows[0]['task'] = None
        del rows[1]['member']
        rows[2]['unknown'] = True
        compact = encode_state(original)
        self.assertEqual(expand_state(compact), original)
        self.assertIsNone(expand_state(compact)['planning_events'][0]['source_context']['impact']['dependency_changes']['G06.1']['before'][0]['task'])
        malformed = reference_state({}, {'$planning_sequence': 0})
        del malformed['planning_evidence']
        self.assertEqual(expand_state(malformed), malformed)

    def test_invalid_table_fields_versions_and_sequences(self):
        tables = [None, [], {}, {'schema': True, 'sequences': []},
                  {'schema': 2, 'sequences': []}, {'schema': 1, 'sequences': {}},
                  {'schema': 1, 'sequences': [], 'extra': 1},
                  {'schema': 1, 'sequences': [None]},
                  {'schema': 1, 'sequences': [{'kind': 'unknown', 'items': []}]},
                  {'schema': 1, 'sequences': [{'kind': [], 'items': []}]},
                  {'schema': 1, 'sequences': [{'kind': 'members', 'items': [1]}]},
                  {'schema': 1, 'sequences': [{'kind': 'members', 'items': [], 'extra': 1}]},
                  {'schema': 1, 'sequences': [{'kind': 'edges', 'items': [{'task': None}]}]}]
        for table in tables:
            with self.subTest(table=table), self.assertRaises(TaskError):
                expand_state(reference_state(table))

    def test_invalid_reference_shapes_indices_and_kinds(self):
        table = {'schema': 1, 'sequences': [{'kind': 'members', 'items': ['06.001']}]}
        for reference in (None, True, 0, {}, {'$planning_sequence': True},
                          {'$planning_sequence': -1}, {'$planning_sequence': 1},
                          {'$planning_sequence': '0'}, {'$planning_sequence': 0, 'extra': 1}):
            value = reference_state(table)
            value['planning_events'][0]['source_context']['impact']['gates']['G06.1']['before'] = reference
            with self.subTest(reference=reference), self.assertRaises(TaskError):
                expand_state(value)
        with self.assertRaises(TaskError):
            expand_state(reference_state(table, kind='edges'))

    def test_invalid_delta_references_and_counts(self):
        first = {'kind': 'members', 'items': ['a', 'b']}
        delta = dict(kind='members', base=0, prefix=1, suffix=1, items=['middle'])
        changes = [dict(base=-1), dict(base=1), dict(base=2), dict(base=True),
                   dict(prefix=-1), dict(prefix=True), dict(suffix=-1), dict(suffix=1.5),
                   dict(prefix=2, suffix=1), dict(kind='edges'), dict(extra=1)]
        for change in changes:
            table = {'schema': 1, 'sequences': [first, {**delta, **change}]}
            with self.subTest(change=change), self.assertRaises(TaskError):
                expand_state(reference_state(table, {'$planning_sequence': 1}))
        self.assertEqual(expand_state(reference_state(
            {'schema': 1, 'sequences': [first, delta]}, {'$planning_sequence': 1}))
            ['planning_events'][0]['source_context']['impact']['gates']['G06.1']['before'],
            ['a', 'middle', 'b'])

    def test_strict_json_boundary_remains_in_force(self):
        for raw in (b'{"schema":1,"schema":2}', b'{"x":NaN}', b'\xff', '{"x":"\\ud800"}'):
            with self.subTest(raw=raw), self.assertRaises(TaskError):
                decode_state(raw, 'bad state')


if __name__ == '__main__':
    unittest.main()

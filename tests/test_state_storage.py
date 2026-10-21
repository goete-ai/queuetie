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


def delivery_record(step, members):
    decision = {'withdrawal': {'reason': f'Acceptance moved to outcome scope {step}.', 'commitment': False}}
    obligations = [{'gate': 'G06.1', 'prerequisite': ident, **deepcopy(decision)} for ident in members[step::5]]
    before = list(members)
    after = [ident for index, ident in enumerate(members) if index % 9 != step] + [f'06.9{step:02}']
    return dict(version=1, milestones={'before': {'outcome': {'title': 'Outcome', 'items': list(members[:30])}},
                                       'after': {'outcome': {'title': 'Outcome', 'items': list(members[:31])}}},
                obligations=obligations, explicit_replacements=[],
                acceptance_closure={gate: {'before': before, 'after': after, 'gates_before': [], 'gates_after': []}
                                    for gate in ('G06.1', 'G06.2')},
                ownership={'06.001': {'before': ['a'], 'after': ['b']}},
                sequence_order={'reflow': {'before': list(members[:40]), 'after': None}}, holds={})


def delivery_state():
    members = [f'06.{index:03}' for index in range(120)]
    transfers = []
    for step in range(3):
        record = delivery_record(step, members)
        transfers.append({'operation_id': f'reflow-{step}',
                          'request': {'delivery': {'obligations': deepcopy(record['obligations'])}},
                          'composition': {'version': 2, 'delivery': record}})
    value = state()
    value['sequence_transfers'], value['pending_transfer'] = transfers[:2], {'schema': 2, 'event': transfers[2]}
    return value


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

    def test_reorganization_evidence_uses_schema_two_losslessly(self):
        original = delivery_state()
        untouched = deepcopy(original)
        compact = encode_state(original)
        table = compact['planning_evidence']
        self.assertEqual((table['schema'], len(table['values'])), (2, 3))
        self.assertEqual(expand_state(compact), original)
        self.assertEqual(decode_state(dumps_state(original), 'delivery'), original)
        self.assertEqual(original, untouched)
        transfer = compact['sequence_transfers'][1]
        record = transfer['composition']['delivery']
        # The request's obligations and the record's share one entry.
        self.assertEqual(record['obligations'], transfer['request']['delivery']['obligations'])
        self.assertIn('$planning_sequence', record['acceptance_closure']['G06.1']['before'])
        self.assertIsNone(record['sequence_order']['reflow']['after'])
        self.assertIn('$planning_sequence', compact['pending_transfer']['event']['composition']['delivery']['acceptance_closure']['G06.2']['after'])
        kinds = {(entry['kind'], 'splices' in entry) for entry in table['sequences']}
        self.assertIn(('members', True), kinds)
        self.assertIn(('obligations', False), kinds)
        restored = expand_state(compact)
        restored['sequence_transfers'][0]['composition']['delivery']['obligations'][0]['withdrawal']['reason'] = 'changed'
        self.assertEqual(restored['sequence_transfers'][1], original['sequence_transfers'][1])

    def test_planning_only_states_keep_schema_one_encoding(self):
        original = state()
        original['sequence_transfers'] = [{'composition': {'planning_event': deepcopy(original['planning_events'][0])}}]
        self.assertEqual(encode_state(original)['planning_evidence']['schema'], 1)
        self.assertNotIn('values', encode_state(original)['planning_evidence'])

    def test_irregular_obligation_rows_remain_ordinary_json(self):
        original = delivery_state()
        rows = original['sequence_transfers'][0]['composition']['delivery']['obligations']
        rows[0] = {'prerequisite': rows[0]['prerequisite'], 'gate': rows[0]['gate'], 'withdrawal': rows[0]['withdrawal']}
        rows[1]['gate'] = 'G06 1'
        rows[2]['extra'] = True
        compact = encode_state(original)
        self.assertIsInstance(compact['sequence_transfers'][0]['composition']['delivery']['obligations'], list)
        self.assertEqual(expand_state(compact), original)
        self.assertEqual(list(expand_state(compact)['sequence_transfers'][0]['composition']['delivery']['obligations'][0]),
                         ['prerequisite', 'gate', 'withdrawal'])

    def test_invalid_schema_two_tables_are_rejected(self):
        members = {'kind': 'members', 'items': ['06.001', '06.002']}
        tables = [{'schema': 2, 'sequences': [members]},
                  {'schema': 2, 'values': {}, 'sequences': [members]},
                  {'schema': 1, 'values': [], 'sequences': [members]},
                  {'schema': 1, 'sequences': [members, {'kind': 'members', 'base': 0, 'splices': [[0, 1, ['x']]]}]},
                  {'schema': 1, 'sequences': [{'kind': 'obligations', 'items': []}]},
                  {'schema': 2, 'values': [], 'sequences': [{'kind': 'obligations', 'items': ['G06.1 06.001 w0']}]},
                  {'schema': 2, 'values': [{}], 'sequences': [{'kind': 'obligations', 'items': ['G06.1 06.001 x0']}]},
                  {'schema': 2, 'values': [{}], 'sequences': [{'kind': 'obligations', 'items': ['G06.1  06.001 w0']}]},
                  {'schema': 2, 'values': [{}], 'sequences': [{'kind': 'obligations', 'items': ['G06.1 06.001 w01']}]},
                  *({'schema': 2, 'values': [], 'sequences': [members, {'kind': 'members', 'base': 0, 'splices': splices}]}
                    for splices in ([], None, [[1, 0, []]], [[0, 3, []]], [[1, 2, []], [0, 1, []]], [[0, 1]],
                                    [[True, 1, []]], [[0, 1, [1]]], [[0, 1, 'x']])),
                  {'schema': 2, 'values': [], 'sequences': [members, {'kind': 'edges', 'base': 0, 'splices': [[0, 1, []]]}]},
                  {'schema': 2, 'values': [], 'sequences': [{'kind': 'members', 'base': 0, 'splices': [[0, 0, []]]}]}]
        for table in tables:
            with self.subTest(table=table), self.assertRaises(TaskError):
                expand_state(reference_state(table, {'$planning_sequence': len(table['sequences']) - 1}))
        for reference in (True, {}, {'$planning_sequence': 9}, {'$planning_sequence': 0, 'extra': 1}):
            value = {'schema': 12, 'planning_evidence': {'schema': 2, 'values': [], 'sequences': [members]},
                     'sequence_transfers': [{'composition': {'delivery': {'acceptance_closure': {'G06.1': {'before': reference}}}}}]}
            with self.subTest(reference=reference), self.assertRaises(TaskError):
                expand_state(value)

    def test_schema_one_never_expands_reorganization_fields(self):
        marker = {'$planning_sequence': 0}
        value = reference_state({'schema': 1, 'sequences': [{'kind': 'members', 'items': ['06.001']}]})
        value['sequence_transfers'] = [{'composition': {'delivery': {'acceptance_closure': {'G06.1': {'before': marker}}}}}]
        closure = expand_state(value)['sequence_transfers'][0]['composition']['delivery']['acceptance_closure']
        self.assertEqual(closure['G06.1']['before'], marker)

    def test_splice_delta_reconstructs_scattered_changes(self):
        first = {'kind': 'members', 'items': ['a', 'b', 'c', 'd', 'e']}
        splice = {'kind': 'members', 'base': 0, 'splices': [[0, 1, []], [2, 2, ['x', 'y']], [4, 5, ['z']]]}
        value = {'schema': 12, 'planning_evidence': {'schema': 2, 'values': [], 'sequences': [first, splice]},
                 'sequence_transfers': [{'composition': {'delivery': {'acceptance_closure': {'G06.1': {'before': {'$planning_sequence': 1}}}}}}]}
        self.assertEqual(expand_state(value)['sequence_transfers'][0]['composition']['delivery']['acceptance_closure']['G06.1']['before'],
                         ['b', 'x', 'y', 'c', 'd', 'z'])

    def test_layout_puts_scalar_lists_inline_and_one_record_per_line(self):
        from queuetie.state_storage import layout
        value = dict(schema=12, current=None, empty=[], mapping={}, ids=['06.001', '06.002'],
                     events=[dict(task='06.001', kinds=['a', 'b'], note='café\n"quoted"'), [1, [2]], 3],
                     nested=dict(start=dict(project=['06.001'], label=dict(red=['06.002']))))
        text = layout(value)
        self.assertEqual(json.loads(text), value)
        self.assertTrue(text.endswith('}\n'))
        lines = text.splitlines()
        self.assertIn('  "ids": ["06.001", "06.002"],', lines)
        self.assertIn('    {"task": "06.001", "kinds": ["a", "b"], "note": "café\\n\\"quoted\\""},', lines)
        self.assertIn('    [1, [2]],', lines)
        self.assertIn('  "empty": [],', lines)
        self.assertEqual(layout(deepcopy(value)), text)

    def test_appending_a_record_changes_one_line_and_dumps_use_the_layout(self):
        from queuetie.state_storage import layout
        original = delivery_state()
        before = dumps_state(original).splitlines()
        self.assertEqual(dumps_state(original), layout(encode_state(original)))
        grown = deepcopy(original)
        grown['notes'].append({'message': 'One more historical note.'})
        after = dumps_state(grown).splitlines()
        self.assertEqual(len(after), len(before) + 1)
        from difflib import unified_diff
        changed = [line for line in unified_diff(before, after, lineterm='', n=0)
                   if line[:1] in '+-' and line[:3] not in ('+++', '---')]
        # The new record, and the previous last record gaining its comma.
        self.assertEqual(len(changed), 3, changed)
        self.assertEqual(decode_state('\n'.join(after).encode(), 'grown'), grown)

    def test_strict_json_boundary_remains_in_force(self):
        for raw in (b'{"schema":1,"schema":2}', b'{"x":NaN}', b'\xff', '{"x":"\\ud800"}'):
            with self.subTest(raw=raw), self.assertRaises(TaskError):
                decode_state(raw, 'bad state')


if __name__ == '__main__':
    unittest.main()

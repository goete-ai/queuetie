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

    def factored_state(self):
        cycle = dict(completion_count=0, cycles=[], lifecycle_count=0, complete=False)
        post = dict(complete=False, selection=None, deferral=None, membership=None, selection_count=0,
                    deferral_count=0, lifecycle_count=0, completion_cycles=[])
        busy = dict(completion_count=1, cycles=['c1'], lifecycle_count=0, complete=True)
        value = delivery_state()
        for index, transfer in enumerate(value['sequence_transfers']):
            composition = transfer['composition']
            composition['cycle_context'] = {'06.002': deepcopy(cycle), '06.001': deepcopy(busy), 'G06.1': deepcopy(cycle)}
            composition['postconditions'] = {'06.002': deepcopy(post), '06.001': dict(post, complete=True)}
            record = composition['delivery']
            empty = dict(requires=[], after=[])
            record['gate_prerequisites'] = {'G06.2': dict(before=deepcopy(empty), after=deepcopy(empty)),
                                            'G06.1': dict(before=deepcopy(empty), after=dict(requires=['06.001'], after=[])),
                                            'G06.3': dict(before=dict(requires=['x'], after=[]), after=dict(requires=['x'], after=[])),
                                            'G06.4': dict(before=deepcopy(empty), after=deepcopy(empty))}
            record['acceptance_closure']['G06.3'] = dict(before=['06.001'] * 1, after=['06.001'], gates_before=[], gates_after=[])
            record['holds'] = {'06.002': dict(before={'reason': 'kept'}, after={'reason': 'kept'})}
            milestones = record['milestones']
            milestones['before']['other'] = {'title': 'Other', 'items': ['06.003']}
            milestones['after']['other'] = {'title': 'Other', 'items': ['06.003']}
        value['planning_events'][0]['cycle_context'] = {'06.650': deepcopy(cycle)}
        return value

    def test_schema_three_omits_defaults_and_unchanged_sides_exactly(self):
        original = self.factored_state()
        compact = encode_state(original)
        self.assertEqual(compact['planning_evidence']['schema'], 3)
        composition = compact['sequence_transfers'][0]['composition']
        self.assertEqual(composition['cycle_context']['$defaulted'], 'cycle')
        self.assertEqual(composition['cycle_context']['items'][0], '06.002')
        self.assertEqual(composition['cycle_context']['items'][1][0], '06.001')
        record = composition['delivery']
        self.assertEqual(record['gate_prerequisites']['$unchanged'], {'requires': [], 'after': []})
        self.assertEqual(record['gate_prerequisites']['items'][0], 'G06.2')
        self.assertEqual(record['gate_prerequisites']['items'][2], ['G06.3', {'$same': {'requires': ['x'], 'after': []}}])
        self.assertEqual(record['milestones']['after']['other'], {'$same': 'before'})
        self.assertIn('$same', record['acceptance_closure']['G06.3'])
        restored = expand_state(compact)
        self.assertEqual(restored, original)
        # Exact spelling, including key order, so every retained comparison is unchanged.
        self.assertEqual(json.dumps(restored), json.dumps(original))
        self.assertEqual(decode_state(dumps_state(original).encode(), 'factored'), original)
        self.assertEqual(dumps_state(restored), dumps_state(original))
        restored['sequence_transfers'][0]['composition']['cycle_context']['06.002']['cycles'].append('changed')
        self.assertEqual(expand_state(compact)['sequence_transfers'][0]['composition']['cycle_context']['06.002']['cycles'], [])

    def test_differently_spelled_defaults_and_pairs_stay_as_written(self):
        original = self.factored_state()
        composition = original['sequence_transfers'][0]['composition']
        composition['cycle_context']['06.002'] = dict(reversed(list(composition['cycle_context']['06.002'].items())))
        prerequisites = composition['delivery']['gate_prerequisites']
        prerequisites['G06.2'] = dict(after=prerequisites['G06.2']['after'], before=prerequisites['G06.2']['before'])
        compact = encode_state(original)
        stored = compact['sequence_transfers'][0]['composition']
        self.assertIn(['06.002', original['sequence_transfers'][0]['composition']['cycle_context']['06.002']], stored['cycle_context']['items'])
        self.assertEqual(json.dumps(expand_state(compact)), json.dumps(original))

    def test_malformed_schema_three_forms_are_refused(self):
        compact = encode_state(self.factored_state())
        def broken(path, value):
            copy = deepcopy(compact)
            target = copy
            for key in path[:-1]:
                target = target[key]
            target[path[-1]] = value
            return copy
        composition = ['sequence_transfers', 0, 'composition']
        cases = [broken(composition + ['cycle_context'], {'$defaulted': 'post', 'items': ['06.002']}),
                 broken(composition + ['cycle_context'], {'$defaulted': 'cycle', 'items': [3]}),
                 broken(composition + ['cycle_context'], {'$defaulted': 'cycle', 'items': ['a', 'a']}),
                 broken(composition + ['cycle_context'], {'$defaulted': 'cycle', 'items': [], 'extra': 1}),
                 broken(composition + ['delivery', 'gate_prerequisites'], {'$unchanged': {}, 'items': [['G06.1']]}),
                 broken(composition + ['delivery', 'gate_prerequisites'], {'$unchanged': {}, 'items': ['G06.1', 'G06.1']}),
                 broken(composition + ['delivery', 'gate_prerequisites'], {'$unchanged': {}, 'items': [['G06.1', {'$same': 1, 'x': 2}]]}),
                 broken(composition + ['delivery', 'acceptance_closure', 'G06.3'], {'$same': {'members': []}}),
                 broken(composition + ['delivery', 'acceptance_closure', 'G06.3'], {'$same': 1, 'other': 2}),
                 broken(composition + ['delivery', 'milestones', 'after', 'other'], {'$same': 'after'}),
                 broken(composition + ['delivery', 'milestones', 'after', 'missing'], {'$same': 'before'})]
        for value in cases:
            with self.subTest(value=value['sequence_transfers'][0]['composition']), self.assertRaises(TaskError):
                expand_state(value)

    def test_every_older_storage_form_reads_identically_and_reencodes_to_schema_three(self):
        from unittest import mock
        from queuetie import state_storage
        original = self.factored_state()
        with mock.patch.object(state_storage, '_factor', return_value=False):
            schema_two = encode_state(original)  # as 43.01-43.06 wrote it
        planning_only = state()
        forms = {'expanded': original, 'schema 2': schema_two, 'schema 1': encode_state(planning_only)}
        self.assertEqual(schema_two['planning_evidence']['schema'], 2)
        self.assertEqual(forms['schema 1']['planning_evidence']['schema'], 1)
        for name, stored in forms.items():
            with self.subTest(form=name):
                expected = planning_only if name == 'schema 1' else original
                text = json.dumps(stored, indent=2, ensure_ascii=False) + '\n'
                restored = decode_state(text.encode(), name)
                self.assertEqual(json.dumps(restored), json.dumps(expected))
                rewritten = dumps_state(restored)
                self.assertEqual(decode_state(rewritten.encode(), name), expected)
                if name != 'schema 1':
                    self.assertEqual(json.loads(rewritten)['planning_evidence']['schema'], 3)

    def test_unknown_storage_schemas_name_the_upgrade(self):
        with self.assertRaises(TaskError) as caught:
            expand_state(reference_state({'schema': 4, 'values': [], 'sequences': []}))
        self.assertIn('unsupported task-state storage schema 4', str(caught.exception))
        self.assertEqual(caught.exception.details['reason'], 'unsupported_storage_schema')

    def test_strict_json_boundary_remains_in_force(self):
        for raw in (b'{"schema":1,"schema":2}', b'{"x":NaN}', b'\xff', '{"x":"\\ud800"}'):
            with self.subTest(raw=raw), self.assertRaises(TaskError):
                decode_state(raw, 'bad state')


if __name__ == '__main__':
    unittest.main()

"""24.03 pure proposals through the real Markdown parser and graph primitives.

The frozen abstract fixture worlds are translated explicitly into source and
captured in-memory inputs. Their history stubs provide only prior rationale to
the pure engine: they are never serialized as schema-8 events or advertised as
host provenance. Publication/history/fault tests exercise real event identities
in the complementary integration suite.
"""
from __future__ import annotations

from copy import copy, deepcopy
from dataclasses import replace
import json
from pathlib import Path

from queuetie.catalogue import read_tasks, serialize_metadata
from queuetie.disposition_transitions import ACTIONS, planning_edges, propose_transition
from queuetie.errors import TaskError
from queuetie.hierarchy import index_parents
from queuetie.identities import alias_index
from queuetie.operations import initialize
from queuetie.sequences import read_sequences
from test_product import ProductCase


FIXTURES = json.loads((Path(__file__).parent / 'fixtures/planning_dispositions/transitions.json').read_text())['cases']


def source_for(world, *, newline='\n'):
    parts = ['# Captured planning catalogue', '']
    for item in world['tasks']:
        if item.get('removed'):
            continue
        ident = item['id']
        metadata = dict(requires=item.get('requires', []), after=item.get('after', []),
                        priority=item.get('priority', 100), unit=item.get('unit'))
        for key in ('disposition', 'aliases', 'labels', 'parent', 'model_override'):
            if item.get(key) is not None:
                metadata[key] = item[key]
        parts.extend([f'<a id="todo-{ident.lower().replace(".", "-")}"></a>', '',
                      f'- [{"x" if item.get("complete") else " "}] **{ident} — {item["title"]}**', '',
                      '<!-- task: ' + serialize_metadata(metadata) + ' -->', '',
                      item.get('description', 'Retain prose café 雪.  '), ''])
    for name, items in world.get('sequences', {}).items():
        parts.extend([f'## Sequence {name} — Captured delivery', '',
                      '<!-- sequence: ' + json.dumps(dict(items=items)) + ' -->', '',
                      'Retain sequence description.', ''])
    return newline.join(parts) + newline


def fixture_snapshot(base, world, *, newline='\n'):
    """Stage real parsed definitions without claiming an imported decision log."""
    tracker = copy(base)
    tracker.catalogue_text = source_for(world, newline=newline)
    tracker.tasks = read_tasks(base.config.tasks, text=tracker.catalogue_text)
    tracker.parents, tracker.children, tracker.depths = index_parents(tracker.tasks)
    tracker.aliases = alias_index(tracker.tasks.values())
    tracker.units = {}
    for task in tracker.tasks.values():
        tracker.units.setdefault(task.key, []).append(task.id)
    tracker.done = {i for i, task in tracker.tasks.items() if task.done}
    tracker.sequences = read_sequences(tracker.catalogue_text)
    tracker.sequence_membership = {i: name for name, seq in tracker.sequences.items() for i in seq.items}
    tracker.optional_groups = frozenset(world.get('optional_groups', []))
    tracker.state = deepcopy(base.state)
    tracker.state['removed'] = {t['id']: {} for t in world['tasks'] if t.get('removed')}
    tracker.state['deferrals'] = deepcopy(world.get('deferrals', {}))
    current = world.get('current')
    tracker.state['current'] = None if current is None else dict(task=current, reason='Captured selection', at_commit=None)
    tracker.state['planning_events'] = [dict(kind=e['kind'], reason=e['reason'],
        changes={i: dict(before=e['before'][i], after=e['to'], changed=e['before'][i] != e['to']) for i in e['targets']})
        for e in world.get('planning_events', [])]
    return tracker


def fixture_request(case):
    """Translate a valid final-list witness to explicit final insertion positions.

    A witness that also moves/removes an unrelated member has no representation
    in the narrow production insertion API and is passed through to its ordinary
    argument validator. The adapter never looks at expected acceptance.
    """
    request, world = deepcopy(case['request']), case['world']
    args = {k: request[k] for k in ('reason', 'actions', 'placement', 'amend_reason') if k in request}
    if 'placement' in args:
        joining = {i for i in request['targets'] if request['to'] == 'planned' and
                   next((t.get('disposition', 'planned') for t in world['tasks'] if t['id'] == i), None) != 'planned'}
        witnesses = {}
        for ident, place in list(args['placement'].items()):
            if not isinstance(place, dict) or set(place) != {'sequence', 'items'}:
                continue
            name, items = place['sequence'], place['items']
            retained = world.get('sequences', {}).get(name, [])
            if (isinstance(items, list) and len(items) == len(set(items)) and items.count(ident) == 1 and
                    [i for i in items if i not in joining] == retained and
                    (name not in witnesses or witnesses[name] == items)):
                witnesses[name] = items
                args['placement'][ident] = dict(sequence=name, position=items.index(ident))
    return request['targets'], request['to'], args


class DispositionTransitionFixtures(ProductCase):
    def setUp(self):
        super().setUp()
        self.base = initialize(self.root)

    def check_fixture(self, case):
        world = deepcopy(case['world'])
        tracker = fixture_snapshot(self.base, world)
        before_state, before_source = deepcopy(tracker.state), tracker.catalogue_text
        files = self.files()
        targets, disposition, args = fixture_request(case)
        error = None
        try:
            proposal = propose_transition(tracker, targets, disposition, **args)
            accepted = proposal['can_apply']
        except TaskError as caught:
            error, accepted = caught, False
        self.assertEqual(accepted, case['expected']['accepted'],
                         f'{case["id"]}: {error or proposal}')
        self.assertEqual(tracker.state, before_state)
        self.assertEqual(tracker.catalogue_text, before_source)
        self.assertEqual(self.files(), files)
        self.assertEqual(world, case['world'])
        if accepted:
            expected = case['expected']
            self.assertEqual(proposal['changed'], expected['changed'])
            parsed = read_tasks(tracker.config.tasks, text=proposal['catalogue'])
            for ident, value in expected.get('dispositions', {}).items():
                self.assertEqual(parsed[ident].disposition, value)
            if 'event_kind' in expected:
                self.assertEqual(proposal['kind'], expected['event_kind'])
            for ident in expected.get('pending', []):
                self.assertFalse(parsed[ident].done)
            if 'sequences' in expected:
                self.assertEqual({name:list(s.items) for name,s in read_sequences(proposal['catalogue']).items()},
                                 expected['sequences'])
            if 'current' in expected:
                after_current = None if proposal['required_actions']['clear_selection'] else world.get('current')
                self.assertEqual(after_current, expected['current'])
            if 'deferrals' in expected:
                after_deferrals = {i:v for i,v in world.get('deferrals',{}).items()
                                   if i not in proposal['required_actions']['cancel_deferrals']}
                self.assertEqual(after_deferrals,expected['deferrals'])
            for ident in expected.get('cycles', {}):
                # An explicit correction is the runtime prerequisite for a new
                # cycle; abstract fixture cycle numbers are never emitted.
                self.assertIn(ident, proposal['required_actions']['reopen'])
            self.assertFalse({i for i, t in parsed.items() if t.done} - tracker.done)
            for ident, task in parsed.items():
                old = tracker.tasks[ident]
                self.assertEqual(task.description, old.description)
                self.assertEqual(task.title, old.title)
                for field in ('requires', 'after', 'unit', 'parent', 'aliases', 'labels', 'model_override'):
                    self.assertEqual(task.metadata.get(field), old.metadata.get(field))
                if task.disposition != 'planned':
                    self.assertFalse(task.done)
                    self.assertNotIn(ident, {i for seq in read_sequences(proposal['catalogue']).values() for i in seq.items})


# Creation, state-history corruption and publication concurrency are explicitly
# owned by production history/publication tests, not manufactured by this adapter.
OUTSIDE_PURE_ENGINE = {'stale_revision', 'pending_recovery', 'reject_missing_history_reason',
                      'state_history_disagree', 'offplan_has_no_creation_or_transition_event'}
for _case in FIXTURES:
    if 'creation' not in _case['tags'] and _case['id'] not in OUTSIDE_PURE_ENGINE:
        def run(self, case=_case):
            self.check_fixture(case)
        setattr(DispositionTransitionFixtures, 'test_fixture_' + _case['id'], run)


class DispositionTransitionInvariants(ProductCase):
    def setUp(self):
        super().setUp()
        self.base = initialize(self.root)

    def snapshot(self, tasks, *, sequences=None, current=None, deferrals=None, events=None, newline='\n'):
        tasks = [dict(id=t['id'], title=t.get('title', t['id']), **{k:v for k,v in t.items() if k not in ('id','title')}) for t in tasks]
        return fixture_snapshot(self.base, dict(tasks=tasks, sequences=sequences or {}, current=current,
                                deferrals=deferrals or {}, planning_events=events or []), newline=newline)

    def test_both_numeric_group_and_cross_group_sequence_gate_scopes_are_explicit(self):
        tracker = self.snapshot([dict(id='01.01'), dict(id='G01.1'), dict(id='02.01'), dict(id='G02.1')],
                                sequences={'delivery':['01.01','G02.1']})
        proposal = propose_transition(tracker, ['01.01'], 'unplanned', reason='Review delivery')
        self.assertFalse(proposal['can_apply'])
        self.assertEqual(proposal['required_actions']['acknowledge_gates'], ['G01.1','G02.1'])
        self.assertEqual(proposal['required_actions']['detach'], ['01.01'])
        self.assertEqual(proposal['action_context']['acknowledge_gates']['G02.1'],
                         dict(before=['01.01','02.01'],after=['02.01']))
        parsed = read_tasks(tracker.config.tasks, text=proposal['catalogue'])
        self.assertFalse(parsed['G01.1'].done)
        self.assertFalse(parsed['G02.1'].done)

    def test_atomic_positions_insert_without_reordering_retained_sequence_members(self):
        tracker = self.snapshot([dict(id='01.01',disposition='unplanned'),dict(id='01.02'),
                                 dict(id='01.03',disposition='rejected'),dict(id='01.04')],
                                sequences={'delivery':['01.02','01.04']})
        proposal = propose_transition(tracker, ['01.01','01.03'], 'planned', reason='Commit both',
            placement={'01.03':dict(sequence='delivery',position=2), '01.01':dict(sequence='delivery',position=0)})
        self.assertTrue(proposal['can_apply'])
        self.assertEqual(read_sequences(proposal['catalogue'])['delivery'].items, ('01.01','01.02','01.03','01.04'))
        self.assertEqual(proposal['targets'], ['01.01','01.03'])
        with self.assertRaisesRegex(TaskError, 'batch order'):
            propose_transition(tracker, ['01.03','01.01'], 'planned', reason='Commit both',
                placement={'01.03':dict(sequence='delivery',position=2), '01.01':dict(sequence='delivery',position=0)})
        for placements in ({'01.01':dict(sequence='delivery',position=0), '01.03':dict(sequence='delivery',position=0)},
                           {'01.01':dict(sequence='delivery',position=0), '01.03':dict(sequence='delivery',position=4)}):
            with self.assertRaises(TaskError):
                propose_transition(tracker, ['01.01','01.03'], 'planned', reason='Commit both', placement=placements)

    def test_aliases_resolve_before_target_action_and_placement_duplicates(self):
        tracker = self.snapshot([dict(id='01.01',aliases=['idea'])], current='01.01')
        good = propose_transition(tracker, ['idea'], 'rejected', reason='Keep rationale',
                                  actions={'clear_selection':['idea']})
        self.assertTrue(good['can_apply'])
        self.assertEqual(good['targets'], ['01.01'])
        self.assertEqual(good['actions']['clear_selection'], ['01.01'])
        for targets, kwargs in ((['idea','01.01'], {}), (['idea'], {'actions':{'clear_selection':['idea','01.01']}}),
                                (['idea'], {'placement':{'idea':'group-only','01.01':'group-only'}})):
            with self.assertRaises(TaskError):
                propose_transition(tracker, targets, 'unplanned', reason='Review', **kwargs)

    def test_mixed_batch_records_noop_participant_without_amending_its_reason(self):
        event = dict(kind='creation',targets=['01.02'],before={'01.02':None},to='unplanned',reason='Earlier rationale')
        tracker = self.snapshot([dict(id='01.01'),dict(id='01.02',disposition='unplanned')], events=[event])
        proposal = propose_transition(tracker, ['01.01','01.02'], 'unplanned', reason='New decision')
        self.assertEqual(proposal['unchanged_targets'], ['01.02'])
        self.assertEqual(proposal['changes']['01.02'], dict(before='unplanned',after='unplanned',changed=False))
        tracker.state['planning_events'].append(dict(kind='transition',changes=proposal['changes'],reason=proposal['reason']))
        self.assertFalse(propose_transition(tracker, ['01.02'], 'unplanned', reason=' Earlier rationale ')['changed'])
        with self.assertRaises(TaskError):
            propose_transition(tracker, ['01.02'], 'unplanned', reason='New decision')

    def test_group_gate_and_final_gate_edges_remain_after_last_member_withdrawal(self):
        tracker = self.snapshot([dict(id='01.01'),dict(id='G01.1'),dict(id='G01.2')])
        proposal = propose_transition(tracker, ['01.01'], 'unplanned', reason='Review',
                                      actions={'acknowledge_gates':['G01.1','G01.2']})
        staged = copy(tracker)
        staged.tasks = read_tasks(tracker.config.tasks, text=proposal['catalogue'])
        edges = planning_edges(staged)
        self.assertEqual(edges['01.01'], {})
        self.assertEqual(edges['G01.1'], {})
        self.assertEqual(edges['G01.2'], {'G01.1':['final group gate']})

    def test_existing_crlf_prose_and_raw_definition_fields_survive_localized_changes(self):
        tracker = self.snapshot([dict(id='01.01', aliases=['idea'], labels=['review'],
                    model_override=dict(provider='missing',spec=' exact café\r\nraw ')),
                    dict(id='01.02')], newline='\r\n')
        proposal = propose_transition(tracker, ['idea'], 'rejected', reason='  Décision\r\n保持  ')
        self.assertEqual(proposal['reason'], 'Décision\r\n保持')
        self.assertEqual(proposal['catalogue'].count('\r\n'),tracker.catalogue_text.count('\r\n'))
        edits = proposal['edits']
        self.assertEqual(len(edits), 1)
        task = tracker.tasks['01.01']
        self.assertEqual(edits[0]['start'], task.metadata_start)
        self.assertEqual(proposal['catalogue'].split('<a id="todo-01-02">')[1],
                         tracker.catalogue_text.split('<a id="todo-01-02">')[1])

    def test_unrelated_extra_actions_never_turn_transition_into_cleanup(self):
        tracker = self.snapshot([dict(id='01.01'),dict(id='02.01',complete=True)])
        proposal = propose_transition(tracker, ['01.01'], 'unplanned', reason='Review',actions={'reopen':['02.01']})
        self.assertFalse(proposal['can_apply'])
        self.assertEqual(proposal['unexpected_actions']['reopen'], ['02.01'])
        self.assertTrue(read_tasks(tracker.config.tasks,text=proposal['catalogue'])['02.01'].done)

    def test_dormant_after_inside_joint_unit_does_not_evade_unit_ordering_rule(self):
        tracker = self.snapshot([dict(id='01.01',unit='together',disposition='unplanned',after=['01.02']),
                                 dict(id='01.02',unit='together',disposition='unplanned')])
        with self.assertRaisesRegex(TaskError,'durable ordering inside joint unit'):
            propose_transition(tracker,['01.01','01.02'],'rejected',reason='Review')

    def test_unknown_duplicate_and_boolean_actions_or_positions_fail_preview(self):
        tracker = self.snapshot([dict(id='01.01',disposition='unplanned')],sequences={'delivery':[]})
        for actions in ({'clear_selection':['01.99']}, {'detach':['01.01','01.01']}, {'reopen':True}):
            with self.assertRaises(TaskError):
                propose_transition(tracker,['01.01'],'planned',reason='Commit',actions=actions,
                                   placement={'01.01':'group-only'})
        for position in (True, -1, 1.0, '0'):
            with self.assertRaises(TaskError):
                propose_transition(tracker,['01.01'],'planned',reason='Commit',
                                   placement={'01.01':dict(sequence='delivery',position=position)})

    def test_optional_fresh_commitment_requires_inclusion_but_withdrawal_does_not(self):
        tracker = self.snapshot([dict(id='01.01',disposition='unplanned')])
        tracker.optional_groups = frozenset({'01'})
        with self.assertRaisesRegex(TaskError,'optional fresh commitment'):
            propose_transition(tracker,['01.01'],'planned',reason='Commit',placement={'01.01':'group-only'})
        tracker.include_optional = True
        proposal = propose_transition(tracker,['01.01'],'planned',reason='Commit',placement={'01.01':'group-only'})
        self.assertTrue(proposal['can_apply'])
        tracker.tasks = read_tasks(tracker.config.tasks,text=proposal['catalogue'])
        tracker.catalogue_text = proposal['catalogue']
        tracker.include_optional = False
        self.assertTrue(propose_transition(tracker,['01.01'],'rejected',reason='Withdraw')['can_apply'])

    def test_completed_descendant_beyond_pending_intermediates_requires_explicit_reopen(self):
        tracker = self.snapshot([dict(id='01.01',disposition='unplanned'),dict(id='G01.1'),
                                dict(id='02.01',requires=['G01.1']),
                                dict(id='03.01',requires=['02.01'],complete=True)])
        args = dict(reason='Commit scoped work',placement={'01.01':'group-only'},
                    actions={'acknowledge_gates':['G01.1']})
        incomplete = propose_transition(tracker,['01.01'],'planned',**args)
        self.assertFalse(incomplete['can_apply'])
        self.assertEqual(incomplete['missing_actions']['reopen'],['03.01'])
        args['actions']['reopen'] = ['03.01']
        complete = propose_transition(tracker,['01.01'],'planned',**args)
        self.assertTrue(complete['can_apply'])
        tasks = read_tasks(tracker.config.tasks,text=complete['catalogue'])
        self.assertFalse(tasks['03.01'].done)
        self.assertFalse(tasks['G01.1'].done)
        self.assertEqual(tasks['03.01'].metadata['requires'],['02.01'])

    def test_all_planned_edge_types_and_order_match_the_existing_graph_builder(self):
        tracker = self.snapshot([dict(id='01.01'),dict(id='01.02',unit='pair'),
                                dict(id='01.03',unit='pair',requires=['01.01','01.02']),
                                dict(id='G01.1'),dict(id='G01.2',after=['G01.1']),
                                dict(id='02.01',requires=['G01']),dict(id='02.02',after=['02.01']),
                                dict(id='G02.1')],sequences={'delivery':['01.01','02.01','02.02','G02.1']})
        tracker.edges = {ident:{} for ident in tracker.tasks}
        tracker.build_edges()
        for sequence in tracker.sequences.values():
            for earlier,later in zip(sequence.items,sequence.items[1:]):
                tracker.add_edge(later,earlier,'sequence '+sequence.id)
        tracker.validate_graph()
        self.assertEqual(planning_edges(tracker),tracker.edges)

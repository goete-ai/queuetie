"""Validation of compound transfer evidence, including native child associations."""
from __future__ import annotations

from .disposition_state import (_context, _ids, _selection, validate_event as validate_planning,
                                normalize_reason)
from .deferrals import validate_record
from .errors import require
from .lifecycle_state import validate_event as validate_lifecycle
from .sequences import SEQUENCE_ID
from .sequence_transfers import ACTIONS
import re

FIELDS = frozenset({'version', 'actions', 'planning_changes', 'planning_event', 'correction_event',
                    'cycle_context', 'postconditions'})


def _gate(value, known, *, delivery=False):
    fields = {'group_members', 'earlier_gates', 'closing_sequences'} | ({'scope_revision'} if delivery else set())
    require(isinstance(value, dict) and set(value) == fields,
            'invalid compound gate context')
    if delivery:
        require(isinstance(value['scope_revision'], str) and re.fullmatch(r'[0-9a-f]{64}', value['scope_revision']),
                'invalid delivery scope revision')
    for key in ('group_members', 'earlier_gates'):
        _ids(value[key], known, 'compound gate ' + key)
    require(isinstance(value['closing_sequences'], dict), 'invalid compound closing contexts')
    for name, items in value['closing_sequences'].items():
        require(isinstance(name, str) and re.fullmatch(SEQUENCE_ID, name), 'invalid compound closing sequence')
        _ids(items, known, 'compound closing members')


def validate_composition(event, known):
    compound, request = event['composition'], event['request']
    delivery = 'delivery' in request
    # Delivery compositions are version 2 (complete delivery record and subject
    # context) or version 3 (changed-only record; context for affected subjects).
    require(isinstance(compound, dict) and set(compound) == (FIELDS | {'delivery'} if delivery else FIELDS) and
            type(compound['version']) is int and compound['version'] in ((2, 3) if delivery else (1,)) and
            (not delivery or isinstance(compound['delivery'], dict) and
             compound['delivery'].get('version') == compound['version'] - 1), 'invalid transfer composition fields')
    if delivery:
        from .milestone_reorganization import validate_record as validate_delivery
        validate_delivery(compound['delivery'], request['delivery'], known)
    effects = compound['actions']
    require(isinstance(effects, dict) and set(effects) == set(ACTIONS), 'invalid compound actions')
    for key, rows in effects.items():
        require(isinstance(rows, dict) and set(rows) == set(request['actions'][key]),
                'compound requested actions differ from captured effects')
        for ident, pair in rows.items():
            require(isinstance(pair, dict) and set(pair) == {'before', 'after'}, 'invalid compound action effect')
            before, after = pair['before'], pair['after']
            if key == 'acknowledge_gates':
                require(ident.startswith('G') and before != after, 'invalid compound gate acknowledgement')
                created = event.get('bulk', {}).get('created_ids', {}).values()
                if ident not in created or before is not None: _gate(before, known, delivery=delivery)
                _gate(after, known, delivery=delivery)
            elif key == 'reopen':
                require(before is True and after is False, 'invalid compound reopen effect')
            elif key == 'clear_selection':
                _selection(before, ident)
                require(after is None, 'invalid compound cleared selection')
            else:
                validate_record(ident, before, history=True, tagged=True)
                require(after is None, 'invalid compound cancelled hold')
    companion = request['planning']
    changes = compound['planning_changes']
    require(isinstance(changes, dict) and set(changes) == set(companion['targets'] if companion else []),
            'invalid compound planning subjects')
    changed = []
    for ident, change in changes.items():
        require(isinstance(change, dict) and set(change) == {'before', 'after', 'changed'} and
                change['before'] in ('planned', 'unplanned', 'rejected') and
                change['after'] == companion['disposition'] and type(change['changed']) is bool and
                change['changed'] == (change['before'] != change['after']) and not ident.startswith('G'),
                'invalid compound planning changes')
        if change['changed']:
            changed.append(ident)
    child, correction = compound['planning_event'], compound['correction_event']
    require((child is not None) == bool(changed), 'compound planning child does not match disposition changes')
    require((correction is not None) == bool(request['actions']['reopen']),
            'compound correction does not match requested reopen set')
    reason = request['reason'] or (companion['reason'] if companion else None)
    if correction is not None:
        validate_lifecycle(correction, known, lambda *args: require(False, 'transfer cannot archive tasks'))
        require(correction['operation'] == 'reopen' and correction['tasks'] == request['actions']['reopen'] and
                correction['reason'] == normalize_reason(reason) and correction['source'] == 'recorded',
                'compound correction disagrees with explicit intent')
    if child is not None:
        validate_planning(child, known)
        require(child['targets'] == companion['targets'] and child['changes'] == changes and
                child['reason'] == companion['reason'] and child['request_id'] is None and child['kind'] == 'transition',
                'compound planning child disagrees with explicit intent')
        source = child['source_context']
        require(source.get('composition') == dict(transfer_id=event['operation_id'],
                                                  correction_reason=reason if correction else None) and
                source['correction_id'] == (correction['operation_id'] if correction else None) and
                all(source[key] == event[key] for key in ('before_tasks', 'after_tasks')),
                'compound planning association disagrees with its transfer')
        native = child['actions']['requested']
        require(all(native[k] == request['actions'][k] for k in ('reopen', 'clear_selection', 'cancel_deferrals')) and
                set(native['acknowledge_gates']) <= set(request['actions']['acknowledge_gates']),
                'compound planning child has different associated actions')
        for ident, change in changes.items():
            if change['changed'] and change['after'] == 'planned':
                require(ident in event['memberships'] and
                        child['placement'].get(ident) == (event['memberships'][ident]['after'] or 'group-only'),
                        'compound commitment lacks its explicit fresh placement')
    native_events = [row for row in (child, correction) if row is not None]
    identities = [event['operation_id'], *(row['operation_id'] for row in native_events)]
    require(len(set(identities)) == len(identities), 'compound operation identities collide')
    for row in native_events:
        require(row['recorded_at'] == event['recorded_at'] and row['head'] == event['head'],
                'compound child provenance differs from its publication')
    subjects = set(request['targets']) | set(changes)
    subjects.update(i for values in request['actions'].values() for i in values)
    if delivery and compound['version'] == 2:
        from .milestone_reorganization import subjects as delivery_subjects
        subjects.update(delivery_subjects(request['delivery']))
    _context(compound['cycle_context'], known)
    _context(compound['postconditions'], known, after=True)
    require(set(compound['cycle_context']) == subjects == set(compound['postconditions']),
            'compound cycle context omits or adds affected subjects')
    for ident, before in compound['cycle_context'].items():
        after = compound['postconditions'][ident]
        reopened = ident in request['actions']['reopen']
        require(before['cycles'] == after['completion_cycles'] and
                before['lifecycle_count'] + int(reopened) == after['lifecycle_count'] and
                (before['complete'] is True and after['complete'] is False if reopened else
                 before['complete'] == after['complete']), 'compound operation rewrites completion context')
        if reopened:
            require(correction['completion_counts'][ident] == before['completion_count'],
                    'compound correction lost its captured completion count')
        if ident in request['actions']['clear_selection']:
            require(after['selection'] is None, 'compound selection was not cleared')
        if ident in request['actions']['cancel_deferrals']:
            require(after['deferral'] is None, 'compound hold was not cancelled')
        if ident in changes and changes[ident]['after'] != 'planned':
            require(not after['complete'] and all(after[k] is None for k in ('membership', 'selection', 'deferral')),
                    'compound off-plan target retains implementation eligibility')
        if ident in event['memberships']:
            membership = after['membership']
            actual = None if membership is None else {key: membership[key] for key in ('sequence', 'position')}
            require(actual == event['memberships'][ident]['after'], 'compound membership and postconditions differ')
        if child is not None and ident in child['source_context']['postconditions']:
            require(after == child['source_context']['postconditions'][ident], 'compound planning postconditions differ')
    require(delivery or any(v['before'] != v['after'] for v in event['sequences'].values()) or changed or correction,
            'a no-op cannot record a compound transfer')


def validate_associations(state, known, seen):
    """Finalized children exist exactly; pending children do not exist yet."""
    events = state['sequence_transfers']
    parents = {row['operation_id']: row for row in events}
    used = set()
    for event in events:
        compound = event.get('composition')
        if compound is None:
            continue
        for key, history in (('planning_event', 'planning_events'), ('correction_event', 'lifecycle')):
            child = compound[key]
            if child is not None:
                require(child['operation_id'] not in used and
                        [row for row in state[history] if row['operation_id'] == child['operation_id']] == [child],
                        'compound child differs from retained native history')
                used.add(child['operation_id'])
        for ident, effect in compound['actions']['cancel_deferrals'].items():
            history = [row for row in state['deferral_events'] if row['task'] == ident]
            count = compound['postconditions'][ident]['deferral_count']
            require(0 < count <= len(history) and history[count - 1] == dict(
                        task=ident, operation='undefer', recorded_at=event['recorded_at'],
                        head=event['head'], record=effect['before']),
                    'compound cancellation differs from retained deferral history')
        for ident, context in compound['postconditions'].items():
            require(context['selection_count'] <= sum(r['task'] == ident for r in state['selections']) and
                    context['deferral_count'] <= sum(r['task'] == ident for r in state['deferral_events']) and
                    context['lifecycle_count'] <= sum(ident in r['tasks'] for r in state['lifecycle']),
                    'compound postconditions refer to missing history')
    for child in state['planning_events']:
        association = child['source_context'].get('composition')
        if association:
            parent = parents.get(association['transfer_id'])
            require(parent is not None and parent.get('composition', {}).get('planning_event') == child,
                    'native planning child has no matching compound transfer')
    pending = state.get('pending_transfer')
    if pending and 'composition' in pending['event']:
        for key in ('planning_event', 'correction_event'):
            child = pending['event']['composition'][key]
            if child:
                require(child['operation_id'] not in seen, 'pending compound child is already recorded')
                seen.add(child['operation_id'])


def validate_evidence(state, journal):
    """Bind compound context to real retained cycles, including pending intent.

    A transfer is never completion evidence. Captured contexts are prefixes of
    the journal, not a replacement journal or a claim that work succeeded again.
    """
    events = list(state.get('sequence_transfers', []))
    if state.get('pending_transfer'):
        events.append(state['pending_transfer']['event'])
    for event in events:
        compound = event.get('composition')
        if compound is None:
            continue
        for contexts, key in ((compound['cycle_context'], 'cycles'),
                              (compound['postconditions'], 'completion_cycles')):
            for ident, context in contexts.items():
                actual = [record.cycle for record in journal.by_task.get(ident, ())]
                captured = context[key]
                require(len(captured) <= len(actual) and actual[:len(captured)] == captured,
                        f'{ident}: compound transfer refers to missing or reordered completion history')

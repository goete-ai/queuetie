"""Schema-9 transfer receipts and local sequence-generation invalidation.

Receipts are administrative history, not implementation evidence. Pending edits
are never trusted as an edit program: recovery rebuilds them from their request.
"""
from __future__ import annotations

from copy import deepcopy
from datetime import datetime
import json
import marshal
import re

from .catalogue import ID
from .completion_state import digest
from .errors import TaskError, require
from .history import commit_id
from .sequences import SEQUENCE_ID
from .sequence_transfers import affected_sequences, membership_lists, normalize_request

EVENT_FIELDS = frozenset({'operation', 'operation_id', 'request_id', 'recorded_at', 'head',
                           'request', 'sequences', 'memberships', 'before_tasks', 'after_tasks',
                           'revision', 'post_revision', 'completion_evidence'})
PENDING_FIELDS = frozenset({'schema', 'event', 'edits', 'inputs', 'state_sha256', 'files', 'intent_sha256'})


def hash_data(value):
    return digest(json.dumps(value, ensure_ascii=False, sort_keys=True,
                             separators=(',', ':'), allow_nan=False).encode('utf-8'))


def state_digest(state):
    value = deepcopy(state)
    value['pending_transfer'] = None
    return hash_data(value)


def intent_digest(receipt):
    return hash_data({key: value for key, value in receipt.items() if key != 'intent_sha256'})


def upgrade(tracker, journal):
    from .disposition_state import upgrade as upgrade_planning
    state = upgrade_planning(tracker, journal)
    state['schema'] = max(9, state['schema'])
    state.setdefault('sequence_transfers', [])
    state.setdefault('pending_transfer', None)
    state.setdefault('sequence_epochs', {'sequences': {}, 'tasks': {}})
    return state


def advance_epochs(state, before, after):
    """Keep ABA edits visible, including legacy sequence add/edit/remove operations.

    Invalidation is local, retained for removed containers, and never a planning
    decision. Older projects are not upgraded by unrelated legacy authoring.
    """
    result = deepcopy(state)
    if result['schema'] < 9:
        return result
    epochs = result['sequence_epochs']
    touched = set()
    for name in dict.fromkeys([*before.sequences, *after.sequences]):
        old, new = before.sequences.get(name), after.sequences.get(name)
        def context(sequence):
            return None if sequence is None else (sequence.title, sequence.description, sequence.items)
        if context(old) != context(new):
            epochs['sequences'][name] = epochs['sequences'].get(name, 0) + 1
            touched.update(old.items if old else ())
            touched.update(new.items if new else ())
    for ident in touched:
        epochs['tasks'][ident] = epochs['tasks'].get(ident, 0) + 1
    return result


def track_sequence_edit(before, after):
    """Return an updated legacy-authoring proposal without touching the caller."""
    from .operations import _updated
    state = advance_epochs(after.state, before, after)
    return after if state == after.state else _updated(after, state=state)


def _hex(value, count=64):
    return isinstance(value, str) and re.fullmatch(r'[0-9a-f]{' + str(count) + '}', value) is not None


def _text(value):
    require(isinstance(value, str) and '\0' not in value and not any(0xD800 <= ord(c) <= 0xDFFF for c in value),
            'invalid sequence-transfer text')


def _ids(value, known):
    require(isinstance(value, list) and all(isinstance(i, str) and re.fullmatch(ID, i) and i in known for i in value)
            and len(set(value)) == len(value), 'invalid sequence-transfer identity list')


def _retained_identity(event):
    """Locate a rejected retained event by identity only, never by its content (01.18)."""
    operation, key = event.get('operation_id'), event.get('request_id')
    return dict(operation_id=operation if _hex(operation, 32) else None,
                request_id=key if isinstance(key, str) and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._:-]*', key) else None,
                position=None)


def validate_event(event, known):
    require(isinstance(event, dict) and set(event) in (EVENT_FIELDS, EVENT_FIELDS | {'composition'},
            EVENT_FIELDS | {'bulk'}, EVENT_FIELDS | {'bulk','composition'}), 'invalid sequence-transfer event fields')
    require(event['operation'] == 'sequence_transfer' and _hex(event['operation_id'], 32) and
            event['completion_evidence'] is False, 'invalid sequence-transfer event identity or evidence')
    stamp = event['recorded_at']
    require(isinstance(stamp, str) and re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}\+00:00', stamp),
            'invalid sequence-transfer timestamp')
    try:
        datetime.fromisoformat(stamp)
    except ValueError as error:
        raise TaskError('invalid sequence-transfer timestamp') from error
    require(event['head'] is None or commit_id(event['head']), 'invalid sequence-transfer commit')
    require(all(_hex(event[key]) for key in ('before_tasks', 'after_tasks', 'revision', 'post_revision')) and
            event['before_tasks'] != event['after_tasks'], 'invalid sequence-transfer generation identities')
    request = event['request']
    if 'bulk' in event:
        from .bulk_state import validate_event as validate_bulk
        validate_bulk(event, known)
        if not request: return
    def resolve(ident):
        require(isinstance(ident, str) and re.fullmatch(ID, ident) and ident in known,
                'invalid retained sequence-transfer target')
        return ident
    def sequence(name):
        require(isinstance(name, str) and re.fullmatch(SEQUENCE_ID, name), 'invalid retained sequence name')
    try:
        normalized = normalize_request(request, resolve, sequence, retained=True)
    except TaskError as error:
        where = _retained_identity(event)
        raise TaskError(f"invalid retained sequence-transfer request in operation {where['operation_id']} "
                        f"(request {where['request_id']}): {error}",
                        details=dict(where, cause=error.code, reason=error.details.get('reason'))) from error
    require(normalized == request and event['request_id'] == request['request_id'] and
            not any(i.startswith('G') for i in request['targets']) and
            ('composition' in event or request['planning'] is None and not any(request['actions'].values())), 'noncanonical or unsupported retained sequence-transfer request')
    require('delivery' not in request or 'composition' in event, 'delivery requires its native compound evidence')
    sequences = event['sequences']
    require(isinstance(sequences, dict) and set(sequences) == affected_sequences(request),
            'sequence-transfer receipt omits or adds affected containers')
    old, new = {}, {}
    for name, pair in sequences.items():
        sequence(name)
        require(isinstance(pair, dict) and set(pair) == {'before', 'after'}, 'invalid sequence-transfer lists')
        _ids(pair['before'], known)
        _ids(pair['after'], known)
        old[name], new[name] = pair['before'], pair['after']
        if old[name] and old[name][-1].startswith('G'):
            require(new[name] and new[name][-1] == old[name][-1], 'transfer receipt changed a closing gate')
    for lists in (old, new):
        flat = [ident for items in lists.values() for ident in items]
        require(len(flat) == len(set(flat)), 'duplicate membership in sequence-transfer receipt')
    require('composition' in event or any(old[name] != new[name] for name in old), 'no-op cannot record a sequence transfer')
    try:
        expected = membership_lists(old, request)
    except (TaskError, KeyError) as error:
        raise TaskError('invalid retained sequence-transfer insertion') from error
    require(expected == new, 'sequence-transfer receipt differs from ordered membership algebra')
    memberships = event['memberships']
    require(isinstance(memberships, dict) and set(memberships) == set(request['targets']),
            'invalid sequence-transfer membership subjects')
    def locate(lists, ident):
        return next((dict(sequence=name, position=items.index(ident)) for name, items in lists.items()
                     if ident in items), None)
    for ident, pair in memberships.items():
        require(isinstance(pair, dict) and set(pair) == {'before', 'after'} and
                pair['before'] == locate(old, ident) == request['source'][ident] and
                pair['after'] == locate(new, ident), 'sequence-transfer receipt has stale membership assertions')

    if 'composition' in event:
        from .sequence_transfer_composition_state import validate_composition
        validate_composition(event, known)


# The last validated (snapshots, known) in this process. An event's checks depend
# only on its content and the identities it names, so any earlier validation of a
# byte-identical event against a subset of today's identities still holds (46.03).
_LAST_SETTLED = None


def validate_state(state, known, *, settled=None):
    """Validate transfer history and return what a derived state may reuse.

    The result is (snapshots, known): a marshal (version 2, no object
    references) snapshot of each validated settled event, taken now, and the
    identities they were checked against. Passed back as `settled`, an event
    whose snapshot is byte-identical at the same position was validated against
    a subset of today's identities. Event checks only require named identities
    to be known, so it stays valid and is not checked again; any difference,
    including spelling or key order, validates it again. History-wide checks
    (identities, request keys, associations) always run.
    """
    events, epochs = state['sequence_transfers'], state['sequence_epochs']
    require(isinstance(events, list), 'sequence_transfers must be an ordered history')
    require(isinstance(epochs, dict) and set(epochs) == {'sequences', 'tasks'}, 'invalid sequence epoch fields')
    for kind, pattern in (('sequences', SEQUENCE_ID), ('tasks', ID)):
        require(isinstance(epochs[kind], dict) and all(
            isinstance(key, str) and re.fullmatch(pattern, key) and type(value) is int and value > 0 and
            (kind != 'tasks' or key in known) for key, value in epochs[kind].items()), 'invalid sequence epochs')
    pending_ops = [op for op in ('completion', 'removal', 'lifecycle', 'planning', 'transfer')
                   if state.get('pending_' + op) is not None]
    require(len(pending_ops) <= 1, 'conflicting publication receipts', code='conflict')
    seen = {row['cycle'] for rows in state.get('completions', {}).values() for row in rows}
    seen.update(row['operation_id'] for row in state.get('lifecycle', []) if row['operation_id'] is not None)
    seen.update(row['operation_id'] for row in state.get('notes', []))
    seen.update(row['operation_id'] for row in state.get('planning_events', []))
    keys = {row['request_id'] for row in [*state.get('notes', []), *state.get('planning_events', [])]
            if row['request_id'] is not None}
    global _LAST_SETTLED
    if settled is None:
        settled = _LAST_SETTLED
    previous = settled[0] if settled is not None and settled[1] <= known else ()
    snapshots = []
    def event_check(event, pending_known=known, *, index=None):
        if index is not None:
            snapshots.append(marshal.dumps(event, 2))
        if index is None or index >= len(previous) or snapshots[index] != previous[index]:
            try:
                validate_event(event, pending_known)
            except TaskError as error:
                if 'position' in error.details:  # locate a rejected retained request
                    error.details['position'] = 'pending' if index is None else index
                raise
        require(event['operation_id'] not in seen, 'duplicate sequence-transfer operation ID')
        seen.add(event['operation_id'])
        key = event['request_id']
        require(key is None or key not in keys, 'duplicate project request ID in sequence transfers')
        if key is not None:
            keys.add(key)
    for index, event in enumerate(events):
        event_check(event, index=index)
    from .sequence_transfer_composition_state import validate_associations
    # Validate the pending shape below before traversing its optional children.
    if state['pending_transfer'] is None:
        validate_associations(state, known, seen)
    result = (snapshots, set(known))
    _LAST_SETTLED = result
    pending = state['pending_transfer']
    if pending is None:
        return result
    require(isinstance(pending, dict) and set(pending) == PENDING_FIELDS and
            type(pending['schema']) is int and pending['schema'] in (1, 2, 3), 'invalid pending sequence-transfer fields')
    pending_known = known
    if pending['schema'] == 3:
        from .bulk_state import validate as validate_bulk
        require(isinstance(pending['event'], dict) and 'bulk' in pending['event'], 'bulk receipt omits its intent')
        validate_bulk(pending['event']['bulk'])
        pending_known = set(known) | set(pending['event']['bulk']['created_ids'].values())
    event_check(pending['event'], pending_known)
    delivery = 'delivery' in pending['event']['request']
    require(pending['schema'] == (3 if 'bulk' in pending['event'] else 2 if delivery else 1), 'transfer receipt schema differs from its intent')
    require(isinstance(pending['files'], dict) and
            set(pending['files']) == {'tasks', 'todo', 'done', 'state', 'policy'} and
            all(isinstance(v, str) for v in pending['files'].values()), 'invalid sequence-transfer path bindings')
    require(isinstance(pending['inputs'], dict) and bool(pending['inputs']), 'invalid sequence-transfer input bindings')
    for path, identity in pending['inputs'].items():
        _text(path)
        require(path and (identity is None or _hex(identity)), 'invalid sequence-transfer input identity')
    require(_hex(pending['state_sha256']) and _hex(pending['intent_sha256']), 'invalid transfer receipt digests')
    edits = pending['edits']
    require(isinstance(edits, list) and bool(edits), 'invalid sequence-transfer localized edits')
    end = 0
    for edit in edits:
        require(isinstance(edit, dict) and set(edit) == {'start', 'before', 'after'} and
                type(edit['start']) is int and edit['start'] >= end, 'invalid sequence-transfer edit offset')
        _text(edit['before'])
        _text(edit['after'])
        require((delivery or pending['schema'] == 3 or bool(edit['before']) and bool(edit['after'])) and edit['before'] != edit['after'],
                'invalid sequence-transfer edit text')
        end = edit['start'] + len(edit['before'])
    require(intent_digest(pending) == pending['intent_sha256'], 'sequence-transfer intent digest mismatch')
    require(state_digest(state) == pending['state_sha256'], 'state changed after interrupted sequence transfer', code='conflict')

    validate_associations(state, pending_known, seen)
    return result

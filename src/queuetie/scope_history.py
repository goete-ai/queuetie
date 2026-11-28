"""Scope membership history (state schema 11; docs/SCOPE-HISTORY.md).

One hook in native publication compares the membership of the generation being
published with the membership the history records and appends one event per
difference. History starts lazily, at the first native write that changes
membership, with an observation snapshot; nothing earlier is reconstructed.
Readers never upgrade.
"""
from copy import deepcopy
import json
import re
from types import SimpleNamespace
import uuid

from .catalogue import ID, read_tasks
from .errors import require
from .history import commit_id
from .milestones import read_milestones
from .releases import read_releases
from .sequences import read_sequences

KINDS = ('project', 'label', 'sequence', 'milestone', 'release')
LEDGERS = ('planning_events', 'lifecycle', 'sequence_transfers')
PENDING = ('completion', 'removal', 'lifecycle', 'planning', 'transfer', 'claim')
UNATTRIBUTED = {'operation': 'unattributed', 'operation_id': None}
_TIME = re.compile(r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}\+00:00')
_TOKEN = re.compile(r'[a-z][a-z0-9]*(?:-[a-z0-9]+)*')
_OPERATION = re.compile(r'[a-z][a-z0-9_-]*')
# Kinds a `renamed` event may carry (47.04 releases; 47.05 milestones and sequences).
RENAMED_KINDS = ('release', 'milestone', 'sequence')
RENAMED_SCHEMA = 13  # the first state schema that may hold a `renamed` event


def _key(member):
    return json.dumps(member, sort_keys=True) if isinstance(member, dict) else member


def membership(tasks, sequences, milestones, releases):
    """Every scope's members as {(kind, name): {key: member}}; empty scopes are absent."""
    result = {('project', None): {ident: ident for ident in tasks}}
    for ident, task in tasks.items():
        for label in task.labels:
            result.setdefault(('label', label), {})[ident] = ident
    for kind, scopes in (('sequence', sequences), ('milestone', milestones)):
        for name, scope in scopes.items():
            if scope.items:
                result[(kind, name)] = {item: item for item in scope.items}
    for name, release in releases.items():
        if release.commitments:
            result[('release', name)] = {_key(row): dict(row) for row in release.commitments}
    return {scope: members for scope, members in result.items() if members}


def text_membership(config, text):
    tasks = read_tasks(config.tasks, text=text)
    return tasks, membership(tasks, read_sequences(text), read_milestones(text), read_releases(text))


def tracker_membership(tracker):
    return membership(tracker.tasks, tracker.sequences, tracker.milestones, tracker.releases)


def _snapshot(scopes):
    stored = {'project': sorted(scopes.get(('project', None), {}))}
    for kind in KINDS[1:]:
        stored[kind] = {name: [members[k] for k in sorted(members)]
                        for (scope_kind, name), members in sorted(scopes.items(), key=lambda p: p[0][1] or '')
                        if scope_kind == kind}
    return stored


def _restore(stored):
    scopes = {}
    if stored['project']:
        scopes[('project', None)] = {ident: ident for ident in stored['project']}
    for kind in KINDS[1:]:
        for name, members in stored[kind].items():
            scopes[(kind, name)] = {_key(m): deepcopy(m) for m in members}
    return scopes


def renamed(scopes, renames):
    """Membership with every renamed scope moved to its new name, all pairs at once (47.04).

    A pair of an empty scope moves nothing: empty scopes are absent from membership.
    Release commitments naming a renamed milestone name its new name (47.05), as
    the rename rewrites them in the catalogue, so they are neither removed nor added.
    """
    result = dict(scopes)
    moved = {(r['kind'], r['to']): result.pop((r['kind'], r['from'])) for r in renames
             if (r['kind'], r['from']) in result}
    result.update(moved)
    milestones = {r['from']: r['to'] for r in renames if r['kind'] == 'milestone'}
    if milestones:
        for key, members in list(result.items()):
            if key[0] == 'release' and any(m.get('milestone') in milestones for m in members.values()):
                remapped = {}
                for member in members.values():
                    if member.get('milestone') in milestones:
                        member = {**member, 'milestone': milestones[member['milestone']]}
                    remapped[_key(member)] = member
                result[key] = remapped
    return result


def lineage(history, start, end=None):
    """{(kind, name at `end`): name at `start`} for scopes renamed between two positions."""
    mapping = {}
    for event in history['events'][start:end]:
        if event['change'] == 'renamed':
            current = {(kind, to): origin for (kind, to), origin in mapping.items()}
            step = {}
            for row in event['renames']:
                step[(row['kind'], row['to'])] = current.pop((row['kind'], row['from']), row['from'])
            current.update(step)
            mapping = current
    return {key: origin for key, origin in mapping.items() if origin != key[1]}


def replay(history, *, until=None):
    """Membership at a position (default: the latest); position 0 is the observation start."""
    scopes = _restore(history['start']['membership'])
    for event in history['events']:
        if until is not None and event['position'] > until:
            break
        if event['change'] == 'record':
            continue
        if event['change'] == 'renamed':
            scopes = renamed(scopes, event['renames'])
            continue
        scope = (event['scope']['kind'], event['scope']['name'])
        member = event['commitment'] if scope[0] == 'release' else event['task']
        if event['change'] == 'added':
            scopes.setdefault(scope, {})[_key(member)] = deepcopy(member)
        else:
            scopes[scope].pop(_key(member))
            if not scopes[scope]:
                del scopes[scope]
    return scopes


def differences(before, after):
    """Membership changes in a stable order: removals, then additions, by kind, scope and member."""
    rows = []
    for change, old, new in (('removed', before, after), ('added', after, before)):
        for scope, members in old.items():
            other = new.get(scope, {})
            rows.extend((KINDS.index(scope[0]), change == 'added', scope[1] or '', key, change, scope, members[key])
                        for key in members if key not in other)
    return [row[4:] for row in sorted(rows, key=lambda row: row[:4])]


def _task_snapshot(tasks):
    """Each live task's completion, gate flag and disposition, compactly: lists, and only non-planned dispositions."""
    return dict(done=sorted(i for i, t in tasks.items() if t.done), gates=sorted(i for i, t in tasks.items() if t.gate),
                dispositions={i: t.disposition for i, t in sorted(tasks.items()) if t.disposition != 'planned'})


def _ledgers(state):
    return {**{name: len(state.get(name) or []) for name in LEDGERS},
            'completions': {task: len(rows) for task, rows in sorted((state.get('completions') or {}).items())}}


def _record_key(record):
    return json.dumps(record, sort_keys=True)


def _unreferenced(state, history):
    """Ledger records written after the observation start that no `record` event places yet."""
    start = history['start']['ledgers']
    seen = {_record_key(e['record']) for e in history['events'] if e['change'] == 'record'}
    found = []
    for name in LEDGERS:
        for row in (state.get(name) or [])[start[name]:]:
            if row.get('operation_id') is not None:
                found.append(({'ledger': name, 'operation_id': row['operation_id']}, row.get('operation')))
    for task, rows in sorted((state.get('completions') or {}).items()):
        for row in rows[start['completions'].get(task, 0):]:
            found.append(({'ledger': 'completions', 'task': task, 'cycle': row['cycle']}, 'done'))
    return [(record, operation) for record, operation in found if _record_key(record) not in seen]


def _pending(state):
    return any(state.get('pending_' + op) for op in PENDING)


def _upgrade(state, journal):
    if state['schema'] < 10:
        from .claim_state import upgrade
        # The journal only counts completions for archives that predate schema 5;
        # a project without one (or without such archives) never needs it.
        needed = state['schema'] < 5 and state.get('removed')
        state = upgrade(SimpleNamespace(state=state), journal() if needed else None)
    upgraded = deepcopy(state)
    upgraded['schema'] = max(11, upgraded['schema'])
    return upgraded


def record_publication(tracker, files, outputs, operation=None, *, decoded=None, renames=None):
    """Return outputs whose final task state carries this publication's scope events.

    Intermediate receipt generations are left exactly as written; their final
    publication (or recovery through sync) records the change. The final state
    is updated in place on the tracker, which already describes the generation.
    `decoded`, when given, receives {final state text: its state} for later
    read-only use in the same publication, so that text is not decoded again.
    A final state given as a `ProposedState` is used without decoding, and a
    recorded state is returned as one, for the publication to encode once.
    `renames`, from a native rename, carries scopes to their new names (47.04).
    """
    decoded = {} if decoded is None else decoded
    config = tracker.config
    if files.get(config.state) is None or files.get(config.tasks) is None:
        return outputs  # initialization; no generation to observe yet
    from .state_storage import decode_state, ProposedState
    indexes = [i for i, (path, _) in enumerate(outputs) if path == config.state]
    final = outputs[indexes[-1]][1] if indexes else None
    if isinstance(final, ProposedState):
        state = final.state  # the caller's object, not encoded yet (46.05)
    elif indexes:
        state = decode_state(final.encode('utf-8'), 'proposed state')
        decoded[final] = state
    else:
        state = tracker.state
    if _pending(state):
        return outputs
    old_text = files[config.tasks].decode('utf-8')
    new_text = next((text for path, text in reversed(outputs) if path == config.tasks), old_text)
    if state.get('scope_history') is None and new_text == old_text:
        return outputs
    if state.get('scope_history') is None:
        state = deepcopy(state)  # starting history may upgrade it in place; advance() copies otherwise
    state, changed = advance(tracker, files, state, operation=operation, outputs=outputs, renames=renames)
    if not changed:
        return outputs
    tracker.state = state
    decoded.clear()
    outputs = list(outputs)
    # The publication encodes the recorded state once, as the canonical encoding.
    if indexes:
        outputs[indexes[-1]] = (config.state, ProposedState(state))
    else:
        outputs.append((config.state, ProposedState(state)))
    # Publish the catalogue before the state that records it, so an interruption
    # leaves the change to be recorded (as unattributed) rather than recorded early.
    catalogue = max((i for i, (path, _) in enumerate(outputs) if path == config.tasks), default=-1)
    final = max(i for i, (path, _) in enumerate(outputs) if path == config.state)
    if final < catalogue:
        outputs.insert(catalogue, outputs.pop(final))
    return outputs


def advance(tracker, files, state, *, operation=None, outputs=(), start=False, renames=None):
    """Return (state, changed) with the history brought up to `tracker`'s generation.

    The old generation is the published one in `files`. With `start`, a project
    without history starts its observation even if no membership changes (an
    explicit history write such as recording a baseline); a legacy state that
    cannot carry schema 11 is then refused rather than left as it is.
    With `renames`, one `renamed` event carries the renamed scopes to their new
    names before membership differences are compared, so a rename is not a
    removal and an addition (state schema 13).
    """
    from .state_storage import decode_state
    config = tracker.config
    history = state.get('scope_history')
    observed = history is not None  # whether a history existed before this write
    after = tracker_membership(tracker)
    old_text = files[config.tasks].decode('utf-8')
    # An unchanged catalogue has the tracker's own tasks and membership.
    old_tasks, before = ((tracker.tasks, after) if old_text == tracker.catalogue_text
                         else text_membership(config, old_text))
    if history is None and before == after and not start:
        return state, False
    old_states = []

    def old_state():
        # Decoded only when the history starts or the published generation drifted.
        if not old_states:
            old_states.append(decode_state(files[config.state], str(config.state)))
        return old_states[0]

    def journal():
        from .validation import validate_journal
        combined = dict(files)
        combined.update({path: text.encode('utf-8') for path, text in outputs if path != config.state})
        return validate_journal(tracker, combined[config.done])

    when = dict(recorded_at=_stamp(tracker.now), head=tracker.head)
    adopting = history is None and state['schema'] < 10
    if history is None:
        state = _upgrade(state, journal)
        # Upgrading a pre-schema-5 state synthesizes lifecycle rows for archived
        # removals; they describe the past and precede the observation.
        ledgers = _ledgers(old_state())
        lifecycle = state['lifecycle'][ledgers['lifecycle']:]
        ledgers['lifecycle'] += next((i for i, row in enumerate(lifecycle) if row.get('source') != 'archive'),
                                     len(lifecycle))
        history = dict(history_id=uuid.uuid4().hex, start=dict(
            **when, membership=_snapshot(before),
            tasks=_task_snapshot(old_tasks),
            ledgers=ledgers), events=[])
        recorded = before
    else:
        state = deepcopy(state)
        history = state['scope_history']
        recorded = replay(history)
    records = _unreferenced(state, history)
    cause = dict(operation=operation or next((op for _, op in records if op), None) or 'write',
                 operation_id=None)
    ids = {r['operation_id'] for r, _ in records if 'operation_id' in r}
    if len(ids) == 1:
        cause['operation_id'] = ids.pop()
    # Differences the old generation already showed were not made by this write
    # (a hand edit, or an interrupted earlier publication), unless the old state
    # is this operation's own receipt, whose final step is publishing now.
    renames = [dict(kind=r['kind'], to=r['to'], **{'from': r['from']}) for r in renames or ()]
    # A rename always changes the catalogue. If the published catalogue already is
    # this generation, an interrupted publication wrote it before this state: the
    # rename applies to the recorded history, not to the published membership,
    # and a history that only starts now already observes the new names.
    written = bool(renames) and old_text == tracker.catalogue_text
    events = []
    if written and observed:
        events.append(('renamed', None, renames, cause))
        recorded = renamed(recorded, renames)
    drifted = differences(recorded, before)
    drift = (UNATTRIBUTED if not _pending(old_state()) else cause) if drifted else None
    events += [(change, scope, member, drift) for change, scope, member in drifted]
    if renames and not written:
        events.append(('renamed', None, renames, cause))
        before = renamed(before, renames)
    events += [(change, scope, member, cause) for change, scope, member in differences(before, after)]
    started = 'scope_history' not in state
    if not events and not records and not started:
        return state, False
    rows = history['events']
    for change, scope, member, reason in events:
        if change == 'renamed':
            rows.append(dict(position=len(rows) + 1, **when, change=change,
                             renames=[{'kind': r['kind'], 'from': r['from'], 'to': r['to']} for r in member],
                             cause=dict(reason)))
            continue
        rows.append(dict(position=len(rows) + 1, **when, scope=dict(kind=scope[0], name=scope[1]), change=change,
                         **({'commitment': member} if scope[0] == 'release' else {'task': member}),
                         cause=dict(reason)))
    if any(change == 'renamed' for change, *_ in events):
        state['schema'] = max(RENAMED_SCHEMA, state['schema'])
        state.setdefault('baselines', [])
    for record, _ in records:
        rows.append(dict(position=len(rows) + 1, **when, change='record', record=record, cause=dict(cause)))
    state['scope_history'] = history
    if adopting and not _adoptable(tracker, state):
        require(not start, 'scope history cannot start: legacy records need reconciliation first '
                '(for example, off-plan metadata without a planning decision)', code='conflict',
                details={'reason': 'history_unavailable'})
        return state, False
    return state, True


def _adoptable(tracker, state):
    """Whether older records survive the stricter schemas that schema 11 implies.

    A legacy state can hold records that schemas 6 to 10 validate more strictly
    (for example, off-plan metadata without a planning decision). Such a project
    stays legacy, as other writers leave it, until its records are reconciled.
    """
    from .errors import TaskError
    from .tracker import Tracker
    try:
        Tracker(tracker.root, include_optional=tracker.include_optional, config=tracker.config,
                policy=(tracker.optional_policy, tracker.policy_bytes), state=deepcopy(state),
                catalogue_text=tracker.catalogue_text, _head=tracker.head, _today=tracker.today, _now=tracker.now)
    except TaskError:
        return False
    return True


def _stamp(now):
    from .claim_state import stamp
    return stamp(now)


def validate_state(state):
    """Strictly validate schema 11's history, including that its events replay."""
    history = state.get('scope_history')
    require(isinstance(history, dict) and set(history) == {'history_id', 'start', 'events'},
            'invalid scope history fields')
    require(isinstance(history['history_id'], str) and re.fullmatch(r'[0-9a-f]{32}', history['history_id']),
            'invalid scope history ID')
    start = history['start']
    require(isinstance(start, dict) and set(start) == {'recorded_at', 'head', 'membership', 'tasks', 'ledgers'},
            'invalid scope history observation start')
    _when(start, 'observation start')
    stored = start['membership']
    require(isinstance(stored, dict) and set(stored) == set(KINDS), 'invalid observation membership')
    require(isinstance(stored['project'], list) and _ids(stored['project']) and
            stored['project'] == sorted(set(stored['project'])), 'invalid observation project membership')
    for kind in KINDS[1:]:
        require(isinstance(stored[kind], dict), f'invalid observation {kind} membership')
        for name, members in stored[kind].items():
            _scope_name(kind, name)
            require(isinstance(members, list) and members, f'invalid observation {kind} {name} membership')
            for member in members:
                _member(kind, member)
            keys = [_key(m) for m in members]
            require(keys == sorted(set(keys)), f'invalid observation {kind} {name} membership')
    tasks, project = start['tasks'], set(stored['project'])
    require(isinstance(tasks, dict) and set(tasks) == {'done', 'gates', 'dispositions'} and
            all(isinstance(tasks[k], list) and tasks[k] == sorted(set(tasks[k])) and set(tasks[k]) <= project
                for k in ('done', 'gates')) and
            tasks['gates'] == sorted(i for i in project if i.startswith('G')) and
            isinstance(tasks['dispositions'], dict) and set(tasks['dispositions']) <= project and
            all(isinstance(v, str) and v != 'planned' for v in tasks['dispositions'].values()),
            'invalid observation task snapshot')
    ledgers = start['ledgers']
    require(isinstance(ledgers, dict) and set(ledgers) == {*LEDGERS, 'completions'} and
            all(type(ledgers[n]) is int and 0 <= ledgers[n] <= len(state.get(n) or []) for n in LEDGERS) and
            isinstance(ledgers['completions'], dict) and
            all(type(c) is int and 0 <= c <= len(state['completions'].get(t, []))
                for t, c in ledgers['completions'].items()), 'invalid observation ledger lengths')
    require(isinstance(history['events'], list), 'invalid scope history events')
    scopes = _restore(stored)
    existing = _existing_records(state)
    referenced = set()
    for index, event in enumerate(history['events']):
        name = f'scope history event {index + 1}'
        require(isinstance(event, dict) and event.get('position') == index + 1, f'{name}: invalid position')
        _when(event, name)
        cause = event.get('cause')
        require(isinstance(cause, dict) and set(cause) == {'operation', 'operation_id'} and
                isinstance(cause['operation'], str) and _OPERATION.fullmatch(cause['operation']) and
                (cause['operation_id'] is None or isinstance(cause['operation_id'], str)), f'{name}: invalid cause')
        if event.get('change') == 'record':
            require(set(event) == {'position', 'recorded_at', 'head', 'change', 'record', 'cause'},
                    f'{name}: invalid record event fields')
            key = _record_key(event['record'])
            require(key in existing, f'{name}: references a missing ledger record')
            require(key not in referenced, f'{name}: references a ledger record twice')
            require(existing[key] >= _start_length(ledgers, event['record']),
                    f'{name}: references a record that precedes the observation start')
            referenced.add(key)
            continue
        if event.get('change') == 'renamed':
            require(state['schema'] >= RENAMED_SCHEMA, f'{name}: renamed events need state schema {RENAMED_SCHEMA}')
            require(set(event) == {'position', 'recorded_at', 'head', 'change', 'renames', 'cause'},
                    f'{name}: invalid renamed event fields')
            rows = event['renames']
            require(isinstance(rows, list) and rows and all(
                isinstance(r, dict) and set(r) == {'kind', 'from', 'to'} and r['kind'] in RENAMED_KINDS and
                isinstance(r['from'], str) and isinstance(r['to'], str) and _TOKEN.fullmatch(r['from']) and
                _TOKEN.fullmatch(r['to']) and r['from'] != r['to'] for r in rows), f'{name}: invalid renames')
            for field in ('from', 'to'):
                keys = [(r['kind'], r[field]) for r in rows]
                require(len(keys) == len(set(keys)), f'{name}: a scope is renamed twice')
            sources = {(r['kind'], r['from']) for r in rows}
            require(not any(scopes.get((r['kind'], r['to'])) and (r['kind'], r['to']) not in sources for r in rows),
                    f'{name}: renamed event does not follow the recorded membership')
            scopes = {key: members for key, members in renamed(scopes, rows).items() if members}
            continue
        scope = event.get('scope')
        require(isinstance(scope, dict) and set(scope) == {'kind', 'name'} and scope['kind'] in KINDS,
                f'{name}: invalid scope')
        if scope['kind'] == 'project':
            require(scope['name'] is None, f'{name}: invalid project scope')
        else:
            _scope_name(scope['kind'], scope['name'])
        field = 'commitment' if scope['kind'] == 'release' else 'task'
        require(set(event) == {'position', 'recorded_at', 'head', 'scope', 'change', field, 'cause'} and
                event['change'] in ('added', 'removed'), f'{name}: invalid membership event fields')
        _member(scope['kind'], event[field])
        members = scopes.setdefault((scope['kind'], scope['name']), {})
        present = _key(event[field]) in members
        require(present is (event['change'] == 'removed'),
                f'{name}: {event["change"]} event does not follow the recorded membership')
        if event['change'] == 'added':
            members[_key(event[field])] = event[field]
        else:
            del members[_key(event[field])]


def _existing_records(state):
    """Ledger record identity -> its index (for completions, per task)."""
    result = {}
    for name in LEDGERS:
        for index, row in enumerate(state.get(name) or []):
            if row.get('operation_id') is not None:
                result[_record_key({'ledger': name, 'operation_id': row['operation_id']})] = index
    for task, rows in state['completions'].items():
        for index, row in enumerate(rows):
            result[_record_key({'ledger': 'completions', 'task': task, 'cycle': row['cycle']})] = index
    return result


def _start_length(ledgers, record):
    if record['ledger'] == 'completions':
        return ledgers['completions'].get(record['task'], 0)
    return ledgers[record['ledger']]


def _when(row, name):
    require(isinstance(row.get('recorded_at'), str) and _TIME.fullmatch(row['recorded_at']),
            f'{name}: invalid timestamp')
    require(row.get('head') is None or commit_id(row['head']), f'{name}: invalid commit')


def _ids(values):
    return all(isinstance(v, str) and re.fullmatch(ID, v) for v in values)


def _scope_name(kind, name):
    require(isinstance(name, str) and (kind == 'label' and bool(name) or _TOKEN.fullmatch(name)),
            f'invalid {kind} scope name')


def _member(kind, member):
    if kind == 'release':
        require(isinstance(member, dict) and set(member) in ({'milestone'}, {'task'}, {'task', 'milestone'}) and
                all(isinstance(v, str) for v in member.values()), 'invalid release commitment in scope history')
    else:
        require(isinstance(member, str) and bool(member), f'invalid {kind} member in scope history')


def unrecorded(tracker):
    """Membership differences the history does not yet record (hand edits or interruptions)."""
    history = tracker.state.get('scope_history')
    if history is None:
        return []
    return differences(replay(history), tracker_membership(tracker))

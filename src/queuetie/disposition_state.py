"""Retained planning decisions and typed, recoverable publication intents.

TASKS metadata remains the current authority. These records describe decisions,
including their actual completion/correction context; they never certify work.
"""
from __future__ import annotations

from copy import deepcopy
from datetime import datetime
import json
import re

from .catalogue import ID
from .completion_state import digest
from .deferrals import validate_record
from .dispositions import DISPOSITIONS, validate_disposition
from .errors import TaskError, require
from .history import commit_id
from .sequences import SEQUENCE_ID

ACTION_KEYS = frozenset({'clear_selection', 'cancel_deferrals', 'detach',
                         'acknowledge_gates', 'reopen'})
REQUEST_FIELDS = frozenset({'targets', 'disposition', 'reason', 'actions', 'placement',
                            'amend_reason', 'request_id', 'include_optional'})
EVENT_FIELDS = frozenset({'operation', 'kind', 'operation_id', 'request_id', 'recorded_at',
                          'head', 'targets', 'changes', 'reason', 'actions', 'placement',
                          'cycle_context', 'source_context', 'completion_evidence'})
SOURCE_FIELDS = frozenset({'before_tasks', 'after_tasks', 'revision', 'request', 'impact',
                           'postconditions', 'correction_id'})
CREATION_FIELDS = frozenset({'title', 'description', 'priority', 'requires', 'after', 'unit',
                            'labels', 'aliases', 'parent', 'model_override', 'disposition'})
REQUEST_ID = r'[A-Za-z0-9][A-Za-z0-9._:-]*'


def _hex(value, length=64):
    return isinstance(value, str) and re.fullmatch('[0-9a-f]{' + str(length) + '}', value)


def _ids(value, known, name, *, empty=True):
    require(isinstance(value, list) and (empty or value) and
            all(isinstance(i, str) and re.fullmatch(ID, i) and i in known for i in value) and
            len(set(value)) == len(value), 'invalid planning ' + name)


def _text(value, name):
    require(isinstance(value, str) and '\0' not in value, 'invalid planning ' + name)
    try:
        value.encode('utf-8')
    except UnicodeError as error:
        raise TaskError('invalid planning ' + name) from error


def normalize_reason(value, *, optional=False):
    if value is None and optional:
        return None
    _text(value, 'reason')
    require(bool(value.strip()), 'planning requires a nonblank reason')
    return value.strip()


def validate_request_id(value, *, code='invalid_arguments'):
    require(value is None or isinstance(value, str) and re.fullmatch(REQUEST_ID, value),
            'planning request ID must be an ASCII token using letters, digits, dot, underscore, colon, or hyphen',
            code=code)


def state_digest(state):
    value = deepcopy(state)
    value['pending_planning'] = None
    return digest(json.dumps(value, sort_keys=True, ensure_ascii=False,
                             separators=(',', ':')).encode('utf-8'))


def intent_digest(receipt):
    value = {key: item for key, item in receipt.items() if key != 'intent_sha256'}
    return digest(json.dumps(value, sort_keys=True, ensure_ascii=False,
                             separators=(',', ':')).encode('utf-8'))


def upgrade(tracker, journal):
    """Upgrade only when an actual decision/intent is authored, preserving evidence."""
    from .lifecycle_state import upgrade as upgrade_lifecycle
    state = upgrade_lifecycle(tracker, journal)
    state['schema'] = max(8, state['schema'])
    state.setdefault('deferral_events', [])
    state.setdefault('notes', [])
    state.setdefault('planning_events', [])
    state.setdefault('pending_planning', None)
    return state


def cycle_context(tracker, journal, targets):
    """Capture actual retained positions; unknown legacy cycle IDs stay null."""
    return {ident: dict(completion_count=len(journal.by_task.get(ident, ())),
                        cycles=[entry.cycle for entry in journal.by_task.get(ident, ())],
                        lifecycle_count=sum(ident in e['tasks'] for e in tracker.state.get('lifecycle', [])),
                        complete=tracker.tasks[ident].done)
            for ident in targets}


def postconditions(tracker, journal, targets):
    result = {}
    for ident in targets:
        sequence = tracker.sequence_membership.get(ident)
        membership = (None if sequence is None else
                      dict(sequence=sequence, position=tracker.sequences[sequence].items.index(ident),
                           items=list(tracker.sequences[sequence].items)))
        selection = tracker.state['current']
        result[ident] = dict(complete=tracker.tasks[ident].done,
                            selection=deepcopy(selection if selection and selection['task'] == ident else None),
                            deferral=deepcopy(tracker.state['deferrals'].get(ident)), membership=membership,
                            selection_count=sum(e['task'] == ident for e in tracker.state['selections']),
                            deferral_count=sum(e['task'] == ident for e in tracker.state.get('deferral_events', [])),
                            lifecycle_count=sum(ident in e['tasks'] for e in tracker.state.get('lifecycle', [])),
                            completion_cycles=[entry.cycle for entry in journal.by_task.get(ident, ())])
    return result


def _selection(value, ident):
    require(isinstance(value, dict) and set(value) == {'task', 'reason', 'at_commit'} and
            value['task'] == ident and isinstance(value['reason'], str) and
            (value['at_commit'] is None or commit_id(value['at_commit'])),
            'invalid planning captured selection')
    _text(value['reason'], 'captured selection reason')


def _membership(value, *, name='sequence', items=False, known=None, ident=None):
    fields = {name, 'position'} | ({'items'} if items else set())
    require(isinstance(value, dict) and set(value) == fields and
            isinstance(value[name], str) and re.fullmatch(SEQUENCE_ID, value[name]) and
            type(value['position']) is int and value['position'] >= 0,
            'invalid planning captured membership')
    if items:
        _ids(value['items'], known, 'captured sequence items', empty=False)
        require(value['position'] < len(value['items']) and value['items'][value['position']] == ident,
                'inconsistent planning captured membership')


def _actions(value, known):
    require(isinstance(value, dict) and set(value) == ACTION_KEYS, 'invalid planning action fields')
    for key, targets in value.items():
        _ids(targets, known, key + ' targets')
        require(key != 'acknowledge_gates' or all(i.startswith('G') for i in targets),
                'planning gate scope action must identify gates')


def _placement(value, known, targets):
    require(isinstance(value, dict) and set(value) <= set(targets), 'invalid planning placement targets')
    for place in value.values():
        if place == 'group-only':
            continue
        _membership(place)


def validate_request(request, known):
    require(isinstance(request, dict) and REQUEST_FIELDS <= set(request) <=
            REQUEST_FIELDS | {'resolution', 'amend_resolution'}, 'invalid planning request fields')
    _ids(request['targets'], known, 'request targets', empty=False)
    validate_disposition(request['disposition'], name='planning request disposition')
    reason = normalize_reason(request['reason'], optional=True)
    require(reason == request['reason'], 'noncanonical planning request reason')
    validate_request_id(request['request_id'], code='invalid_data')
    require(type(request['amend_reason']) is bool and type(request['include_optional']) is bool,
            'invalid planning request options')
    _actions(request['actions'], known)
    _placement(request['placement'], known, request['targets'])
    if 'resolution' in request:
        from .resolutions import validate
        require(request['disposition'] == 'rejected', 'resolution requires rejected disposition')
        validate(request['resolution'], known, targets=request['targets'])
    if 'amend_resolution' in request:
        require(request['amend_resolution'] is True and 'resolution' in request,
                'invalid resolution amendment request')


def validate_creation(value):
    """A captured native add recipe is data, never an arbitrary source edit."""
    from .catalogue import validate_metadata
    from .operations import _description, _title
    from .text_input import CAPTURE_DESCRIPTION_MAX_BYTES
    require(isinstance(value, dict) and CREATION_FIELDS <= set(value) <= CREATION_FIELDS | {'test_guidance', 'resolution', 'request_id'},
            'invalid off-plan creation fields')
    _text(value['title'], 'creation title')
    _text(value['description'], 'creation description')
    require(len(value['description'].encode('utf-8')) <= CAPTURE_DESCRIPTION_MAX_BYTES,
            'native creation description exceeds its UTF-8 byte limit')
    require(_title(value['title']) == value['title'], 'noncanonical off-plan creation title')
    _description(value['description'])
    require(isinstance(value['disposition'], str) and value['disposition'] in ('unplanned', 'rejected'),
            'native capture requires unplanned or rejected disposition')
    require(isinstance(value['requires'], list) and isinstance(value['after'], list) and
            isinstance(value['labels'], list) and isinstance(value['aliases'], list),
            'invalid off-plan creation collection')
    metadata = {key: deepcopy(value[key]) for key in ('requires', 'after', 'priority', 'unit', 'disposition')}
    for key in ('labels', 'aliases'):
        if value[key]:
            metadata[key] = deepcopy(value[key])
    if 'test_guidance' in value:
        metadata['test_guidance'] = deepcopy(value['test_guidance'])
    for key in ('parent', 'model_override'):
        if value[key] is not None:
            metadata[key] = deepcopy(value[key])
    require(validate_metadata(metadata) == metadata, 'noncanonical off-plan creation metadata')
    if 'resolution' in value:
        require(value['disposition'] == 'rejected', 'creation resolution requires rejected disposition')
    if 'request_id' in value:
        require(value['disposition'] == 'rejected' and value['request_id'] is not None,
                'keyed creation requires rejected disposition')
        validate_request_id(value['request_id'], code='invalid_data')


def _effects(actions, known):
    require(isinstance(actions, dict) and set(actions) == {'requested', 'effects'},
            'invalid planning captured actions')
    _actions(actions['requested'], known)
    effects = actions['effects']
    require(isinstance(effects, dict) and set(effects) == ACTION_KEYS, 'invalid planning action effects')
    for key, rows in effects.items():
        require(isinstance(rows, dict) and set(rows) == set(actions['requested'][key]),
                'planning requested actions and captured effects disagree')
        for ident, effect in rows.items():
            require(isinstance(effect, dict) and set(effect) == {'before', 'after'},
                    'invalid planning action effect')
            before, after = effect['before'], effect['after']
            if key == 'clear_selection':
                _selection(before, ident)
                require(after is None, 'selection-clear must capture null after state')
            elif key == 'cancel_deferrals':
                validate_record(ident, before, history=True, tagged=True)
                require(after is None, 'hold cancellation must capture null after state')
            elif key == 'detach':
                _membership(before)
                require(after is None, 'detach must capture null after membership')
            elif key == 'acknowledge_gates':
                _ids(before, known, 'before gate scope')
                _ids(after, known, 'after gate scope')
                require(before != after, 'gate scope acknowledgement must record a change')
            else:
                require(before is True and after is False, 'planning reopen must capture checkbox correction')


def _cycles(value, name):
    require(isinstance(value, list) and all(v is None or _hex(v, 32) for v in value) and
            len([v for v in value if v is not None]) == len({v for v in value if v is not None}),
            'invalid planning ' + name)


def _context(value, known, *, after=False):
    require(isinstance(value, dict) and all(isinstance(i, str) and i in known for i in value),
            'invalid planning cycle context targets')
    fields = ({'complete', 'selection', 'deferral', 'membership', 'selection_count', 'deferral_count',
               'lifecycle_count', 'completion_cycles'}
              if after else {'completion_count', 'cycles', 'lifecycle_count', 'complete'})
    for ident, row in value.items():
        require(isinstance(row, dict) and set(row) == fields, 'invalid planning cycle context fields')
        require(type(row['complete']) is bool and type(row['lifecycle_count']) is int and row['lifecycle_count'] >= 0,
                'invalid planning captured lifecycle context')
        _cycles(row['completion_cycles' if after else 'cycles'], 'completion cycle identities')
        if not after:
            require(type(row['completion_count']) is int and row['completion_count'] == len(row['cycles']),
                    'invalid planning captured completion count')
        else:
            require(all(type(row[k]) is int and row[k] >= 0 for k in ('selection_count', 'deferral_count')),
                    'invalid planning captured eligibility history position')
            if row['selection'] is not None:
                _selection(row['selection'], ident)
            if row['deferral'] is not None:
                validate_record(ident, row['deferral'], history=True, tagged=True)
            if row['membership'] is not None:
                _membership(row['membership'], items=True, known=known, ident=ident)


def _json_data(value):
    """Captured impact is data, never an executable edit or an authority."""
    try:
        from .storage import decode_json
        decode_json(json.dumps(value, ensure_ascii=False, allow_nan=False), 'planning impact')
    except (TypeError, ValueError, RecursionError) as error:
        raise TaskError('invalid planning impact data') from error


def _dependencies(value, known, ident):
    require(isinstance(value, list), 'invalid planning dependency impact')
    for edge in value:
        require(isinstance(edge, dict) and set(edge) == {'task', 'prerequisite', 'member', 'kinds'} and
                edge['task'] == ident and isinstance(edge['prerequisite'], str) and edge['prerequisite'] in known and
                isinstance(edge['member'], str) and edge['member'] in known and
                isinstance(edge['kinds'], list) and bool(edge['kinds']) and
                all(isinstance(k, str) and k for k in edge['kinds']) and
                len(set(edge['kinds'])) == len(edge['kinds']), 'invalid planning effective dependency record')


def _impact(event, known):
    impact = event['source_context']['impact']
    fields = {'targets', 'gates', 'sequences', 'reopen', 'dependency_changes'}
    require(isinstance(impact, dict) and set(impact) == fields, 'invalid planning impact fields')
    _json_data(impact)
    require(isinstance(impact['targets'], dict) and set(impact['targets']) == set(event['targets']),
            'planning impact target identities disagree')
    context_fields = {'disposition', 'complete', 'selection', 'deferral', 'sequence',
                      'requires', 'after', 'effective_dependencies'}
    for ident, pair in impact['targets'].items():
        require(isinstance(pair, dict) and set(pair) == {'before', 'after'}, 'invalid planning target impact')
        for side, context in pair.items():
            if side == 'before' and event['kind'] == 'creation':
                require(context is None, 'planning creation has no previous task context')
                continue
            require(isinstance(context, dict) and set(context) == context_fields,
                    'invalid planning target context fields')
            require(context['disposition'] == event['changes'][ident][side] and type(context['complete']) is bool,
                    'planning target impact disagrees with captured state')
            if context['selection'] is not None:
                _selection(context['selection'], ident)
            if context['deferral'] is not None:
                validate_record(ident, context['deferral'], history=True, tagged=True)
            if context['sequence'] is not None:
                _membership(context['sequence'])
            for field in ('requires', 'after'):
                refs = context[field]
                require(isinstance(refs, list) and all(isinstance(r, str) and bool(r) for r in refs) and
                        len(refs) == len(set(refs)), 'invalid planning retained dependency references')
            _dependencies(context['effective_dependencies'], known, ident)
        if event['kind'] != 'creation':
            require(pair['before']['complete'] == event['cycle_context'][ident]['complete'] and
                    all(pair['before'][key] == pair['after'][key] for key in ('requires', 'after')),
                    'planning impact cannot rewrite retained relationships or cycle state')
        post = event['source_context']['postconditions'][ident]
        membership = post['membership']
        captured_membership = None if membership is None else {key: membership[key] for key in ('sequence', 'position')}
        require(all(pair['after'][key] == post[key] for key in ('complete', 'selection', 'deferral')) and
                pair['after']['sequence'] == captured_membership,
                'planning impact and recorded postconditions disagree')
    require(impact['gates'] == event['actions']['effects']['acknowledge_gates'],
            'planning gate impact and acknowledged effects disagree')
    _ids(impact['reopen'], known, 'impact reopened identities')
    require(set(impact['reopen']) == set(event['actions']['requested']['reopen']),
            'planning reopened impact and requested correction disagree')
    sequences = impact['sequences']
    require(isinstance(sequences, dict), 'invalid planning sequence impact')
    for name, pair in sequences.items():
        require(isinstance(name, str) and re.fullmatch(SEQUENCE_ID, name) and
                isinstance(pair, dict) and set(pair) == {'before', 'after'},
                'invalid planning sequence impact fields')
        _ids(pair['before'], known, 'before sequence members')
        _ids(pair['after'], known, 'after sequence members')
        require(pair['before'] != pair['after'], 'unchanged sequence cannot be a planning effect')
    changes = impact['dependency_changes']
    require(isinstance(changes, dict), 'invalid planning dependency changes')
    for ident, pair in changes.items():
        require(isinstance(ident, str) and ident in known and isinstance(pair, dict) and
                set(pair) == {'before', 'after'}, 'invalid planning dependency change fields')
        _dependencies(pair['before'], known, ident)
        _dependencies(pair['after'], known, ident)
        require(pair['before'] != pair['after'], 'unchanged dependencies cannot be a planning effect')


def validate_event(event, known):
    from .resolutions import AMENDMENTS, validate, resolution_of
    require(isinstance(event, dict) and EVENT_FIELDS <= set(event) <= EVENT_FIELDS | {'resolutions'},
            'invalid planning event fields')
    require(event['operation'] == 'planning' and event['completion_evidence'] is False,
            'planning decisions cannot record successful completion evidence')
    require(isinstance(event['kind'], str) and event['kind'] in ('creation', 'transition', *AMENDMENTS),
            'invalid planning event kind')
    require(_hex(event['operation_id'], 32), 'invalid planning operation ID')
    validate_request_id(event['request_id'], code='invalid_data')
    stamp = event['recorded_at']
    require(isinstance(stamp, str) and re.fullmatch(
        r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}\+00:00', stamp),
        'invalid planning timestamp')
    try:
        datetime.fromisoformat(stamp)
    except ValueError as error:
        raise TaskError('invalid planning timestamp') from error
    require(event['head'] is None or commit_id(event['head']), 'invalid planning commit')
    targets = event['targets']
    _ids(targets, known, 'event targets', empty=False)
    require(all(not i.startswith('G') for i in targets), 'gate objects cannot have planning decisions')
    changes = event['changes']
    require(isinstance(changes, dict) and set(changes) == set(targets), 'invalid planning disposition changes')
    changed = []
    for ident, change in changes.items():
        require(isinstance(change, dict) and set(change) == {'before', 'after', 'changed'},
                'invalid planning disposition change fields')
        old, new = change['before'], change['after']
        validate_disposition(new, name='planning after disposition')
        require(old is None and event['kind'] == 'creation' or
                isinstance(old, str) and old in DISPOSITIONS and event['kind'] != 'creation',
                'invalid planning before disposition')
        require(type(change['changed']) is bool and change['changed'] == (old != new),
                'invalid planning changed-participant marker')
        if change['changed']:
            changed.append(ident)
    require((event['kind'] in AMENDMENTS) == (not changed),
            'planning event kind disagrees with disposition changes')
    if 'resolutions' in event:
        resolutions = event['resolutions']
        require(isinstance(resolutions, dict) and bool(resolutions) and set(resolutions) <= set(targets),
                'invalid planning resolution participants')
        for ident, value in resolutions.items():
            require(changes[ident]['after'] == 'rejected', 'only rejected decisions can have resolutions')
            validate(value, known, targets=[ident])
    reason = normalize_reason(event['reason'], optional=event['kind'] == 'creation' and
                              all(c['after'] != 'rejected' for c in changes.values()))
    require(reason == event['reason'], 'noncanonical planning reason')
    _effects(event['actions'], known)
    _placement(event['placement'], known, targets)
    if event['kind'] in AMENDMENTS:
        require(not any(event['actions']['requested'].values()) and not event['placement'],
                'reason amendment cannot change eligibility or membership')
    _context(event['cycle_context'], known)
    require(set(event['cycle_context']) == set(targets) | set(event['actions']['requested']['reopen']),
            'planning cycle context omits or adds affected identities')
    source = event['source_context']
    require(isinstance(source, dict) and set(source) in
            (SOURCE_FIELDS, SOURCE_FIELDS | {'composition'}, SOURCE_FIELDS | {'creation'}),
            'invalid planning source context fields')
    if 'creation' in source:
        from .text_input import CAPTURE_REASON_MAX_BYTES
        validate_creation(source['creation'])
        require(event['reason'] is None or len(event['reason'].encode('utf-8')) <= CAPTURE_REASON_MAX_BYTES,
                'native creation reason exceeds its UTF-8 byte limit')
        require(event['kind'] == 'creation' and len(targets) == 1 and
                event['request_id'] == source['creation'].get('request_id') and not any(event['actions']['requested'].values()) and
                not event['placement'] and source['correction_id'] is None and
                all(change == {'before': None, 'after': source['creation']['disposition'], 'changed': True}
                    for change in changes.values()),
                'native creation cannot transition existing work or perform delivery actions')
    if 'composition' in source:
        association = source['composition']
        require(isinstance(association, dict) and set(association) == {'transfer_id', 'correction_reason'} and
                _hex(association['transfer_id'], 32), 'invalid planning transfer association')
        rationale = normalize_reason(association['correction_reason'], optional=True)
        require(rationale == association['correction_reason'] and
                (rationale is None) == (not event['actions']['requested']['reopen']),
                'invalid compound correction rationale')
    require(all(_hex(source[key]) for key in ('before_tasks', 'after_tasks', 'revision')),
            'invalid planning source identity')
    validate_request(source['request'], known)
    request = source['request']
    require(request['targets'] == targets and request['reason'] == event['reason'] and
            request['request_id'] == event['request_id'] and request['actions'] == event['actions']['requested'] and
            request['placement'] == event['placement'] and
            all(c['after'] == request['disposition'] for c in changes.values()) and
            (request['amend_reason'] or request.get('amend_resolution', False)) == (event['kind'] in AMENDMENTS) and
            (event['kind'] != 'resolution_amendment' or request.get('amend_resolution') is True),
            'planning request and event disagree')
    for ident, change in changes.items():
        if change['changed'] or request.get('amend_resolution'):
            require(resolution_of(event, ident) == request.get('resolution'),
                    'planning resolution differs from the request')
    if 'creation' in source:
        require(source['creation'].get('resolution') == request.get('resolution'),
                'creation resolution differs from the decision')
    _context(source['postconditions'], known, after=True)
    affected = set(targets).union(*(set(v) for v in event['actions']['requested'].values()))
    require(set(source['postconditions']) == affected, 'planning postconditions omit or add affected identities')
    correction = source['correction_id']
    require((correction is None) == (not event['actions']['requested']['reopen']) and
            (correction is None or _hex(correction, 32)), 'invalid planning correction association')
    for ident, before in event['cycle_context'].items():
        after = source['postconditions'][ident]
        reopening = ident in event['actions']['requested']['reopen']
        require(before['cycles'] == after['completion_cycles'] and
                before['lifecycle_count'] + int(reopening) == after['lifecycle_count'] and
                (after['complete'] is False if reopening else before['complete'] == after['complete']),
                'planning decision cannot rewrite completion-cycle context')
    for ident, change in changes.items():
        after = source['postconditions'][ident]
        require(change['after'] == 'planned' or not after['complete'] and after['selection'] is None and
                after['deferral'] is None and after['membership'] is None,
                'off-plan decision has unreconciled eligibility state')
    _impact(event, known)
    if 'creation' in source:
        ident, = targets
        require(event['cycle_context'][ident] ==
                dict(completion_count=0, cycles=[], lifecycle_count=0, complete=False) and
                source['postconditions'][ident] ==
                dict(complete=False, selection=None, deferral=None, membership=None,
                     selection_count=0, deferral_count=0, lifecycle_count=0, completion_cycles=[]),
                'native creation cannot fabricate earlier eligibility or completion history')
        require(not any(source['impact'][key] for key in ('gates', 'sequences', 'reopen', 'dependency_changes')),
                'native off-plan creation cannot change delivery obligations')
        context = source['impact']['targets'][ident]['after']
        require(all(context[key] == source['creation'][key] for key in ('requires', 'after')) and
                context['effective_dependencies'] == [],
                'native creation impact differs from its captured dormant relationships')


def latest_decisions(state):
    """No-op batch participants do not acquire another member's new rationale."""
    result = {}
    from .resolutions import applies
    for event in state.get('planning_events', []):
        for ident, change in event['changes'].items():
            if applies(event, ident, result.get(ident)):
                result[ident] = event
    return result


def validate_state(state, known):
    from .resolutions import AMENDMENTS, applies, resolution_of, validate_notes
    events = state['planning_events']
    require(isinstance(events, list), 'planning_events must be an ordered event list')
    seen = {e['cycle'] for rows in state.get('completions', {}).values() for e in rows}
    seen.update(e['operation_id'] for e in state.get('lifecycle', []) if e['operation_id'] is not None)
    seen.update(e['operation_id'] for e in state.get('notes', []))
    keys = {e['request_id'] for e in state.get('notes', []) if e['request_id'] is not None}
    previous, positions = {}, {}
    lifecycle = {ident: [e for e in state.get('lifecycle', []) if ident in e['tasks']] for ident in known}
    for event in events:
        validate_event(event, known)
        require('composition' not in event['source_context'] or state['schema'] >= 9,
                'compound planning evidence requires its schema-9 transfer owner')
        require(event['operation_id'] not in seen, 'duplicate planning/event operation ID')
        seen.add(event['operation_id'])
        key = event['request_id']
        require(key is None or key not in keys, 'duplicate project request ID in planning decisions')
        if key is not None:
            keys.add(key)
        amended = resolution_amended = False
        for ident, change in event['changes'].items():
            old = previous.get(ident)
            require(change['before'] == (old['changes'][ident]['after'] if old else 'planned') or
                    old is None and event['kind'] == 'creation' and change['before'] is None,
                    f'{ident}: noncontiguous planning decision history')
            require(event['kind'] not in AMENDMENTS or old is not None,
                    f'{ident}: reason amendment has no recorded rationale')
            amendment = event['kind'] in AMENDMENTS and applies(event, ident, old)
            resolution_amended = resolution_amended or (event['kind'] in AMENDMENTS and old is not None and
                                                        resolution_of(old, ident) != resolution_of(event, ident))
            if old is not None and not change['changed']:
                request = event['source_context']['request']
                require(old['reason'] == event['reason'] or request['amend_reason'] or event['kind'] == 'transition',
                        'changed rationale requires an explicit amendment')
                require(resolution_of(old, ident) == resolution_of(event, ident) or request.get('amend_resolution'),
                        'changed resolution requires an explicit amendment')
            amended = amended or amendment
            if change['changed'] or amendment:
                previous[ident] = event
        require(event['kind'] not in AMENDMENTS or amended,
                'all-identical reason amendment must not append a planning event')
        require(event['kind'] not in AMENDMENTS or
                (event['kind'] == 'resolution_amendment') == resolution_amended,
                'planning amendment kind disagrees with its resolution changes')
        for value in event.get('resolutions', {}).values():
            validate_notes(value, state)
        for ident, context in event['cycle_context'].items():
            cc, lc = context['completion_count'], context['lifecycle_count']
            require((cc >= positions.get(ident, (0, 0))[0] and lc >= positions.get(ident, (0, 0))[1]) and
                    lc <= len(lifecycle[ident]), f'{ident}: invalid planning history position')
            positions[ident] = (cc, event['source_context']['postconditions'][ident]['lifecycle_count'])
            if lc:
                preceding = lifecycle[ident][lc - 1]
                require(preceding['operation'] != 'remove' and preceding['completion_counts'][ident] <= cc,
                        f'{ident}: planning decision conflicts with captured lifecycle position')
            if lc < len(lifecycle[ident]):
                require(cc <= lifecycle[ident][lc]['completion_counts'][ident],
                        f'{ident}: planning decision exceeds captured lifecycle position')
        for ident, context in event['source_context']['postconditions'].items():
            require(context['lifecycle_count'] <= len(lifecycle[ident]) and
                    context['selection_count'] <= sum(e['task'] == ident for e in state['selections']) and
                    context['deferral_count'] <= sum(e['task'] == ident for e in state['deferral_events']),
                    f'{ident}: planning postconditions refer to missing retained eligibility history')
        correction_id = event['source_context']['correction_id']
        if correction_id is not None:
            correction = next((e for e in state.get('lifecycle', []) if e['operation_id'] == correction_id), None)
            require(correction is not None and correction['operation'] == 'reopen' and
                    set(correction['tasks']) == set(event['actions']['requested']['reopen']) and
                    correction['reason'] == event['source_context'].get('composition', {}).get('correction_reason', event['reason']) and
                    correction['recorded_at'] == event['recorded_at'] and
                    correction['head'] == event['head'], 'planning correction association differs from lifecycle history')
            for ident in correction['tasks']:
                context = event['cycle_context'][ident]
                require(correction['completion_counts'][ident] == context['completion_count'] and
                        context['lifecycle_count'] < len(lifecycle[ident]) and
                        lifecycle[ident][context['lifecycle_count']]['operation_id'] == correction_id,
                        f'{ident}: planning correction has a different retained cycle position')
    pending = state['pending_planning']
    if pending is None:
        return
    require(not any(state.get('pending_' + op) for op in ('completion', 'removal', 'lifecycle', 'transfer')),
            'conflicting planning publication receipts', code='conflict')
    fields = {'schema', 'event', 'request', 'edits', 'before', 'after_tasks', 'state_sha256', 'files', 'intent_sha256'}
    require(isinstance(pending, dict) and type(pending.get('schema')) is int and
            (pending['schema'] == 1 and set(pending) == fields or
             pending['schema'] == 2 and set(pending) == fields | {'creation'}),
            'invalid pending planning receipt')
    pending_known = known
    if pending['schema'] == 2:
        validate_creation(pending['creation'])
        event = pending['event']
        require(isinstance(event, dict) and isinstance(event.get('targets'), list) and
                len(event['targets']) == 1 and isinstance(event['targets'][0], str) and
                re.fullmatch(ID, event['targets'][0]) and not event['targets'][0].startswith('G') and
                isinstance(event.get('source_context'), dict) and
                event['source_context'].get('creation') == pending['creation'],
                'invalid pending unplanned creation identity')
        ident, = event['targets']
        require(ident not in state.get('removed', {}) and ident not in state.get('completions', {}) and
                ident not in state['deferrals'] and
                not any(e['task'] == ident for e in state['selections']) and
                not any(e['task'] == ident for e in state.get('deferral_events', [])) and
                not any(e['task'] == ident for e in state.get('notes', [])) and
                not any(ident in e['tasks'] for e in state.get('lifecycle', [])) and
                not any(ident in e['targets'] for e in events) and
                ident not in state.get('sequence_epochs', {}).get('tasks', {}),
                'pending creation identity already has retained history')
        # The one pending creation target may not have reached TASKS yet. This
        # exception never broadens known identities for previously recorded data.
        pending_known = set(known) | {ident}
    validate_event(pending['event'], pending_known)
    for value in pending['event'].get('resolutions', {}).values():
        validate_notes(value, state)
    require((pending['schema'] == 2) == ('creation' in pending['event']['source_context']),
            'planning receipt kind disagrees with native creation event')
    validate_request(pending['request'], pending_known)
    require(pending['request'] == pending['event']['source_context']['request'], 'pending planning request mismatch')
    require(pending['event']['operation_id'] not in seen and
            (pending['event']['request_id'] is None or pending['event']['request_id'] not in keys),
            'pending planning event or request identity already recorded')
    before = pending['before']
    require(isinstance(before, dict) and set(before) == {'tasks', 'done', 'todo', 'config', 'policy'},
            'invalid planning input identities')
    for key, value in before.items():
        require(_hex(value) or value is None and key in ('todo', 'config', 'policy'), 'invalid planning input digest')
    require(all(_hex(pending[key]) for key in ('after_tasks', 'state_sha256', 'intent_sha256')),
            'invalid planning receipt digest')
    require(pending['event']['source_context']['before_tasks'] == before['tasks'] and
            pending['event']['source_context']['after_tasks'] == pending['after_tasks'],
            'planning receipt and event generations disagree')
    require(isinstance(pending['files'], dict) and set(pending['files']) == {'tasks', 'todo', 'done', 'state', 'policy'} and
            all(isinstance(v, str) and v and '\0' not in v for v in pending['files'].values()),
            'invalid planning path bindings')
    edits, end = pending['edits'], -1
    require(isinstance(edits, list), 'invalid planning localized edits')
    for edit in edits:
        require(isinstance(edit, dict) and set(edit) == {'start', 'before', 'after'} and
                type(edit['start']) is int and edit['start'] >= end and
                isinstance(edit['before'], str) and isinstance(edit['after'], str) and edit['before'] != edit['after'],
                'invalid planning localized edit')
        _text(edit['before'], 'localized source text')
        _text(edit['after'], 'localized replacement text')
        end = edit['start'] + len(edit['before'])
    require(intent_digest(pending) == pending['intent_sha256'], 'pending planning intent digest mismatch')
    require(state_digest(state) == pending['state_sha256'],
            'state changed after interrupted planning operation; reconcile without overwriting history', code='conflict')


def validate_current(tracker, *, strict=False):
    """Validate managed planning chains without reinterpreting older storage-only states."""
    if tracker.state['schema'] < 8 and not strict:
        return
    latest = latest_decisions(tracker.state)
    tasks = dict(tracker._archived_tasks)
    tasks.update(tracker.tasks)
    for ident, task in tasks.items():
        require(not task.gate or task.disposition == 'planned', f'{ident}: gates must remain planned')
        previous = latest.get(ident)
        require(previous is not None or task.disposition == 'planned',
                f'{ident}: off-plan metadata has no recorded planning decision; reconcile the captured inputs')
        if previous is not None:
            require(previous['changes'][ident]['after'] == task.disposition,
                    f'{ident}: current disposition and retained planning history disagree')
        if ident in tracker.tasks and task.disposition != 'planned':
            require(not task.done and ident not in tracker.state['deferrals'] and
                    (tracker.state['current'] is None or tracker.state['current']['task'] != ident) and
                    ident not in tracker.sequence_membership,
                    f'{ident}: off-plan metadata has unreconciled current eligibility state')
    for key, members in tracker.units.items():
        require(len({tracker.tasks[i].disposition for i in members}) == 1,
                f'{key}: joint work-unit members have mixed planning dispositions')


def validate_planning_history(tracker):
    validate_current(tracker)


def validate_planning_evidence(state, journal):
    """Bind captured positions to actual journal entries, including legacy null IDs."""
    events = list(state.get('planning_events', []))
    if state.get('pending_planning'):
        events.append(state['pending_planning']['event'])
    for event in events:
        for contexts, key in ((event['cycle_context'], 'cycles'),
                              (event['source_context']['postconditions'], 'completion_cycles')):
            for ident, row in contexts.items():
                actual = [record.cycle for record in journal.by_task.get(ident, ())]
                captured = row[key]
                require(len(captured) <= len(actual) and actual[:len(captured)] == captured,
                        f'{ident}: planning decision refers to missing or reordered completion history')


def history_events(state, ident):
    """Detached append-order decisions, with no synthetic completion records."""
    result = []
    for event in state.get('planning_events', []):
        if ident in event['targets']:
            row = deepcopy(event)
            row.update(task=ident, change=deepcopy(event['changes'][ident]), source='task-state',
                       provenance='git' if event['head'] else 'no-git')
            result.append(row)
    return result

"""Cheap revision probes and bounded change reports (45.01; docs/CHANGE-REPORTS.md).

A probe captures the managed bytes under the ordinary reader lock and hashes
them into the same opaque revision a Snapshot carries, without parsing the
catalogue or building a tracker. A report compares two captured generations:
task fields come from the shared status rows, so derived consequences such as
readiness are reported too, and scopes say which queries must be refreshed.
Events are the ledger records appended between the generations; a change with
no record stays unattributed. Nothing is written, upgraded or repaired.
"""
from __future__ import annotations

import base64
from dataclasses import dataclass, field, fields as dataclass_fields
import hashlib
import json
import re
import zlib

from .errors import TaskError, require

REPORT_LIMIT = 100        # default task, container and event rows per report
REPORT_MAX = 10000
VALUE_LIMIT = 4096        # encoded bytes of an old or new field value
CURSOR_PREFIX = 'qc1.'
PENDING = ('removal', 'completion', 'lifecycle', 'planning', 'transfer', 'claim')

# Snapshot queries, all invalidated unless a scope is known to affect fewer.
QUERIES = ('baseline_status', 'check', 'compare', 'delivery_status', 'inventory', 'label_status',
           'milestone_status', 'next_task', 'plan', 'prerequisite', 'ready_units', 'rejected',
           'release_status', 'review', 'roadmap_status', 'scope_report', 'sequence_status', 'status', 'tree')
NARROW_QUERIES = {'generated_views': ('check',), 'notes': ('check', 'status')}
RESET_SCOPES = ('root', 'include_optional', 'config', 'policy')

# Top-level task-state fields by the scope they belong to; others are `state`.
STATE_SCOPES = {
    'schema': 'format', 'current': 'selection', 'selections': 'selection',
    'deferrals': 'deferrals', 'deferral_events': 'deferrals',
    'notes': 'notes', 'completions': 'completions',
    'claims': 'claims', 'claim_events': 'claims', 'pending_claim': 'recovery',
    'scheduling': 'scheduling', 'lifecycle': 'lifecycle',
    'planning_events': 'planning', 'planning_evidence': 'planning',
    'removed': 'archive', 'sequence_transfers': 'sequences', 'sequence_epochs': 'sequences',
    'scope_history': 'scope_history', 'baselines': 'baselines',
    **{'pending_' + name: 'recovery' for name in PENDING},
}
# Append-only ledgers whose new records are reported as events.
LEDGERS = ('selections', 'notes', 'lifecycle', 'deferral_events', 'planning_events',
           'claim_events', 'sequence_transfers')
GLOBAL_ITEM_FIELDS = ('catalogue', 'head')   # the same in every row; reported as scopes
CONTAINER_KINDS = (('sequence', 'sequences'), ('milestone', 'milestones'), ('release', 'releases'))


def _digest(raw):
    return hashlib.sha256(raw).hexdigest()


def _canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True, allow_nan=False, separators=(',', ':'))


def revision_of(root, include_optional, head, today, files, claims, now):
    """The opaque Snapshot revision; the body is unchanged since 28.02."""
    body = dict(api_version=1, root=str(root), include_optional=include_optional,
                head=head, today=today.isoformat(),
                files={str(path.relative_to(root)): None if raw is None else _digest(raw)
                       for path, raw in sorted(files.items())})
    if claims:
        from .claim_state import expired
        body['claim_phases'] = {key: expired(lease, now) for key, lease in claims.items()}
    return _digest(json.dumps(body, ensure_ascii=True, allow_nan=False, separators=(',', ':')).encode('utf-8'))


def _require_settled(state):
    """Interrupted publication is an error here, exactly as for capture."""
    for name in PENDING:
        require(not state.get('pending_' + name),
                f'interrupted {name} is pending; run queuetie sync or retry the same command',
                code='recovery_pending', details={'reason': 'recovery_pending', 'pending': name})


def _state_components(state):
    return {'state.' + key: _digest(_canonical(value).encode('utf-8'))[:16]
            for key, value in sorted(state.items())}


def components(root, include_optional, config, files, state, head, today, claims, now, *, state_parts=None):
    """Short digests of each separately invalidated input: files, state fields, Git, day and leases."""
    def short(raw):
        return None if raw is None else _digest(raw)[:16]
    known = {config.config_file: 'config', config.policy: 'policy', config.tasks: 'catalogue',
             config.done: 'journal', config.state: None}
    result = {'root': short(str(root).encode('utf-8')), 'include_optional': str(include_optional).lower(),
              'head': head or '', 'today': today.isoformat()}
    views = []
    for path, raw in sorted(files.items()):
        name = known.get(path, 'generated_views')
        if name == 'generated_views':
            views.append([str(path.relative_to(root)), short(raw)])
        elif name is not None:
            result[name] = short(raw) or ''
    result['generated_views'] = short(_canonical(views).encode('utf-8'))
    result.update(_state_components(state) if state_parts is None else state_parts)
    if claims:
        from .claim_state import expired
        result['claim_phases'] = short(_canonical({k: expired(v, now) for k, v in claims.items()}).encode('utf-8'))
    return result


@dataclass(frozen=True)
class _StateProbe:
    """One successfully decoded byte string; no expanded history is retained.

    Only probe owners hold this private value. Each call still captures current
    bytes under the reader lock; neither stat metadata nor a timeout establishes
    sameness. Claims are reevaluated against each capture's clock.
    """
    raw: bytes
    claims: dict
    parts: dict


@dataclass(frozen=True)
class Probe:
    revision: str
    components: dict
    _state: _StateProbe | None = field(default=None, repr=False, compare=False)
    _captured: object | None = field(default=None, repr=False, compare=False)
    _decoded: tuple | None = field(default=None, repr=False, compare=False)

    @property
    def cursor(self):
        return encode_cursor(self.revision, self.components)

    def to_dict(self):
        return dict(revision=self.revision, cursor=self.cursor)


def probe(root, *, include_optional=False, previous=None, retain_capture=False):
    """The current revision from captured bytes only: no catalogue parse, no tracker."""
    from .snapshots import capture_project
    from .state_storage import decode_state
    captured = capture_project(root)
    config, files = captured.config, captured.files
    require(files[config.tasks] is not None, f'{config.tasks}: missing catalogue; run queuetie init')
    require(files[config.state] is not None, f'{config.state}: missing task state; run queuetie init')
    raw = files[config.state]
    saved = previous._state if previous is not None else None
    decoded = None
    if saved is None or saved.raw != raw:
        state = decode_state(raw, str(config.state))
        _require_settled(state)
        # The changed-capture path transfers this freshly decoded value to its
        # tracker. Keep the long-lived probe hint independent of that owner.
        from copy import deepcopy
        saved = _StateProbe(raw, deepcopy(state.get('claims') or {}), _state_components(state))
        if retain_capture:
            decoded = (raw, state)
    root = config.root
    claims = saved.claims
    revision = revision_of(root, include_optional, captured.head, captured.today, files, claims, captured.now)
    return Probe(revision, components(root, include_optional, config, files, None, captured.head,
                                      captured.today, claims, captured.now, state_parts=saved.parts), saved,
                 captured if retain_capture else None, decoded)


def tracker_probe(tracker):
    """A probe describing an already captured tracker generation."""
    require(tracker._files is not None, 'change reports need a captured generation')
    claims = tracker.state.get('claims') or {}
    revision = revision_of(tracker.root, tracker.include_optional, tracker.head, tracker.today,
                           tracker._files, claims, tracker.now)
    return Probe(revision, components(tracker.root, tracker.include_optional, tracker.config, tracker._files,
                                      tracker.state, tracker.head, tracker.today, claims, tracker.now))


def encode_cursor(revision, parts):
    raw = zlib.compress(_canonical({'v': 1, 'revision': revision, 'components': parts}).encode('ascii'), 9)
    return CURSOR_PREFIX + base64.urlsafe_b64encode(raw).decode('ascii').rstrip('=')


def decode_cursor(text):
    """(revision, components) of a cursor from `probe`; anything else is refused."""
    try:
        require(isinstance(text, str) and text.startswith(CURSOR_PREFIX) and len(text) <= 65536
                and re.fullmatch(r'[A-Za-z0-9_-]*', text[len(CURSOR_PREFIX):]), 'malformed')
        body = text[len(CURSOR_PREFIX):]
        value = json.loads(zlib.decompress(base64.urlsafe_b64decode(body + '=' * (-len(body) % 4))))
        require(isinstance(value, dict) and value.get('v') == 1 and set(value) == {'v', 'revision', 'components'}
                and isinstance(value['revision'], str) and re.fullmatch(r'[0-9a-f]{64}', value['revision'])
                and isinstance(value['components'], dict)
                and all(isinstance(k, str) and isinstance(v, str) for k, v in value['components'].items()), 'malformed')
    except (TaskError, ValueError, zlib.error) as error:
        raise TaskError('change cursor is not one returned by a revision probe', code='invalid_arguments',
                        details={'reason': 'invalid_cursor'}) from error
    return value['revision'], value['components']


def _scope(component):
    if component.startswith('state.'):
        return STATE_SCOPES.get(component[len('state.'):], 'state')
    return {'today': 'day', 'claim_phases': 'claims'}.get(component, component)


def changed_scopes(old, new):
    return sorted({_scope(name) for name in old.keys() | new.keys() if old.get(name) != new.get(name)})


def _queries(scopes):
    if any(scope in RESET_SCOPES for scope in scopes):
        return list(QUERIES)
    return sorted({query for scope in scopes for query in NARROW_QUERIES.get(scope, QUERIES)})


def _base(old_revision, new_revision, scopes, limit):
    changed = old_revision != new_revision
    reset = any(scope in RESET_SCOPES for scope in scopes)
    return {'from_revision': old_revision, 'to_revision': new_revision, 'changed': changed,
            'precision': 'unchanged' if not changed else 'reset' if reset else 'precise',
            'recapture': changed and reset, 'scopes': scopes, 'queries': _queries(scopes) if changed else [],
            'limit': limit, 'tasks': [], 'task_count': 0, 'containers': [], 'container_count': 0,
            'events': [], 'event_count': 0, 'unknown': []}


def _unknown(report, scope, reason):
    report['unknown'].append({'scope': scope, 'reason': reason})


def check_limit(limit):
    require(type(limit) is int and 1 <= limit <= REPORT_MAX,
            f'change report limit must be an integer from 1 to {REPORT_MAX}', code='invalid_arguments')
    return limit


def unchanged(revision, *, limit=REPORT_LIMIT):
    return _base(revision, revision, [], check_limit(limit))


def scoped_report(old_revision, old_components, current, *, limit=REPORT_LIMIT):
    """Changes since a cursor: the scopes are exact, task identities are not available."""
    check_limit(limit)
    scopes = changed_scopes(old_components, current.components) if old_revision != current.revision else []
    report = _base(old_revision, current.revision, scopes, limit)
    if report['precision'] == 'precise':
        report['precision'], report['recapture'] = 'scoped', True
        for scope in scopes:
            _unknown(report, scope, 'a cursor keeps no earlier content; refresh the listed queries')
    return report


def _bounded(value):
    encoded = _canonical(value)
    if len(encoded.encode('utf-8')) <= VALUE_LIMIT:
        return value, False
    return None, True


def _items(tracker):
    """Status rows of every live and archived identity, cached on the captured generation."""
    cached = getattr(tracker, '_change_items', None)
    if cached is None:
        from .inventory import item_record
        ids = [*tracker.tasks, *(i for i in tracker.state.get('removed', {}) if i not in tracker.tasks)]
        cached = {ident: item_record(tracker, ident) for ident in ids}
        tracker._change_items = cached
    return cached


def _task_ids(row):
    found = []
    for key in ('task', 'unit'):
        if isinstance(row.get(key), str):
            found.append(row[key])
    for key in ('tasks', 'targets'):
        if isinstance(row.get(key), list):
            found.extend(i for i in row[key] if isinstance(i, str))
    return list(dict.fromkeys(found))


def _history(state):
    """{task: {ledger: record count}} over the per-task ledgers."""
    counts = {}
    for ledger in LEDGERS:
        for row in state.get(ledger) or []:
            if isinstance(row, dict):
                for ident in _task_ids(row):
                    slot = counts.setdefault(ident, {})
                    slot[ledger] = slot.get(ledger, 0) + 1
    for ident, rows in (state.get('completions') or {}).items():
        counts.setdefault(ident, {})['completions'] = len(rows)
    for event in ((state.get('scope_history') or {}).get('events') or []):
        if isinstance(event, dict) and isinstance(event.get('task'), str):
            slot = counts.setdefault(event['task'], {})
            slot['scope_history'] = slot.get('scope_history', 0) + 1
    return counts


def _event(ledger, row):
    return {'ledger': ledger, 'operation': row.get('operation') or {'selections': 'select', 'notes': 'note'}.get(ledger, ledger),
            'operation_id': row.get('operation_id'), 'tasks': _task_ids(row),
            'recorded_at': row.get('recorded_at')}


def _events(old, new, report):
    """Ledger records appended between the generations; a rewritten ledger is unknown."""
    found = []
    for ledger in LEDGERS:
        before, after = old.get(ledger) or [], new.get(ledger) or []
        if after[:len(before)] != before:
            _unknown(report, STATE_SCOPES.get(ledger, 'state'), f'{ledger} was rewritten, not appended')
            continue
        found.extend(_event(ledger, row) for row in after[len(before):] if isinstance(row, dict))
    before = old.get('completions') or {}
    for ident, rows in sorted((new.get('completions') or {}).items()):
        earlier = before.get(ident) or []
        if rows[:len(earlier)] != earlier:
            _unknown(report, 'completions', f'completions of {ident} were rewritten, not appended')
            continue
        found.extend({'ledger': 'completions', 'operation': 'done', 'operation_id': None, 'tasks': [ident],
                      'cycle': row.get('cycle'), 'recorded_at': row.get('recorded_at')} for row in rows[len(earlier):])
    if any(ident not in (new.get('completions') or {}) for ident in before):
        _unknown(report, 'completions', 'completion records were removed')
    history = lambda state: ((state.get('scope_history') or {}).get('events') or [])
    events_before, events_after = history(old), history(new)
    same = (old.get('scope_history') is None or
            old['scope_history'].get('history_id') == (new.get('scope_history') or {}).get('history_id'))
    if same and events_after[:len(events_before)] == events_before:
        found.extend({'ledger': 'scope_history', 'operation': (row.get('cause') or {}).get('operation'),
                      'operation_id': (row.get('cause') or {}).get('operation_id'),
                      'tasks': [row['task']] if isinstance(row.get('task'), str) else [],
                      'recorded_at': row.get('recorded_at')} for row in events_after[len(events_before):])
    elif old.get('scope_history') is not None:
        _unknown(report, 'scope_history', 'scope history was replaced or rewritten')
    return found


def _journal_sections(tracker):
    from .journal import parse_journal
    raw = tracker._files.get(tracker.config.done)
    if raw is None:
        return {}
    text = raw.decode('utf-8')
    journal = parse_journal(text, name=tracker.config.names['done'])
    return {ident: text[section.start:section.end] for ident, section in journal.sections.items()}


def _block(tracker, ident):
    task = tracker.tasks.get(ident)
    return None if task is None else (tracker.catalogue_text[task.start:task.end], [task.start, task.end])


def _task_rows(old, new, report, *, journal):
    items_old, items_new = _items(old), _items(new)
    history_old, history_new = _history(old.state), _history(new.state)
    sections_old, sections_new = (_journal_sections(old), _journal_sections(new)) if journal else ({}, {})
    rows = []
    order = {ident: i for i, ident in enumerate([*items_new, *(i for i in items_old if i not in items_new)])}
    for ident in sorted(order, key=order.get):
        before, after = items_old.get(ident), items_new.get(ident)
        values = {}
        if before is not None and after is not None:
            for key in sorted(before.keys() | after.keys()):
                if key not in GLOBAL_ITEM_FIELDS and before.get(key) != after.get(key):
                    values[key] = (before.get(key), after.get(key))
        if history_old.get(ident) != history_new.get(ident):
            values['history'] = (history_old.get(ident, {}), history_new.get(ident, {}))
        if sections_old.get(ident) != sections_new.get(ident):
            values['journal'] = None
        old_block, new_block = _block(old, ident), _block(new, ident)
        source = None
        if (old_block and old_block[0]) != (new_block and new_block[0]):
            source = {'old': old_block and old_block[1], 'new': new_block and new_block[1]}
            if not values and before is not None and after is not None:
                values['source'] = None
        if before is not None and after is not None and not values:
            continue
        row = {'task': ident, 'change': 'added' if before is None else 'removed' if after is None else 'modified',
               'fields': sorted(values), 'values': {}, 'omitted_values': []}
        for key, pair in values.items():
            if pair is None:
                continue
            (old_value, too_large_old), (new_value, too_large_new) = _bounded(pair[0]), _bounded(pair[1])
            if too_large_old or too_large_new:
                row['omitted_values'].append(key)
            else:
                row['values'][key] = {'old': old_value, 'new': new_value}
        if source is not None:
            row['source'] = source
        rows.append(row)
    return rows


def _container_value(container):
    return {f.name: getattr(container, f.name) for f in dataclass_fields(container)
            if not (f.name in ('start', 'end') or f.name.endswith('_start') or f.name.endswith('_end'))}


def _renames(old, new):
    """{(kind, new name): old name} for native renames recorded between two captures (47.04)."""
    later = new.state.get('scope_history')
    earlier = old.state.get('scope_history')
    if later is None or earlier is not None and earlier['history_id'] != later['history_id']:
        return {}
    from .scope_history import lineage
    return lineage(later, 0 if earlier is None else len(earlier['events']))


def _container_rows(old, new):
    rows = []
    renames = _renames(old, new)
    for kind, attribute in CONTAINER_KINDS:
        before, after = getattr(old, attribute), getattr(new, attribute)
        moved_from, moved_to = set(), set()
        # Relative order among declarations present in both generations (47.06), so
        # an added or removed declaration does not make its neighbours "moved".
        common = set(before) & set(after)
        before_order = [n for n in before if n in common]
        after_order = [n for n in after if n in common]
        for (renamed_kind, name), origin in sorted(renames.items()):
            a, b = before.get(origin), after.get(name)
            if renamed_kind != kind or a is None or b is None:
                continue
            va, vb = _container_value(a), _container_value(b)
            rows.append({'kind': kind, 'name': name, 'change': 'renamed', 'renamed_from': origin,
                         'fields': sorted(k for k in va.keys() | vb.keys() if k != 'id' and va.get(k) != vb.get(k)),
                         'source': {'old': [a.start, a.end], 'new': [b.start, b.end]}})
            moved_from.add(origin)
            moved_to.add(name)
        for name in [*after, *(n for n in before if n not in after)]:
            a = None if name in moved_from else before.get(name)
            b = None if name in moved_to else after.get(name)
            if a is None and b is None:
                continue
            moved = None
            if a is not None and b is not None:
                va, vb = _container_value(a), _container_value(b)
                changed = sorted(k for k in va.keys() | vb.keys() if va.get(k) != vb.get(k))
                # A reorder (47.06) moves a declaration among its kind; its position is
                # a change clients refresh for, even when its text is unchanged.
                moved = _positions(before_order, a.id) != _positions(after_order, b.id)
                same = (old.catalogue_text[a.start:a.end].rstrip('\r\n') ==
                        new.catalogue_text[b.start:b.end].rstrip('\r\n'))
                if not changed and not moved and old.catalogue_text[a.start:a.end] == new.catalogue_text[b.start:b.end]:
                    continue
                if not changed and moved and same:
                    rows.append({'kind': kind, 'name': name, 'change': 'reordered', 'fields': ['position'],
                                 'position': {'old': _positions(before_order, a.id), 'new': _positions(after_order, b.id)},
                                 'source': {'old': [a.start, a.end], 'new': [b.start, b.end]}})
                    continue
            else:
                changed = []
            row = {'kind': kind, 'name': name,
                   'change': 'added' if a is None else 'removed' if b is None else 'modified',
                   'fields': changed or (['source'] if a is not None and b is not None else []),
                   'source': {'old': None if a is None else [a.start, a.end],
                              'new': None if b is None else [b.start, b.end]}}
            if moved:
                row['fields'] = sorted({*row['fields'], 'position'})
                row['position'] = {'old': _positions(before_order, a.id), 'new': _positions(after_order, b.id)}
            rows.append(row)
    return rows


def _positions(names, name):
    """A declaration's index among its kind's declarations common to both generations."""
    return names.index(name) if name in names else None


def report(old, new, *, limit=REPORT_LIMIT, probes=None):
    """Net changes between captures, with optional probes owned by those captures.

    Watch already holds its previous probe and needs the new one for its next
    iteration. API callers also need the new cursor. Share those values rather
    than hashing/serializing the same captured state again for each consumer.
    This is an internal handoff; no live-file or timestamp cache is involved.
    """
    check_limit(limit)
    before, after = probes if probes is not None else (tracker_probe(old), tracker_probe(new))
    scopes = changed_scopes(before.components, after.components) if before.revision != after.revision else []
    result = _base(before.revision, after.revision, scopes, limit)
    if result['precision'] != 'precise':
        if result['precision'] == 'reset':
            _unknown(result, 'project', 'root, optional policy, configuration or optional-group policy changed')
        return result
    events = _events(old.state, new.state, result)
    tasks = _task_rows(old, new, result, journal='journal' in scopes)
    containers = _container_rows(old, new) if 'catalogue' in scopes else []
    truncated = False
    for key, count, rows in (('tasks', 'task_count', tasks), ('containers', 'container_count', containers),
                             ('events', 'event_count', events)):
        result[count] = len(rows)
        result[key] = rows[:limit]
        if len(rows) > limit:
            truncated = True
            _unknown(result, key, f'{len(rows) - limit} more {key} beyond the limit of {limit}')
    precise = set(STATE_SCOPES.values()) | {'catalogue', 'journal', 'generated_views', 'head', 'day', 'claims'}
    for scope in scopes:
        if scope not in precise:
            _unknown(result, scope, 'an input without a change model changed')
    if result['unknown']:
        # Only rows beyond the limit: coalesced. Anything unattributable: scoped.
        limited = all(row['scope'] in ('tasks', 'containers', 'events') for row in result['unknown'])
        result['precision'] = 'coalesced' if truncated and limited else 'scoped'
        result['recapture'] = True
    return result

"""Named, shared review baselines pinned to scope-history positions (schema 12).

A baseline records a team decision such as "sprint 12 review" as a history
position; everything it means is reconstructed from the history at that
position, so it cannot drift. Retiring one marks it retired and never alters
history. Personal "since I last looked" positions belong to clients. See
docs/SCOPE-HISTORY.md#review-baselines.
"""
from __future__ import annotations

from contextlib import nullcontext
from copy import deepcopy
from pathlib import Path
import re
import uuid

from .errors import require
from .scope_history import KINDS, _TIME, differences, replay, tracker_membership

FIELDS = {'name', 'position', 'history_id', 'recorded_at', 'head', 'note', 'operation_id', 'request_id', 'retired'}
RETIRED_FIELDS = {'operation_id', 'recorded_at', 'head', 'reason', 'request_id'}
NAME = re.compile(r'[a-z0-9][a-z0-9._-]{0,63}')
TEXT_MAX_BYTES = 4096


def _name(value):
    require(isinstance(value, str) and NAME.fullmatch(value),
            'baseline name must be 1 to 64 lowercase letters, digits, dot, underscore or hyphen, '
            'starting with a letter or digit', code='invalid_arguments')
    return value


def _text(value, kind):
    if value is None:
        return None
    from .text_input import bounded_text
    bounded_text(value, TEXT_MAX_BYTES, kind)
    require('\0' not in value and not any(0xD800 <= ord(c) <= 0xDFFF for c in value),
            f'{kind} must be text without NUL or lone surrogates', code='invalid_arguments')
    value = value.strip()
    require(bool(value), f'{kind} must not be blank', code='invalid_arguments')
    return value


def _other_request(state, key):
    """Request IDs are project-wide: refuse one that another native operation owns."""
    if key is None:
        return
    owners = ('notes', 'planning_events', 'sequence_transfers', 'claim_events')
    require(not any(e.get('request_id') == key for name in owners for e in state.get(name, [])),
            'request ID already belongs to another operation', code='conflict',
            details={'reason': 'request_id_conflict', 'request_id': key})


def request_ids(state):
    """Every request ID that baseline records and retirements own."""
    keys = []
    for row in state.get('baselines', []):
        keys.append(row['request_id'])
        if row['retired'] is not None:
            keys.append(row['retired']['request_id'])
    return [key for key in keys if key is not None]


def _find(state, name):
    return next((row for row in state.get('baselines', []) if row['name'] == name), None)


def _public(row, history):
    current = len(history['events'])
    return dict(name=row['name'], position=row['position'], history_id=row['history_id'],
                recorded_at=row['recorded_at'], head=row['head'], note=row['note'],
                operation_id=row['operation_id'], request_id=row['request_id'],
                status='retired' if row['retired'] is not None else 'active',
                retired=deepcopy(row['retired']), events_since=current - row['position'])


def _change(root, operation, name, text, request_id, expected_revision, dry_run):
    from .disposition_state import validate_request_id
    from .milestone_ops import _revision
    from .operations import _load, _publish, _updated
    from .scope_history import advance
    from .state_storage import dumps_state
    from .storage import state_lock
    require(type(dry_run) is bool, 'dry_run must be a boolean', code='invalid_arguments')
    name = _name(name)
    text = _text(text, 'baseline note' if operation == 'record' else 'retirement reason')
    validate_request_id(request_id)
    request = dict(operation=operation, name=name, **({'note': text} if operation == 'record' else {'reason': text}))
    with (nullcontext() if dry_run else state_lock(Path(root).resolve())):
        tracker, files = _load(root, read_only=dry_run)
        revision = _revision(tracker, request)
        require(expected_revision is None or expected_revision == revision,
                'baseline proposal changed; preview again', code='conflict',
                details={'reason': 'stale_revision', 'revision': revision})
        state = tracker.state
        _other_request(state, request_id)
        existing = _find(state, name)
        prior = None
        if request_id is not None:
            prior = next((row for row in state.get('baselines', []) if row['request_id'] == request_id or
                          row['retired'] is not None and row['retired']['request_id'] == request_id), None)
        if prior is not None:
            # An exact retry replays the recorded operation; nothing is written.
            same = (prior['name'] == name and (
                operation == 'record' and prior['request_id'] == request_id and prior['note'] == text or
                operation == 'retire' and prior['retired'] is not None and
                prior['retired']['request_id'] == request_id and prior['retired']['reason'] == text))
            require(same, 'baseline request ID is bound to a different operation or inputs', code='conflict',
                    details={'reason': 'stale_retry', 'request_id': request_id})
            return tracker, dict(operation='baseline', action=operation, result='ok', dry_run=dry_run,
                                 revision=revision, changed=False, already_applied=True,
                                 baseline=_public(prior, state['scope_history']), files=[])
        identity = dict(operation_id=uuid.uuid4().hex, recorded_at=_stamp(tracker.now), head=tracker.head)
        if operation == 'record':
            require(existing is None, f'baseline {name} already exists; names are permanent, even when retired',
                    code='conflict', details={'reason': 'baseline_exists', 'name': name})
            # Bring the history up to the published generation first, so the
            # pinned position follows every change made before the baseline.
            state, _ = advance(tracker, files, deepcopy(state), operation='baseline', start=True)
            state = upgrade(state)
            history = state['scope_history']
            row = dict(name=name, position=len(history['events']), history_id=history['history_id'],
                       recorded_at=identity['recorded_at'], head=identity['head'], note=text,
                       operation_id=identity['operation_id'], request_id=request_id, retired=None)
            state['baselines'].append(row)
        else:
            require(existing is not None, f'unknown baseline {name}', code='unknown_identity',
                    details={'name': name})
            require(existing['retired'] is None, f'baseline {name} is already retired', code='conflict',
                    details={'reason': 'already_retired', 'name': name})
            state = deepcopy(state)
            row = _find(state, name)
            row['retired'] = dict(operation_id=identity['operation_id'], recorded_at=identity['recorded_at'],
                                  head=identity['head'], reason=text, request_id=request_id)
        updated = _updated(tracker, state=state)
        outputs = [(tracker.config.state, dumps_state(updated.state))]
        report = dict(operation='baseline', action=operation, result='ok', dry_run=dry_run, revision=revision,
                      changed=True, already_applied=False, baseline=_public(row, state['scope_history']),
                      files=[] if dry_run else [str(tracker.config.state.relative_to(tracker.root))])
        if dry_run:
            report['baseline'].update(operation_id=None, recorded_at=None)
            if operation == 'retire':
                report['baseline']['retired'].update(operation_id=None, recorded_at=None)
            return tracker, report
        _publish(updated, files, outputs, operation='baseline')
        return updated, report


def record_baseline(root, name, *, note=None, request_id=None, expected_revision=None, dry_run=False):
    """Record a named baseline at the current scope-history position.

    A project without history starts its observation here. Returns (Tracker,
    report); an exact keyed retry reports the original record.
    """
    return _change(root, 'record', name, note, request_id, expected_revision, dry_run)


def retire_baseline(root, name, *, reason=None, request_id=None, expected_revision=None, dry_run=False):
    """Mark a baseline retired. History and the baseline's position are unchanged."""
    return _change(root, 'retire', name, reason, request_id, expected_revision, dry_run)


def upgrade(state):
    state = deepcopy(state)
    state['schema'] = max(12, state['schema'])
    state.setdefault('baselines', [])
    return state


def _stamp(now):
    from .claim_state import stamp
    return stamp(now)


def _scope(value):
    require(isinstance(value, str), 'scope must be kind:name, or project', code='invalid_arguments')
    if value == 'project':
        return ('project', None)
    kind, _, name = value.partition(':')
    require(kind in KINDS[1:] and bool(name), 'scope must be label:NAME, sequence:NAME, milestone:NAME, '
            'release:NAME or project', code='invalid_arguments')
    return (kind, name)


def _scope_name(scope):
    return scope[0] if scope[1] is None else f'{scope[0]}:{scope[1]}'


def baseline_status(tracker, name=None, *, include_retired=False, scope=None):
    """List baselines, or compare one with current membership.

    Membership at the baseline is reconstructed from the history at its
    position; current membership is the catalogue's. Without `scope`, each
    changed scope reports counts; with it, the identities added and removed.
    Overlapping scopes are reported independently and must not be summed.
    """
    require(type(include_retired) is bool, 'include_retired must be a boolean', code='invalid_arguments')
    history = tracker.state.get('scope_history')
    rows = tracker.state.get('baselines', [])
    if name is None:
        require(scope is None, 'scope requires a baseline name', code='invalid_arguments')
        return dict(history_id=history['history_id'] if history else None,
                    position=len(history['events']) if history else None,
                    baselines=[_public(row, history) for row in rows
                               if include_retired or row['retired'] is None])
    name = _name(name)
    row = next((r for r in rows if r['name'] == name), None)
    require(row is not None, f'unknown baseline {name}', code='unknown_identity', details={'name': name})
    from .scope_history import lineage, renamed
    # Scopes renamed since the baseline compare under their current names (47.04),
    # with release commitments following renamed milestones (47.05).
    origins = lineage(history, row['position'])
    then = replay(history, until=row['position'])
    for event in history['events'][row['position']:]:
        if event['change'] == 'renamed':
            then = renamed(then, event['renames'])
    now = tracker_membership(tracker)
    unrecorded = len(differences(replay(history), now))
    result = dict(baseline=_public(row, history), history_id=history['history_id'],
                  position=len(history['events']), unrecorded_changes=unrecorded,
                  notice='Scopes overlap; per-scope counts must not be summed.')
    if origins:
        result['renamed'] = [dict(scope=_scope_name(key), renamed_from=_scope_name((key[0], origin)))
                             for key, origin in sorted(origins.items())]
    if scope is not None:
        key = _scope(scope)
        old, new = then.get(key, {}), now.get(key, {})
        result['scope'] = dict(scope=_scope_name(key), at_baseline=len(old), now=len(new),
                               added=[new[k] for k in sorted(set(new) - set(old))],
                               removed=[old[k] for k in sorted(set(old) - set(new))])
        if key in origins:
            result['scope']['renamed_from'] = _scope_name((key[0], origins[key]))
        return result
    changed = {}
    for change, key, member in differences(then, now):
        row = changed.setdefault(key, dict(scope=_scope_name(key), at_baseline=len(then.get(key, {})),
                                           now=len(now.get(key, {})), added=0, removed=0))
        row[change] += 1
    for key, origin in origins.items():
        if key in changed:
            changed[key]['renamed_from'] = _scope_name((key[0], origin))
    result['scopes'] = [changed[key] for key in sorted(changed, key=lambda k: (KINDS.index(k[0]), k[1] or ''))]
    return result


def validate_state(state):
    """Strictly validate schema 12's baselines against the scope history."""
    rows = state.get('baselines')
    history = state.get('scope_history')
    require(isinstance(rows, list) and isinstance(history, dict), 'invalid review baselines')
    names, operations, keys, last = set(), set(), set(), 0
    others = {e.get('request_id') for name in ('notes', 'planning_events', 'sequence_transfers', 'claim_events')
              for e in state.get(name, [])} - {None}
    for row in rows:
        require(isinstance(row, dict) and set(row) == FIELDS, 'invalid review baseline fields')
        require(isinstance(row['name'], str) and NAME.fullmatch(row['name']) and row['name'] not in names,
                'invalid or duplicate review baseline name')
        names.add(row['name'])
        label = 'baseline ' + row['name']
        require(row['history_id'] == history['history_id'], f'{label}: belongs to a different scope history')
        require(type(row['position']) is int and last <= row['position'] <= len(history['events']),
                f'{label}: invalid history position')
        last = row['position']
        _record(row, label, operations, keys, others)
        require(row['note'] is None or isinstance(row['note'], str) and row['note'] == row['note'].strip() and
                bool(row['note']), f'{label}: invalid note')
        retired = row['retired']
        if retired is not None:
            require(isinstance(retired, dict) and set(retired) == RETIRED_FIELDS, f'{label}: invalid retirement')
            _record(retired, label + ' retirement', operations, keys, others)
            require(retired['reason'] is None or isinstance(retired['reason'], str) and
                    retired['reason'] == retired['reason'].strip() and bool(retired['reason']),
                    f'{label}: invalid retirement reason')


def _record(row, label, operations, keys, others):
    from .history import commit_id
    require(isinstance(row['operation_id'], str) and re.fullmatch(r'[0-9a-f]{32}', row['operation_id']) and
            row['operation_id'] not in operations, f'{label}: invalid or duplicate operation ID')
    operations.add(row['operation_id'])
    require(isinstance(row['recorded_at'], str) and _TIME.fullmatch(row['recorded_at']), f'{label}: invalid timestamp')
    require(row['head'] is None or commit_id(row['head']), f'{label}: invalid commit')
    key = row['request_id']
    if key is not None:
        from .disposition_state import validate_request_id
        validate_request_id(key, code='invalid_data')
        require(key not in keys and key not in others, f'{label}: duplicate project request ID')
        keys.add(key)


ACTIONS = {
    'record': 'record a named baseline at the current scope-history position',
    'list': 'list active baselines (with --all, retired ones too)',
    'show': 'compare a baseline with current scope membership',
    'retire': 'mark a baseline retired; history and its position are unchanged',
    'report': 'report scope changes and progress since a baseline or between history positions',
}


def add_arguments(parser, *, json_mode, common, once):
    actions = parser.add_subparsers(dest='baseline_action', required=True)
    for name, description in ACTIONS.items():
        sub = actions.add_parser(name, help=description, description=description, allow_abbrev=False)
        sub.json_mode, sub.command = json_mode, 'baseline'
        common(sub, suppress=True)
        if name not in ('list', 'report'):
            sub.add_argument('name', metavar='NAME', help='baseline name')
        if name == 'list':
            sub.add_argument('--all', action='store_true', help='include retired baselines')
        if name == 'show':
            sub.add_argument('--scope', action=once, metavar='KIND:NAME',
                             help='list identities added and removed in one scope (label:, sequence:, milestone:, '
                                  'release: or project)')
        if name == 'report':
            _report_arguments(sub, once)
        if name in ('record', 'retire'):
            sub.add_argument('--note' if name == 'record' else '--reason', action=once,
                             help='short note for the baseline' if name == 'record' else 'reason for retiring it')
            sub.add_argument('--request-id', action=once, metavar='KEY', help='project-wide exact retry key')
            sub.add_argument('--expected-revision', action=once, metavar='SHA256',
                             help='apply only if unchanged since the --dry-run preview that returned this revision')
            sub.add_argument('--dry-run', action='store_true', help='preview without writing')


def run_cli(root, args):
    from .contract import success, write_json
    action = args.baseline_action
    if action in ('record', 'retire'):
        function = record_baseline if action == 'record' else retire_baseline
        text = {'note': args.note} if action == 'record' else {'reason': args.reason}
        _, result = function(root, args.name, request_id=args.request_id,
                             expected_revision=args.expected_revision, dry_run=args.dry_run, **text)
    elif action == 'report':
        from .scope_reports import scope_report
        from .tracker import Tracker
        result = scope_report(Tracker(root), since=args.since, from_position=args.from_position,
                              since_time=args.since_time, until=args.until, until_position=args.until_position,
                              until_time=args.until_time, history_id=args.history_id, labels=args.scope_label,
                              sequences=args.scope_sequence, milestones=args.scope_milestone,
                              releases=args.scope_release,
                              project=args.project, identities=args.identities, member_limit=args.member_limit,
                              series=args.series)
    else:
        from .tracker import Tracker
        tracker = Tracker(root)
        result = (baseline_status(tracker, include_retired=args.all) if action == 'list' else
                  baseline_status(tracker, args.name, scope=args.scope))
    if args.json:
        write_json(success('baseline', result))
    else:
        for line in human_lines(action, result):
            print(line)
    return 0


def human_lines(action, result):
    from .model_presentation import diagnostic_text
    def describe(row):
        text = (f'{row["name"]}: position {row["position"]} ({row["events_since"]} events since), '
                f'{row["status"]}, recorded {row["recorded_at"] or "(preview)"}')
        return text + (f' — {diagnostic_text(row["note"])}' if row['note'] else '')
    if action == 'report':
        from .scope_reports import human_lines as report_lines
        return report_lines(result)
    if action in ('record', 'retire'):
        verb = {'record': 'Recorded', 'retire': 'Retired'}[action]
        prefix = 'Preview (nothing written): ' if result['dry_run'] else (
            'Already applied: ' if result['already_applied'] else f'{verb} baseline ')
        lines = [prefix + describe(result['baseline'])]
        if result['dry_run']:
            lines.append(f'Revision: {result["revision"]}')
        return lines
    if action == 'list':
        if result['history_id'] is None:
            return ['No scope history yet; recording a baseline starts it.']
        return [describe(row) for row in result['baselines']] or ['No baselines.']
    lines = [describe(result['baseline']), f'Current position: {result["position"]}']
    if result['unrecorded_changes']:
        lines.append(f'{result["unrecorded_changes"]} current change(s) are not yet recorded; sync records them.')
    if 'scope' in result:
        row = result['scope']
        lines.append(f'{row["scope"]}: {row["at_baseline"]} at baseline, {row["now"]} now')
        for label in ('added', 'removed'):
            members = [m if isinstance(m, str) else _commitment(m) for m in row[label]]
            lines.append(f'  {label.capitalize()}: ' + (', '.join(members) or 'none'))
        return lines
    for row in result['scopes']:
        lines.append(f'{row["scope"]}: {row["at_baseline"]} -> {row["now"]} (+{row["added"]} -{row["removed"]})')
    if not result['scopes']:
        lines.append('No membership changes since the baseline.')
    else:
        lines.append(result['notice'])
    return lines


def _commitment(value):
    return ' '.join(f'{k}:{v}' for k, v in sorted(value.items()))


def _report_arguments(sub, once):
    start = sub.add_mutually_exclusive_group()
    start.add_argument('--since', action=once, metavar='BASELINE', help='start at a baseline (default: observation start)')
    start.add_argument('--from-position', action=once, type=int, metavar='N', help='start at a history position')
    start.add_argument('--since-time', action=once, metavar='TIME',
                       help='start at the last position recorded at or before this UTC time or date')
    end = sub.add_mutually_exclusive_group()
    end.add_argument('--until', action=once, metavar='BASELINE', help='end at a baseline (default: latest position)')
    end.add_argument('--until-position', action=once, type=int, metavar='N', help='end at a history position')
    end.add_argument('--until-time', action=once, metavar='TIME', help='end at the last position at or before this time')
    sub.add_argument('--history-id', action=once, metavar='ID', help='refuse positions from a different history')
    for flag, help_ in (('label', 'label'), ('sequence', 'sequence'), ('milestone', 'milestone'),
                        ('release', 'release (task scope derived from its commitments)')):
        sub.add_argument('--' + flag, dest='scope_' + flag, action='append', default=[], metavar='NAME',
                         help=f'report this {help_}; repeatable')
    sub.add_argument('--project', action='store_true', help='report all live task identities')
    sub.add_argument('--identities', action='store_true', help='list identities (with causes for added/removed)')
    sub.add_argument('--member-limit', type=int, default=50, metavar='N', help='identities per measure (default 50)')
    sub.add_argument('--series', action='store_true',
                     help='add end-of-day committed and done counts per UTC day from the observation start')

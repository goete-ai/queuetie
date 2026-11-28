"""Public, provider-free commitment and rejection authoring over the native writer.

The adapter supplies explicit intent, never inferred consent. Relative placement
is canonicalized again under the common planning writer's lock, and retained
receipts keep mixed-batch retries stable after the joining items are planned.
"""
from __future__ import annotations

from copy import deepcopy
import json
from pathlib import Path
import re

from .errors import require
from .text_input import CAPTURE_REASON_MAX_BYTES, acquire_text, bounded_text

FLAGS = {'clear_selection': '--clear-selection', 'cancel_deferrals': '--cancel-deferral',
         'detach': '--detach-from-sequence', 'acknowledge_gates': '--acknowledge-gate',
         'reopen': '--reopen'}
PLACEMENT_FIELDS = ('group_only', 'in_sequence', 'at_start', 'at_end', 'before_item', 'after_item')


def add_arguments(parser, *, once):
    parser.epilog = (
        'Change commitment, not completion. Use --also for an explicit ordered batch. '
        'Fresh planning requires --group-only or --in-sequence with exactly one position. '
        'Name every required effect (for example --detach-from-sequence or --acknowledge-gate); '
        'a refusal lists any that are missing. --dry-run previews them, and passing its revision '
        'as --expected-revision optionally binds the apply to that exact review. '
        'Use --request-id to retry the same request safely. Providers never run. '
        'Rejection requires a nonblank reason; --reason-editor explicitly edits it. '
        'Reconsider a rejected feature with --to unplanned (review only) or --to planned '
        '(fresh placement and all checks); earlier rejection reasons stay in history. '
        'The plan command remains an advisory forecast.')
    parser.add_argument('task', metavar='ID', help='existing task ID or exact alias')
    parser.add_argument('--also', action='extend', nargs='+', default=[], metavar='ID',
                        help='additional explicit task IDs or aliases, in batch order (repeatable)')
    parser.add_argument('--to', action=once, required=True, choices=('planned', 'unplanned', 'rejected'),
                        help='explicit destination commitment; never inferred from placement or a timer')
    reason = parser.add_mutually_exclusive_group()
    reason.add_argument('--reason', action=once, metavar='TEXT',
                        help='nonblank decision rationale; at most 16384 UTF-8 bytes')
    reason.add_argument('--reason-file', action=once, metavar='FILE',
                        help='UTF-8 rationale file, or - for stdin; at most 16384 bytes, read once before locking')
    reason.add_argument('--reason-editor', action=once, nargs=0, const=True, default=False,
                        help='explicitly edit a rejection reason with VISUAL/EDITOR; not allowed with --dry-run')
    location = parser.add_mutually_exclusive_group()
    location.add_argument('--group-only', action=once, nargs=0, const=True, default=False,
                          help='fresh commitment to the unchanged numeric group, with no sequence membership')
    location.add_argument('--in-sequence', action=once, metavar='NAME',
                          help='fresh placement in this existing sequence; requires one explicit position')
    position = parser.add_mutually_exclusive_group()
    for flag in ('at-start', 'at-end'):
        position.add_argument('--' + flag, action=once, nargs=0, const=True, default=False,
                              help='insert the newly planned block ' + flag.replace('-', ' '))
    position.add_argument('--before-item', action=once, metavar='ID', help='insert before this existing sequence member or alias')
    position.add_argument('--after-item', action=once, metavar='ID', help='insert after this existing sequence member or alias')
    for key, flag in FLAGS.items():
        parser.add_argument(flag, dest=key, action='extend', nargs='+', metavar='ID',
                            help='explicit ' + key.replace('_', ' ') + ' consent; name the exact affected IDs (repeatable)')
    parser.add_argument('--amend-reason', action=once, nargs=0, const=True, default=False,
                        help='amend an existing decision rationale without changing its disposition')
    from .resolutions import add_arguments as resolution_arguments
    resolution_arguments(parser, once=once, amendment=True)
    parser.add_argument('--request-id', action=once, metavar='KEY', help='project-wide exact retry key')
    parser.add_argument('--expected-revision', action=once, metavar='SHA256',
                        help='opaque affected-input token from the fully consented --dry-run request')
    parser.add_argument('--dry-run', action='store_true', help='inspect the full proposal without writes or recovery')


def placement_intent(disposition, *, group_only=False, in_sequence=None, at_start=False,
                     at_end=False, before_item=None, after_item=None):
    """Reject contradictory syntax without reading project files or stdin."""
    require(isinstance(disposition, str) and disposition in ('planned', 'unplanned', 'rejected'), 'destination must be planned, unplanned or rejected', code='invalid_arguments')
    require(all(type(v) is bool for v in (group_only, at_start, at_end)),
            'placement switches must be booleans', code='invalid_arguments')
    require(all(v is None or isinstance(v, str) and bool(v) for v in (in_sequence, before_item, after_item)),
            'placement references must be nonempty names', code='invalid_arguments')
    positions = [('start', at_start), ('end', at_end), ('before', before_item), ('after', after_item)]
    selected = [(name, value) for name, value in positions if value]
    require(not (group_only and in_sequence is not None), 'choose group-only or a sequence, not both', code='invalid_arguments')
    require(len(selected) <= 1, 'choose exactly one sequence insertion position', code='invalid_arguments')
    require(bool(selected) == (in_sequence is not None),
            '--in-sequence requires exactly one position; positions require --in-sequence', code='invalid_arguments')
    require(disposition == 'planned' or not group_only and in_sequence is None,
            'off-plan work cannot have delivery placement', code='invalid_arguments')
    if group_only:
        return {'kind': 'group-only'}
    if in_sequence is not None:
        from .sequences import SEQUENCE_ID
        require(re.fullmatch(SEQUENCE_ID, in_sequence), 'invalid sequence name', code='invalid_arguments')
        return {'kind': selected[0][0], 'sequence': in_sequence,
                'anchor': selected[0][1] if selected[0][0] in ('before', 'after') else None}
    return None


def arguments(args):
    from .resolutions import arguments as resolution_arguments
    fields = {key: getattr(args, key) for key in PLACEMENT_FIELDS}
    placement_intent(args.to, **fields)
    validate_revision(args.expected_revision)
    require(not args.reason_editor or args.to == 'rejected' and not args.dry_run,
            '--reason-editor requires --to rejected and cannot be used with --dry-run', code='invalid_arguments')
    if args.to == 'rejected' and args.reason_file is None and not args.reason_editor:
        from .disposition_transitions import normalize_reason
        normalize_reason(args.reason, required=True)
    return dict(**fields, **resolution_arguments(args), amend_resolution=args.amend_resolution,
                reason=args.reason, reason_file=args.reason_file,
                actions={key: list(getattr(args, key) or ()) for key in FLAGS},
                amend_reason=args.amend_reason, request_id=args.request_id,
                expected_revision=args.expected_revision, dry_run=args.dry_run,
                include_optional=args.include_optional)


def validate_revision(value):
    require(value is None or isinstance(value, str) and re.fullmatch(r'[0-9a-f]{64}', value),
            '--expected-revision must be a captured 64-character lowercase SHA-256 token', code='invalid_arguments')


def resolve_placement(tracker, targets, intent, request_id):
    """Resolve one explicit block against the captured (and later locked) world.

    Only a matching key's original joining set is retained, never an old implicit
    sequence position. The normal native retry validator still compares the whole
    canonical request and verifies its live postconditions and decision history.
    """
    if intent is None:
        return {}
    joining = [i for i in targets if tracker.tasks[i].disposition != 'planned']
    retained = None
    if request_id is not None:
        retained = next((e['source_context']['request'] for e in tracker.state.get('planning_events', [])
                         if e['request_id'] == request_id), None)
    pending = tracker.state.get('pending_planning')
    if retained is None and isinstance(pending, dict) and pending.get('schema') == 1:
        # Exact unkeyed requests may also resume a durable intent. Any changed
        # operands are still refused by recover_planning's exact request check.
        retained = pending['request']
    if retained is not None:
        joining = [i for i in targets if i in retained.get('placement', {})]
    # A same-state placement without a receipt is NOT an implicit move. Keep the
    # supplied placement visible so the common proposal rejects it as irrelevant.
    if not joining:
        joining = list(targets)
    if intent['kind'] == 'group-only':
        return {i: 'group-only' for i in joining}
    name = intent['sequence']
    require(name in tracker.sequences, f'unknown sequence {name}', code='unknown_identity')
    items = [i for i in tracker.sequences[name].items if i not in joining]
    kind = intent['kind']
    if kind == 'start':
        position = 0
    elif kind == 'end':
        position = len(items)
    else:
        anchor = tracker.resolve_id(intent['anchor'])
        require(anchor in items, 'placement anchor must be an existing retained member of the destination sequence',
                code='conflict', details={'reason': 'invalid_placement', 'task': anchor, 'sequence': name})
        position = items.index(anchor) + (kind == 'after')
    return {i: {'sequence': name, 'position': position + offset} for offset, i in enumerate(joining)}


def disposition_tasks(root: str | Path, targets, disposition, *, reason=None, reason_file=None,
                      actions=None, group_only=False, in_sequence=None, at_start=False, at_end=False,
                      before_item=None, after_item=None, amend_reason=False, request_id=None,
                      expected_revision=None, dry_run=False, include_optional=False, resolution=None,
                      resolution_target=None, evidence_notes=(), evidence_message=None, amend_resolution=False,
                      _editor_revision=None):
    """Preview or publish one commitment/rejection batch via the native planning API.

    File/stdin input is bounded, captured once before any writer lock and checked
    against managed output aliases and configuration again before publication.
    Rejected identities support exact rejection repeats, explicit rationale
    amendments and explicit reconsideration: to unplanned review, or to planned
    with fresh placement and every dependency/gate/unit/selection check. Earlier
    decisions stay in history; the report names each prior rejection it leaves.
    """
    intent = placement_intent(disposition, group_only=group_only, in_sequence=in_sequence,
                              at_start=at_start, at_end=at_end, before_item=before_item, after_item=after_item)
    validate_revision(expected_revision)
    require(reason is None or reason_file is None, 'reason and reason_file are mutually exclusive', code='invalid_arguments')
    text = None
    if reason_file is not None:
        require(isinstance(reason_file, (str, Path)), 'reason_file must be a path or the string -', code='invalid_arguments')
        text = acquire_text(root, reason_file, 'planning reason', max_utf8_bytes=CAPTURE_REASON_MAX_BYTES)
        reason = text.text
    if reason is not None:
        bounded_text(reason, CAPTURE_REASON_MAX_BYTES, 'planning reason')
    from .disposition_transitions import normalize_reason
    reason = normalize_reason(reason, required=disposition == 'rejected')
    from .disposition_operations import transition_tasks
    tracker, report = transition_tasks(root, targets, disposition, reason=reason, actions=actions,
        amend_reason=amend_reason, request_id=request_id, expected_revision=expected_revision,
        resolution=resolution, resolution_target=resolution_target, evidence_notes=evidence_notes,
        evidence_message=evidence_message, amend_resolution=amend_resolution,
        dry_run=dry_run, include_optional=include_optional, _placement_intent=intent,
        _allowed_sources=('planned', 'unplanned', 'rejected'),
        _text_input=text, _editor_revision=_editor_revision)
    report = deepcopy(report)
    report.update(current=deepcopy(tracker.state['current']), head=tracker.head,
                  effects_basis='retained_receipt' if report['already_applied'] else 'current_proposal',
                  reconsideration=reconsideration_context(tracker, report))
    return tracker, report


def reconsideration_context(tracker, report):
    """Name the prior rejection each reconsidered target leaves.

    Derived from the retained planning history, never stored separately: the
    rejection event and its reason remain in task-state; only the current
    commitment changes. Dry runs and retries report the same prior decision.
    """
    from .disposition_state import latest_decisions
    events = tracker.state.get('planning_events', [])
    current = report.get('operation_id')
    if current is not None:
        events = events[:next((i for i, e in enumerate(events) if e['operation_id'] == current), len(events))]
    latest = latest_decisions({'planning_events': events})
    rows = []
    for ident, change in report['changes'].items():
        if change['changed'] and change['before'] == 'rejected':
            prior = latest.get(ident)
            rows.append(dict(task=ident, to=change['after'],
                             rejection_operation_id=prior['operation_id'] if prior else None,
                             rejection_reason=prior['reason'] if prior else None,
                             rejected_at=prior['recorded_at'] if prior else None))
    return rows


def human_disposition(report):
    """Render the detached proposal without emitting terminal control characters."""
    def literal(value):
        # JSON encoding escapes C0; ensure_ascii also escapes bidi/format controls.
        return json.dumps(value, ensure_ascii=True, sort_keys=True)
    mode = ('Preview' if report['dry_run'] else 'Already applied' if report['already_applied']
            else 'Applied' if report['changed'] else 'Unchanged')
    lines = [mode + ' planning decision (not completion):']
    for ident, change in report['changes'].items():
        lines.append(f'  {ident}: {change["before"]} -> {change["after"]}' + (' (unchanged)' if not change['changed'] else ''))
    if report.get('reason') is not None:
        lines.append('Reason: ' + literal(report['reason']))
    if report.get('resolutions'):
        lines.append('Resolutions: ' + literal(report['resolutions']))
    for row in report.get('reconsideration', ()):
        lines.append(f'Reconsidered {row["task"]}: earlier rejection retained in history: '
                     + literal(row['rejection_reason']))
    for key, label in (('placement', 'Fresh placement'), ('action_context', 'Explicit effects'),
                       ('impact', 'Delivery/dependency impact'), ('current', 'Current selection')):
        if key in report:
            lines.append(label + ': ' + literal(report[key]))
    for key, label in (('required_actions', 'Required actions'), ('missing_actions', 'Missing actions'),
                       ('unexpected_actions', 'Unexpected actions')):
        if key in report and any(report[key].values()):
            lines.append(label + ': ' + literal({FLAGS[k]: v for k, v in report[key].items() if v}))
    lines.append('Can apply: ' + ('yes' if report['can_apply'] else 'no; explicit reconciliation required'))
    if report.get('revision'):
        lines.append('Review revision: ' + report['revision'])
    if report.get('catalogue_diff'):
        lines.append('Catalogue diff: ' + literal(report['catalogue_diff']))
    if report.get('files'):
        lines.append('Output changes: ' + literal(report['files']))
    lines.append('Completion journal preserved; no successful implementation is asserted.')
    return '\n'.join(lines) + '\n'


__all__ = ['disposition_tasks']

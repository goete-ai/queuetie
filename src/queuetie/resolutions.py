"""Optional rejection resolutions; these decisions never certify completion."""
from __future__ import annotations

import re

from .catalogue import ID
from .errors import require

KINDS = ('wont-fix', 'infeasible', 'failed-attempt', 'duplicate-of', 'superseded-by')
LINK_KINDS = ('duplicate-of', 'superseded-by')
AMENDMENTS = ('reason_amendment', 'resolution_amendment')


def validate(value, known, *, targets=(), code='invalid_data'):
    require(isinstance(value, dict) and isinstance(value.get('kind'), str) and value['kind'] in KINDS,
            'unknown rejection resolution kind', code=code)
    kind = value['kind']
    fields = {'kind'} | ({'target'} if kind in LINK_KINDS else set())
    require(fields <= set(value) <= fields | ({'evidence'} if kind == 'failed-attempt' else set()),
            'invalid rejection resolution fields', code=code)
    if kind in LINK_KINDS:
        target = value['target']
        require(isinstance(target, str) and re.fullmatch(ID, target) and target in known,
                'unknown resolution target', code=code)
        require(not target.startswith('G') and target not in targets,
                'resolution target cannot be a gate or the rejected item itself', code=code)
    if 'evidence' in value:
        evidence = value['evidence']
        require(isinstance(evidence, dict) and bool(evidence) and set(evidence) <= {'notes', 'message'},
                'invalid failed-attempt evidence', code=code)
        if 'notes' in evidence:
            notes = evidence['notes']
            require(isinstance(notes, list) and bool(notes) and
                    all(isinstance(n, str) and re.fullmatch(r'[0-9a-f]{32}', n) for n in notes) and
                    len(notes) == len(set(notes)), 'evidence notes must be distinct note IDs', code=code)
        if 'message' in evidence:
            from .text_input import CAPTURE_REASON_MAX_BYTES
            message = evidence['message']
            require(isinstance(message, str) and bool(message.strip()) and '\0' not in message and
                    not any(0xD800 <= ord(c) <= 0xDFFF for c in message) and
                    len(message.encode('utf-8')) <= CAPTURE_REASON_MAX_BYTES and message.strip() == message,
                    'noncanonical resolution evidence message', code=code)


def canonical(tracker, disposition, resolution=None, *, target=None, evidence_notes=(), evidence_message=None,
              targets=()):
    """Resolve links once per snapshot; repeat under the writer lock before use."""
    require(isinstance(evidence_notes, (tuple, list)), 'evidence_notes must be a list of note IDs', code='invalid_arguments')
    if resolution is None:
        require(target is None and not evidence_notes and evidence_message is None,
                'resolution target/evidence requires a resolution kind', code='invalid_arguments')
        return None
    require(disposition == 'rejected', 'resolutions require rejected disposition', code='invalid_arguments')
    require(isinstance(resolution, str) and resolution in KINDS,
            'unknown rejection resolution kind', code='invalid_arguments')
    value = {'kind': resolution}
    require((target is not None) == (resolution in LINK_KINDS),
            'duplicate-of/superseded-by requires a target; other resolutions cannot have one', code='invalid_arguments')
    if target is not None:
        require(isinstance(target, str), 'resolution target must be a task ID or alias', code='invalid_arguments')
        value['target'] = tracker.resolve_id(target)
        require(value['target'] not in tracker.state.get('removed', {}),
                'resolution target is retired; restore it before linking', code='conflict')
    if evidence_notes or evidence_message is not None:
        from .disposition_transitions import normalize_reason
        from .text_input import bounded_text, CAPTURE_REASON_MAX_BYTES
        evidence = {}
        if evidence_notes:
            evidence['notes'] = list(evidence_notes)
        if evidence_message is not None:
            bounded_text(evidence_message, CAPTURE_REASON_MAX_BYTES, 'resolution evidence')
            evidence['message'] = normalize_reason(evidence_message, required=True)
        value['evidence'] = evidence
    validate(value, set(tracker.tasks), targets=targets, code='invalid_arguments')
    validate_notes(value, tracker.state, code='invalid_arguments')
    return value


def validate_notes(value, state, *, code='invalid_data'):
    notes = value.get('evidence', {}).get('notes', ())
    require(set(notes) <= {n['operation_id'] for n in state.get('notes', [])},
            'resolution evidence refers to an unknown note ID', code=code)


def resolution_of(event, ident):
    return event.get('resolutions', {}).get(ident) if event else None


def applies(event, ident, previous):
    return event['changes'][ident]['changed'] or (event['kind'] in AMENDMENTS and previous is not None and
            (previous['reason'] != event['reason'] or resolution_of(previous, ident) != resolution_of(event, ident)))


def target_status(tracker, resolution):
    """Current snapshot diagnostics, kept separate from the immutable decision."""
    if not resolution or resolution['kind'] not in LINK_KINDS:
        return {}
    ident = resolution['target']
    retired = ident in tracker.state.get('removed', {})
    task = tracker._archived_tasks[ident] if retired else tracker.tasks[ident]
    status = dict(task=ident, state='removed' if retired else 'done' if task.done else 'pending',
                  disposition=task.disposition)
    if retired or task.disposition == 'rejected':
        status['warning'] = 'replacement is retired' if retired else 'replacement is rejected'
    return {'resolution_target': status}


def add_arguments(parser, *, once, amendment=False):
    parser.add_argument('--resolution', action=once, choices=KINDS, help='optional typed rejection resolution')
    parser.add_argument('--resolution-target', action=once, metavar='ID', help='live task ID or alias for duplicate-of/superseded-by')
    parser.add_argument('--evidence-note', action='append', default=[], metavar='NOTE_ID', help='retained note ID supporting a failed attempt (repeatable)')
    parser.add_argument('--evidence-message', action=once, metavar='TEXT', help='failed-attempt evidence; never completion')
    if amendment:
        parser.add_argument('--amend-resolution', action=once, nargs=0, const=True, default=False,
                            help='explicitly amend the resolution of an already rejected item')


def arguments(args):
    return dict(resolution=args.resolution, resolution_target=args.resolution_target,
                evidence_notes=args.evidence_note, evidence_message=args.evidence_message)


def human(value):
    import json
    text = value['kind'] + (' ' + value['target'] if 'target' in value else '')
    if 'evidence' in value:
        text += '; evidence ' + json.dumps(value['evidence'], ensure_ascii=True, sort_keys=True)
    return text

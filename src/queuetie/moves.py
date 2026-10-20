"""Public atomic sequence moves: exact requests, bounded input, one shared writer.

This adapter never acquires a writer lock while reading stdin/files, launches an
editor, discovers a provider, or synthesizes consent from the current graph.
"""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import re
from typing import Any

from .errors import TaskError, require
from .sequences import SEQUENCE_ID
from .sequence_transfers import ACTIONS

MAX_REQUEST_BYTES = 1_048_576
MAX_REQUEST_DEPTH = 32


def add_arguments(parser, *, once) -> None:
    """Static parser declarations, shared with completion; no project reads."""
    parser.epilog = (
        'Give ordered IDs, one --source ID=SEQUENCE:INDEX (or ID=none) per target, '
        'and either --to NAME --position INDEX or --detach. Indices are zero-based; '
        'remove all targets before interpreting the destination index. '
        'Alternatively --request-file FILE (or - for stdin) supplies the complete '
        'JSON request, including compound planning actions or a delivery object '
        'for milestone ownership and gate reorganization. It cannot be mixed '
        'with inline request fields. --expected-revision may bind either mode. '
        'No editor or provider code runs. Legacy edit --sequence is not an atomic move.')
    parser.add_argument('targets', nargs='*', metavar='ID', help='existing task IDs or exact aliases, in insertion order')
    parser.add_argument('--request-file', action=once, metavar='FILE',
                        help='complete UTF-8 JSON request; - means stdin; maximum 1048576 bytes, no editor')
    parser.add_argument('--source', action='append', metavar='ID=NAME:INDEX',
                        help='exact original source for one target; repeat in any order; ID=none asserts unsequenced')
    destination = parser.add_mutually_exclusive_group()
    destination.add_argument('--to', action=once, metavar='NAME', help='existing destination sequence, never an implicit new container')
    destination.add_argument('--detach', action=once, nargs=0, const=True, default=False,
                             help='remove delivery-sequence membership; retain task identity and planning state unless explicitly changed')
    parser.add_argument('--position', action=once, type=int, metavar='INDEX',
                        help='zero-based insertion index in the destination after removing all named targets')
    parser.add_argument('--reason', action=once, metavar='TEXT', help='transfer rationale; nonblank rationale required for reopen actions')
    for name in ACTIONS:
        parser.add_argument('--' + name.replace('_', '-'), action='extend', nargs='+', metavar='ID',
                            help='explicit ' + name.replace('_', ' ') + ' consent; name the exact required set (repeatable)')
    parser.add_argument('--request-id', action=once, metavar='KEY', help='project-wide exact retry key; never reuse for another intent')
    parser.add_argument('--expected-revision', action=once, metavar='SHA256', help='opaque affected-input token returned by --dry-run')
    parser.add_argument('--dry-run', action='store_true', help='review the complete proposal without writes, recovery or identity reservation')
    parser.add_argument('--summary', action='store_true',
                        help='with --dry-run on a milestone reorganization (--request-file with delivery), print only the '
                             'compact impact summary; JSON always includes it')


def request_from_arguments(args) -> dict[str, Any] | None:
    """Reject ambiguous/mixed CLI modes before root discovery or input reads."""
    revision = args.expected_revision
    require(not args.summary or args.dry_run, '--summary requires --dry-run', code='invalid_arguments')
    require(revision is None or re.fullmatch(r'[0-9a-f]{64}', revision) is not None,
            '--expected-revision must be a captured 64-character lowercase SHA-256 token', code='invalid_arguments')
    if args.request_file is not None:
        require(not args.targets and args.source is None and args.to is None and not args.detach
                and args.position is None and args.reason is None and args.request_id is None
                and not args.include_optional and not any(getattr(args, key) is not None for key in ACTIONS),
                '--request-file cannot be combined with inline targets, placement, actions, reason, retry key or optional policy',
                code='invalid_arguments')
        return None
    require(bool(args.targets), 'move requires ordered target IDs or --request-file', code='invalid_arguments')
    require(bool(args.source), 'move requires one explicit --source per target', code='invalid_arguments')
    require(args.to is not None or args.detach, 'move requires --to NAME or --detach', code='invalid_arguments')
    require((args.position is None if args.detach else args.position is not None and args.position >= 0),
            '--to requires a nonnegative --position; --detach cannot take --position', code='invalid_arguments')
    require(args.to is None or re.fullmatch(SEQUENCE_ID, args.to), '--to requires a lowercase sequence ID', code='invalid_arguments')
    sources: dict[str, Any] = {}
    for value in args.source:
        ident, sep, locator = value.partition('=')
        require(bool(ident) and bool(sep) and ident not in sources,
                '--source requires unique ID=NAME:INDEX or ID=none assertions', code='invalid_arguments')
        if locator == 'none':
            sources[ident] = None
        else:
            name, sep, index = locator.rpartition(':')
            require(bool(sep) and re.fullmatch(SEQUENCE_ID, name) and re.fullmatch(r'[0-9]+', index),
                    '--source requires ID=NAME:INDEX or ID=none', code='invalid_arguments')
            try:
                position = int(index)
            except ValueError as error:
                raise TaskError('--source index is too large', code='invalid_arguments') from error
            sources[ident] = dict(sequence=name, position=position)
    return dict(targets=list(args.targets), source=sources, destination=args.to, position=args.position,
                actions={key: list(getattr(args, key) or ()) for key in ACTIONS},
                reason=args.reason, request_id=args.request_id, include_optional=args.include_optional)


def _request_object(value: object) -> dict[str, Any]:
    """Detach exact JSON data without invoking arbitrary object conversion hooks."""
    from .strict_json import encode_json_object, ResultBoundaryError
    from .storage import decode_json
    require(type(value) is dict, 'move requires a JSON request object', code='invalid_arguments',
            details={'reason': 'invalid_request'})
    try:
        encoded = encode_json_object(value, max_bytes=MAX_REQUEST_BYTES, max_depth=MAX_REQUEST_DEPTH)
    except ResultBoundaryError as error:
        raise TaskError('move request: ' + str(error), code='invalid_arguments',
                        details={'reason': error.code}) from error
    return decode_json(encoded, 'move request')


def move_tasks(root: str | Path, request: dict[str, Any] | None = None, *,
               request_file: str | Path | None = None, expected_revision: str | None = None,
               dry_run: bool = False, _require_delivery: bool = False):
    """Return ``(Tracker, detached_report)`` for one explicit atomic transfer.

    Supply exactly one complete request object or UTF-8 JSON request file. Only a
    string '-' reads stdin; Path('-') names a literal file. Sources/placement and
    companion decisions are never inferred. File input is captured once before
    locking, then its project/output bindings are revalidated by the writer.

    ``expected_revision`` may be in the request or this keyword, not both. A true
    no-op or exact keyed retry performs no writes; a preview cannot recover an
    interrupted writer. TaskError retains the ordinary typed error contract.
    """
    require(type(dry_run) is bool, 'dry_run must be a boolean', code='invalid_arguments')
    require((request is None) != (request_file is None),
            'supply exactly one request object or request_file', code='invalid_arguments')
    require(expected_revision is None or type(expected_revision) is str and
            re.fullmatch(r'[0-9a-f]{64}', expected_revision),
            'expected_revision must be a captured 64-character lowercase SHA-256 token', code='invalid_arguments')
    text_input = None
    if request_file is not None:
        from .text_input import acquire_text
        from .storage import decode_json
        require(isinstance(request_file, (str, Path)), 'request_file must be a path or the string -', code='invalid_arguments')
        text_input = acquire_text(root, request_file, 'move request', max_utf8_bytes=MAX_REQUEST_BYTES)
        request = decode_json(text_input.text, 'move request')
    raw = _request_object(request)
    require(not _require_delivery or 'delivery' in raw, 'milestone reorganization requires delivery intent', code='invalid_arguments')
    if expected_revision is not None:
        require('expected_revision' not in raw, 'expected_revision was supplied both inside and outside the request',
                code='invalid_arguments')
        raw['expected_revision'] = expected_revision
    from .sequence_transfer_operations import transfer_tasks
    tracker, report = transfer_tasks(root, raw, dry_run=dry_run, _text_input=text_input)
    # Exact retries use retained context, never a reconstructed historical graph.
    # Older receipts retain acknowledgement pairs rather than full graph detail.
    report = deepcopy(report)
    report['associated_actions'] = deepcopy(report['request']['actions'])
    report['effects_basis'] = 'retained_receipt' if report['already_applied'] else 'current_proposal'
    if 'gate_effects' not in report:
        report['gate_effects'] = deepcopy(report.get('action_context', {}).get('acknowledge_gates', {}))
    return tracker, report


__all__ = ['move_tasks', 'MAX_REQUEST_BYTES', 'MAX_REQUEST_DEPTH']

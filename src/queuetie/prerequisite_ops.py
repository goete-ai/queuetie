"""Bounded prerequisite-only proposals over native catalogue authoring.

No independent transaction log: one authoritative TASKS replacement, then the
ordinary generated-view publisher. Retrying exact assignments is a no-op.
"""
from __future__ import annotations

from contextlib import nullcontext
from pathlib import Path

from .errors import require
from .operations import _edited_catalogue, _load, _publish, _updated
from .references import dependent, inspect, normalize, parse
from .storage import state_lock, decode_json


def prepare(tracker, request):
    """Stage different edge assignments against one snapshot, validating once."""
    from .moves import _request_object
    request = _request_object(request)
    require(set(request) == {'edits'} and isinstance(request['edits'], list) and 0 < len(request['edits']) <= 1000,
            'prerequisite proposal requires 1 to 1000 edits', code='invalid_arguments')
    edits, resolved, spans = [], set(), []
    for row in request['edits']:
        require(isinstance(row, dict) and 'dependent' in row and set(row) <= {'dependent', 'requires', 'after'}
                and len(row) > 1, 'each edit requires dependent and requires/after assignments', code='invalid_arguments')
        ident = dependent(tracker, row['dependent'], start=True)
        require(ident not in resolved, f'duplicate dependent boundary {ident}', code='invalid_arguments')
        resolved.add(ident)
        fields = {}
        for kind in ('requires', 'after'):
            if kind in row:
                require(isinstance(row[kind], list), kind + ' must be a list', code='invalid_arguments')
                fields[kind] = [tracker.resolve_reference(ref) for ref in row[kind]]
        if parse(ident):
            # A start barrier is stored once in its container's declaration.
            from .barriers import assign, entity, members
            kind, name, _ = parse(ident)
            container = entity(tracker, kind, name)
            start = assign(tracker, container.start_barrier, fields.get('requires'), fields.get('after'))
            spans.append((container.metadata_start, container.metadata_end, _declaration(kind, container, start)))
            edits.append(dict(dependent=ident, task=None, members=members(tracker, kind, name), **fields))
            continue
        candidate = _edited_catalogue(tracker, [ident], fields)
        task = tracker.tasks[ident]
        # _edited_catalogue is the native lossless metadata editor. Only the
        # changed task span is copied; offsets always address the same source.
        suffix = len(tracker.catalogue_text) - task.end
        spans.append((task.start, task.end, candidate[task.start:len(candidate)-suffix if suffix else None]))
        edits.append(dict(dependent=normalize(row['dependent'], tracker.resolve_id), task=ident, **fields))
    text = tracker.catalogue_text
    for start, end, value in sorted(spans, reverse=True):
        text = text[:start] + value + text[end:]
    updated = _updated(tracker, catalogue=text)
    from .barriers import members
    for edit in edits:
        if edit['task'] is None:
            # Report membership in the proposed generation, after every edit.
            kind, name, _ = parse(edit['dependent'])
            edit['members'] = members(updated, kind, name)
    active = updated.active()
    if active:
        require(not updated.blockers(updated.tasks[active['task']].key),
                'prerequisite edit would block active work; clear selection first', code='conflict')
    return updated, edits


def _declaration(kind, container, start):
    if kind == 'sequence':
        from .sequences import metadata
        return metadata(container.items, start)
    if kind == 'milestone':
        from .milestones import metadata
        return metadata(container.items, container.gate, start)
    from .releases import metadata
    return metadata(container.commitments, container.gate, start, container.version)  # keep a declared version (47.08)


def change_prerequisites(root, request=None, *, request_file=None, expected_revision=None, dry_run=False):
    """Return (Tracker, detached report); callers never supply callbacks under lock."""
    require((request is None) != (request_file is None), 'supply a request or request_file', code='invalid_arguments')
    require(type(dry_run) is bool, 'dry_run must be boolean', code='invalid_arguments')
    from .text_input import acquire_text
    source = acquire_text(root, request_file, 'prerequisite request', max_utf8_bytes=1_048_576) if request_file is not None else None
    if source is not None:
        request = decode_json(source.text.encode('utf-8'), 'prerequisite request')
    from .moves import _request_object
    request = _request_object(request)
    with (nullcontext() if dry_run else state_lock(Path(root).resolve())):
        tracker, files = _load(root, read_only=dry_run)
        if source is not None:
            source.validate(tracker.config)
        from .milestone_ops import _revision
        revision = _revision(tracker, request)
        require(expected_revision is None or expected_revision == revision, 'prerequisite proposal changed; preview again',
                code='conflict', details={'reason': 'stale_revision'})
        updated, edits = prepare(tracker, request)
        outputs = [(updated.config.tasks, updated.catalogue_text), (updated.config.todo, updated.markdown())]
        from .preview import describe
        tasks = [i for e in edits for i in ([e['task']] if e['task'] else e['members'])]
        report = describe(tracker, updated, outputs, operation='prerequisites', tasks=list(dict.fromkeys(tasks)))
        report.update(result='ok', dry_run=dry_run, revision=revision, edits=edits,
                      changed=updated.catalogue_text != tracker.catalogue_text)
        if not dry_run and report['changed']:
            _publish(updated, files, outputs, operation='prerequisites')
        return updated, report


def add_arguments(parser, *, once):
    parser.add_argument('reference', nargs='?', help='task ID/alias or kind:identity:boundary (container start barriers: kind:name:start)')
    parser.add_argument('--requires', nargs='*', help='replace the dependent boundary\'s capability prerequisites')
    parser.add_argument('--after', nargs='*', help='replace its durable ordering prerequisites')
    parser.add_argument('--request-file', action=once, help='UTF-8 JSON edits, or - for stdin (maximum 1 MiB)')
    parser.add_argument('--expected-revision', action=once, help='revision returned by the preview')
    parser.add_argument('--dry-run', action='store_true')


def run_cli(root, args):
    from .contract import success, write_json
    from .tracker import Tracker
    require(args.request_file is None or args.reference is None and args.requires is None and args.after is None,
            'request-file cannot combine with inline reference or fields', code='invalid_arguments')
    editing = args.requires is not None or args.after is not None or args.request_file is not None
    if editing:
        require(args.reference is not None or args.request_file is not None, 'name a dependent reference', code='invalid_arguments')
        request = None if args.request_file is not None else dict(edits=[dict(dependent=args.reference,
            **{k: getattr(args, k) for k in ('requires', 'after') if getattr(args, k) is not None})])
        _, result = change_prerequisites(root, request, request_file=args.request_file,
                                         expected_revision=args.expected_revision, dry_run=args.dry_run)
    else:
        require(args.reference is not None and not args.dry_run and args.expected_revision is None,
                'inspection requires a reference and no mutation flags', code='invalid_arguments')
        tracker = Tracker(root)
        result = inspect(tracker, args.reference)
    if args.json:
        write_json(success('prerequisites', result))
    else:
        # ASCII JSON is terminal-safe and retains full provenance and scope.
        import json
        print(json.dumps(result, indent=2, ensure_ascii=True))
    return 0

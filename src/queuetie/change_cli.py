"""`revision` and `watch`: cheap change detection for CLI JSON clients (45.01)."""
from __future__ import annotations

import json
import sys
import time

from . import changes
from .contract import failure, success, write_json
from .errors import TaskError


def revision(root, args):
    current = changes.probe(root, include_optional=args.include_optional)
    result = current.to_dict()
    if args.since is not None:
        old_revision, parts = changes.decode_cursor(args.since)
        result['changes'] = changes.scoped_report(old_revision, parts, current, limit=args.limit)
    if args.json:
        write_json(success('revision', result))
    else:
        print(result['revision'])
        if 'changes' in result:
            report = result['changes']
            print('unchanged' if not report['changed'] else
                  f'changed ({report["precision"]}): ' + ', '.join(report['scopes']))
    return 0


def _line(value, json_mode):
    if json_mode:
        print(json.dumps(value, ensure_ascii=True, allow_nan=False, separators=(',', ':')), flush=True)
        return
    data = value.get('data') or {}
    if not value['ok']:
        print(f'error: {value["error"]["message"]}', flush=True)
    elif data['event'] == 'start':
        print(f'watching {data["revision"]}', flush=True)
    else:
        report = data['report']
        tasks = ', '.join(row['task'] for row in report['tasks'])
        print(f'{report["to_revision"]} {report["precision"]}: {", ".join(report["scopes"])}'
              + (f'; tasks {tasks}' if tasks else ''), flush=True)


def watch(root, args):
    """Hold one captured generation and print a report whenever the probe sees another.

    Unchanged polls only probe. A failure (such as an interrupted publication)
    is printed once per distinct error and watching continues from the last
    good generation, so no change between the two is lost.
    """
    from .tracker import Tracker
    changes.check_limit(args.limit)
    held = Tracker(root, include_optional=args.include_optional)
    current = changes.tracker_probe(held)
    _line(success('watch', dict(event='start', revision=current.revision, cursor=current.cursor)), args.json)
    reported, last_error = 0, None
    deadline = None if args.timeout is None else time.monotonic() + args.timeout
    while args.max_reports is None or reported < args.max_reports:
        if deadline is not None:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                break
            time.sleep(min(args.interval, remaining))
        else:
            time.sleep(args.interval)
        try:
            if changes.probe(root, include_optional=args.include_optional).revision == current.revision:
                last_error = None
                continue
            fresh = Tracker(root, include_optional=args.include_optional)
            report = changes.report(held, fresh, limit=args.limit)
        except TaskError as error:
            key = (error.code, str(error))
            if key != last_error:
                _line(failure('watch', error), args.json)
                last_error = key
            continue
        last_error = None
        if not report['changed']:
            continue
        held, current = fresh, changes.tracker_probe(fresh)
        _line(success('watch', dict(event='change', revision=current.revision, cursor=current.cursor,
                                    report=report)), args.json)
        reported += 1
    return 0


def run_cli(root, args):
    if args.command == 'revision':
        return revision(root, args)
    if args.interval <= 0 or args.interval > 3600:
        raise TaskError('watch --interval must be greater than 0 and at most 3600 seconds', code='invalid_arguments')
    if args.max_reports is not None and args.max_reports < 1:
        raise TaskError('watch --max-reports must be at least 1', code='invalid_arguments')
    if args.timeout is not None and not 0 <= args.timeout <= 86400:
        raise TaskError('watch --timeout must be from 0 to 86400 seconds', code='invalid_arguments')
    try:
        return watch(root, args)
    finally:
        sys.stdout.flush()

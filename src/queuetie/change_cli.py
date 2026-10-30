"""`revision` and `watch`: cheap change detection for CLI JSON clients (45.01)."""
from __future__ import annotations

import json
import os
import select
import sys
import threading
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


# How often an idle watch checks for a vanished consumer, independent of --interval (01.15).
CONSUMER_CHECK_SECONDS = 0.2


def consumer_gone_check(stream=None):
    """A function reporting whether `stream`'s reader has gone away, or None where it cannot be observed.

    Closing the read end of a pipe, socket or terminal is otherwise only seen at
    the next write, which an idle watch may never make. poll() reports it as
    POLLHUP or POLLERR on the write end (POLLOUT must be requested on macOS).
    Regular files never hang up, and a descriptor poll() cannot observe (such as
    /dev/null on macOS, POLLNVAL) or a platform without poll() disables the check.
    """
    stream = sys.stdout if stream is None else stream
    if not hasattr(select, 'poll'):
        return None
    try:
        descriptor = stream.fileno()
        poller = select.poll()
        poller.register(descriptor, select.POLLOUT)
        if any(events & select.POLLNVAL for _, events in poller.poll(0)):
            return None
    except (AttributeError, OSError, ValueError):
        return None

    def gone():
        try:
            return any(events & (select.POLLHUP | select.POLLERR) for _, events in poller.poll(0))
        except OSError:
            return True
    return gone


def _stop_when_gone(gone):
    """Exit as soon as the consumer goes away, whether idle, probing or reporting.

    Only this thread polls the output (a poll object is not shared between
    threads). A probe of a large tracker can take seconds, so checking between
    probes would notice late. A watch only reads (a probe's reader lock is
    released by the kernel at exit) and has nobody left to write to, so it exits
    at once with code 0.
    """
    def monitor():
        while True:
            time.sleep(CONSUMER_CHECK_SECONDS)
            if gone():
                os._exit(0)
    threading.Thread(target=monitor, name='queuetie-watch-consumer', daemon=True).start()


def watch(root, args):
    """Hold one captured generation and print a report whenever the probe sees another.

    Unchanged polls only probe. A failure (such as an interrupted publication)
    is printed once per distinct error and watching continues from the last
    good generation, so no change between the two is lost. When the output's
    reader goes away (a closed pipe, a disconnected SSH client), the watch exits
    with code 0 within about CONSUMER_CHECK_SECONDS, without writing, whether
    it is idle or probing (01.15).
    """
    from .tracker import Tracker
    changes.check_limit(args.limit)
    held = Tracker(root, include_optional=args.include_optional)
    current = changes.tracker_probe(held)
    from .read_cli import capability
    _line(success('watch', dict(event='start', revision=current.revision, cursor=current.cursor,
                               read_reports=capability())), args.json)
    reported, last_error, previous_probe = 0, None, None
    gone = consumer_gone_check()
    if gone is not None:
        _stop_when_gone(gone)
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
            observed = changes.probe(root, include_optional=args.include_optional, previous=previous_probe,
                                     retain_capture=True)
            # Keep only the thin exact-byte hint between polls, not an expanded
            # state or whole captured project. The changed tracker owns those.
            previous_probe = changes.Probe(observed.revision, observed.components, observed._state)
            if observed.revision == current.revision:
                last_error = None
                continue
            fresh = Tracker(root, include_optional=args.include_optional,
                            _captured=observed._captured, _previous=held, _decoded=observed._decoded)
            fresh_probe = changes.tracker_probe(fresh)
            report = changes.report(held, fresh, limit=args.limit, probes=(current, fresh_probe))
        except TaskError as error:
            key = (error.code, str(error))
            if key != last_error:
                _line(failure('watch', error), args.json)
                last_error = key
            continue
        finally:
            observed = None
        last_error = None
        if not report['changed']:
            continue
        held, current = fresh, fresh_probe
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

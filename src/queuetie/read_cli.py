"""Bounded API-v1 reports with the identity of their single capture (01.16)."""
import json
import sys

from .api import Project, Snapshot
from .changes import tracker_probe
from .contract import error_exit_code, failure, success
from .errors import TaskError, require
from .storage import decode_json

VERSION = 1
METHODS = ('status', 'inventory', 'next_task')
REQUEST_BYTES = 16384
RESPONSE_BYTES = 1024 * 1024
ERROR_BYTES = 64 * 1024


def capability():
    # `stdin`: `read --stdin` answers JSON-lines requests from one held capture (48.05).
    return dict(version=VERSION, methods=list(METHODS), stdin=True)


def arguments(method, positional, options):
    require(method in METHODS, 'unsupported read method', code='invalid_arguments')
    try:
        size = len(positional.encode('utf-8')) + len(options.encode('utf-8'))
        require(size <= REQUEST_BYTES, 'read request exceeds 16384 bytes', code='invalid_arguments')
        positional = decode_json(positional, 'read --args')
        options = decode_json(options, 'read --options')
    except (TaskError, UnicodeError) as error:
        raise TaskError(str(error), code='invalid_arguments') from error
    require(type(positional) is list and type(options) is dict,
            'read requires an args array and options object', code='invalid_arguments')
    if method == 'status':
        require(len(positional) == 1 and type(positional[0]) is str and bool(positional[0]),
                'status requires one task ID', code='invalid_arguments')
        require(all(k in ('context', 'history', 'dependencies') and type(v) is bool
                    for k, v in options.items()), 'invalid status options', code='invalid_arguments')
    else:
        require(not positional, method + ' takes no positional arguments', code='invalid_arguments')
    if method == 'next_task':
        require(set(options) <= {'claimant'} and
                (options.get('claimant') is None or type(options['claimant']) is str),
                'invalid next_task options', code='invalid_arguments')
    if method == 'inventory':
        sequences = {'states', 'dispositions', 'parents', 'groups', 'labels', 'providers'}
        numbers = {'limit', 'offset', 'min_priority', 'max_priority'}
        texts = {'search', 'label_mode', 'sort'}
        require(set(options) <= sequences | numbers | texts | {'has_model'},
                'invalid inventory options', code='invalid_arguments')
        for key, value in options.items():
            if key in sequences:
                valid = type(value) is list and all(type(v) is str for v in value)
            elif key in numbers:
                valid = value is None or type(value) is int
            elif key in texts:
                valid = value is None or type(value) is str
            else:
                valid = value is None or type(value) is bool
            require(valid, 'invalid inventory option: ' + key, code='invalid_arguments')
        require(type(options.get('limit')) is int and 1 <= options['limit'] <= 1000,
                'read inventory requires limit from 1 to 1000', code='invalid_arguments')
    return positional, options


def report(root, method, positional, options, *, include_optional=False):
    positional, options = arguments(method, positional, options)
    return answer(Project(root, include_optional=include_optional).capture(), method, positional, options)


def answer(snapshot, method, positional, options):
    """One validated request against one capture, labelled with that capture's identity."""
    # This is core code, using the already captured tracker to encode its native
    # recovery cursor. No second capture/probe can silently label older data new.
    identity = dict(version=VERSION, root=snapshot.root, revision=snapshot.revision,
                    cursor=tracker_probe(snapshot._tracker).cursor)
    try:
        query = {'status': Snapshot.status, 'inventory': Snapshot.inventory,
                 'next_task': Snapshot.next_task}[method]
        return success('read', dict(snapshot=identity, report=query(snapshot, *positional, **options).data))
    except (TaskError, OSError, KeyboardInterrupt) as error:
        result = failure('read', error, exit_code=error_exit_code(error))
        result['error']['details'] = {**result['error']['details'], 'snapshot': identity}
        return result


def encoded(result, extra=None):
    """One bounded JSON line; `extra` (the loop's echoed `id`) survives an oversize replacement."""
    extra = extra or {}
    raw = json.dumps({**result, **extra}, ensure_ascii=True, allow_nan=False, separators=(',', ':')) + '\n'
    limit = RESPONSE_BYTES if result['ok'] else ERROR_BYTES
    if len(raw) > limit:  # ASCII encoding: characters are bytes.
        identity = result['data']['snapshot'] if result['ok'] else result['error']['details'].get('snapshot')
        details = dict(limit=limit, reason='response_too_large')
        if identity is not None:
            details['snapshot'] = identity
        result = failure('read', TaskError('read response exceeds byte limit', code='invalid_arguments',
                                         details=details))
        raw = json.dumps({**result, **extra}, ensure_ascii=True, allow_nan=False, separators=(',', ':')) + '\n'
    return result['exit_code'], raw


def _requests(stream):
    """Yield (line bytes or None if oversized) for each nonblank request line, never holding more than the bound."""
    while True:
        line = stream.readline(REQUEST_BYTES + 2)
        if not line:
            return
        if not line.endswith(b'\n') and len(line) > REQUEST_BYTES:
            while line and not line.endswith(b'\n'):  # discard the rest of an oversized line
                line = stream.readline(65536)
            yield None
            continue
        body = line.rstrip(b'\r\n')
        if len(body) > REQUEST_BYTES:
            yield None
        elif body.strip():
            yield body


def _parse(body):
    """(method, args JSON, options JSON, extra) for one request line; extra holds a valid echoed id."""
    try:  # the same strict boundary as --args/--options: no duplicate keys or nonfinite numbers
        value = decode_json(body, 'read request')
    except (TaskError, UnicodeError, ValueError) as error:
        raise TaskError('read request must be one strict UTF-8 JSON object per line', code='invalid_arguments',
                        details={'reason': 'invalid_request'}) from error
    require(type(value) is dict, 'read request must be a JSON object', code='invalid_arguments',
            details={'reason': 'invalid_request'})
    extra = {}
    if 'id' in value:
        require(type(value['id']) in (str, int), 'read request id must be a string or integer',
                code='invalid_arguments', details={'reason': 'invalid_request'})
        extra['id'] = value['id']
    require(not set(value) - {'id', 'method', 'args', 'options'}, 'read request accepts id, method, args and options',
            code='invalid_arguments', details={'reason': 'invalid_request', **extra})
    require(type(value.get('method')) is str, 'read request needs a method', code='invalid_arguments',
            details={'reason': 'invalid_request', **extra})
    return value['method'], json.dumps(value.get('args', [])), json.dumps(value.get('options', {})), extra


def loop(root, *, include_optional=False, stdin=None, stdout=None):
    """`read --stdin`: answer JSON-lines requests in order from one held capture (48.05).

    Before each request the revision is probed; an unchanged project is answered
    from the held capture and a changed one is captured again. Each response
    names its capture. A bad line gets an error line and the loop continues. No
    lock is held between requests and nothing is written. End of input exits 0.
    """
    stdin = sys.stdin.buffer if stdin is None else stdin
    stdout = sys.stdout if stdout is None else stdout
    project = Project(root, include_optional=include_optional)
    snapshot = None
    try:
        for body in _requests(stdin):
            extra = {}
            try:
                require(body is not None, 'read request line exceeds 16384 bytes', code='invalid_arguments',
                        details={'reason': 'request_too_large', 'limit': REQUEST_BYTES})
                method, positional, options, extra = _parse(body)
                positional, options = arguments(method, positional, options)
                snapshot = project.capture() if snapshot is None else project.refresh(snapshot)
                result = answer(snapshot, method, positional, options)
            except (TaskError, OSError) as error:
                result = failure('read', error, exit_code=error_exit_code(error))
                if not extra and 'id' in (getattr(error, 'details', None) or {}):
                    extra = {'id': error.details['id']}
            stdout.write(encoded(result, extra)[1])
            stdout.flush()
    except KeyboardInterrupt:
        return 130
    except BrokenPipeError:
        return 0  # the reader went away; nothing was written to the project
    return 0


def run_cli(root, args):
    require(args.json, 'read requires --json', code='invalid_arguments')
    if args.stdin:
        return loop(root, include_optional=args.include_optional)
    try:
        result = report(root, args.method, args.args if args.args is not None else '[]',
                        args.options if args.options is not None else '{}', include_optional=args.include_optional)
    except (TaskError, OSError, KeyboardInterrupt) as error:
        result = failure('read', error, exit_code=error_exit_code(error))
    code, raw = encoded(result)
    (sys.stderr if code else sys.stdout).write(raw)
    return code

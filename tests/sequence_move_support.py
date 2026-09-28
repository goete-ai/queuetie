"""Shared assertions for the public 25.05 move boundary."""
from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
import io
import json
from pathlib import Path
import tempfile
import unittest

from queuetie.cli import main
from sequence_transfer_support import create, managed, move


def invoke(root, *args, json_mode=True):
    argv = ['--root', str(root), 'move', *map(str, args)]
    if json_mode:
        argv.append('--json')
    with redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()) as err:
        try:
            code = main(argv)
        except SystemExit as error:
            code = error.code
    return code, out.getvalue(), err.getvalue()


def inline(request):
    """Only spell the supplied intent; no inferred consent or source snapshot."""
    assert not request.get('planning')
    args = list(request['targets'])
    for ident, value in request['source'].items():
        locator = 'none' if value is None else value['sequence'] + ':' + str(value['position'])
        args += ['--source', ident + '=' + locator]
    if request['destination'] is None:
        args += ['--detach']
    else:
        args += ['--to', request['destination'], '--position', str(request['position'])]
    for name, ids in request.get('actions', {}).items():
        if ids:
            args += ['--' + name.replace('_', '-'), *ids]
    for key in ('reason', 'request_id', 'expected_revision'):
        if request.get(key) is not None:
            args += ['--' + key.replace('_', '-'), request[key]]
    if request.get('include_optional'):
        args += ['--include-optional']
    return args


class MoveCase(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='qt public move ')
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.before = create(self.root)

    def call(self, *args, code=0):
        actual, out, err = invoke(self.root, *args)
        self.assertEqual(actual, code, out + err)
        self.assertEqual(err if code == 0 else out, '')
        row = json.loads(out if code == 0 else err)
        self.assertEqual({k: row[k] for k in ('schema_version', 'command', 'ok', 'exit_code')},
                         dict(schema_version=1, command='move', ok=code == 0, exit_code=code))
        self.assertNotIn('Traceback', out + err)
        return row['data'] if code == 0 else row['error']

    def request_file(self, request, name='request.json'):
        path = self.root / name
        path.write_text(json.dumps(request, ensure_ascii=False), encoding='utf-8')
        return path

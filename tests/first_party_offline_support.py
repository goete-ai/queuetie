"""22.04 installation probes; disposable audit instrumentation, not a sandbox.

The worker deliberately ignores sitecustomize (-I -S). The parent hook therefore
adds the same sentinel to the *command's* bootstrap, before captured provider
code executes. No provider, resource, dependency or installed source is edited.
Receipts bind positive controls and attempted violations to actual process IDs.
"""
from __future__ import annotations

from contextlib import contextmanager
import base64
import csv
from email.parser import BytesParser
import io
import json
import os
from pathlib import Path, PurePosixPath
import stat
import uuid
import zipfile


# Only this base is injected into workers. It neither changes their allowed
# imports nor supplies a substitute implementation/result.
GUARD = r'''
import json as _qj, os as _qo, sys as _qs
if '_qt_offline_policy' not in globals():
    _qt_offline_policy = _qj.loads(_qo.environ['QT_FIRST_PARTY_OFFLINE'])
_qp = _qt_offline_policy
_qcontrol = None

def _qemit(suffix, value):
    path = _qo.path.join(_qp['directory'], _qp['token'] + suffix)
    with open(path, 'a', encoding='utf-8') as stream:
        stream.write(_qj.dumps(value, ensure_ascii=True) + '\n')

def _qdeny(kind):
    _qemit('-events.jsonl', dict(kind=kind, control=_qcontrol,
        pid=_qo.getpid(), token=_qp['token'], role=_qp['role']))
    raise RuntimeError('first-party offline sentinel: ' + kind)

def _qprovider(path):
    if not isinstance(path, (str, bytes, _qo.PathLike)):
        return False
    parts = _qo.fsdecode(path).replace('\\', '/').split('/')
    return 'provider_plugins' in parts

def _qaudit(event, args):
    if event.startswith('socket.'):
        _qdeny('network')
    if _qp['level'] in ('ordinary', 'metadata'):
        if event == 'import' and args and args[0].startswith('queuetie.provider_plugins'):
            _qdeny('provider_exec')
        if event in ('compile', 'exec'):
            name = args[1] if event == 'compile' else getattr(args[0], 'co_filename', None)
            if _qprovider(name):
                _qdeny('provider_exec')
    if event in ('subprocess.Popen', 'os.system', 'os.posix_spawn', 'os.exec',
                 'os.fork', 'os.forkpty'):
        # Core's existing read-only repository probe is not a provider worker.
        if (event == 'subprocess.Popen' and isinstance(args[1], (list, tuple))
                and len(args[1]) == 6 and args[1][0] == 'git'
                and args[1][1] == '-C' and args[1][3:] == ['rev-parse', '--verify', 'HEAD']):
            return
        if _qp['role'] == 'worker' or _qp['level'] in ('ordinary', 'metadata'):
            _qdeny('process')

_qs.addaudithook(_qaudit)
# A genuine DNS call must fail *before* DNS/network I/O. An ordinary refusal
# from the operating system cannot satisfy this positive control.
import socket as _qsocket
_qchecks = [('network', lambda: _qsocket.getaddrinfo('qt-offline.invalid', 443))]
if _qp['level'] in ('ordinary', 'metadata'):
    _qchecks.append(('provider_exec', lambda: compile('pass',
        '/positive-control/provider_plugins/sentinel.py', 'exec')))
if _qp['role'] == 'worker' or _qp['level'] in ('ordinary', 'metadata'):
    _qchecks.append(('process', lambda: _qs.audit('os.system', b'not-executed')))
for _qkind, _qoperation in _qchecks:
    _qcontrol = _qkind
    try:
        _qoperation()
    except RuntimeError as _qe:
        if str(_qe) != 'first-party offline sentinel: ' + _qkind:
            raise
    else:
        raise RuntimeError('inactive first-party offline sentinel: ' + _qkind)
_qcontrol = None
import queuetie as _qq
_qemit('-' + str(_qo.getpid()) + '.json', dict(
    pid=_qo.getpid(), token=_qp['token'], role=_qp['role'], level=_qp['level'],
    active=True, controls=[kind for kind, operation in _qchecks],
    package=_qo.path.dirname(_qo.path.realpath(_qq.__file__)),
    executable=_qs.executable, prefix=_qs.prefix, sys_path=list(_qs.path),
    environment_keys=sorted(_qo.environ)))
'''

WORKER_PATCH = '''
if _qp['role'] == 'parent' and _qp['level'] == 'runtime':
    from queuetie import provider_worker as _qw
    _qoriginal = _qw._worker_command
    def _qworker_command(*args):
        argv = _qoriginal(*args)
        index = argv.index('-c') + 1
        marker = 'from queuetie.provider_worker_process import main\\n'
        if argv[index].count(marker) != 1:
            raise RuntimeError('first-party worker instrumentation boundary changed')
        policy = dict(_qp, role='worker')
        code = '_qt_offline_policy = ' + repr(policy) + '\\n' + WORKER_GUARD
        argv[index] = argv[index].replace(marker, marker + code + '\\n')
        return argv
    _qw._worker_command = _qworker_command
'''.replace('WORKER_GUARD', repr(GUARD))
STARTUP = "import os\nif 'QT_FIRST_PARTY_OFFLINE' in os.environ:\n" + ''.join(
    '    ' + line + '\n' for line in (GUARD + WORKER_PATCH).splitlines())

# -I probes intentionally bypass startup directories. Execute the identical
# hook explicitly after exposing only the selected source path (if applicable).
def guarded_probe(probe):
    return ("import sys\nif sys.argv[1] != '-': sys.path.insert(0, sys.argv[1])\n"
            + 'exec(' + repr(STARTUP) + ')\n'
            + "exec(compile(" + repr(probe) + ", '<installed-package-probe>', 'exec'))\n")


class OfflineAudit:
    def __init__(self, directory, startup):
        self.directory = Path(directory)
        self.startup = Path(startup)
        self.hook = self.startup / 'sitecustomize.py'

    @contextmanager
    def installed(self):
        self.directory.mkdir(parents=True, exist_ok=False)
        self.startup.mkdir(parents=True, exist_ok=True)
        # Never truncate somebody else's startup hook, even a dangling symlink.
        with self.hook.open('x', encoding='utf-8') as stream:
            stream.write(STARTUP)
        try:
            yield self
        finally:
            self.hook.unlink()

    def prepare(self, environment, *, level='runtime'):
        if level not in ('ordinary', 'metadata', 'runtime'):
            raise ValueError('invalid first-party audit level')
        policy = dict(directory=str(self.directory), token=uuid.uuid4().hex,
                      level=level, role='parent')
        env = dict(environment, QT_FIRST_PARTY_OFFLINE=json.dumps(policy))
        prior = env.get('PYTHONPATH')
        env['PYTHONPATH'] = str(self.startup) + (os.pathsep + prior if prior else '')
        return env, policy

    def collect(self, policy, pid, *, verify=True):
        receipts = [json.loads(path.read_text()) for path in sorted(
            self.directory.glob(policy['token'] + '-[0-9]*.json'))]
        events_path = self.directory / (policy['token'] + '-events.jsonl')
        events = [json.loads(line) for line in events_path.read_text().splitlines()] if events_path.exists() else []
        value = dict(parent_pid=pid, policy=policy, receipts=receipts, events=events)
        if verify:
            validate_audit(value)
        return value


def validate_audit(value):
    """Fail closed on absent, swallowed, mismatched or incomplete observations."""
    policy, receipts, events = value['policy'], value['receipts'], value['events']
    parents = [row for row in receipts if row['role'] == 'parent']
    if len(parents) != 1 or parents[0]['pid'] != value['parent_pid']:
        raise AssertionError('missing or mismatched parent audit receipt')
    ids = [row['pid'] for row in receipts]
    if len(ids) != len(set(ids)):
        raise AssertionError('duplicate process audit receipt')
    for row in receipts:
        if row['role'] not in ('parent', 'worker') or row['active'] is not True:
            raise AssertionError('inactive or invalid audit role')
        if row['token'] != policy['token'] or row['level'] != policy['level']:
            raise AssertionError('audit policy mismatch')
        expected = ['network']
        if policy['level'] in ('ordinary', 'metadata'):
            expected += ['provider_exec', 'process']
            if row['role'] == 'worker':
                raise AssertionError('metadata/ordinary command launched a worker')
        elif row['role'] == 'worker':
            expected += ['process']
        if row['controls'] != expected:
            raise AssertionError('missing positive control')
        actual = [event for event in events if event['pid'] == row['pid']]
        if len(actual) != len(expected) or [event['kind'] for event in actual] != expected:
            raise AssertionError('unexpected or missing sentinel event')
        if any(event['control'] != event['kind'] or event['token'] != row['token']
               or event['role'] != row['role'] for event in actual):
            raise AssertionError('uncontrolled sentinel violation')
    if any(event['pid'] not in ids for event in events):
        raise AssertionError('unreceipted sentinel violation')
    return True


def verify_wheel(wheel, inputs):
    """Compare every application leaf and every RECORD entry, not just providers."""
    import hashlib
    expected = {name.removeprefix('src/'): row for name, row in inputs.items()
                if name.startswith('src/queuetie/')}
    with zipfile.ZipFile(wheel) as archive:
        names = archive.namelist()
        if len(names) != len(set(names)):
            raise AssertionError('duplicate wheel member')
        for info in archive.infolist():
            path = PurePosixPath(info.filename)
            mode = info.external_attr >> 16
            if (path.is_absolute() or any(part in ('', '.', '..') for part in info.filename.split('/'))
                    or '\\' in info.filename or not stat.S_ISREG(mode) or mode & 0o7000):
                raise AssertionError('unsafe wheel member: ' + info.filename)
        application = {name for name in names if name.startswith('queuetie/')}
        if application != set(expected):
            raise AssertionError('wheel application membership differs from source')
        for name, row in expected.items():
            data = archive.read(name)
            if len(data) != row['size'] or hashlib.sha256(data).hexdigest() != row['sha256']:
                raise AssertionError('wheel source content differs: ' + name)
            if (archive.getinfo(name).external_attr >> 16) & 0o777 != row['mode']:
                raise AssertionError('wheel source mode differs: ' + name)
        metadata_names = [name for name in names if name.endswith('.dist-info/METADATA')]
        if len(metadata_names) != 1:
            raise AssertionError('wheel must contain one distribution')
        info_root = metadata_names[0].rsplit('/', 1)[0] + '/'
        if any(name not in application and not name.startswith(info_root) for name in names):
            raise AssertionError('unexpected wheel payload')
        metadata = BytesParser().parsebytes(archive.read(metadata_names[0]))
        if metadata['Name'] != 'queuetie' or metadata.get_all('Requires-Dist', []):
            raise AssertionError('core wheel acquired runtime dependencies')
        records = list(csv.reader(io.StringIO(archive.read(info_root + 'RECORD').decode('utf-8'))))
        if len(records) != len(names) or {row[0] for row in records} != set(names):
            raise AssertionError('wheel RECORD membership differs')
        for name, hashed, size in records:
            if name == info_root + 'RECORD':
                if hashed or size:
                    raise AssertionError('RECORD must not hash itself')
                continue
            data = archive.read(name)
            actual = 'sha256=' + base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b'=').decode('ascii')
            if hashed != actual or size != str(len(data)):
                raise AssertionError('wheel RECORD content differs: ' + name)
    return dict(application_files=len(expected), record_entries=len(records),
                requires_dist=[], complete_content_verified=True)

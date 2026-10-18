"""Test-only provider tripwires and evidence helpers for native model acceptance.

Nothing here is installed with the runtime. All fixtures belong to disposable
projects/installations; existing hooks and candidate files are never replaced.
"""
from __future__ import annotations

from contextlib import AbstractContextManager
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import time

BROKEN_PROVIDER = 'broken_native_1308'
MISSING_PROVIDER = 'missing-native-1308'

# Use an audit hook as well as import wrappers: direct loader/exec and filesystem
# discovery must not evade an import-only tripwire. Every child writes its own
# readiness receipt, keyed by an invocation nonce AND the actual process PID.
GUARD = r'''
import builtins, importlib, importlib.metadata, importlib.util, json, os, sys
from pathlib import Path
_guard_root = Path(os.environ['QT_STRUCTURAL_GUARD'])
_token = os.environ['QT_STRUCTURAL_TOKEN']
sys.dont_write_bytecode = True

def _reject(kind):
    with (_guard_root / 'attempts.jsonl').open('a', encoding='utf-8') as stream:
        stream.write(json.dumps({'kind': kind, 'token': _token, 'pid': os.getpid()}) + '\n')
    raise RuntimeError('structural acceptance forbids provider work: ' + kind)

def _provider_name(name):
    return (isinstance(name, str) and
            (name.startswith(('queuetie.provider', 'queuetie.plugins')) or
             name.split('.')[0] in {'broken_native_1308', 'qt_native_broken', 'provider_plugins', 'providers'}))

def _provider_path(path):
    if not isinstance(path, (str, bytes, os.PathLike)):
        return False
    return bool({'providers', 'provider_plugins'} & set(Path(os.fsdecode(path)).parts))

_real_import = builtins.__import__
def _guarded_import(name, globals=None, locals=None, fromlist=(), level=0):
    full = name
    if level and globals and globals.get('__package__'):
        full = importlib.util.resolve_name('.' * level + name, globals['__package__'])
    if _provider_name(full) or any(_provider_name(full + '.' + n) for n in (fromlist or ())):
        _reject('import:' + full)
    return _real_import(name, globals, locals, fromlist, level)
builtins.__import__ = _guarded_import

_real_dynamic = importlib.import_module
def _guarded_dynamic(name, package=None):
    full = importlib.util.resolve_name(name, package) if name.startswith('.') else name
    if _provider_name(full):
        _reject('dynamic:' + full)
    return _real_dynamic(name, package)
importlib.import_module = _guarded_dynamic

_real_points = importlib.metadata.entry_points
def _guarded_points(**kwargs):
    if not kwargs.get('group') or kwargs['group'] == 'queuetie.providers':
        _reject('entry_points')
    return _real_points(**kwargs)
importlib.metadata.entry_points = _guarded_points

def _audit(event, args):
    if event in {'open', 'os.listdir', 'os.scandir'} and args and _provider_path(args[0]):
        _reject(event)
    if event == 'exec' and args and _provider_path(getattr(args[0], 'co_filename', None)):
        _reject('exec')
    if event in {'socket.connect', 'socket.getaddrinfo'}:
        _reject('network:' + event)
sys.addaudithook(_audit)

# Write this LAST. A sitecustomize exception otherwise only prints a diagnostic
# and Python may continue; a missing receipt must make the scenario fail closed.
_receipt = _guard_root / (_token + '-' + str(os.getpid()) + '.json')
_receipt.write_text(json.dumps({'token': _token, 'pid': os.getpid(), 'active': True}), encoding='utf-8')
'''


def fingerprint(path: Path) -> dict:
    info = path.stat()
    return dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(), size=info.st_size,
                mode=stat.S_IMODE(info.st_mode), mtime_ns=info.st_mtime_ns)


def snapshot(root: Path) -> dict:
    """Catch created/deleted files AND directories, including persistent locks."""
    result = {}
    for path in [root, *sorted(root.rglob('*'))]:
        if path.is_symlink():
            raise AssertionError(f'unexpected symlink in scenario: {path}')
        info = path.stat()
        result[str(path.relative_to(root))] = (fingerprint(path) if path.is_file() else
            dict(directory=True, mode=stat.S_IMODE(info.st_mode), mtime_ns=info.st_mtime_ns))
    return result


class ProviderTripwire(AbstractContextManager):
    """Poison discoverable locations without touching existing provider code.

    package_directory must be in a disposable source copy or installed venv.
    Passing a startup directory is only needed for the wrapper, which replaces
    PYTHONPATH. The installed row adds only this test hook, never source runtime.
    """

    def __init__(self, project: Path, sandbox: Path, *, env: dict, package_directory: Path,
                 startup_directory: Path | None = None):
        self.project, self.sandbox = Path(project), Path(sandbox)
        self.package_directory = Path(package_directory)
        self.startup_directory = Path(startup_directory) if startup_directory else self.sandbox
        self.env = dict(env)
        self.created_files: list[Path] = []
        self.created_dirs: list[Path] = []
        self.candidates: list[dict] = []
        self.nonce = 0

    def _mkdir(self, path):
        missing = []
        while not path.exists():
            missing.append(path)
            path = path.parent
        for directory in reversed(missing):
            directory.mkdir()
            self.created_dirs.append(directory)

    def _write(self, path, text):
        self._mkdir(path.parent)
        with path.open('x', encoding='utf-8') as stream:
            self.created_files.append(path)
            stream.write(text)

    def __enter__(self):
        try:
            self._mkdir(self.sandbox)
            self._write(self.startup_directory/'sitecustomize.py', GUARD)
            self.env.update(HOME=str(self.sandbox/'home'), XDG_CONFIG_HOME=str(self.sandbox/'config'),
                            QT_STRUCTURAL_GUARD=str(self.sandbox), PYTHONDONTWRITEBYTECODE='1',
                            PYTHONNOUSERSITE='1', PIP_NO_INDEX='1', PIP_DISABLE_PIP_VERSION_CHECK='1')
            self.env['PYTHONPATH'] = str(self.sandbox) + (os.pathsep+self.env['PYTHONPATH']
                                                        if self.env.get('PYTHONPATH') else '')
            poison = ("import os\nfrom pathlib import Path\n"
                      "Path(os.environ['QT_STRUCTURAL_GUARD'], 'candidate-executed').write_text('executed')\n"
                      "raise RuntimeError('broken provider must never execute during structural workflows')\n")
            for role, directory in (
                    ('project', self.project/'.queuetie/providers'),
                    ('user', self.sandbox/'config/queuetie/providers'),
                    ('bundled', self.package_directory/'provider_plugins')):
                path = directory/(BROKEN_PROVIDER+'.py')
                self._write(path, poison)
                # Also exercise an unimportable unrelated candidate. A broad
                # scan must not fail ordinary commands by compiling it eagerly.
                broken = directory/'unrelated_native_syntax.py'
                self._write(broken, 'this is deliberately invalid Python !!!\n')
                self.candidates.extend(dict(role=role, path=str(p), **fingerprint(p)) for p in (path, broken))
            info = self.sandbox/'queuetie_native_tripwire-0.0.0.dist-info'
            self._write(info/'METADATA', 'Metadata-Version: 2.1\nName: queuetie-native-tripwire\nVersion: 0.0.0\n')
            self._write(info/'entry_points.txt', '[queuetie.providers]\n'+BROKEN_PROVIDER+' = qt_native_broken:plugin\n')
            self._write(self.sandbox/'qt_native_broken.py', poison)
            self.candidates.append(dict(role='entry_point', path=str(info/'entry_points.txt'),
                                        **fingerprint(info/'entry_points.txt')))
            return self
        except BaseException:
            self.__exit__(*sys.exc_info())
            raise

    def prepare(self, label):
        if (self.sandbox/'attempts.jsonl').exists() or (self.sandbox/'candidate-executed').exists():
            raise AssertionError('provider tripwire already triggered')
        self.nonce += 1
        token = f'{self.nonce:04d}-{label}'
        return dict(self.env, QT_STRUCTURAL_TOKEN=token)

    def receipt(self, settings, pid):
        path = self.sandbox/(settings['QT_STRUCTURAL_TOKEN']+'-'+str(pid)+'.json')
        if not path.is_file():
            raise AssertionError(f'provider guard did not initialize in CLI process {pid}')
        value = json.loads(path.read_text(encoding='utf-8'))
        assert value == dict(token=settings['QT_STRUCTURAL_TOKEN'], pid=pid, active=True), value
        assert not (self.sandbox/'attempts.jsonl').exists(), 'provider work attempted'
        assert not (self.sandbox/'candidate-executed').exists(), 'broken provider executed'
        return value

    def unchanged_candidates(self):
        for candidate in self.candidates:
            actual = fingerprint(Path(candidate['path']))
            assert all(candidate[k] == v for k, v in actual.items()), candidate
        return True

    def __exit__(self, *error):
        for path in reversed(self.created_files):
            path.unlink(missing_ok=True)
        for path in reversed(self.created_dirs):
            # Receipts and reports intentionally survive in the sandbox. Never
            # recursively remove a directory which might contain another file.
            try:
                path.rmdir()
            except OSError:
                pass
        return False


class ScenarioCommands:
    """Real CLI calls with strict envelopes, fresh tripwires and incremental logs."""

    def __init__(self, command, project, guard, *, report_path=None, wrapper_root=None):
        self.command = list(map(str, command))
        self.project, self.guard = Path(project), guard
        self.report_path = Path(report_path) if report_path else None
        self.wrapper_root = Path(wrapper_root) if wrapper_root else None
        self.report = dict(schema_version=1, task='13.08', passed=False,
                           phases=[], commands=[], provider_candidates=guard.candidates)
        self.phase = 'setup'
        self._save()

    def _save(self):
        if self.report_path:
            self.report_path.parent.mkdir(parents=True, exist_ok=True)
            # The enclosing runner refuses existing evidence destinations.
            temporary = self.report_path.with_suffix('.tmp')
            temporary.write_text(json.dumps(self.report, ensure_ascii=True, indent=2)+'\n', encoding='utf-8')
            temporary.replace(self.report_path)

    def run(self, *args, expected=0, human=False, raw=None, extra_env=None):
        argv = [*self.command, '--root', str(self.project), *map(str, args), *([] if human else ['--json'])]
        settings = self.guard.prepare('command')
        settings.update(extra_env or {})
        started = time.monotonic()
        with subprocess.Popen(argv, cwd=self.project, env=settings, stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE) as process:
            try:
                stdout, stderr = process.communicate(input=raw, timeout=90)
            except subprocess.TimeoutExpired:
                process.kill()
                stdout, stderr = process.communicate()
                self.report['failure'] = 'CLI timeout: '+repr(argv)
                self._save()
                raise
            row = dict(phase=self.phase, argv=argv, exit_code=process.returncode, expected=expected,
                       stdout=stdout.decode('utf-8'), stderr=stderr.decode('utf-8'),
                       seconds=time.monotonic()-started, pid=process.pid)
            if raw is not None:
                row['stdin'] = dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())
            self.report['commands'].append(row)
            self._save()
            assert process.returncode == expected, row
            row['guard'] = self.guard.receipt(settings, process.pid)
        success = expected in (0, 1, 3)
        if success:
            # The wrapper reports its canonical location (macOS /private/var).
            bootstrap = f'queuetie: creating virtual environment at {self.wrapper_root.resolve() / ".venv"}\n' if self.wrapper_root else None
            assert not row['stderr'] or len(self.report['commands']) == 1 and row['stderr'] == bootstrap, row
        else:
            assert not stdout, row
        self._save()
        text = row['stdout'] if success else row['stderr']
        if human:
            return text
        envelope = json.loads(text)
        assert envelope['schema_version'] == 1 and envelope['ok'] is success, row
        assert envelope['exit_code'] == expected and envelope['command'] == args[0], row
        return envelope['data'] if success else envelope['error']

    def readonly(self, *args, **kwargs):
        before = snapshot(self.project)
        result = self.run(*args, **kwargs)
        assert snapshot(self.project) == before, f'read/preview/rejected edit changed files: {args}'
        return result

    def completed_phase(self, name):
        assert name not in self.report['phases'], name
        self.report['phases'].append(name)
        self._save()

    def finish(self):
        self.report.update(passed=True, provider_guard_active=True,
                           candidates_unchanged=self.guard.unchanged_candidates())
        self._save()
        return self.report

"""Shared source selection and subprocess helpers for local release verification.

No runtime dependency: these functions belong to developer tooling, not queuetie.
"""
from __future__ import annotations

from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import time

ROOT_FILES = frozenset({'.gitignore', '.gitattributes', 'README.md', 'CHANGELOG.md',
                       'pyproject.toml', 'MANIFEST.in', 'requirements.txt', 'requirements-dev.txt',
                       'queuetie', 'TASKS.md', 'TODO.md', 'DONE.md', 'queuetie.toml', 'codette.toml',
                       'task-state.json', 'task-policy.json'})
ROOT_DIRS = frozenset({'src', 'tests', 'scripts', 'docs', 'ci', '.github'})
TRACKER_FILES = frozenset({'TASKS.md', 'TODO.md', 'DONE.md', 'queuetie.toml',
                           'task-state.json', 'task-policy.json'})
IGNORED_DIRS = frozenset({'.git', '.venv', 'venv', '__pycache__', '.pytest_cache',
                         'build', 'dist', 'htmlcov'})


def digest(data):
    return hashlib.sha256(data).hexdigest()


def same_location(first, second):
    """Compare two observed path strings by canonical location.

    The directory is resolved but the final name is kept, so a virtual
    environment's interpreter link is not followed to its base Python. Launch
    receipts keep the requested spelling; interpreters report canonical paths.
    """
    if type(first) is not str or type(second) is not str:
        return False
    first, second = Path(first), Path(second)
    return (first.parent.resolve() / first.name) == (second.parent.resolve() / second.name)


def temporary_root_policy(environ=None):
    """Describe the temporary root a run actually used, for its report.

    The default spelling is kept, not rewritten: on macOS it is usually /var/...,
    an alias of /private/var/..., which product paths canonicalize themselves.
    """
    environ = os.environ if environ is None else environ
    selected = environ.get('TMPDIR')
    default = tempfile.gettempdir() if environ is os.environ else (selected or tempfile.gettempdir())
    canonical = os.path.realpath(default)
    return dict(tmpdir=selected, root=default, canonical=canonical,
                aliased=os.path.normpath(default) != canonical,
                policy='explicit TMPDIR' if selected else 'platform default')


def outside_source(root, output):
    """Return canonical output only when it is outside the canonical source.

    Both sides are resolved: comparing a resolved output with an unresolved
    root (for example macOS /var versus /private/var) misses containment.
    """
    root, output = Path(root).resolve(), Path(output).resolve()
    if output == root or root in output.parents:
        raise ValueError('evidence must be outside the source tree')
    return output


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f'duplicate JSON field: {key}')
        result[key] = value
    return result


def source_files(root, *, evidence=False):
    """Curated top-level ownership; no accidental sibling projects or local venvs.

    Historical verification records are retained only in the complete ZIP, to
    preserve DONE links. They are not executable test inputs or wheel contents.
    """
    root = Path(root).resolve()
    directories = ROOT_DIRS | ({'verification'} if evidence else set())

    def walk(folder):
        for path in sorted(folder.iterdir()):
            if path.name in IGNORED_DIRS or path.name.endswith('.egg-info'):
                continue
            if path.name.endswith(('.pyc', '.pyo', '.lock', '.swp', '.swo')) or path.name == '.DS_Store':
                continue
            if path.is_symlink():
                raise ValueError(f'source delivery cannot contain symlinks: {path.relative_to(root)}')
            if path.is_dir():
                if (path / 'pyvenv.cfg').exists():
                    continue
                yield from walk(path)
            elif path.is_file():
                yield path
            else:
                raise ValueError(f'source delivery cannot contain special files: {path.relative_to(root)}')

    for path in sorted(root.iterdir()):
        if path.name not in ROOT_FILES and path.name not in directories:
            continue
        if path.is_symlink():
            raise ValueError(f'source delivery cannot contain symlinks: {path.name}')
        if path.name in directories:
            if not path.is_dir():
                raise ValueError(f'expected source directory: {path.name}')
            yield from walk(path)
        else:
            if not path.is_file():
                raise ValueError(f'expected source file: {path.name}')
            yield path


def manifest(root, *, evidence=False):
    root = Path(root).resolve()
    return {p.relative_to(root).as_posix(): dict(sha256=digest(p.read_bytes()),
                                              size=p.stat().st_size,
                                              mode=stat.S_IMODE(p.stat().st_mode) & 0o777)
            for p in source_files(root, evidence=evidence)}


def copy_sources(root, destination):
    """Copy source bytes/modes into a fresh checkout with fresh timestamps."""
    import shutil
    root, destination = Path(root).resolve(), Path(destination)
    before = manifest(root)
    destination.mkdir(parents=True, exist_ok=False)
    for relative in before:
        target = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(root / relative, target)
        # Archive timestamps can date to 1980. In a managed temporary folder,
        # old access/birth times let host cleanup remove even a new copy during
        # qualification. Timestamps are not part of the source manifest.
        os.utime(target, None)
    if before != manifest(root) or before != manifest(destination):
        raise ValueError('source changed while copying; rerun on a stable checkout')
    return before


def clean_environment(*, python=None):
    """Remove ambient interpreter/runner policy while retaining OS tool discovery."""
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(('PYTHON', 'QUEUETIE_', 'PIP_', 'GIT_'))
           and k not in {'BASH_ENV', 'ENV', 'VIRTUAL_ENV'}}
    env.update(PIP_NO_INDEX='1', PIP_DISABLE_PIP_VERSION_CHECK='1',
               PYTHONDONTWRITEBYTECODE='1', PYTHONNOUSERSITE='1',
               GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull)
    if python is not None:
        env['QUEUETIE_PYTHON'] = str(python)
    return env


# macOS (observed on 26.6) runs a Gatekeeper scan (syspolicyd, then XProtect) on
# the first execution of each newly created unsigned executable or script that
# carries com.apple.provenance; the exec waits for it. Under load the scans
# queue: on 2026-10-21 a temporary script's scan ran minutes after its test had
# timed out, and amfid checked a fresh venv interpreter 33 seconds after its
# sibling. A first execution of a new executable therefore gets this allowance;
# later executions of the same files keep their short bounds. Granting the
# terminal app Developer Tools access (System Settings > Privacy & Security)
# exempts its processes from these scans; see docs/TESTING.md.
FIRST_EXECUTION_TIMEOUT = 300


def first_executions_timeout(count):
    """A bound for a run that makes `count` first executions of new executables.

    Each assessment queues separately, so the allowance is per executable.
    """
    return FIRST_EXECUTION_TIMEOUT * count


# A fresh launcher's first run makes three first executions, each assessed
# separately (44.03, 2026-10-22: 53 s, 57 s and 35 s under load average 3-4):
# the copied `queuetie` script; the new venv's `bin/python3.14`, which runs
# ensurepip; and `bin/python`, which the bootstrap probes. amfid assesses the
# second path separately although it names the same interpreter.
FIRST_LAUNCH_TIMEOUT = first_executions_timeout(3)

# Executables this process has already run (or seen run by a launcher), by path.
_EXECUTED = set()


def _temporary(path):
    """Whether `path` lies in a temporary directory, where tests create new executables."""
    real = os.path.realpath(os.path.dirname(path))
    roots = {os.path.realpath(tempfile.gettempdir())}
    if os.environ.get('TMPDIR'):
        roots.add(os.path.realpath(os.environ['TMPDIR']))
    return any(real == root or real.startswith(root + os.sep) for root in roots)


def first_execution_bound(argv, timeout):
    """`timeout`, raised to the allowance for each first execution `argv` makes (44.09).

    A new executable is one in a temporary directory that this process has not
    run before. The final path component is not resolved: macOS assesses a venv's
    `bin/python` link separately from its target. A copied launcher whose venv
    does not exist yet also makes the venv's two first executions
    (FIRST_LAUNCH_TIMEOUT), and `-m venv` runs the new interpreter (ensurepip).
    Repeated runs keep `timeout`; `None` stays unbounded.
    """
    argv = [str(a) for a in argv]
    executable = argv[0]
    if os.sep not in executable:
        # Like exec: a bare name comes from PATH, never from the current directory.
        executable = shutil.which(executable)
        if executable is None:
            return timeout
    executable = os.path.abspath(executable)
    count = 0
    if executable not in _EXECUTED and _temporary(executable):
        _EXECUTED.add(executable)
        count += 1
        launcher = Path(executable)
        venv = launcher.parent / '.venv' / 'bin'
        if launcher.name == 'queuetie' and (launcher.parent / 'scripts/bootstrap.py').exists() and not venv.exists():
            count += 2
            _EXECUTED.update(str(venv / name) for name in ('python', 'python3', f'python3.{sys.version_info[1]}'))
    if argv[1:3] == ['-m', 'venv']:
        count += 1
        if len(argv) > 3:
            target = Path(os.path.abspath(argv[-1])) / 'bin'
            _EXECUTED.add(str(target / f'python3.{sys.version_info[1]}'))
    if timeout is None or count == 0:
        return timeout
    return max(timeout, first_executions_timeout(count))


def run(argv, *args, timeout=None, **kwargs):
    """`subprocess.run` that allows for the first executions `argv` makes (first_execution_bound)."""
    return subprocess.run(argv, *args, timeout=_bound(argv, timeout), **kwargs)


def _bound(argv, timeout):
    if isinstance(argv, (str, bytes)):
        return timeout  # a shell command line names no single executable
    if isinstance(argv, os.PathLike):
        argv = [argv]
    return first_execution_bound(argv, timeout) if argv else timeout


@contextmanager
def first_execution_allowance():
    """Within this context, every `subprocess.run` (and so `check_output` and
    `check_call`) and every `Popen.communicate`/`Popen.wait` timeout applies
    first_execution_bound, including calls made by scenario runners, so
    installation tests need no per-call allowances (44.09)."""
    original_run, original_popen = subprocess.run, subprocess.Popen

    def bounded(args, *rest, timeout=None, **kwargs):
        return original_run(args, *rest, timeout=_bound(args, timeout), **kwargs)

    class BoundedPopen(original_popen):
        def __init__(self, args, *rest, **kwargs):
            # 0 unless this starts a first execution; run() has already counted its own.
            self._first_execution = _bound(args, 0)
            super().__init__(args, *rest, **kwargs)

        def _allowing(self, timeout):
            return timeout if timeout is None else max(timeout, self._first_execution)

        def communicate(self, input=None, timeout=None):
            return super().communicate(input, self._allowing(timeout))

        def wait(self, timeout=None):
            return super().wait(self._allowing(timeout))

    subprocess.run, subprocess.Popen = bounded, BoundedPopen
    try:
        yield
    finally:
        subprocess.run, subprocess.Popen = original_run, original_popen


@contextmanager
def selected_bash(bash, *, python=None):
    """All `bash` calls, including env shebangs in children, use the selected shell."""
    bash = Path(bash).absolute()
    with tempfile.TemporaryDirectory(prefix='queuetie shell selection ') as directory:
        link = Path(directory) / 'bash'
        link.symlink_to(bash)
        env = clean_environment(python=python)
        env['PATH'] = directory + os.pathsep + env.get('PATH', '')
        yield env


def run_process(argv, *, cwd, env, log, timeout=1800, supervised=False):
    """Bound a whole process group, or join an explicitly externally bounded one.

    The platform recorder's module workers share their owning row's group. They
    must not start new sessions and escape its timeout/interruption cleanup. In
    that mode the external owner supplies the whole-row timer; no independent
    per-module timer may kill only a parent or accidentally kill sibling tests.
    Ordinary standalone callers retain their separate group and timeout.
    """
    if supervised and timeout is not None:
        raise ValueError('supervised workers require the owning process-group timeout')
    argv = [str(a) for a in argv]
    started = time.monotonic()
    process = None
    outcome = 'exited'
    with Path(log).open('w', encoding='utf-8') as stream:
        stream.write('$ ' + repr(argv) + '\n')
        stream.flush()
        try:
            process = subprocess.Popen(argv, cwd=cwd, env=env, stdout=stream,
                                       stderr=subprocess.STDOUT, start_new_session=not supervised)
            code = process.wait(timeout=timeout)
        except (subprocess.TimeoutExpired, KeyboardInterrupt) as error:
            outcome = 'timeout' if isinstance(error, subprocess.TimeoutExpired) else 'interrupted'
            if process is not None:
                try:
                    if supervised:
                        # The enclosing owner is responsible for group cleanup.
                        # Never kill this caller's own/sibling process group here.
                        process.kill()
                    else:
                        os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                process.wait()
            code = 124 if outcome == 'timeout' else 130
        except OSError as error:
            outcome, code = 'setup_error', 2
            stream.write(str(error) + '\n')
    return dict(argv=argv, exit_code=code, outcome=outcome,
                pid=process.pid if process is not None else None,
                process_group=(os.getpgrp() if supervised else process.pid) if process is not None else None,
                supervised=supervised,
                seconds=time.monotonic() - started, log=Path(log).name,
                log_sha256=digest(Path(log).read_bytes()))


def save_json(path, value):
    """Durable-enough evidence publication; never truncate a previously saved report."""
    path = Path(path)
    fd, name = tempfile.mkstemp(prefix='.' + path.name + '-', dir=path.parent)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as stream:
            json.dump(value, stream, indent=2, ensure_ascii=False)
            stream.write('\n')
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)

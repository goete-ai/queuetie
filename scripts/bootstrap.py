#!/usr/bin/env python3
"""Idempotent, cross-process-safe local venv bootstrap for the Bash entrypoint."""
from __future__ import annotations
import fcntl
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import venv

# macOS assesses a newly written executable on its first run, and under load
# that scan can stall for minutes (see FIRST_EXECUTION_TIMEOUT in
# scripts/release_support.py). A freshly created interpreter gets that
# allowance; probing an existing one keeps the short bound.
PROBE_TIMEOUT = 30
FIRST_EXECUTION_TIMEOUT = 300


def main():
    if sys.version_info < (3, 11):
        print('queuetie: Python 3.11+ is required; set QUEUETIE_PYTHON to a suitable interpreter.', file=sys.stderr)
        return 2
    root = Path(__file__).resolve().parents[1]
    environment = Path(os.environ.get('QUEUETIE_VENV', str(root / '.venv'))).expanduser().absolute()
    python = environment / 'bin/python'
    marker = environment / '.queuetie-bootstrap.json'
    requirements = root / 'requirements.txt'
    signature = {'schema': 1, 'source': str(root), 'environment': str(environment),
                 'python': str(Path(sys.executable).resolve()), 'version': list(sys.version_info[:3]),
                 'requirements_sha256': hashlib.sha256(requirements.read_bytes()).hexdigest()}
    # Lock outside the environment so a first bootstrap can create it while locked.
    environment.parent.mkdir(parents=True, exist_ok=True)
    lock = environment.parent / ('.' + environment.name.lstrip('.') + '.queuetie-venv.lock')
    fd = os.open(lock, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'a') as stream:
        fcntl.flock(stream.fileno(), fcntl.LOCK_EX)
        saved = None
        if marker.exists():
            try:
                saved = json.loads(marker.read_text(encoding='utf-8'))
            except (ValueError, UnicodeError):
                pass
        created = not python.exists()
        if created:
            if environment.exists() and any(environment.iterdir()) and not (environment / 'pyvenv.cfg').exists():
                raise RuntimeError(f'refusing to overwrite a non-venv directory: {environment}')
            print(f'queuetie: creating virtual environment at {environment}', file=sys.stderr)
            venv.EnvBuilder(with_pip=True).create(environment)
        check = subprocess.run([str(python), '-I', '-c',
                                'import sys; raise SystemExit(0 if sys.version_info >= (3,11) and sys.prefix != sys.base_prefix else 1)'],
                               stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                               timeout=FIRST_EXECUTION_TIMEOUT if created else PROBE_TIMEOUT)
        if check.returncode:
            raise RuntimeError(f'{environment} is not a usable Python 3.11+ venv; choose another QUEUETIE_VENV')
        if saved != signature:
            dependencies = [line for line in requirements.read_text(encoding='utf-8').splitlines()
                            if line.strip() and not line.lstrip().startswith('#')]
            if dependencies:
                # Only install when dependency inputs change; no automatic pip upgrades.
                subprocess.run([str(python), '-I', '-m', 'pip', 'install', '--disable-pip-version-check',
                                '-r', str(requirements)], check=True, stdout=sys.stderr)
            temporary = marker.with_suffix('.tmp')
            temporary.write_text(json.dumps(signature, sort_keys=True) + '\n', encoding='utf-8')
            os.replace(temporary, marker)
    env = dict(os.environ)
    env['PYTHONPATH'] = str(root / 'src')  # Do not import an unrelated checkout from ambient PYTHONPATH.
    env['VIRTUAL_ENV'] = str(environment)
    env['PATH'] = str(environment / 'bin') + os.pathsep + env.get('PATH', '')
    os.execve(python, [str(python), '-P', '-m', 'queuetie', *sys.argv[1:]], env)


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (OSError, RuntimeError, subprocess.SubprocessError) as error:
        print(f'queuetie: virtual environment setup failed: {error}', file=sys.stderr)
        raise SystemExit(2)

"""13.07 real CLI concurrency scenario reused for source, wrapper and wheel."""
from __future__ import annotations
import json
import os
from pathlib import Path
import select
import subprocess

from model_lifecycle_scenario import GUARD

CAPTURE_BARRIER = '''
# Announce the actual read boundary, not process startup or a guessed sleep.
if os.environ.get('QT_MODEL_CAPTURE_FD'):
    import queuetie.text_input as _text_input
    _original_read = _text_input._bounded_read
    def _announced_read(stream, limit, kind):
        os.write(int(os.environ['QT_MODEL_CAPTURE_FD']), b'R')
        return _original_read(stream, limit, kind)
    _text_input._bounded_read = _announced_read
'''


def run_scenario(command, root, *, env=None, startup_directory=None, first_timeout=60):
    """`first_timeout` bounds the command's first run, which may be a fresh
    launcher's first execution (44.08)."""
    root = Path(root)
    root.mkdir(parents=True, exist_ok=False)
    environment = dict(os.environ if env is None else env)
    guard = root.parent/(root.name+' startup guard')
    guard.mkdir()
    hook = (Path(startup_directory) if startup_directory is not None else guard)/'sitecustomize.py'
    assert not hook.exists(), 'never overwrite a startup hook'
    hook.write_text(GUARD+CAPTURE_BARRIER, encoding='utf-8')
    environment['PYTHONPATH'] = str(guard)+(os.pathsep+environment['PYTHONPATH'] if environment.get('PYTHONPATH') else '')
    seen, attempted = guard/'seen', guard/'attempted'
    environment.update(QUEUETIE_TEST_GUARD_SEEN=str(seen), QUEUETIE_TEST_PROVIDER_ATTEMPT=str(attempted))
    records = []

    def argv(args):
        return [*map(str, command), '--root', str(root), *args, '--json']

    def result_record(args, completed, expected):
        out, err = completed.stdout.decode(), completed.stderr.decode()
        row = dict(argv=argv(args), exit_code=completed.returncode, expected=expected, stdout=out, stderr=err)
        records.append(row)
        assert completed.returncode == expected, row
        assert seen.exists() and not attempted.exists(), 'provider guard bypassed/triggered'
        assert not out if expected else True, row
        result = json.loads(err if expected else out)
        assert result['ok'] == (not expected) and result['exit_code'] == expected, row
        return result['error'] if expected else result['data']

    first = [first_timeout]

    def run(*args, expected=0):
        return result_record(args, subprocess.run(argv(args), cwd=root, env=environment, capture_output=True,
                                                  timeout=first.pop() if first else 60), expected)

    def files():
        return {str(p.relative_to(root)):(p.read_bytes(), p.stat().st_mtime_ns, p.stat().st_mode)
                for p in root.rglob('*') if p.is_file() and not p.name.endswith('.lock')}

    def delayed_edit(concurrent, *, expected, also=()):
        read_fd, write_fd = os.pipe()
        args = ('edit', 'first', *also, '--model-provider', 'example', '--model-spec-file', '-')
        process = subprocess.Popen(argv(args), cwd=root, env=dict(environment, QT_MODEL_CAPTURE_FD=str(write_fd)),
                                   stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                   pass_fds=(write_fd,))
        os.close(write_fd)
        try:
            ready, _, _ = select.select([read_fd], [], [], 30)
            assert ready and os.read(read_fd, 1) == b'R', 'model input read barrier not reached'
            concurrent()
            before = files()
            out, err = process.communicate(b'  exact caf\xc3\xa9\r\n-->\t ', timeout=30)
            result = result_record(args, subprocess.CompletedProcess(argv(args), process.returncode, out, err), expected)
            if expected:
                assert result['code']=='conflict', result
                assert files()==before, 'rejected stale edit published files'
            return result
        finally:
            os.close(read_fd)
            if process.poll() is None:
                process.kill();process.communicate(timeout=10)

    try:
        run('init', '--tasks-file', 'planning/Tasks.md', '--todo-file', 'views/Todo.md')
        # 16.01: this structural-only regression explicitly avoids provider work.
        with (root/'queuetie.toml').open('a', encoding='utf-8') as settings:
            settings.write('\n[providers]\nauthoring_policy="skip"\n')
        run('add', '01.01', '--title', 'First', '--aliases', 'first', '--model-provider', 'example', '--model-spec', 'old')
        run('add', '01.02', '--title', 'Second')
        tasks = root/'planning/Tasks.md'
        tasks.write_bytes(tasks.read_bytes().replace(b'\n', b'\r\n'))
        tasks.chmod(0o640)
        run('sync')
        # Independent fields on the same task survive an unlocked slow read.
        delayed_edit(lambda: run('edit', '01.01', '--title', 'Retained title'), expected=0)
        detail = run('status', 'first')
        assert detail['title']=='Retained title' and detail['model_override']=={'provider':'example','spec':'  exact café\r\n-->\t '}
        # A concurrent replacement is not silently overwritten by the reader.
        delayed_edit(lambda: run('edit', '01.01', '--model-provider', 'other', '--model-spec', 'concurrent'), expected=2)
        assert run('status', 'first')['model_override']=={'provider':'other','spec':'concurrent'}
        # Retargeting a named alias cannot redirect an entire multi-item request.
        run('add', '01.03', '--title', 'Third')
        def retarget():
            run('edit', '01.01', '--aliases')
            run('edit', '01.02', '--aliases', 'first')
        delayed_edit(retarget, expected=2, also=('--also', '01.03'))
        assert run('status', '01.02')['model_override'] is None
        assert run('status', '01.03')['model_override'] is None
        assert run('status', '01.01')['model_override']=={'provider':'other','spec':'concurrent'}
        run('edit', '01.01', '--model-provider', 'example', '--model-spec', 'final')
        before = files()
        run('edit', '01.01', '--model-provider', 'example', '--model-spec', 'final')
        assert before==files(), 'replayed pair was not a no-op'
        assert tasks.stat().st_mode & 0o777 == 0o640
        assert b'\n' not in tasks.read_bytes().replace(b'\r\n', b'')
        run('check', '--generated', '--strict-evidence')
        return dict(passed=True, provider_guard_active=True, slow_input_conflicts=True,
                    independent_fields_preserved=True, alias_batch_conflict=True, commands=records)
    finally:
        hook.unlink(missing_ok=True)

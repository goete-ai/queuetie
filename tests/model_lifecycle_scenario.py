"""13.04 public-command acceptance shared by source, wrapper and installed wheel.

The startup guard contains only test code: no source package is added to an
installed wheel's import path. It forbids provider work and can interrupt one
actual catalogue replacement to exercise recovery through the real CLI.
"""
from __future__ import annotations
import json
import os
from pathlib import Path
import subprocess

GUARD = r'''
import builtins, importlib, importlib.metadata, importlib.util, os
from pathlib import Path
Path(os.environ['QUEUETIE_TEST_GUARD_SEEN']).write_text('active', encoding='utf-8')
def forbidden(name):
    return (name.startswith(('queuetie.provider', 'queuetie.plugins')) or
            name.split('.')[0] in {'example', 'provider_plugins', 'providers'})
def reject():
    Path(os.environ['QUEUETIE_TEST_PROVIDER_ATTEMPT']).write_text('called', encoding='utf-8')
    raise AssertionError('provider execution/discovery forbidden in lifecycle')
original_import = builtins.__import__
def guarded_import(name, globals=None, locals=None, fromlist=(), level=0):
    if forbidden(name) or level and any(forbidden(n) for n in fromlist):
        reject()
    return original_import(name, globals, locals, fromlist, level)
builtins.__import__ = guarded_import
original_dynamic = importlib.import_module
def dynamic(name, package=None):
    if forbidden(name): reject()
    return original_dynamic(name, package)
importlib.import_module = dynamic
original_spec = importlib.util.spec_from_file_location
def file_spec(name, location=None, *args, **kwargs):
    if forbidden(name) or location and any(p in {'providers', 'provider_plugins'} for p in Path(location).parts):
        reject()
    return original_spec(name, location, *args, **kwargs)
importlib.util.spec_from_file_location = file_spec
original_points = importlib.metadata.entry_points
def points(**kwargs):
    if kwargs.get('group') == 'queuetie.providers': reject()
    return original_points(**kwargs)
importlib.metadata.entry_points = points
if os.environ.get('QUEUETIE_TEST_FAIL_TASKS'):
    import queuetie.operations as operations
    real_write = operations.atomic_write
    def interrupt(path, text):
        real_write(path, text)
        # Compare canonical paths: the product writes under its resolved root.
        if os.path.realpath(path) == os.path.realpath(os.environ['QUEUETIE_TEST_FAIL_TASKS']):
            raise OSError('injected model lifecycle interruption after catalogue publication')
    operations.atomic_write = interrupt
'''


def run_scenario(command, root, *, env=None, startup_directory=None):
    root = Path(root)
    root.mkdir(parents=True, exist_ok=False)
    environment = dict(os.environ if env is None else env)
    guard = root.parent / (root.name + ' startup guard')
    guard.mkdir()
    # The wrapper intentionally replaces ambient PYTHONPATH. Its disposable
    # source copy receives this test-only hook in src/, not a production change.
    hook = (Path(startup_directory) if startup_directory is not None else guard) / 'sitecustomize.py'
    assert not hook.exists(), 'never overwrite an existing startup hook'
    hook.write_text(GUARD, encoding='utf-8')
    environment['PYTHONPATH'] = str(guard) + (os.pathsep + environment['PYTHONPATH'] if environment.get('PYTHONPATH') else '')
    seen, attempted = guard / 'seen', guard / 'attempted'
    environment.update(QUEUETIE_TEST_GUARD_SEEN=str(seen), QUEUETIE_TEST_PROVIDER_ATTEMPT=str(attempted))
    records = []

    def run(*args, raw=None, expected=0, fault=False):
        argv = [*map(str, command), '--root', str(root), *args, '--json']
        settings = dict(environment)
        if fault:
            settings['QUEUETIE_TEST_FAIL_TASKS'] = str(root / 'planning/All Tasks.md')
        result = subprocess.run(argv, cwd=root, env=settings, input=raw,
                                capture_output=True, timeout=90)
        row = dict(argv=argv, exit_code=result.returncode, expected=expected,
                   stdout=result.stdout.decode('utf-8'), stderr=result.stderr.decode('utf-8'))
        records.append(row)
        assert result.returncode == expected, row
        envelope = json.loads(row['stdout'] if expected == 0 else row['stderr'])
        assert envelope['schema_version'] == 1 and envelope['command'] == args[0], row
        assert seen.is_file() and not attempted.exists(), 'provider guard was bypassed or triggered'
        if expected:
            assert not result.stdout and not envelope['ok'], row
            return envelope['error']
        assert envelope['ok'], row
        return envelope['data']

    def snapshot():
        return {str(p.relative_to(root)): (p.read_bytes(), p.stat().st_mtime_ns, p.stat().st_mode)
                for p in root.rglob('*') if p.is_file() and p.name != '.task-state.lock'}

    run('init', '--tasks-file', 'planning/All Tasks.md', '--todo-file', 'views/Open.md',
        '--done-file', 'history/Done.md', '--state-file', '.queuetie/State.json')
    # 16.01: this structural-only regression explicitly avoids provider work.
    with (root/'queuetie.toml').open('a', encoding='utf-8') as settings:
        settings.write('\n[providers]\nauthoring_policy="skip"\n')
    spec = '  lifecycle-request-UNIQUE\ufeff café 🧠\r\n<!-- task: {} -->\t${HOME}  '
    pair = dict(provider='example', spec=spec)
    run('add', '01.01', '--title', 'Historical model request', '--aliases', 'historical',
        '--model-provider', 'example', '--model-spec-file', '-', raw=spec.encode('utf-8'))
    run('add', '01.02', '--title', 'Legacy task without override')
    tasks, journal, state = (root / 'planning/All Tasks.md', root / 'history/Done.md', root / '.queuetie/State.json')
    tasks.write_bytes(tasks.read_bytes().replace(b'\n', b'\r\n'))
    tasks.chmod(0o640)
    with journal.open('ab') as stream:
        stream.write(b'\nRetain handwritten history.\n')
    run('sync')
    original = tasks.read_bytes()
    assert run('status', 'historical')['metadata']['model_override'] == pair
    before = snapshot()
    run('remove', 'historical', '--dry-run')
    assert snapshot() == before
    run('done', 'historical', '--message', 'Measured results supplied by the user.')
    done_bytes = journal.read_bytes()
    assert b'lifecycle-request-UNIQUE' not in done_bytes
    completed_ledger = json.loads(state.read_bytes())['completions']
    run('reopen', 'historical', '--reason', 'Recheck implementation')
    assert tasks.read_bytes() == original and journal.read_bytes() == done_bytes
    run('remove', 'historical')
    retired = run('status', 'historical')
    assert retired['metadata']['model_override'] == pair
    block = retired['definition']
    before = snapshot()
    run('add', '01.01', '--title', 'Never reuse a retired identity', expected=2)
    assert snapshot() == before
    # Installing a broken/rejecting project provider must not control restoration.
    plugin = root / '.queuetie/providers/example.py'
    plugin.parent.mkdir()
    plugin.write_text("raise RuntimeError('old model is no longer accepted')\n", encoding='utf-8')
    run('restore', 'historical', '--reason', 'Preserve archived request')
    assert tasks.read_bytes() == original and journal.read_bytes() == done_bytes
    assert json.loads(state.read_bytes())['completions'] == completed_ledger
    # The real CLI is interrupted after removing the live definition.
    run('remove', 'historical', expected=2, fault=True)
    saved_state = state.read_bytes()
    pending = json.loads(saved_state)
    assert pending['pending_removal'] is not None
    assert pending['removed']['01.01']['block'] == block
    before = snapshot()
    run('status', 'historical', expected=2)
    assert snapshot() == before
    # A self-consistent changed archive still must match the receipt's source hash.
    pending['removed']['01.01']['block'] = pending['removed']['01.01']['block'].replace(
        'lifecycle-request-UNIQUE', 'changed-after-publication')
    pending['lifecycle'][-1]['archives']['01.01'] = pending['removed']['01.01']
    state.write_text(json.dumps(pending), encoding='utf-8')
    before = snapshot()
    error = run('sync', expected=2)
    assert error['code'] == 'conflict' and snapshot() == before
    state.write_bytes(saved_state)
    run('sync')
    run('restore', 'historical', '--reason', 'Recovered original archived request')
    assert tasks.read_bytes() == original and journal.read_bytes() == done_bytes
    run('done', 'historical', '--message', 'Second measured result.')
    done_bytes = journal.read_bytes()
    run('remove', 'historical', '--allow-done')
    run('restore', 'historical')
    assert run('status', 'historical')['metadata']['model_override'] == pair
    assert journal.read_bytes() == done_bytes
    run('remove', '01.02')
    run('restore', '01.02')
    assert 'model_override' not in run('status', '01.02')['metadata']
    run('check', '--generated', '--strict-evidence')
    assert tasks.stat().st_mode & 0o777 == 0o640
    assert not attempted.exists()
    return dict(passed=True, exact_lifecycle_round_trip=True, archive_receipt_conflict_no_writes=True,
                provider_guard_active=True, execution_evidence_not_inferred=True,
                custom_paths_crlf_modes=True, commands=records)

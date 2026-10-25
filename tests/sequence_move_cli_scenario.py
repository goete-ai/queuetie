"""Real public move processes, including typed failures, in any installation.

Fixture setup is a separate test-only script running the selected interpreter.
Every public operation uses the supplied actual command (module, wrapper or
installed console script). No installed test can fall back to source imports.
"""
import json
import os
from pathlib import Path
import signal
import subprocess
import threading

from sequence_move_support import inline
from sequence_transfer_support import move


def snapshot(root):
    return {str(path.relative_to(root)): (path.read_bytes(), path.stat().st_mtime_ns,
                                        path.stat().st_mode & 0o777)
            for path in root.rglob('*') if path.is_file()}


def run_scenario(command, python, root, *, env, fixtures=None, first_timeout=90):
    """`first_timeout` bounds the command's first run, which may be the first
    execution of an installed entry point (44.08)."""
    root = Path(root); root.mkdir(parents=True)
    fixtures = Path(fixtures or Path(__file__).parent)
    driver = fixtures/'sequence_move_process_fixture.py'
    records = []; failures = set(); origins = set()
    command = list(map(str, command))
    first = [first_timeout]

    def observed(argv, p, expected, *, verb='move'):
        records.append(dict(argv=list(map(str, argv)), exit=p.returncode, stdout=p.stdout, stderr=p.stderr))
        assert p.returncode == expected, records[-1]
        assert not (p.stderr if expected == 0 else p.stdout), records[-1]
        row = json.loads(p.stdout if expected == 0 else p.stderr)
        assert {k: row[k] for k in ('schema_version', 'command', 'ok', 'exit_code')} == {
            'schema_version': 1, 'command': verb, 'ok': expected == 0, 'exit_code': expected}, row
        assert 'Traceback' not in p.stdout+p.stderr
        result = row['data'] if expected == 0 else row['error']
        if expected != 0: failures.add(result['code'])
        return result

    def run(project, *args, expected=0, stdin=None):
        argv = [*command, '--root', str(project), *map(str, args), '--json']
        p = subprocess.run(argv, env=env, cwd=root, input=stdin, text=True, encoding='utf-8',
                           capture_output=True, timeout=first.pop() if first else 90)
        return observed(argv, p, expected, verb=args[0])

    def setup(name, mode='ordinary'):
        project = root/name
        argv = [str(python), str(driver), mode, str(project)]
        p = subprocess.run(argv, env=env, cwd=root, text=True, capture_output=True, timeout=90)
        assert p.returncode == 0 and not p.stderr, (argv, p.stdout, p.stderr)
        origins.add(json.loads(p.stdout)['move_origin'])
        records.append(dict(argv=argv, exit=p.returncode, stdout=p.stdout, stderr=p.stderr))
        return project

    def rejected(project, *args, code, stdin=None):
        saved = snapshot(project)
        error = run(project, 'move', *args, expected=2, stdin=stdin)
        assert error['code'] == code, error
        assert snapshot(project) == saved, ('rejection mutated project', args)
        return error

    project = setup('ordinary public commands')
    initial_state = json.loads((project/'task-state.json').read_text())
    journal = (project/'DONE.md').read_bytes()
    request = move(request_id='move-public:ordinary')
    args = inline(request)
    saved = snapshot(project)
    preview = run(project, 'move', *args, '--dry-run')
    assert preview['can_apply'] and preview['changed'] and not preview['event_identity_reserved']
    assert preview['memberships']['01.02'] == {'before': {'sequence': 'alpha', 'position': 1},
                                              'after': {'sequence': 'beta', 'position': 0}}
    assert snapshot(project) == saved
    result = run(project, 'move', *args, '--expected-revision', preview['revision'])
    assert result['changed'] and result['memberships'] == preview['memberships']
    assert result['associated_actions'] == preview['associated_actions']
    saved = snapshot(project)
    retry = run(project, 'move', *args, '--expected-revision', preview['revision'])
    assert retry['already_applied'] and not retry['changed'] and retry['effects_basis'] == 'retained_receipt'
    assert snapshot(project) == saved
    noop = ['01.02', '--source', '01.02=beta:0', '--to', 'beta', '--position', '0']
    assert not run(project, 'move', *noop)['changed']
    assert snapshot(project) == saved

    batch = ['01.03', '01.04', '--source', '01.04=none', '--source', '01.03=alpha:1',
             '--to', 'empty', '--position', '0', '--request-id', 'move-public:batch']
    assert run(project, 'move', *batch)['tasks'] == ['01.03', '01.04']
    assert run(project, 'move', '01.04', '--source', '01.04=empty:1',
               '--to', 'empty', '--position', '0')['changed']
    assert run(project, 'move', '01.04', '--source', '01.04=empty:0', '--detach')['changed']
    attach = dict(targets=['alias-01.04'], source={'01.04': None}, destination='empty', position=1,
                  reason='Attach by explicit captured JSON.', request_id='move-public:attach')
    path = root/'request with spaces café.json'; path.write_text(json.dumps(attach), encoding='utf-8')
    saved = snapshot(project)
    reviewed = run(project, 'move', '--request-file', path, '--dry-run')
    from_stdin = run(project, 'move', '--request-file', '-', '--dry-run', stdin=path.read_text())
    assert reviewed == from_stdin and snapshot(project) == saved
    assert run(project, 'move', '--request-file', '-', '--expected-revision', reviewed['revision'],
               stdin=path.read_text())['changed']
    # Affected definition changes invalidate reviews; malformed/unknown input
    # and stale explicit source positions fail without publishing partial work.
    next_args = ['01.04', '--source', '01.04=empty:1', '--detach']
    old = run(project, 'move', *next_args, '--dry-run')
    run(project, 'edit', '01.04', '--title', 'Changed between review and application')
    rejected(project, *next_args, '--expected-revision', old['revision'], code='conflict')
    rejected(project, '--request-file', path, '--detach', code='invalid_arguments')
    rejected(project, '--request-file', '-', code='invalid_data', stdin='{"targets": [}')
    rejected(project, '99.99', '--source', '99.99=none', '--detach', code='unknown_identity')
    rejected(project, '01.04', '--source', '01.04=alpha:0', '--detach', code='conflict')
    rejected(project, '--request-file', root/'no-such-request.json', code='io_error')
    optional = setup('optional delivery', 'optional')
    rejected(optional, '01.01', '--source', '01.01=alpha:0', '--to', 'beta', '--position', '1',
             code='unmet_prerequisites')

    # Actual stdin acquisition interrupted after the child starts reading. A
    # payload larger than the pipe buffer provides a barrier without sleeps.
    saved = snapshot(project)
    argv = [*command, '--root', str(project), 'move', '--request-file', '-', '--json']
    child = subprocess.Popen(argv, cwd=root, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                             stderr=subprocess.PIPE, start_new_session=True)
    write_errors = []
    def feed():
        try:
            child.stdin.write(b' '*524288); child.stdin.flush()
        except BaseException as error: write_errors.append(repr(error))
    writer = threading.Thread(target=feed, daemon=True); writer.start(); writer.join(30)
    try:
        assert not writer.is_alive() and not write_errors, write_errors
        child.send_signal(signal.SIGINT)
        child.stdin.close(); child.stdin = None
        out, err = child.communicate(timeout=30)
        p = subprocess.CompletedProcess(argv, child.returncode, out.decode(), err.decode())
        assert observed(argv, p, 130)['code'] == 'interrupted'
        assert snapshot(project) == saved
    finally:
        if child.poll() is None: child.kill(); child.wait()
        writer.join(5)

    # Test-only fault driver crosses the real durable replacement boundary.
    # Both recovery diagnostics and recovery itself use the ordinary public CLI.
    recovery = setup('recovery public commands')
    argv = [str(python), str(driver), 'fault', str(recovery), *args]
    p = subprocess.run(argv, cwd=root, env=env, text=True, capture_output=True, timeout=90)
    assert observed(argv, p, 2)['code'] == 'io_error'
    rejected(recovery, *args, '--dry-run', code='recovery_pending')
    assert run(recovery, 'move', *args)['recovered']
    assert len(json.loads((recovery/'task-state.json').read_text())['sequence_transfers']) == 1
    # A closed output pipe cannot undo or repeat a successful mutation.
    pipe_root = setup('closed output pipe')
    argv = [*command, '--root', str(pipe_root), 'move', *args, '--json']
    child = subprocess.Popen(argv, cwd=root, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    child.stdout.close(); child.stdout = None
    out, err = child.communicate(timeout=60)
    assert child.returncode == 0 and not err, (child.returncode, err)
    assert len(json.loads((pipe_root/'task-state.json').read_text())['sequence_transfers']) == 1
    records.append(dict(argv=argv, exit=child.returncode, stdout='[closed pipe]', stderr=err.decode()))

    # The full companion request is data, not inferred consent. The native
    # history links are checked in addition to the human/JSON output shape.
    compound = setup('compound public commands', 'rich')
    compound_path = root/'compound public commands-request.json'
    saved = snapshot(compound)
    compound_before = json.loads((compound/'task-state.json').read_text())
    done_before = (compound/'DONE.md').read_bytes()
    review = run(compound, 'move', '--request-file', compound_path, '--dry-run')
    assert review['can_apply'] and review['required_actions']['reopen'] == ['01.01', '04.01', 'G01.1']
    assert review['associated_actions']['clear_selection'] == ['04.02']
    assert snapshot(compound) == saved
    accepted = run(compound, 'move', '--request-file', compound_path, '--expected-revision', review['revision'])
    assert accepted['changed'] and accepted['done_preserved']
    assert accepted['gate_effects'] == review['gate_effects']
    compound_after = json.loads((compound/'task-state.json').read_text())
    assert compound_after['completions'] == compound_before['completions']
    assert (compound/'DONE.md').read_bytes() == done_before
    assert compound_after['current'] is None
    assert compound_after['deferrals']['09.02'] == compound_before['deferrals']['09.02']
    assert not compound_after['deferrals'].get('03.01')
    retry = run(compound, 'move', '--request-file', compound_path)
    assert retry['already_applied'] and retry['associated_actions'] == accepted['associated_actions']

    assert (project/'DONE.md').read_bytes() == journal
    final_state = json.loads((project/'task-state.json').read_text())
    assert final_state['completions'] == initial_state['completions']
    assert final_state['notes'] == initial_state['notes']
    for folder in (project, optional, recovery, pipe_root, compound):
        run(folder, 'check', '--generated', '--strict-evidence')
    # Static help and the packaged helper do not need a valid project. They
    # must come from the same installation as the command under test.
    argv = [*command, '--root', str(root/'absent'), 'move', '--help']
    p = subprocess.run(argv, cwd=root, env=env, text=True, capture_output=True, timeout=60)
    assert p.returncode == 0 and not p.stderr and '--request-file' in p.stdout
    records.append(dict(argv=argv, exit=p.returncode, stdout=p.stdout, stderr=p.stderr))
    assert len(origins) == 1
    origin, = origins
    helper = Path(origin).with_name('shell_completion.py')
    argv = [str(python), '-I', '-B', str(helper), 'move', '--']
    p = subprocess.run(argv, cwd=root, env=env, text=True, capture_output=True, timeout=60)
    assert p.returncode == 0 and not p.stderr and '--source' in p.stdout
    records.append(dict(argv=argv, exit=p.returncode, stdout=p.stdout, stderr=p.stderr))
    assert failures == {'invalid_arguments', 'invalid_data', 'unknown_identity', 'unmet_prerequisites',
                        'conflict', 'io_error', 'interrupted', 'recovery_pending'}, failures
    return dict(passed=True, records=records, move_origin=origin, error_codes=sorted(failures))

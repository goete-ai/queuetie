"""Bounded public-command capture acceptance, reusable for source and installed CLI."""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import signal
import subprocess
import sys
import time

FAKE_EDITOR = Path(__file__).with_name('fake_editor.py')


def run_scenario(command, root, *, env=None, editor_python=None):
    root = Path(root)
    root.mkdir(parents=True)
    env = dict(os.environ if env is None else env)
    env.pop('VISUAL', None)
    records = []
    prefix = list(map(str, command))

    def run(*args, data=None, expected=0, environment=None):
        argv = [*prefix, *map(str, args)]
        result = subprocess.run(argv, cwd=root, env=environment or env, input=data,
                                capture_output=True, text=True, encoding='utf-8', timeout=60)
        records.append({'argv': argv, 'exit': result.returncode, 'expected': expected,
                        'stdin': data, 'stdout': result.stdout, 'stderr': result.stderr})
        assert result.returncode == expected, result.stdout + result.stderr
        assert 'Traceback' not in result.stderr
        return result

    def row(*args, **kwargs):
        return json.loads(run(*args, '--json', **kwargs).stdout)['data']

    run('init', '--optional-group', '90')
    for n, title in enumerate(('Draft instructions', 'Check examples', 'Review wording'), 1):
        added = row('add', '--title', title)
        assert added['task'] == f'01.{n:02}' and not added['dependencies']
    run('status', '--all')
    assert row('add', '--group', '04', '--title', 'Structured parent')['task'] == '04.01'
    child = row('add', '--parent', '04.01', '--title', 'Child identity')
    assert child['task'] == '04.01.01' and not child['dependencies']
    run('add', '--sequence', 'delivery', '--title', 'Delivery')
    member = row('add', '--title', 'Sequenced capture', '--in-sequence', 'delivery')
    assert member['task'] == '01.04' and member['sequence'] == 'delivery'
    assert row('status', '--sequence', 'delivery')['items'] == ['01.04']
    run('add', '02.09', '--title', 'Reserved numeric gap')
    assert row('add', '--group', '02', '--title', 'Will retire')['task'] == '02.10'
    run('remove', '02.10')
    assert row('add', '--group', '02', '--title', 'Above archive')['task'] == '02.11'
    run('add', '--group', '90', '--title', 'Optional remains excluded')
    assert not row('status', '90.01')['enabled']
    piped = row('add', '--title', 'Piped criteria', '--description-file', '-', data='Criteria café\r\nSecond line.\r\n')
    assert 'Criteria café' in piped['description']
    run('edit', piped['task'], '--description-file', '-', data='Revised criteria.\n')
    assert row('status', piped['task'])['description'] == 'Revised criteria.'
    journal_path = root/'DONE.md'
    handwritten = journal_path.read_bytes() + b'\nHandwritten acceptance notes retained.\n'
    journal_path.write_bytes(handwritten)
    message = 'Draft checked with café and Unicode 雪.\n'
    run('done', '01.01', '--message-file', '-', data=message)
    journal = journal_path.read_bytes()
    run('done', '01.01', '--message-file', '-', data=message)
    assert journal_path.read_bytes() == journal
    run('done', '01.03', '--message-file', '-', data='', expected=2)
    run('add', '01.99', '--group', '01', '--title', 'Conflict', expected=2)

    processes = [subprocess.Popen([*prefix, 'add', '--group', '08', '--title', f'Parallel {n}', '--json'],
                     cwd=root, env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE) for n in range(4)]
    ids = []
    try:
        for p in processes:
            out, err = p.communicate(timeout=60)
            records.append({'argv':p.args, 'exit':p.returncode, 'expected':0, 'stdout':out,'stderr':err})
            assert p.returncode == 0, out + err
            result = json.loads(out)['data']; ids.append(result['task'])
            assert row('status', result['task'])['title'] == result['title']
    finally:
        for p in processes:
            if p.poll() is None:p.kill()
            p.communicate()
    assert set(ids) == {f'08.{n:02}' for n in range(1,5)}

    editor = root/'editor with spaces.py'
    shutil.copy2(FAKE_EDITOR, editor)
    case = root/'editor case.json'
    editor_env = dict(env, EDITOR=shlex.join([str(editor_python or sys.executable),str(editor),str(case)]))
    capture = root/'editor-seed.json'
    case.write_text(json.dumps({'text':'Editor-written description café.','capture':str(capture),'stdout':'Editor diagnostics'}))
    authored = row('edit', '04.01', '--editor', environment=editor_env)
    assert authored['description'] == 'Editor-written description café.'
    captured = json.loads(capture.read_text())
    assert captured['mode'] == 0o600 and captured['directory_mode'] == 0o700
    assert not Path(captured['argv'][-1]).parent.exists()
    case.write_text(json.dumps({'text':'Examples checked in an editor.'}))
    run('done','01.02','--editor',environment=editor_env)

    ready, release = root/'editor-ready', root/'editor-release'
    case.write_text(json.dumps({'text':'Unpublished completion draft.','ready':str(ready),'release':str(release)}))
    argv = [*prefix, 'done', '01.03', '--editor', '--json']
    process = subprocess.Popen(argv, cwd=root, env=editor_env, stdin=subprocess.DEVNULL,
                  text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
    try:
        deadline = time.monotonic()+30
        while not ready.exists():
            if process.poll() is not None:
                out,err=process.communicate();raise AssertionError(out+err)
            assert time.monotonic() < deadline, 'editor did not reach its barrier'
            time.sleep(0.01)
        # Both finish while the editor is still waiting. The target update causes
        # a conflict, while an unrelated addition demonstrates continued capture.
        run('edit', '01.03', '--priority', '7')
        assert row('add','--group','08','--title','Arrived while editing')['task']=='08.05'
        before = journal_path.read_bytes()
        release.touch()
        out,err=process.communicate(timeout=60)
        records.append({'argv':argv,'exit':process.returncode,'expected':2,'stdout':out,'stderr':err})
        assert process.returncode==2 and 'target changed during editor session' in err, out+err
        error = json.loads(err)['error']
        assert error['code'] == 'conflict'
        draft = Path(error['details']['draft_path'])
        try:
            assert draft.read_text() == 'Unpublished completion draft.'
        finally:
            shutil.rmtree(draft.parent)
        assert journal_path.read_bytes()==before
        assert row('status','01.03')['state']=='pending'
    finally:
        release.touch()
        if process.poll() is None:
            os.killpg(process.pid,signal.SIGKILL)
        process.communicate()
    assert journal_path.read_bytes().startswith(handwritten)
    run('check','--generated','--strict-evidence')
    final = row('status')
    state = json.loads((root/'task-state.json').read_text())
    assert all(not state.get(k) for k in ('pending_completion','pending_lifecycle','pending_removal'))
    assert not (root/'.git').exists()
    return {'passed':True, 'command_count':len(records), 'commands':records,
            'final_status':final, 'parallel_ids':sorted(ids), 'editor_conflict_preserved_draft':True,
            'independent_writer_finished_during_editor':True, 'handwritten_journal_preserved':True,
            'files':{name:hashlib.sha256((root/name).read_bytes()).hexdigest()
                     for name in ('TASKS.md','TODO.md','DONE.md','task-state.json','queuetie.toml','task-policy.json')}}

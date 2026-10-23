"""Public note workflow shared by source, fresh wrapper, and sdist-built wheel."""
from __future__ import annotations
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys


def run_scenario(command, root, *, env=None, editor_python=None, first_timeout=90):
    """`first_timeout` bounds the command's first run, which may be the first
    execution of new executables (a fresh launcher and its venv; 44.07)."""
    root=Path(root);root.mkdir(parents=True,exist_ok=False)
    environment=dict(os.environ if env is None else env)
    records=[]
    first=[first_timeout]
    def run(*args, expected=0, input=None):
        argv=[*map(str,command),'--root',str(root),*map(str,args),'--json']
        result=subprocess.run(argv,cwd=root,env=environment,text=True,encoding='utf-8',
                              input=input,capture_output=True,timeout=first.pop() if first else 90)
        records.append(dict(argv=argv,exit_code=result.returncode,expected=expected,
                            stdout=result.stdout,stderr=result.stderr))
        assert result.returncode==expected,(argv,result.stdout,result.stderr)
        if expected == 0:
            # The source wrapper may announce its first venv bootstrap on stderr;
            # JSON stdout is still exactly one envelope. No task diagnostic is hidden.
            assert not result.stderr or args[0] == 'init' and all(
                line.startswith('queuetie: creating virtual environment at ')
                for line in result.stderr.splitlines()), (argv, result.stderr)
        else:
            assert not result.stdout, (argv, result.stdout, result.stderr)
        row=json.loads(result.stdout if expected==0 else result.stderr)
        assert row['command']==args[0] and row['schema_version']==1
        return row['data'] if row['ok'] else row['error']
    def files():
        return {str(p.relative_to(root)):(p.read_bytes(),p.stat().st_mtime_ns)
                for p in root.rglob('*') if p.is_file()}
    run('init','--tasks-file','plan/Work.md','--todo-file','plan/Next.md',
        '--done-file','history/Done.md','--state-file','.qt/state.json','--optional-group','90')
    journal=root/'history/Done.md'
    handwritten=journal.read_bytes()+b'\nKeep these handwritten notes.\n'
    journal.write_bytes(handwritten)
    run('add','--title','First task','--description','Original acceptance criteria.')
    run('add','--title','Second task','--requires','01.01')
    run('add','90.01','--title','Optional observation')
    run('select','01.01')
    before=files()
    preview=run('note','01.01','-m','Investigated café.','--request-id','first-note','--dry-run')
    assert preview['fields']=={} and preview['note']['completion_evidence'] is False
    assert preview['files']==[{'path':'.qt/state.json','changed':True}]
    assert before==files()
    result=run('note','01.01','--message-file','-','--request-id','first-note',input='Investigated café.\n')
    assert result['note']['message']=='Investigated café.\n'
    assert result['note']['complete_at_recording'] is False
    assert {name for name in before if before[name]!=files()[name]}=={'.qt/state.json'}
    before=files()
    assert run('note','01.01','-m','Investigated café.','--request-id','first-note')['already_recorded']
    assert before==files()
    assert run('note','01.01','-m','Different','--request-id','first-note',expected=2)['code']=='conflict'
    assert before==files()
    run('note','01.02','-m','Waiting on the other task, without changing the dependency.')
    run('note','90.01','-m','Excluded optional work can still be annotated.')
    message=root/'message.md';message.write_text('Repeated observation.\n',encoding='utf-8')
    one=run('note','01.01','--message-file',message)
    two=run('note','01.01','--message-file',message)
    assert one['note']['operation_id']!=two['note']['operation_id']
    assert journal.read_bytes()==handwritten
    run('done','01.01','-m','Actual completion evidence.')
    run('note','01.01','-m','Post-completion observation.')
    saved_journal=journal.read_bytes()
    run('reopen','01.01','--reason','Revisit after review')
    run('note','01.01','-m','After reopening.')
    # Note authoring shares the editor runner and starts with a blank draft.
    editor=Path(__file__).with_name('fake_editor.py')
    config=root/'editor.json';capture=root/'editor-capture.json'
    config.write_text(json.dumps(dict(text='Editor-authored observation.\n',capture=str(capture))))
    environment['VISUAL']=shlex.join([str(editor_python or sys.executable),str(editor),str(config)])
    authored=run('note','01.01','--editor')
    assert json.loads(capture.read_text())['seed']==''
    assert authored['note']['message']=='Editor-authored observation.\n'
    run('done','01.01','-m','Actual completion evidence.')
    final_evidence=journal.read_bytes()
    assert final_evidence!=saved_journal
    # Remove an independent task with observations; keyed retry remains safe.
    run('note','90.01','-m','Before retirement.','--request-id','retired-note')
    run('remove','90.01')
    assert run('note','90.01','-m','Before retirement.','--request-id','retired-note')['already_recorded']
    assert run('note','90.01','-m','New after removal.',expected=2)['code']=='conflict'
    run('restore','90.01','--include-optional')
    run('note','90.01','-m','After restoration.')
    restored=run('status','90.01','--history')['history']
    assert [e['operation'] for e in restored]==['note','note','remove','restore','note']
    history=run('status','01.01','--history')['history']
    assert [e['operation'] for e in history]==['note','note','note','done','note','reopen','note','note','done']
    assert history[3]['cycle']!=history[-1]['cycle']
    run('defer','01.02','--until','9999-01-01','--reason','Wait for review')
    run('note','01.02','-m','Date waiting remains intact.')
    run('undefer','01.02');run('sync');run('check','--generated','--strict-evidence')
    assert journal.read_bytes()==final_evidence
    assert run('status','01.01')['description']=='Original acceptance criteria.'
    assert not run('status','01.02')['complete']
    assert run('status','90.01')['status']=='excluded'
    # Read-only shell lookup exposes the new verb and live task IDs, not keys.
    helper=Path(__file__).resolve().parents[1]/'src/queuetie/shell_completion.py'
    if editor_python is not None:
        locate=subprocess.run([str(editor_python),'-I','-c',
                               'from importlib.resources import files; print(files("queuetie").joinpath("shell_completion.py"))'],
                               text=True,capture_output=True,env=environment,check=True)
        helper=Path(locate.stdout.strip())
    proc=subprocess.run([str(editor_python or sys.executable),'-I','-B',str(helper),
                         '--root',str(root),'note',''],cwd=root,env=environment,
                         text=True,capture_output=True,timeout=30)
    assert proc.returncode==0 and set(proc.stdout.split())=={'01.01','01.02','90.01'},proc.stderr
    return dict(passed=True,commands=len(records),records=records,
                completion_evidence_preserved=True,note_only_state_writes=True,
                lifecycle_history_ordered=True,explicit_retries_idempotent=True)

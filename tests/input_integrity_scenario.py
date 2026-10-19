"""One public-command integration for lock admission, comparison and evidence indexing."""
import json
import os
from pathlib import Path
import subprocess


def run_scenario(command, root, *, env):
    root=Path(root);root.mkdir(parents=True)
    records=[]
    def run(*args, target=root, expected=0, timeout=30):
        argv=[*map(str,command),'--root',str(target),*map(str,args),'--json']
        result=subprocess.run(argv,cwd=root,env=env,capture_output=True,text=True,encoding='utf-8',timeout=timeout)
        records.append(dict(argv=argv,exit_code=result.returncode,stdout=result.stdout,stderr=result.stderr))
        assert result.returncode==expected,(args,result.stdout,result.stderr)
        assert 'Traceback' not in result.stderr
        envelope=json.loads(result.stdout if expected in (0,1) else result.stderr)
        assert envelope['exit_code']==expected
        return envelope['data'] if expected in (0,1) else envelope['error']
    def files():
        return {str(p.relative_to(root)):(p.read_bytes(),p.stat().st_mtime_ns) for p in root.rglob('*')
                if p.is_file() and p.name!='.task-state.lock'}
    # A fresh source wrapper may create its offline virtual environment here.
    # Keep setup separate from ordinary-command and special-file hang guards.
    run('init', timeout=120)
    run('add','01.01','--title','First')
    run('add','01.02','--title','Second')
    run('note','01.01','--message','Retained observation')
    run('done','01.01','--message','Repeated evidence')
    run('reopen','01.01','--reason','Verify another cycle')
    run('done','01.01','--message','Repeated evidence')
    history=run('status','01.01','--history')
    assert [e['operation'] for e in history['history']]==['note','done','reopen','done']
    run('check','--generated','--strict-evidence')
    other=root/'incoming'
    run('init',target=other)
    (other/'TASKS.md').write_bytes((root/'TASKS.md').read_bytes())
    (other/'task-state.json').write_bytes(b'{unrelated broken state')
    (other/'task-policy.json').write_bytes(b'{unrelated broken policy')
    (other/'DONE.md').unlink()
    before=files()
    assert not any(run('compare',other/'TASKS.md').values())
    assert files()==before
    incoming=other/'TASKS.md'; original=incoming.read_bytes()
    incoming.write_bytes(original.replace(b'"priority": 100',b'"priority": 5',1))
    assert run('compare',incoming,expected=1)['metadata_changes'][0]['fields']['priority']['incoming']==5
    incoming.write_bytes(original.replace(b'"priority": 100',b'"priority": 1e9999',1))
    before=files()
    assert run('compare',incoming,expected=2)['code']=='invalid_data'
    assert files()==before
    incoming.write_bytes(original)
    state=root/'task-state.json';original=state.read_bytes()
    state.write_bytes(original.replace(b'"current": null',b'"current": {"task":"01.01","reason":"\\ud800","at_commit":null}'))
    before=files()
    assert run('status',expected=2)['code']=='invalid_data'
    assert run('done','01.02','--message','Must not publish',expected=2)['code']=='invalid_data'
    assert files()==before
    state.write_bytes(original)
    lock=root/'.task-state.lock';lock.unlink();os.mkfifo(lock)
    before=files()
    assert 'regular file' in run('status',expected=2,timeout=10)['message']
    assert 'regular file' in run('edit','01.02','--priority','2',expected=2,timeout=10)['message']
    assert files()==before
    lock.unlink();lock.touch(mode=0o600)
    invalid=root/'fifo configuration';invalid.mkdir();os.mkfifo(invalid/'queuetie.toml')
    assert 'regular configuration file' in run('status',target=invalid,expected=2,timeout=10)['message']
    assert {p.name for p in invalid.iterdir()}=={'queuetie.toml'}
    # Exercise buffered shutdown in the installed console script and the source
    # wrapper, not only through in-process mocks. A closed consumer is not a
    # reason to repeat an already accepted completion.
    def closed(*args, channel='stdout'):
        reader, writer = os.pipe(); os.close(reader)
        argv = [*map(str, command), '--root', str(root), *args]
        try:
            process = subprocess.Popen(argv, cwd=root, env=env, text=True,
                stdout=writer if channel == 'stdout' else subprocess.PIPE,
                stderr=writer if channel == 'stderr' else subprocess.PIPE)
        finally:
            os.close(writer)
        try:
            stdout, stderr = process.communicate(timeout=30)
        finally:
            if process.poll() is None:
                process.kill(); process.communicate(timeout=5)
        records.append(dict(argv=argv, exit_code=process.returncode,
                            closed_output=channel, stdout=stdout, stderr=stderr))
        assert process.returncode == 0 and not stdout and not stderr, (stdout, stderr)
    closed('status', '--json')
    closed('--version')
    closed('status', '99.99', '--json', channel='stderr')
    closed('done', '01.02', '--message', 'Published once despite a closed consumer', '--json')
    assert len(run('status', '01.02', '--history')['history']) == 1
    run('check','--generated','--strict-evidence')
    return dict(passed=True,commands=records,cycles_preserved=True,comparison_ignores_unrelated_state=True,
                invalid_input_writes_nothing=True,special_files_rejected_without_blocking=True,
                closed_output_pipes_are_quiet=True,closed_output_completion_recorded_once=True)

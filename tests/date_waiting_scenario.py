"""Date waiting through real commands, shared by source wrapper and installed wheel."""
from __future__ import annotations
import json
import os
from pathlib import Path
import subprocess


def run_scenario(command, root, *, env=None):
    root=Path(root); root.mkdir(parents=True)
    environment=dict(os.environ if env is None else env)
    records=[]

    def run(*args, expected=0):
        argv=[*map(str,command),'--root',str(root),*args]
        result=subprocess.run(argv,cwd=root,env=environment,text=True,encoding='utf-8',
                              capture_output=True,timeout=60)
        records.append(dict(argv=argv,exit_code=result.returncode,expected=expected,
                            stdout=result.stdout,stderr=result.stderr))
        assert result.returncode==expected, result.stdout+result.stderr
        assert 'Traceback' not in result.stderr
        return result

    def row(*args):
        return json.loads(run(*args,'--json').stdout)['data']

    def managed():
        return {name:((root/name).read_bytes(),(root/name).stat().st_mtime_ns)
                for name in ('queuetie.toml','planning/Tasks.md','view/Todo.md','history/Done.md','task-state.json','task-policy.json')}

    run('init','--optional-group','90','--tasks-file','planning/Tasks.md',
        '--todo-file','view/Todo.md','--done-file','history/Done.md')
    run('add','--sequence','delivery','--title','Date waiting delivery')
    run('add','01.01','--title','Wait for review café','--in-sequence','delivery')
    run('add','01.02','--title','Follow up','--in-sequence','delivery')
    run('add','02.01','--title','Independent work')
    run('add','90.01','--title','Optional work')
    journal=root/'history/Done.md'
    handwritten=journal.read_bytes()+b'\nHandwritten review history must remain intact.\n'
    journal.write_bytes(handwritten)
    definitions=(root/'planning/Tasks.md').read_bytes()
    deferred=row('defer','01.01','--until','9999-12-31','--reason','Wait for dated review')['deferral']
    assert deferred['mode']=='date' and deferred['until']=='9999-12-31' and deferred['timezone']=='UTC'
    assert deferred['state']=='deferred' and deferred['remaining_commits'] is None and deferred['remaining_days']>0
    assert deferred['at_commit'] is None
    forecast=row('plan')['forecast']
    assert [r['tasks'] for r in forecast]==[['02.01'],['01.01']]
    assert forecast[-1]['fallback'] and not forecast[-1]['ready_now']
    assert row('status','01.02')['blockers'][0]['task']=='01.01'
    before=managed()
    run('select','01.01',expected=2)
    run('defer','01.01','--until','2027-02-29','--reason','Invalid date',expected=2)
    error=run('defer','01.01','--until','9999-12-31','--indefinite','--reason','Conflicting clocks','--json',expected=2)
    assert json.loads(error.stderr)['error']['code']=='invalid_arguments'
    run('defer','90.01','--until','9999-12-31','--reason','Excluded optional',expected=2)
    for args in [('status','01.01'),('status','01.01','--context'),('status','01.01','--history'),
                 ('status','01.01','--dependencies'),('status','--all'),('plan',),('plan','--ready')]:
        output=run(*args).stdout
        assert 'None commits' not in output
    assert managed()==before
    assert '9999-12-31 at 00:00 UTC' in (root/'view/Todo.md').read_text(encoding='utf-8')
    assert (root/'planning/Tasks.md').read_bytes()==definitions and journal.read_bytes()==handwritten
    run('done','02.01','--message','Independent work done; no date was advanced.')
    assert row('status','01.01')['deferrals'][0]['state']=='deferred'
    run('defer','01.01','--reason','Now waiting indefinitely')
    run('defer','01.01','--until','0001-01-01','--reason','Explicit immediate reconsideration')
    assert row('status','01.01')['selectable']
    assert '0001-01-01 at 00:00 UTC' in run('status','01.01','--history').stdout
    history=row('status','01.01','--history')['deferral_history']
    assert [r['mode'] for r in history]==['date','indefinite','date']
    run('select','01.01')
    run('defer','01.01','--until','9999-12-31','--reason','Must not abandon active work',expected=2)
    run('select','--clear')
    run('undefer','01.01')
    run('done','01.01','--message','Review resolved; work verified.')
    assert row('status','01.02')['selectable']
    run('defer','01.02','--until','9999-12-31','--reason','Preserve archived date')
    run('edit','--sequence','delivery','--items','01.01')
    run('remove','01.02')
    history=row('status','01.02','--history')
    assert history['retained_deferral']['until']=='9999-12-31'
    run('restore','01.02')
    assert row('status','01.02')['deferrals']==[]
    run('defer','90.01','--until','9999-12-31','--reason','Opt-in waiting','--include-optional')
    run('undefer','90.01')
    run('sync')
    run('check','--generated','--strict-evidence')
    assert journal.read_bytes().startswith(handwritten)
    assert not (root/'.git').exists()
    return dict(passed=True,command_outcomes=len(records),records=records,
                reads_preserved_inputs=True,sequence_fallback_did_not_unlock_successor=True,
                history_and_handwritten_notes_preserved=True,restore_did_not_resurrect_date=True)

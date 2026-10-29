"""24.04 scheduling acceptance in source, wrapper and installed interpreters."""
from __future__ import annotations
import json
import os
from pathlib import Path
import subprocess


DRIVER = r'''
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
from queuetie import planning
from queuetie.disposition_operations import transition_tasks
from queuetie.operations import add_task, change_state, done_task, initialize
from queuetie.sequence_ops import change_sequence
from queuetie.tracker import Tracker
from queuetie.validation import check_project

base = Path(__file__).parent
project = base/'mixed project'
project.mkdir()
initialize(project, optional_groups=['90'])
for ident in ('01.01','01.02','01.03','90.01','90.02','90.03'):
    add_task(project, ident, title='Retain '+ident, priority=100 if ident=='01.02' else 0,
             aliases=['idea'] if ident=='01.01' else [])
transition_tasks(project, ['idea','90.02'], 'unplanned', reason='Persistent review.')
transition_tasks(project, ['01.03','90.03'], 'rejected', reason='Retain the nonimplementation decision.')
journal = (project/'DONE.md').read_bytes()

def run(*args, expected=0, json_output=True):
    argv = [sys.executable,'-B','-m','queuetie','--root',str(project),*args]
    if json_output:
        argv.append('--json')
    result = subprocess.run(argv,text=True,encoding='utf-8',capture_output=True,timeout=30)
    assert result.returncode==expected, (argv,result.returncode,result.stdout,result.stderr)
    if not json_output:
        return result
    envelope = json.loads(result.stderr if expected else result.stdout)
    assert envelope['schema_version']==1 and envelope['ok']==(expected==0)
    assert envelope['exit_code']==expected
    if expected:
        assert result.stdout==''
        return envelope['error']
    assert result.stderr==''
    return envelope['data']

def files(root=project):
    config=Tracker(root).config  # managed paths are under the canonical config root
    return {str(path.relative_to(config.root)):(path.read_bytes(),path.stat().st_mtime_ns)
            for path in config.managed_paths() if path.exists()}

def row_ids(rows):
    return [ident for row in rows for ident in row['tasks']]

before = files()
for included in (False,True):
    options = ['--include-optional'] if included else []
    allowed = {'01.02','90.01'} if included else {'01.02'}
    tracker = Tracker(project,include_optional=included)
    for count in (1,2,100):
        forecast = tracker.plan(count)
        assert set(row_ids(forecast['forecast'])) <= allowed
        assert set(row_ids(forecast['ready'])) <= allowed
        assert forecast['pending_tasks']==len(allowed)
        assert forecast['total_pending_tasks']==2
        assert forecast['optional_excluded_pending']==(0 if included else 1)
        assert (forecast['review_count'],forecast['rejected_count'])==(2,2)
    assert set(row_ids(run('plan','--ready',*options)))==allowed
    assert set(row_ids(run('plan',*options)['forecast']))==allowed
    assert run('next',*options)['task']=='01.02'
    result=run('next','--id',*options,json_output=False)
    assert (result.stdout,result.stderr)==('01.02\n','')
    result=run('plan','--id',*options,json_output=False)
    assert (result.stdout,result.stderr)==(('90.01' if included else '01.02')+'\n','')
    for ident in ('01.01','01.03','90.02','90.03'):
        assert not tracker.status(ident)['selectable']
        run('select',ident,'--reason','Cannot opt in to off-plan work.',*options,expected=2)
assert files()==before

change_state(project,'defer',ident='01.02',reason='Existing planned indefinite hold.',indefinite=True)
before=files()
tracker=Tracker(project)
forecast=tracker.plan(100)
assert row_ids(forecast['forecast'])==['01.02'] and forecast['forecast'][0]['fallback']
strict=run('next','--id',expected=2,json_output=False)
assert strict.stdout=='' and '01.02' in strict.stderr
advisory=run('plan','--id',json_output=False)
assert advisory.stdout=='01.02\n' and 'Deferred candidate' in advisory.stderr
assert files()==before
change_state(project,'undefer',ident='01.02')
change_state(project,'select',ident='01.02')
selected=deepcopy(Tracker(project).state['selections'])
transition_tasks(project,['01.02'],'unplanned',reason='Withdraw current delivery explicitly.',
                 actions={'clear_selection':['01.02']})
tracker=Tracker(project)
assert tracker.state['current'] is None and tracker.state['selections']==selected
assert tracker.plan()['optional_excluded_pending']==1
assert tracker.plan()['pending_tasks']==0
assert tracker.next_task()['selection_status']=='no-planned-work'
assert run('next','--include-optional')['task']=='90.01'
transition_tasks(project,['90.01'],'rejected',reason='Optional inclusion is not a planning decision.')
before=files()
for included in (False,True):
    options=['--include-optional'] if included else []
    tracker=Tracker(project,include_optional=included)
    for count in (1,2,100):
        forecast=tracker.plan(count)
        assert forecast['forecast']==forecast['ready']==forecast['deferred']==[]
        assert forecast['pending_tasks']==forecast['total_pending_tasks']==0
        assert forecast['queue_status']==forecast['after_forecast']=='no-planned-work'
    for command in ('next','plan'):
        result=run(command,'--id',*options,json_output=False)
        assert result.stdout=='no_task\n' and result.stderr==''
    result=run('next',*options)
    assert result['task'] is None and result['selection_status']=='no-planned-work'
    assert (result['review_count'],result['rejected_count'])==(3,3)
    assert run('plan','--id',*options)['pending_tasks']==0
    assert run('plan','--ready',*options)==[]
summary=run('status')
assert summary['pending']==6 and summary['planned_pending_tasks']==0
assert (summary['review_count'],summary['rejected_count'])==(3,3)
assert (project/'DONE.md').read_bytes()==journal
assert all(not task.done for task in Tracker(project).tasks.values())
assert files()==before
check_project(Tracker(project),generated=True,strict_evidence=True)

gate_root=base/'gate project'
gate_root.mkdir()
initialize(gate_root)
for ident in ('01.01','G01.1','G01.2'):
    add_task(gate_root,ident,title='Retain '+ident)
change_sequence(gate_root,'add','delivery',title='Explicit acceptance',items=['01.01','G01.1','G01.2'])
journal=(gate_root/'DONE.md').read_bytes()
transition_tasks(gate_root,['01.01'],'rejected',reason='Withdraw the implementation scope.',
                 actions={'detach':['01.01'],'acknowledge_gates':['G01.1','G01.2']})
tracker=Tracker(gate_root)
assert row_ids(tracker.plan(100)['forecast'])==['G01.1','G01.2']
assert tracker.edges['G01.1']=={} and set(tracker.edges['G01.2'])=={'G01.1'}
assert not tracker.tasks['G01.1'].done and not tracker.tasks['G01.2'].done
assert not tracker.sequence_status('delivery')['closure']['closed']
assert (gate_root/'DONE.md').read_bytes()==journal
done_task(gate_root,'G01.1',message='Explicit first gate acceptance.')
done_task(gate_root,'delivery',sequence=True,message='Explicit final sequence acceptance.')
assert Tracker(gate_root).sequence_status('delivery')['closure']['closed']
assert not Tracker(gate_root).tasks['01.01'].done
check_project(Tracker(gate_root),generated=True,strict_evidence=True)

# This fixed all-planned ordering/count witness also passes unchanged on the
# immutable 24.03 package; installing the scenario does not need that ZIP.
legacy=base/'all planned project'
legacy.mkdir()
initialize(legacy,optional_groups=['90'])
add_task(legacy,'01.01',title='First',priority=9)
add_task(legacy,'01.02',title='Second',priority=0)
add_task(legacy,'G01.1',title='Acceptance')
add_task(legacy,'02.01',title='Pair first',unit='pair',requires=['G01.1'])
add_task(legacy,'02.02',title='Pair second',unit='pair')
add_task(legacy,'03.01',title='Held branch',priority=1)
add_task(legacy,'90.01',title='Optional',priority=0)
change_sequence(legacy,'add','delivery',title='Existing order',items=['01.01','01.02','G01.1'])
change_state(legacy,'defer',ident='03.01',reason='Existing indefinite hold.',indefinite=True)
for included,expected in ((False,[['01.01'],['01.02'],['G01.1'],['02.01','02.02'],['03.01']]),
                          (True,[['90.01'],['01.01'],['01.02'],['G01.1'],['02.01','02.02'],['03.01']])):
    tracker=Tracker(legacy,include_optional=included)
    before=files(legacy)
    forecast=tracker.plan(100)
    assert [row['tasks'] for row in forecast['forecast']]==expected
    assert forecast['forecast'][-1]['fallback']
    assert forecast['pending_tasks']==(7 if included else 6)
    assert forecast['total_pending_tasks']==7
    assert tracker.next_task()['task']=='01.01'
    assert 'review_count' not in forecast and 'review_count' not in tracker.next_task()
    assert files(legacy)==before
assert not any(name.startswith(('queuetie.provider','queuetie.plugins')) for name in sys.modules)
print(json.dumps(dict(passed=True,mixed_scope_exclusion=True,truthful_no_planned_work=True,
                      strict_next_and_id_streams=True,planned_waits_preserved=True,
                      gates_not_auto_completed=True,all_planned_compatibility=True,no_providers=True,
                      api_origin=planning.__file__,interpreter=sys.executable)))
'''


def run_scenario(python, root, *, env=None):
    root = Path(root)
    root.mkdir(parents=True, exist_ok=False)
    driver = root / 'disposition_scheduling_driver.py'
    driver.write_text(DRIVER, encoding='utf-8')
    # The whole workflow runs in one driver process; under load it can exceed 90 s
    # (a loaded 4-CPU VM, 07.01). This bounds a hang; it is not a duration target.
    result = subprocess.run([str(python), '-B', str(driver)], cwd=root,
                            env=dict(os.environ if env is None else env), text=True,
                            encoding='utf-8', capture_output=True, timeout=600)
    assert result.returncode == 0, result.stdout + result.stderr
    assert result.stderr == '', result.stderr
    report = json.loads(result.stdout)
    assert report['passed'] and report['mixed_scope_exclusion'] and report['truthful_no_planned_work'], report
    return report

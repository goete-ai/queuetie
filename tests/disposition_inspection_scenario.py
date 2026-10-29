"""24.05 read-only planning inspections from source and installed interpreters.

The copied driver creates real native decisions, retirements and completion
evidence. Provider imports/discovery are forbidden throughout API inspections
and each CLI process; filter strings never become provider invocations.
"""
from __future__ import annotations
import json
import os
from pathlib import Path
import subprocess


DRIVER = r'''
from copy import deepcopy
import builtins
import importlib
import importlib.metadata
import json
from pathlib import Path
import stat
import subprocess
import sys

original_import=builtins.__import__
def guarded_import(name,globals=None,locals=None,fromlist=(),level=0):
    if name.startswith(('queuetie.provider','queuetie.plugins')) or level and name.startswith(('provider','plugins')):
        raise AssertionError('provider import forbidden: '+name)
    return original_import(name,globals,locals,fromlist,level)
builtins.__import__=guarded_import
def no_discovery(*args,**kwargs):
    raise AssertionError('provider entry-point discovery forbidden')
importlib.metadata.entry_points=no_discovery
try:
    __import__('queuetie.provider_worker')
except AssertionError:
    pass
else:
    raise AssertionError('provider guard did not intercept its positive control')

from queuetie import inventory
from queuetie.comparison import compare_catalogues
from queuetie.disposition_operations import transition_tasks
from queuetie.lifecycle import restore_task
from queuetie.notes import note_task
from queuetie.operations import add_task, change_state, done_task, initialize
from queuetie.removal import remove_tasks
from queuetie.sequence_ops import change_sequence
from queuetie.tracker import Tracker
from queuetie.validation import check_project

CLI_GUARD = r"""
import builtins,importlib.metadata,sys
original=builtins.__import__
def guarded(name,globals=None,locals=None,fromlist=(),level=0):
    if name.startswith(('queuetie.provider','queuetie.plugins')) or level and name.startswith(('provider','plugins')):
        raise AssertionError('provider import forbidden: '+name)
    return original(name,globals,locals,fromlist,level)
builtins.__import__=guarded
def no_discovery(*args,**kwargs):
    raise AssertionError('provider discovery forbidden')
importlib.metadata.entry_points=no_discovery
from queuetie.cli import main
raise SystemExit(main(sys.argv[1:]))
"""

base=Path(__file__).parent
root=base/'mixed project'
root.mkdir()
initialize(root,optional_groups=['90'])
RAW='  exact café e\u0301 🧠\r\n\t${MODEL}<!-- task: -->  '
REASON='Reject café e\u0301 🧠\r\n\tliteral ${HOME} \x1b[31m\u202eEND'
AMENDMENT='Clarified decision café\r\nKeep literal \x01 and \u2066direction\u2069.'
def model(provider='offline-a'):
    return dict(provider=provider,spec=RAW)
add_task(root,'01.01',title='Parent A',aliases=['parent-a'])
add_task(root,'01.02',title='Parent B',aliases=['parent-b'])
rows=[('01.01.01','Éclair café','01.01',['red','café'],'offline-a','review-a'),
      ('01.01.02','Rejected beta','01.01',['blue'],'offline-b','rejected-b'),
      ('01.01.03','E\u0301clair cafe\u0301','01.01',['red'],'offline-a',None),
      ('01.01.04','Rejected delta','01.01',['red'],'offline-a',None),
      ('01.02.01','Review epsilon','01.02',['red'],'offline-a',None),
      ('01.02.02','Completed child','01.02',['red'],'offline-a',None),
      ('01.02.03','Archived review','01.02',['red'],'offline-a','archived')]
for ident,title,parent,labels,provider,alias in rows:
    add_task(root,ident,title=title,parent=parent,labels=labels,model_override=model(provider),
             aliases=[] if alias is None else [alias])
add_task(root,'02.01',title='Live delivery')
add_task(root,'G02.1',title='Pending acceptance')
add_task(root,'90.01',title='Optional review',model_override=model(),priority=0)
change_sequence(root,'add','delivery',title='Named delivery',items=['02.01','G02.1'])
done_task(root,'01.02.02',message='Actual successful child implementation.')
note_task(root,'review-a',message='Independent observation, never a planning decision.')
review_ids=['01.01.01','01.01.03','01.02.01','01.02.03','90.01']
transition_tasks(root,review_ids,'unplanned',reason='Persistent review café.')
transition_tasks(root,['01.01.02','01.01.04'],'rejected',reason=REASON)
tracker=Tracker(root)
tracker.config.tasks.write_bytes(tracker.config.tasks.read_bytes().replace(b'\n',b'\r\n'))
tracker.config.tasks.chmod(0o640)
change_state(root,'sync')
remove_tasks(root,['archived'])

commands=[]
def run(*args,project=root,expected=0,json_output=True):
    argv=[sys.executable,'-B','-c',CLI_GUARD,'--root',str(project),*args]
    if json_output:
        argv.append('--json')
    result=subprocess.run(argv,text=True,encoding='utf-8',capture_output=True,timeout=30)
    commands.append(dict(args=list(args),exit_code=result.returncode,expected=expected))
    assert result.returncode==expected,(args,result.returncode,result.stdout,result.stderr)
    if not json_output:
        return result
    envelope=json.loads(result.stderr if expected==2 else result.stdout)
    assert envelope['schema_version']==1 and envelope['command']==args[0]
    assert envelope['ok']==(expected!=2) and envelope['exit_code']==expected
    assert (result.stdout if expected==2 else result.stderr)==''
    return envelope['error' if expected==2 else 'data']

def files(project=root):
    config=Tracker(project).config  # managed paths are under the canonical config root
    return {str(path.relative_to(config.root)):(path.read_bytes(),path.stat().st_mtime_ns,
                                              stat.S_IMODE(path.stat().st_mode))
            for path in config.managed_paths() if path.exists()}
def item_ids(report):
    return [row['task'] for row in report['items']]
def empty_counts():
    return dict(planned=0,unplanned=0,rejected=0)

tracker=Tracker(root)
state=deepcopy(tracker.state)
before=files()
live_counts=dict(planned=5,unplanned=4,rejected=2)
archive_counts=dict(planned=0,unplanned=1,rejected=0)
summary=run('status')
assert summary['disposition_counts']==live_counts
assert sum(summary['disposition_counts'].values())==summary['tasks']==11
assert summary['pending']==10 and summary['done']==1
assert summary['review_count']==4 and summary['rejected_count']==2
assert {row['task'] for row in summary['review']}==set(review_ids)-{'01.02.03'}
assert {row['task'] for row in summary['rejected']}=={'01.01.02','01.01.04'}
human=run('status',json_output=False).stdout
assert 'Unplanned review' in human and 'Rejected decisions' in human
assert '--disposition unplanned' in human and '--disposition rejected' in human
assert 'Archived review' not in human

review=run('status','--disposition','unplanned','--sort','id')
assert item_ids(review)==['01.01.01','01.01.03','01.02.01','01.02.03','90.01']
assert review['total']==12 and review['matched']==5 and review['displayed']==5
assert review['disposition_counts']==live_counts
assert review['removed_disposition_counts']==archive_counts
assert review['matched_disposition_counts']==dict(planned=0,unplanned=4,rejected=0)
assert review['matched_removed_disposition_counts']==archive_counts
live=run('status','--disposition','unplanned','--state','pending','--state','done','--sort','id')
assert item_ids(live)==['01.01.01','01.01.03','01.02.01','90.01']
assert live['matched_removed_disposition_counts']==empty_counts()
rejected=run('status','--disposition','rejected','--sort','id')
assert item_ids(rejected)==['01.01.02','01.01.04']
assert all(row['state']=='pending' and row['disposition']=='rejected' and not row['selectable'] for row in rejected['items'])
assert all(row['planning_decision']['reason']==REASON for row in rejected['items'])

filters=dict(dispositions=['unplanned','rejected'],states=['pending'],labels=['red'],
             providers=['offline-a'],parents=['parent-a'],sort='id')
full=tracker.inventory(**filters)
assert item_ids(full)==['01.01.01','01.01.03','01.01.04']
assert full['disposition_counts']==live_counts and full['removed_disposition_counts']==archive_counts
assert full['matched_disposition_counts']==dict(planned=0,unplanned=2,rejected=1)
assert full['matched_removed_disposition_counts']==empty_counts()
args=['status','--disposition','unplanned','--disposition','rejected','--state','pending',
      '--label','red','--model-provider','offline-a','--parent','parent-a','--sort','id']
assert run(*args)==full
pages=[]
for offset in range(4):
    page=run(*args,'--limit','1','--offset',str(offset))
    assert page==tracker.inventory(**filters,limit=1,offset=offset)
    assert page['total']==12 and page['matched']==3
    assert page['disposition_counts']==live_counts and page['matched_disposition_counts']==full['matched_disposition_counts']
    assert page['next_offset']==(offset+1 if offset<2 else None)
    pages.extend(item_ids(page))
assert pages==item_ids(full)
assert item_ids(run('status','--parent','parent-a','--parent','parent-b','--state','done'))==['01.02.02']
assert item_ids(run('status','--parent','parent-b','--state','removed','--disposition','unplanned'))==['01.02.03']
assert item_ids(run('status','--disposition','unplanned','--label','blue'))==[]
assert item_ids(run('status','--disposition','unplanned','--parent','parent-a','--sort','title'))==['01.01.01','01.01.03']
assert run(*args)==run(*args)
for bad in (('status','--disposition','Planned'),('status','--parent','missing-parent'),
            ('status','review-a','--disposition','unplanned'),
            ('status','--tree','--disposition','unplanned')):
    run(*bad,expected=2)

detail=run('status','review-a')
assert detail['disposition']=='unplanned' and detail['state']=='pending' and not detail['complete']
assert detail['parent']=='01.01' and detail['model_override']==model()
assert detail['delivery_membership']==dict(group_gates=[],sequence=None)
assert detail['planning_decision']['completion_evidence'] is False
assert detail['planning_decision']['operation_id']==tracker.status('review-a')['planning_decision']['operation_id']
context=run('status','review-a','--context')
assert context['disposition']=='unplanned' and context['planning_decision']==detail['planning_decision']
assert context['members'][0]['disposition']=='unplanned'
tree=run('status','parent-a','--tree')
assert {row['task']:row['disposition'] for row in tree['items']}=={
    '01.01':'planned','01.01.01':'unplanned','01.01.02':'rejected','01.01.03':'unplanned','01.01.04':'rejected'}
assert all('planning_decision' in row for row in tree['items'])
sequence=run('status','--sequence','delivery')
assert sequence['disposition_counts']==dict(planned=2,unplanned=0,rejected=0)
assert all(row['disposition']=='planned' and row['planning_decision'] is None for row in sequence['members'])
assert not sequence['closure']['closed']
delivery=run('status','02.01')
assert delivery['delivery_membership']==dict(group_gates=['G02.1'],sequence=dict(sequence='delivery',position=0))
dependencies=run('status','review-a','--dependencies')
assert dependencies['disposition']=='unplanned' and dependencies['planning_decision']==detail['planning_decision']

history=run('status','rejected-b','--history')
assert history['planning_decision']['reason']==REASON
assert history['planning_history'][0]['reason']==REASON
for args in (('status','rejected-b'),('status','rejected-b','--history'),
             ('status','--disposition','rejected')):
    human=run(*args,json_output=False).stdout
    assert '\x1b' not in human and '\u202e' not in human
    assert '${HOME}' in human
assert files()==before and tracker.state==state
assert stat.S_IMODE(tracker.config.tasks.stat().st_mode)==0o640

# Mutate detached public objects; neither the captured tracker nor fresh disk
# inspection may acquire changes from a caller's result object.
detached=tracker.inventory(**filters)
detached['items'][0]['planning_decision']['reason']='Caller mutation'
detached['items'][0]['model_override']['spec']='Caller changed model'
detached['disposition_counts']['unplanned']=999
detached['filters']['dispositions'].append('planned')
assert tracker.inventory(**filters)==full
assert tracker.state==state and files()==before

# A captured tracker and archived definitions retain their original decision
# values when the live identity is restored/reconsidered later.
frozen=Tracker(root)
frozen_inventory=frozen.inventory(dispositions=['unplanned'],sort='id')
previous=base/'captured-catalogue.md'
previous.write_bytes(tracker.config.tasks.read_bytes())
transition_tasks(root,['rejected-b'],'rejected',reason=AMENDMENT,amend_reason=True)
amended=run('status','rejected-b','--history')
assert [event['reason'] for event in amended['planning_history']]==[REASON,AMENDMENT]
assert amended['planning_decision']['reason']==AMENDMENT
transition_tasks(root,['rejected-b'],'unplanned',reason='Reconsider after explicit review.')
restore_task(root,'archived',reason='Restore the same retained identity.')
transition_tasks(root,['archived'],'rejected',reason=REASON)
remove_tasks(root,['archived'])
archived=run('status','archived')
assert archived['state']=='removed' and archived['disposition']=='rejected'
assert archived['planning_decision']['reason']==REASON
assert archived['delivery_membership']==dict(group_gates=[],sequence=None)
restore_task(root,'archived',reason='Reconsider archived definition.')
transition_tasks(root,['archived'],'planned',reason='Fresh live commitment.',placement={'archived':'group-only'})
now=Tracker(root)
before=files()
assert now.status('archived')['disposition']=='planned'
assert frozen.status('archived')['state']=='removed' and frozen.status('archived')['disposition']=='unplanned'
assert frozen.status('rejected-b')['disposition']=='rejected'
assert frozen.status('rejected-b')['planning_decision']['reason']==REASON
assert frozen.inventory(dispositions=['unplanned'],sort='id')==frozen_inventory
captured_history=now.status('archived',history=True)
removals=[event for event in captured_history['history'] if event['operation']=='remove']
assert [event['disposition'] for event in removals]==['unplanned','rejected']
assert any(event['reason']==REASON for event in captured_history['planning_history'])
assert captured_history['planning_decision']['reason']=='Fresh live commitment.'
assert all(event['completion_evidence'] is False for event in captured_history['planning_history'])
for ident in ('review-a','01.02.02'):
    assert all('disposition' not in event for event in now.status(ident,history=True)['history']
               if event['operation'] in ('note','done'))
comparison=compare_catalogues(now,previous)
change=next(row for row in comparison['metadata_changes'] if row['task']=='01.01.02')
assert change['fields']['disposition']==dict(local='unplanned',incoming='rejected')
assert files()==before
check_project(now,generated=True,strict_evidence=True)

# Public review/rejection counts remain useful when implementation is empty.
for label,values,counts in (('mixed empty',['unplanned','rejected'],dict(planned=0,unplanned=1,rejected=1)),
                           ('all rejected',['rejected','rejected'],dict(planned=0,unplanned=0,rejected=2))):
    project=base/label
    project.mkdir()
    initialize(project)
    for index,value in enumerate(values,1):
        ident='01.0'+str(index)
        add_task(project,ident,title='Retained '+ident)
        transition_tasks(project,[ident],value,reason='Retain decision without completion.')
    baseline=files(project)
    summary=run('status',project=project)
    assert summary['disposition_counts']==counts
    assert summary['review_count']==counts['unplanned'] and summary['rejected_count']==counts['rejected']
    assert len(run('status','--disposition','unplanned',project=project)['items'])==counts['unplanned']
    assert len(run('status','--disposition','rejected',project=project)['items'])==counts['rejected']
    for command in ('next','plan'):
        result=run(command,'--id',project=project,json_output=False)
        assert result.stdout=='no_task\n' and result.stderr==''
    assert run('next',project=project)['selection_status']=='no-planned-work'
    assert run('plan','--id',project=project)['forecast']==[]
    assert files(project)==baseline
    assert all(not task.done for task in Tracker(project).tasks.values())
    check_project(Tracker(project),generated=True,strict_evidence=True)

assert not any(name.startswith(('queuetie.provider','queuetie.plugins')) for name in sys.modules)
print(json.dumps(dict(passed=True,mixed_inventory_filters=True,full_count_pagination=True,
                      retained_historical_values=True,safe_reason_rendering=True,
                      read_only_detached=True,no_provider_launch=True,id_streams_preserved=True,
                      api_origin=inventory.__file__,interpreter=sys.executable,commands=commands)))
'''


def run_scenario(python, root, *, env=None):
    root = Path(root)
    root.mkdir(parents=True, exist_ok=False)
    driver = root / 'disposition_inspection_driver.py'
    driver.write_text(DRIVER, encoding='utf-8')
    # The whole workflow runs in one driver process: about 13 s of CPU, but 55 s of
    # wall time at load average 50 and over 120 s in a loaded 4-CPU VM (07.01).
    # This bounds a hang; it is not a duration target.
    result = subprocess.run([str(python), '-B', str(driver)], cwd=root,
                            env=dict(os.environ if env is None else env), text=True,
                            encoding='utf-8', capture_output=True, timeout=600)
    assert result.returncode == 0, result.stdout + result.stderr
    assert result.stderr == '', result.stderr
    report = json.loads(result.stdout)
    assert report['passed'] and report['mixed_inventory_filters'] and report['read_only_detached'], report
    return report

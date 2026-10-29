"""Exercise 24.03's internal API in source, wrapper and installed interpreters.

The driver is copied outside the source tree. Installed qualification runs with
no source PYTHONPATH and reports the actual imported API's location. Public
planning-authoring commands remain owned by the later workflow tasks.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess


DRIVER = r'''
from copy import deepcopy
import json
from pathlib import Path
import stat
import sys
from queuetie import disposition_operations
from queuetie.disposition_operations import transition_tasks
from queuetie.errors import TaskError
from queuetie.lifecycle import restore_task
from queuetie.notes import note_task
from queuetie.operations import add_task, change_state, done_task, edit_task, initialize
from queuetie.removal import remove_tasks
from queuetie.sequence_ops import change_sequence
from queuetie.tracker import Tracker
from queuetie.validation import check_project

root = Path(__file__).with_name('project')
root.mkdir()
initialize(root, paths=dict(tasks='planning/All Tasks.md', todo='views/Next.md',
                           done='history/Done.md', state='state/Decisions.json',
                           policy='state/Policy.json'))
pair = dict(provider='unavailable-provider', spec='  exact café\r\n${MODEL}<!-- task: -->  ')
add_task(root, '01.01', title='Retain the idea', aliases=['idea'], labels=['review'],
         model_override=pair, description='Exact retained prose.  \n\nSecond paragraph.')
add_task(root, '02.01', title='Independent delivery')
change_sequence(root, 'add', 'delivery', title='Explicit delivery', items=['01.01'])
note_task(root, 'idea', message='Initial observation, separate from decisions.')
change_state(root, 'select', ident='idea')
tracker = Tracker(root)
tracker.config.tasks.write_bytes(tracker.config.tasks.read_bytes().replace(b'\n', b'\r\n'))
tracker.config.tasks.chmod(0o640)
tracker.config.done.chmod(0o600)
change_state(root, 'sync')
initial = Tracker(root)
original_notes = deepcopy(initial.state['notes'])
journal = initial.config.done.read_bytes()

def files():
    return {str(path.relative_to(initial.config.root)):(path.read_bytes(), path.stat().st_mtime_ns,
                                        stat.S_IMODE(path.stat().st_mode))
            for path in initial.config.managed_paths() if path.exists()}

def refused(call):
    before = files()
    try:
        call()
    except TaskError:
        pass
    else:
        raise AssertionError('invalid proposal was accepted')
    assert files() == before

actions = dict(clear_selection=['idea'], detach=['idea'])
reason = 'Reconsider café\r\nKeep the earlier acceptance criteria.'
before = files()
_, preview = transition_tasks(root, ['idea'], 'unplanned', reason=reason,
                              actions=actions, dry_run=True)
assert preview['can_apply'] and preview.get('operation_id') is None
assert files() == before
# Incoming durable requirements must be explicitly reconciled, even when the
# target's own source and requested cleanup are otherwise valid.
edit_task(root, '02.01', changes={'requires':['01.01']})
refused(lambda: transition_tasks(root, ['idea'], 'unplanned', reason=reason, actions=actions))
edit_task(root, '02.01', changes={'requires':[]})
first, report = transition_tasks(root, ['idea'], 'unplanned', reason=reason,
                                  actions=actions, request_id='scenario.withdraw')
event_id = report['operation_id']
assert first.state['schema'] >= 8 and first.state['pending_planning'] is None  # 11 with scope history (38.02)
assert first.tasks['01.01'].disposition == 'unplanned'
assert first.sequences['delivery'].items == () and first.state['current'] is None
before = files()
_, retry = transition_tasks(root, ['01.01'], 'unplanned', reason='  '+reason+'\u2003',
                            actions=dict(clear_selection=['01.01'], detach=['01.01']),
                            request_id='scenario.withdraw')
assert retry['already_applied'] and retry['operation_id'] == event_id
assert files() == before
refused(lambda: transition_tasks(root, ['idea'], 'unplanned', reason='Changed without amendment.'))
transition_tasks(root, ['idea'], 'unplanned', reason='Additional review rationale.', amend_reason=True)
before = files()
transition_tasks(root, ['idea'], 'unplanned', reason='Additional review rationale.', amend_reason=True)
assert files() == before

transition_tasks(root, ['idea'], 'rejected', reason='Retain this explicit rejection.')
transition_tasks(root, ['idea'], 'planned', reason='Commit after review.', placement={'idea':'group-only'})
tracker = Tracker(root)
assert tracker.sequences['delivery'].items == () and tracker.state['current'] is None
change_state(root, 'defer', ident='idea', reason='A later explicit hold.', indefinite=True)
transition_tasks(root, ['idea'], 'rejected', reason='Withdraw the new commitment.',
                 actions={'cancel_deferrals':['idea']})
transition_tasks(root, ['idea'], 'unplanned', reason='Reconsider the rejection.')
transition_tasks(root, ['idea'], 'planned', reason='A fresh placement decision.',
                 placement={'idea':{'sequence':'delivery','position':0}})
tracker = Tracker(root)
assert tracker.sequences['delivery'].items == ('01.01',)
assert tracker.state['current'] is None and '01.01' not in tracker.state['deferrals']
assert tracker.config.done.read_bytes() == journal
assert tracker.state['notes'] == original_notes
events = deepcopy(tracker.state['planning_events'])
directions = {(row['before'],row['after']) for event in events if event['kind']=='transition'
              for row in event['changes'].values() if row['before'] != row['after']}
assert directions == {('planned','unplanned'),('planned','rejected'),
                      ('unplanned','planned'),('unplanned','rejected'),
                      ('rejected','planned'),('rejected','unplanned')}
assert any(event['reason']=='Retain this explicit rejection.' for event in events)
assert all(event['operation']=='planning' and event['completion_evidence'] is False for event in events)
done_task(root, 'idea', message='Real implementation evidence, never rewritten as a decision.')
completed = Tracker(root)
journal = completed.config.done.read_bytes()
ledger = deepcopy(completed.state['completions'])
refused(lambda: transition_tasks(root, ['idea'], 'unplanned', reason='Missing explicit reopen.',
                                actions={'detach':['idea']}))
transition_tasks(root, ['idea'], 'unplanned', reason='Explicit correction after completion.',
                 actions={'detach':['idea'], 'reopen':['idea']})
tracker = Tracker(root)
assert not tracker.tasks['01.01'].done
assert tracker.state['completions'] == ledger and tracker.config.done.read_bytes() == journal
remove_tasks(root, ['idea'])
restore_task(root, 'idea', reason='Restore the captured review identity.')
tracker = Tracker(root)
assert tracker.tasks['01.01'].disposition == 'unplanned'
assert tracker.tasks['01.01'].model_override == pair
assert tracker.state['planning_events'][:len(events)] == events
assert tracker.config.done.read_bytes() == journal
assert stat.S_IMODE(tracker.config.tasks.stat().st_mode) == 0o640
assert b'\n' not in tracker.config.tasks.read_bytes().replace(b'\r\n',b'')
assert not any(name.startswith(('queuetie.provider','queuetie.plugins')) for name in sys.modules)
check_project(tracker, generated=True, strict_evidence=True)
print(json.dumps(dict(passed=True, six_directions=True, explicit_reconciliation=True,
                      retained_completion_evidence=True, retry_identity=True, no_providers=True,
                      api_origin=disposition_operations.__file__, interpreter=sys.executable)))
'''


def run_scenario(python, root, *, env=None):
    root = Path(root)
    root.mkdir(parents=True, exist_ok=False)
    driver = root / 'disposition_driver.py'
    driver.write_text(DRIVER, encoding='utf-8')
    # The whole workflow runs in one driver process; under load it can exceed 90 s
    # (a loaded 4-CPU VM, 07.01). This bounds a hang; it is not a duration target.
    result = subprocess.run([str(python), '-B', str(driver)], cwd=root,
                            env=dict(os.environ if env is None else env), text=True,
                            encoding='utf-8', capture_output=True, timeout=600)
    assert result.returncode == 0, result.stdout + result.stderr
    assert not result.stderr, result.stderr
    report = json.loads(result.stdout)
    assert report['passed'] and report['six_directions'] and report['retained_completion_evidence'], report
    return report

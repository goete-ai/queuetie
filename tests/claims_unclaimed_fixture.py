"""Stable public next/plan inputs shared with the frozen pre-claims baseline."""
from queuetie.errors import TaskError
from queuetie.operations import initialize, add_task, change_state, done_task
from queuetie.tracker import Tracker


def capture(root):
    initialize(root, optional_groups=['90'])
    add_task(root,'01.01',title='First',priority=20)
    add_task(root,'01.02',title='Joint A',unit='pair')
    add_task(root,'01.03',title='Joint B',unit='pair')
    add_task(root,'02.01',title='Dependent',requires=['01.01'])
    add_task(root,'90.01',title='Optional',priority=0)
    add_task(root,'03.01',title='Review',disposition='unplanned')
    add_task(root,'04.01',title='Rejected',disposition='rejected',reason='Out of scope')
    add_task(root,'G01.1',title='Acceptance')
    result=[]
    def record(phase):
        for optional in (False,True):
            tracker=Tracker(root,include_optional=optional)
            try: next_result=tracker.next_task()
            except TaskError as error: next_result=dict(error=error.code,details=error.details)
            result.append(dict(phase=phase,include_optional=optional,next=next_result,plan=tracker.plan()))
    record('initial')
    change_state(root,'select',ident='01.01');record('selected')
    change_state(root,'select',clear=True)
    change_state(root,'defer',ident='01.01',reason='Wait explicitly');record('deferred')
    change_state(root,'undefer',ident='01.01')
    done_task(root,'01.01',message='Actual implementation passed');record('first-completed')
    change_state(root,'select',ident='01.02');record('joint-selected')
    return result

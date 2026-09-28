"""Native evidence-backed 25.04 fixtures; never fabricate completion cycles."""
from copy import deepcopy
from pathlib import Path

from disposition_storage_support import PAIR, PATHS, managed, forbid_providers
from queuetie.disposition_operations import transition_tasks
from queuetie.operations import initialize, add_task, change_state, done_task
from queuetie.sequence_ops import change_sequence
from queuetie.sequence_transfers import propose_transfer
from queuetie.storage import atomic_write
from queuetie.tracker import Tracker
from sequence_transfer_graph_support import world
from sequence_transfer_support import fresh


def rich(root, *, custom=False, views=True, crlf=True):
    """A closed gate, completed dependent, active selection and expired hold.

    09.01 is unrelated successful evidence; 09.02 is an unrelated live hold.
    03.01 is an unsequenced companion with a renewal history, not a move target.
    """
    root = Path(root)
    initialize(root, paths=PATHS if custom else None)
    dependencies = {'04.01': ['G01.1', 'G02.1'], '04.02': ['04.01']}
    for ident in ('01.01', 'G01.1', '02.01', 'G02.1', '03.01', '04.01', '04.02', '09.01', '09.02'):
        add_task(root, ident, title='Preserve café ' + ident,
                 description='First paragraph.  \n\nPreserve 雪 and whitespace.',
                 requires=dependencies.get(ident, []), aliases=['alias-' + ident],
                 model_override=deepcopy(PAIR))
    change_sequence(root, 'add', 'alpha', title='First acceptance', items=['01.01', 'G01.1'])
    change_sequence(root, 'add', 'beta', title='Second acceptance', items=['02.01', 'G02.1'])
    change_sequence(root, 'add', 'empty', title='Preserve empty container', items=[])
    for ident in ('01.01', 'G01.1', '02.01', 'G02.1', '04.01', '09.01'):
        done_task(root, ident, message='Retained real successful cycle for ' + ident)
    change_state(root, 'defer', ident='03.01', reason='Earlier indefinite wait.', indefinite=True)
    change_state(root, 'defer', ident='03.01', reason='Expired renewed wait.', until='2001-01-01')
    change_state(root, 'defer', ident='09.02', reason='Independent wait retained.', indefinite=True)
    change_state(root, 'select', ident='04.02', reason='Explicit continuation after gate acceptance.')
    tracker = Tracker(root)
    if views:
        atomic_write(tracker.config.config_file, tracker.config.raw.decode() +
                     '\n[views]\npending="Full Pending.md"\ncompleted="Full Complete.md"\n')
    if crlf:
        atomic_write(tracker.config.tasks, tracker.catalogue_text.replace('\n', '\r\n'))
    for key in ('tasks', 'state', 'done'):
        tracker.config.path(key).chmod(0o640)
    change_state(root, 'sync')
    return Tracker(root)


def withdrawal(tracker, *, consent=True, key='compound:25.04', disposition='unplanned'):
    request = dict(fresh(tracker, ['01.01'], None, None, key=key),
                   reason='Reopen exactly the affected acceptance claims.',
                   planning=dict(targets=['01.01', '03.01'], disposition=disposition,
                                 reason='Withdraw unsupported delivery scope.'))
    if consent:
        request['actions'] = dict(acknowledge_gates=['G01.1'], reopen=['01.01', '04.01', 'G01.1'],
                                 clear_selection=['04.02'], cancel_deferrals=['03.01'])
    return request


def replay_world(root, data):
    """Replay design-fixture planning decisions using the standalone writer.

    Abstract journal/selection history strings are deliberately not imported as
    native evidence. Structural definitions and intent are retained, while real
    planning/hold records are authored through their supported operations.
    """
    definitions = deepcopy(data['tasks'])
    for task in definitions:
        task.pop('disposition', None)
    tracker = world(root, definitions, data['sequences'], optional_groups=data.get('optional_groups', []))
    for event in data.get('planning_events', []):
        tracker, _ = transition_tasks(root, event['targets'], event['to'], reason=event['reason'],
                                      amend_reason=event['kind'] == 'reason_amendment',
                                      request_id=event.get('request_id'))
    for ident, hold in data.get('deferrals', {}).items():
        tracker = change_state(root, 'defer', ident=ident, reason=hold['reason'], until=hold['until'])
    if data.get('current'):
        tracker = change_state(root, 'select', ident=data['current'], reason='Captured native selection.')
    return tracker

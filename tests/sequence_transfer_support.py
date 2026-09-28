"""Real tracker fixtures for the 25.02 ordinary membership engine."""
from copy import deepcopy
from pathlib import Path

from disposition_storage_support import PAIR, PATHS, managed, forbid_providers
from queuetie.operations import initialize, add_task, change_state
from queuetie.sequence_ops import change_sequence
from queuetie.storage import atomic_write
from queuetie.tracker import Tracker


def create(root, *, custom=False, crlf=False, views=False):
    root = Path(root)
    initialize(root, paths=PATHS if custom else None)
    add_task(root, '09.01', title='Independent café', description='Unrelated text.  \n\nKeep exactly.')
    add_task(root, '09.02', title='Independent second')
    for ident in ('01.01', '01.02', '01.03', '01.04', '02.01', '02.02'):
        add_task(root, ident, title='Preserve ' + ident,
                 description='Definition café 雪.  \n\nSecond paragraph.',
                 aliases=['alias-' + ident], model_override=deepcopy(PAIR), parent='09.01')
    change_sequence(root, 'add', 'alpha', title='Source café', description='Source prose.  \n\n雪',
                    items=['01.01', '01.02', '01.03'])
    change_sequence(root, 'add', 'beta', title='Destination', description='Destination prose.', items=['02.01'])
    change_sequence(root, 'add', 'empty', title='Empty retained container', description='Do not clean up.', items=[])
    tracker = Tracker(root)
    if crlf:
        atomic_write(tracker.config.tasks, tracker.catalogue_text.replace('\n', '\r\n'))
    if views:
        raw = tracker.config.raw.decode('utf-8')
        atomic_write(tracker.config.config_file, raw + '\n[views]\npending="Full Pending.md"\ncompleted="Full Complete.md"\n')
    for key in ('tasks', 'state', 'done'):
        tracker.config.path(key).chmod(0o640)
    change_state(root, 'sync')
    return Tracker(root)


def move(**overrides):
    request = dict(targets=['alias-01.02'], source={'01.02': dict(sequence='alpha', position=1)},
                   destination='beta', position=0, reason='Coordinate café\r\nKeep identity.', request_id='transfer:25.02')
    request.update(overrides)
    return request


def fresh(tracker, targets, destination, position, *, key=None):
    from queuetie.sequence_transfers import membership
    return dict(targets=list(targets), source={i: membership(tracker, i) for i in targets},
                destination=destination, position=position, request_id=key)

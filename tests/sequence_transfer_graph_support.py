"""25.03 real parsed graph fixtures and a native, evidence-backed closed delivery."""
from copy import deepcopy
from pathlib import Path

from queuetie.operations import initialize, add_task, change_state, done_task
from queuetie.sequence_ops import change_sequence
from queuetie.tracker import Tracker
from test_disposition_transitions import source_for


def task(ident, **fields):
    return dict(id=ident, title='Preserved ' + ident, **fields)


def world(root, tasks, sequences, *, current=None, optional_groups=()):
    """Import only definitions, not abstract history stubs or invented evidence."""
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    data = dict(tasks=deepcopy(tasks), sequences=deepcopy(sequences))
    (root / 'TASKS.md').write_text(source_for(data), encoding='utf-8')
    tracker = initialize(root, optional_groups=list(optional_groups))
    if current:
        tracker = change_state(root, 'select', ident=current, reason='Captured graph work')
    return tracker


def closed_delivery(root):
    """Actual completion cycles, gate closures and a selected downstream task."""
    initialize(root)
    for ident in ('01.01', 'G01.1', '02.01', 'G02.1', '04.01', '04.02', '09.01'):
        add_task(root, ident, title='Native ' + ident,
                 description='Acceptance café 雪. Preserve this captured definition.',
                 requires={'04.01': ['G02.1'], '04.02': ['04.01']}.get(ident, []))
    change_sequence(root, 'add', 'alpha', title='Source closure', items=['01.01', 'G01.1'])
    change_sequence(root, 'add', 'beta', title='Destination closure', items=['02.01', 'G02.1'])
    change_sequence(root, 'add', 'empty', title='Retained empty container', items=[])
    for ident in ('01.01', 'G01.1', '02.01', 'G02.1', '04.01'):
        done_task(root, ident, message='Actual original evidence for ' + ident)
    change_state(root, 'select', ident='04.02', reason='Continue after accepted delivery')
    return Tracker(root)

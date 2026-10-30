"""01.19: write settled and pending promote-and-place receipts with the b5fce74 writer.

Usage: PYTHONPATH=<b5fce74 src> make_b5_fixtures.py OUTPUT_DIR
"""
import json, shutil, sys
from copy import deepcopy
from pathlib import Path
from unittest import mock
import queuetie
from queuetie.milestone_ops import change_milestone
from queuetie.milestone_reorganization import reorganize_milestones
from queuetie.operations import add_task, initialize
from queuetie.storage import atomic_write

out = Path(sys.argv[1])
assert 'b5' in queuetie.__file__, queuetie.__file__

def world(root):
    initialize(root)
    for ident in ('01.01', '01.02', 'G42.1'):
        add_task(root, ident, title=ident)
    change_milestone(root, 'add', 'current', title='Current', items=['01.01', '01.02'], gate='G42.1',
                     convert_gate=True, ownership='required')
    add_task(root, '02.01', title='Idea', disposition='unplanned', reason='Not yet scheduled.')
    add_task(root, '02.02', title='Other idea', disposition='unplanned', reason='Unrelated decision.')

def promotion(root):
    raw = dict(targets=['02.01'], source={'02.01': None}, destination=None, position=None,
               reason='Schedule the reviewed idea in the current release.', request_id='planning:idea-promotion',
               planning=dict(targets=['02.01'], disposition='planned', reason='The user approved this scope.'),
               delivery=dict(milestones={'current': dict(items=['01.01', '01.02', '02.01'])}))
    _, preview = reorganize_milestones(root, deepcopy(raw), dry_run=True)
    raw['actions'] = preview['required_actions']
    return raw

shutil.rmtree(out, ignore_errors=True)
for name in ('settled', 'pending'):
    root = out / name; root.mkdir(parents=True); world(root); raw = promotion(root)
    if name == 'settled':
        reorganize_milestones(root, raw)
    else:
        count = 0
        def write(path, text):
            global count
            count += 1
            if count == 2:
                raise OSError('publication interrupted after the receipt')
            atomic_write(path, text)
        with mock.patch('queuetie.operations.atomic_write', side_effect=write):
            try: reorganize_milestones(root, raw)
            except OSError: pass
        assert json.loads((root / 'task-state.json').read_text())['pending_transfer'] is not None
    (root / 'request.json').write_text(json.dumps(raw, indent=1) + '\n')
    for lock in root.glob('.*.lock'): lock.unlink()
print(sorted(str(p.relative_to(out)) for p in out.rglob('*') if p.is_file()))

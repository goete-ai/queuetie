"""Test-only process setup/fault driver; the selected installation owns all writes."""
import json
from pathlib import Path
import sys
from unittest import mock


def main(argv):
    mode, directory = argv[:2]
    root = Path(directory)
    if mode == 'ordinary':
        from sequence_transfer_support import create
        from queuetie.operations import done_task
        from queuetie.notes import note_task
        tracker = create(root, crlf=True, views=True)
        note_task(root, '01.02', message='Preserve native progress before moving.', request_id='move-scenario-note')
        done_task(root, '09.01', message='Independent successful evidence must stay successful.')
    elif mode == 'rich':
        from sequence_transfer_composition_support import rich, withdrawal
        tracker = rich(root)
        (root.parent / (root.name + '-request.json')).write_text(json.dumps(withdrawal(tracker)), encoding='utf-8')
    elif mode == 'optional':
        from sequence_transfer_graph_support import world, task
        tracker = world(root, [task('01.01'), task('90.01')],
                        {'alpha': ['01.01'], 'beta': ['90.01']}, optional_groups=['90'])
    elif mode == 'fault':
        from queuetie.cli import main as cli
        from queuetie.storage import atomic_write
        writes = []
        def fault(path, text):
            atomic_write(path, text)
            writes.append(path)
            if len(writes) == 2:
                raise OSError('Test process stopped after durable membership replacement.')
        with mock.patch('queuetie.operations.atomic_write', side_effect=fault):
            return cli(['--root', str(root), 'move', *argv[2:], '--json'])
    else:
        raise AssertionError(mode)
    import queuetie.moves
    print(json.dumps({'move_origin': queuetie.moves.__file__, 'project': str(tracker.root)}))
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))

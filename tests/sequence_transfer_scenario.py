"""Executable ordinary-transfer workflow for source, launcher and installed Python.

This exercises an internal engine, not a not-yet-implemented move CLI. Existing
public inspections are used without adding or promising a new public command.
"""
from pathlib import Path
import json
import subprocess
import sys


def exercise(root):
    from copy import deepcopy
    import queuetie.sequence_transfer_operations as engine
    from queuetie.errors import TaskError
    from queuetie.notes import note_task
    from queuetie.operations import change_state, done_task
    from queuetie.tracker import Tracker
    from queuetie.validation import check_project
    from sequence_transfer_support import create, fresh, move, managed, forbid_providers
    root = Path(root)
    with forbid_providers():
        tracker = create(root, custom=True, views=True, crlf=True)
        note_task(root, '01.02', message='Earlier observation, not completion.', request_id='scenario-note')
        done_task(root, '09.01', message='Earlier real completed independent work.')
        change_state(root, 'select', ident='09.02', reason='Independent selected work')
        change_state(root, 'defer', ident='02.02', reason='Independent external hold', indefinite=True)
        tracker = Tracker(root)
        retained = deepcopy(tracker.state)
        done = tracker.config.done.read_bytes()
        bodies = {i: t.body for i, t in tracker.tasks.items()}
        descriptions = {n: s.description for n, s in tracker.sequences.items()}
        original = managed(root)
        request = move()
        _, preview = engine.transfer_tasks(root, request, dry_run=True)
        assert original == managed(root)
        request['expected_revision'] = preview['revision']
        changed, report = engine.transfer_tasks(root, request)
        assert changed.sequences['alpha'].items == ('01.01', '01.03')
        assert changed.sequences['beta'].items == ('01.02', '02.01')
        original = managed(root)
        _, retry = engine.transfer_tasks(root, request)
        assert retry['already_applied'] and retry['operation_id'] == report['operation_id']
        assert original == managed(root)
        try:
            engine.transfer_tasks(root, move(request_id=None))
        except TaskError as error:
            assert error.details['reason'] == 'stale_source'
        else:
            raise AssertionError('obsolete source position moved a different member')
        assert original == managed(root)
        changed, _ = engine.transfer_tasks(root, fresh(changed, ['01.03'], None, None, key='detach'))
        changed, _ = engine.transfer_tasks(root, fresh(changed, ['01.03'], 'empty', 0, key='attach'))
        changed, _ = engine.transfer_tasks(root, fresh(changed, ['02.01'], 'beta', 0, key='reorder'))
        changed, _ = engine.transfer_tasks(root, fresh(changed, ['01.04', '01.01'], 'empty', 1, key='batch'))
        assert changed.sequences['alpha'].items == ()
        assert changed.sequences['beta'].items == ('02.01', '01.02')
        assert changed.sequences['empty'].items == ('01.03', '01.04', '01.01')
        assert changed.config.done.read_bytes() == done
        assert bodies == {i: t.body for i, t in changed.tasks.items()}
        assert descriptions == {n: s.description for n, s in changed.sequences.items()}
        for name in ('current', 'selections', 'deferrals', 'notes', 'completions'):
            assert changed.state[name] == retained[name], name
        assert len(changed.state['sequence_transfers']) == 5
        assert changed.state['pending_transfer'] is None
        check_project(Tracker(root), generated=True, strict_evidence=True)
    return dict(passed=True, transfers=5, exact_retry=True, stale_refusal=True,
                history_preserved=True, provider_free=True, modes_and_views=True,
                engine_origin=str(Path(engine.__file__).resolve()), python=sys.executable)


def run_scenario(python, root, *, env=None):
    root = Path(root)
    root.parent.mkdir(parents=True, exist_ok=True)
    result = subprocess.run([str(python), '-B', str(Path(__file__).resolve()), '--worker', str(root)],
                            env=env, cwd=root.parent, text=True, capture_output=True, timeout=120)
    if result.returncode:
        raise AssertionError(result.stdout + result.stderr)
    return json.loads(result.stdout)


if __name__ == '__main__':
    assert len(sys.argv) == 3 and sys.argv[1] == '--worker'
    print(json.dumps(exercise(sys.argv[2]), sort_keys=True))

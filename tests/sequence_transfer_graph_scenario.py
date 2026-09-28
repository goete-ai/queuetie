"""25.03 graph acceptance through source, launcher and installed interpreters."""
import json
from pathlib import Path
import subprocess
import sys


def exercise(root):
    from copy import deepcopy
    import queuetie.sequence_transfer_impact as impact
    import queuetie.sequence_transfer_operations as engine
    from queuetie.errors import TaskError
    from queuetie.operations import edit_task
    from queuetie.tracker import Tracker
    from queuetie.validation import check_project
    from sequence_transfer_graph_support import closed_delivery, task, world
    from sequence_transfer_support import fresh, managed, forbid_providers

    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    with forbid_providers():
        closed = root / 'closed'
        tracker = closed_delivery(closed)
        historical = deepcopy(tracker.state['completions'])
        journal = tracker.config.done.read_bytes()
        original = managed(closed)
        request = dict(fresh(tracker, ['01.01'], 'beta', 1), reason='Requalify the changed delivery')
        _, preview = engine.transfer_tasks(closed, request, dry_run=True)
        exact = dict(acknowledge_gates=['G01.1', 'G02.1'], reopen=['04.01', 'G01.1', 'G02.1'],
                     clear_selection=['04.02'], cancel_deferrals=[])
        assert preview['required_actions'] == exact
        assert preview['current_selection']['after'] is None
        assert managed(closed) == original
        request['actions'] = exact
        _, consented = engine.transfer_tasks(closed, request, dry_run=True)
        assert consented['decisions_valid'] and consented['can_apply']
        assert managed(closed) == original
        request['expected_revision'] = consented['revision']
        edit_task(closed, 'G02.1', changes={'description': 'A changed acceptance contract after review'})
        edited = managed(closed)
        try:
            engine.transfer_tasks(closed, request)
        except TaskError as error:
            assert error.details['reason'] == 'stale_revision'
        else:
            raise AssertionError('changed gate acceptance was not bound to review')
        assert managed(closed) == edited
        tracker = Tracker(closed)
        assert tracker.state['completions'] == historical
        assert tracker.config.done.read_bytes() == journal
        assert tracker.state['current']['task'] == '04.02'
        request.pop('expected_revision')
        tracker, applied = engine.transfer_tasks(closed, request)
        assert applied['required_actions'] == exact
        assert tracker.state['current'] is None
        assert tracker.state['completions'] == historical
        assert tracker.config.done.read_bytes() == journal
        assert tracker.state['lifecycle'][-1]['tasks'] == exact['reopen']
        assert not set(exact['reopen']).intersection(tracker.done)
        check_project(tracker, generated=True, strict_evidence=True)

        diamond = root / 'diamond'
        tracker = world(diamond, [task('01.01'), task('02.01', requires=['01.01']),
                                 task('03.01', after=['01.01']), task('04.01', requires=['02.01', '03.01'])],
                        {'alpha': ['01.01', '02.01'], 'beta': ['03.01', '04.01']})
        request = fresh(tracker, ['02.01'], 'beta', 1, key='graph-scenario')
        _, preview = engine.transfer_tasks(diamond, request, dry_run=True)
        assert preview['can_apply']
        request['expected_revision'] = preview['revision']
        changed, report = engine.transfer_tasks(diamond, request)
        assert changed.sequences['alpha'].items == ('01.01',)
        assert changed.sequences['beta'].items == ('03.01', '02.01', '04.01')
        assert changed.edges['02.01'] == {'01.01': ['requires'], '03.01': ['sequence beta']}
        assert changed.edges['04.01'] == {'02.01': ['requires', 'sequence beta'], '03.01': ['requires']}
        assert report['dependency_changes'] == preview['dependency_changes']
        original = managed(diamond)
        _, repeated = engine.transfer_tasks(diamond, request)
        assert repeated['already_applied'] and repeated['operation_id'] == report['operation_id']
        assert original == managed(diamond)
        try:
            engine.transfer_tasks(diamond, fresh(changed, ['02.01'], 'beta', 2))
        except TaskError as error:
            assert error.details['reason'] == 'dependency_cycle'
            assert error.details['cycle']
        else:
            raise AssertionError('opposing final dependency graph accepted')
        assert original == managed(diamond)
        check_project(Tracker(diamond), generated=True, strict_evidence=True)
    return dict(passed=True, graph_cases=6, closed_gate_and_selection_impact=True,
                exact_decisions_with_atomic_lifecycle_publication=True, changed_gate_revision_refused=True,
                successful_diamond_transfer=True, typed_cycle_refused=True,
                history_preserved=True, provider_free=True,
                graph_origin=str(Path(impact.__file__).resolve()),
                engine_origin=str(Path(engine.__file__).resolve()), python=sys.executable)


def run_scenario(python, root, *, env=None):
    root = Path(root)
    root.parent.mkdir(parents=True, exist_ok=True)
    process = subprocess.run([str(python), '-B', str(Path(__file__).resolve()), '--worker', str(root)],
                             env=env, cwd=root.parent, text=True, capture_output=True, timeout=120)
    if process.returncode:
        raise AssertionError(process.stdout + process.stderr)
    return json.loads(process.stdout)


if __name__ == '__main__':
    assert len(sys.argv) == 3 and sys.argv[1] == '--worker'
    print(json.dumps(exercise(sys.argv[2]), sort_keys=True))

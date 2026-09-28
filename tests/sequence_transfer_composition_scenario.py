"""Run the native composed workflow through a separately chosen interpreter."""
import json
from pathlib import Path
import subprocess
import sys


def exercise(root):
    from copy import deepcopy
    from unittest import mock
    import queuetie.sequence_transfer_composition as composition
    from queuetie.errors import TaskError
    from queuetie.operations import edit_task
    from queuetie.sequence_transfer_operations import transfer_tasks
    from queuetie.sequence_transfer_presentation import human_transfer
    from queuetie.tracker import Tracker
    from queuetie.validation import check_project
    from sequence_transfer_composition_support import rich, withdrawal
    from sequence_transfer_support import fresh, managed, forbid_providers
    from test_sequence_transfer_composition_publication import interrupt

    root = Path(root); root.mkdir(parents=True, exist_ok=True)
    with forbid_providers():
        closed = root / 'closed'
        tracker = rich(closed, custom=True)
        journal, history = tracker.config.done.read_bytes(), deepcopy(tracker.state)
        request = withdrawal(tracker, consent=False)
        before = managed(closed)
        with mock.patch('uuid.uuid4', side_effect=AssertionError('no preview identity allocation')):
            _, incomplete = transfer_tasks(closed, request, dry_run=True)
        assert not incomplete['can_apply'] and incomplete['catalogue_diff']
        assert 'Explicit request:' in human_transfer(incomplete)
        assert managed(closed) == before
        request = withdrawal(tracker)
        _, preview = transfer_tasks(closed, request, dry_run=True)
        assert preview['can_apply'] and preview['required_actions'] == request['actions']
        edit_task(closed, '03.01', changes={'description': 'Changed unsequenced companion definition.'})
        edited = managed(closed)
        try:
            transfer_tasks(closed, dict(request, expected_revision=preview['revision']))
        except TaskError as error:
            assert error.details['reason'] == 'stale_revision'
        else:
            raise AssertionError('review failed to bind a planning-only companion')
        assert managed(closed) == edited
        tracker, report = transfer_tasks(closed, request)
        assert tracker.state['current'] is None
        assert tracker.sequences['alpha'].items == ('G01.1',)
        assert tracker.state['planning_events'][-1] == report['event']['composition']['planning_event']
        assert tracker.state['lifecycle'][-1] == report['event']['composition']['correction_event']
        assert tracker.state['lifecycle'][-1]['reason'] == request['reason']
        assert tracker.state['planning_events'][-1]['reason'] == request['planning']['reason']
        assert tracker.state['completions'] == history['completions']
        assert tracker.state['selections'] == history['selections']
        assert tracker.state['deferral_events'][:-1] == history['deferral_events']
        assert tracker.config.done.read_bytes() == journal
        settled = managed(closed)
        _, repeated = transfer_tasks(closed, request)
        assert repeated['already_applied'] and repeated['operation_id'] == report['operation_id']
        assert managed(closed) == settled
        reentry = fresh(tracker, ['01.01', '03.01'], 'empty', 0, key='fresh-commitment')
        reentry.update(planning=dict(targets=['01.01', '03.01'], disposition='planned', reason='Fresh commitment.'),
                       actions=dict(acknowledge_gates=['G01.1']))
        tracker, _ = transfer_tasks(closed, reentry)
        assert tracker.sequences['empty'].items == ('01.01', '03.01')
        assert tracker.sequences['alpha'].items == ('G01.1',)
        assert tracker.state['current'] is None and '03.01' not in tracker.state['deferrals']
        assert tracker.config.done.read_bytes() == journal
        check_project(tracker, generated=True, strict_evidence=True)

        recovery = root / 'recovery'
        tracker = rich(recovery)
        request = withdrawal(tracker, disposition='rejected')
        journal = tracker.config.done.read_bytes()
        interrupt(recovery, request, 2, after=True)
        saved = managed(recovery)
        try:
            Tracker(recovery)
        except TaskError as error:
            assert error.code == 'recovery_pending'
        else:
            raise AssertionError('reader saw a partial compound generation')
        assert managed(recovery) == saved
        tracker, restored = transfer_tasks(recovery, request)
        assert restored['recovered']
        assert tracker.tasks['01.01'].disposition == 'rejected'
        assert tracker.tasks['03.01'].disposition == 'rejected'
        assert tracker.config.done.read_bytes() == journal
        assert len(tracker.state['sequence_transfers']) == len(tracker.state['planning_events']) == 1
        check_project(tracker, generated=True, strict_evidence=True)
    return dict(passed=True, provider_free=True, phases=8,
                incomplete_preview=True, bound_companion_review=True, exact_actions=True,
                native_children=True, preserved_evidence=True, exact_retry=True,
                fresh_reentry=True, interrupted_recovery=True,
                composition_origin=str(Path(composition.__file__).resolve()), python=sys.executable)


def run_scenario(python, root, *, env=None):
    root = Path(root); root.parent.mkdir(parents=True, exist_ok=True)
    process = subprocess.run([str(python), '-B', str(Path(__file__).resolve()), '--worker', str(root)],
                             env=env, cwd=root.parent, text=True, capture_output=True, timeout=120)
    if process.returncode:
        raise AssertionError(process.stdout + process.stderr)
    return json.loads(process.stdout)


if __name__ == '__main__':
    assert len(sys.argv) == 3 and sys.argv[1] == '--worker'
    print(json.dumps(exercise(sys.argv[2]), sort_keys=True))

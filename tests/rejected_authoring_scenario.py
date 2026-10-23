"""27.01 connected rejection workflow executed by the selected installation.

All mutations use actual public CLI subprocesses. Inspection runs in that same
installation and verifies provider guards, retained provenance and absent delivery
membership. The optional guard mode covers every CLI subprocess, not just reads.
"""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import shlex
import subprocess
import sys

from unplanned_review_scenario import snapshot

PATHS = dict(tasks='planning/All Tasks.md', todo='views/Open.md', done='history/Done.md',
             state='.queuetie/State.json', policy='.queuetie/Policy.json')
REJECTED = ['01.01', '01.002', '01.003', '02.001', '03.01', '03.02']


def inspect(root):
    from disposition_storage_support import forbid_providers
    with forbid_providers():
        try: __import__('queuetie.provider_worker')
        except AssertionError: pass
        else: raise AssertionError('provider guard positive control failed')
        from queuetie import commitments, planning_reason, unplanned_creation
        from queuetie.tracker import Tracker
        from queuetie.validation import check_project
        tracker = Tracker(root)
        before = snapshot(root)
        assert check_project(tracker, generated=True, strict_evidence=True)['warnings'] == []
        forecast = [i for unit in tracker.plan()['forecast'] for i in unit['tasks']]
        for ident in REJECTED:
            row = tracker.status(ident)
            assert row['disposition'] == 'rejected' and not row['complete'] and not row['selectable'], row
            assert row['delivery_membership'] == {'group_gates': [], 'sequence': None}
            assert ident not in forecast and ident not in tracker.state['deferrals']
            history = tracker.status(ident, history=True)
            assert history['planning_history']
            assert not any(e['completion_evidence'] for e in history['planning_history'])
        assert not tracker.review()['items']
        assert not tracker.tasks['G01.1'].done
        assert tracker.sequences['declined-delivery'].items == ()
        assert tracker.state['current'] is None
        assert tracker.status('01.01')['planning_decision']['cycle_context']['completion_count'] == 1
        assert len(tracker.state['completions']['01.01']) == 1
        assert len(tracker.state['completions']['G01.1']) == 1
        assert set(tracker.state['completions']) == {'01.01', 'G01.1'}
        assert tracker.resolve_id('reviewed') == '01.002'
        assert tracker.tasks['01.002'].model_override == {'provider': 'unavailable-provider', 'spec': ' Raw ${MODEL} café '}
        assert tracker.tasks['01.003'].metadata['parent'] == '01.01'
        assert tracker.tasks['03.02'].metadata['requires'] == ['03.01']
        assert tracker.edges['03.02'] == {}
        assert len(tracker.state['planning_events']) == 7
        assert snapshot(root) == before
        return dict(operation_origin=str(Path(commitments.__file__).resolve()),
                    reason_origin=str(Path(planning_reason.__file__).resolve()),
                    creation_origin=str(Path(unplanned_creation.__file__).resolve()),
                    provider_guard_control=True, decisions=tracker.state['planning_events'],
                    journal=tracker.file_bytes('done').hex(), rejected=REJECTED)


def run_scenario(command, python, root, *, env, fixtures=None, guarded=False, first_timeout=120):
    """`first_timeout` bounds the command's first run, which may be the first
    execution of a new launcher or installed entry point (44.07)."""
    root = Path(root); root.mkdir(parents=True)
    project = root / 'rejection project café'; project.mkdir()
    fixtures = Path(fixtures or Path(__file__).parent)
    driver = fixtures / Path(__file__).name
    actual = list(map(str, command)) if not guarded else [str(python), '-B', str(driver), 'guarded-cli']
    records = []
    first = [first_timeout]

    def cli(*words, expected=0, pure=False, environment=None):
        argv = [*actual, '--root', str(project), *map(str, words), '--json']
        before = snapshot(project) if pure else None
        result = subprocess.run(argv, cwd=root, env=environment or env, text=True, encoding='utf-8',
                                capture_output=True, timeout=first.pop() if first else 120)
        record = dict(argv=argv, exit_code=result.returncode, expected=expected, readonly=pure,
                      stdout_sha256=hashlib.sha256(result.stdout.encode()).hexdigest(),
                      stderr_sha256=hashlib.sha256(result.stderr.encode()).hexdigest())
        records.append(record)
        with (root / 'process-trace.jsonl').open('a', encoding='utf-8') as trace:
            trace.write(json.dumps({**record, 'stdout': result.stdout, 'stderr': result.stderr}, ensure_ascii=True) + '\n')
        assert result.returncode == expected, (record, result.stdout, result.stderr)
        assert not (result.stderr if expected == 0 else result.stdout), (record, result.stdout, result.stderr)
        if pure: assert snapshot(project) == before, ('read/refusal changed project', record)
        envelope = json.loads(result.stdout if expected == 0 else result.stderr)
        assert envelope['ok'] is (expected == 0)
        return envelope['data'] if expected == 0 else envelope['error']

    flags = [arg for name, path in PATHS.items() for arg in ('--' + name + '-file', path)]
    cli('init', *flags)
    with (project / 'queuetie.toml').open('a', encoding='utf-8') as stream:
        stream.write('\n[views]\nreview="views/Review.md"\npending="views/Pending.md"\n')
    cli('add', '01.01', '--title', 'Actual earlier implementation', '--aliases', 'accepted')
    cli('done', 'accepted', '-m', 'Actual earlier implementation passed.')
    cli('add', 'G01.1', '--title', 'Accepted earlier scope')
    cli('done', 'G01.1', '-m', 'Actual earlier gate acceptance passed.')
    journal = (project / PATHS['done']).read_bytes()
    cli('add', '01.002', '--title', 'Review café', '--aliases', 'reviewed', '--labels', 'research',
        '--description', 'Preserved investigation.  \n\nNo promise.', '--disposition', 'unplanned',
        '--reason', 'Capture for review', '--model-provider', 'unavailable-provider',
        '--model-spec', ' Raw ${MODEL} café ', '--model-validation', 'skip')
    rationale = root / 'reason file with spaces.txt'
    rationale.write_bytes('  Declined from capture café\r\nRetain exact rationale.  '.encode('utf-8'))
    cli('add', '01.003', '--title', 'Never committed', '--parent', 'accepted', '--aliases', 'declined',
        '--description', 'Preserve the proposal.', '--disposition', 'rejected', '--reason-file', rationale)
    cli('add', '01.004', '--title', 'Missing reason must not create', '--disposition', 'rejected', expected=2, pure=True)
    assert cli('status', 'G01.1', pure=True)['complete']
    assert cli('status', '--review', pure=True)['matched'] == 1
    cli('disposition', 'reviewed', '--to', 'rejected', expected=2, pure=True)
    case = root / 'editor case.json'
    case.write_text(json.dumps({'text': 'Editor rejection café\r\nNo delivery.'}), encoding='utf-8')
    editor_env = dict(env, VISUAL='', EDITOR=shlex.join([str(python), str(fixtures / 'fake_editor.py'), str(case)]))
    cli('disposition', 'reviewed', '--to', 'rejected', '--reason-editor', '--request-id', 'review.decision', environment=editor_env)
    assert cli('status', '--review', pure=True)['matched'] == 0
    cli('disposition', 'reviewed', '--to', 'rejected', '--reason', 'Editor rejection café\r\nNo delivery.',
        '--request-id', 'review.decision', pure=True)
    cli('note', 'reviewed', '-m', 'A new observation is not a replacement reason.')
    cli('disposition', 'reviewed', '--to', 'rejected', '--reason', 'New rationale', expected=2, pure=True)
    cli('disposition', 'reviewed', '--to', 'rejected', '--reason', 'New rationale', '--amend-reason')
    history = cli('status', 'reviewed', '--history', pure=True)['planning_history']
    assert [e['reason'] for e in history] == ['Capture for review', 'Editor rejection café\r\nNo delivery.', 'New rationale']
    args = ['disposition', 'accepted', '--to', 'rejected', '--reason', 'Decline further implementation']
    preview = cli(*args, '--dry-run', pure=True)
    assert set(preview['missing_actions']['reopen']) == {'01.01', 'G01.1'}
    assert preview['missing_actions']['acknowledge_gates'] == ['G01.1']
    cli(*args, '--reopen', '01.01', expected=2, pure=True)
    args += ['--reopen', '01.01', 'G01.1', '--acknowledge-gate', 'G01.1', '--request-id', 'closed.decision']
    preview = cli(*args, '--dry-run', pure=True)
    assert preview['can_apply']
    cli(*args, '--expected-revision', preview['revision'])
    cli(*args, pure=True)
    cli('add', '02.001', '--title', 'Rejected through reason editor', '--disposition', 'rejected',
        '--reason-editor', environment=editor_env)
    cli('add', '03.01', '--title', 'Selected candidate')
    cli('add', '03.02', '--title', 'Dependent candidate', '--requires', '03.01')
    cli('add', '--sequence', 'declined-delivery', '--title', 'Delivery', '--items', '03.01', '03.02')
    cli('select', '03.01', '--reason', 'Explicitly inspect this delivery before the open gate')
    cli('defer', '03.02', '--indefinite', '--reason', 'Explicit hold')
    cli('disposition', '03.01', '--to', 'rejected', '--reason', 'Partial rejection', expected=2, pure=True)
    args = ['disposition', '03.01', '--also', '03.02', '--to', 'rejected', '--reason', 'Reject both commitments',
            '--clear-selection', '03.01', '--cancel-deferral', '03.02', '--detach-from-sequence', '03.01', '03.02',
            '--request-id', 'batch.decision']
    preview = cli(*args, '--dry-run', pure=True)
    assert preview['can_apply']
    cli(*args, '--expected-revision', preview['revision'])
    cli(*args, pure=True)
    for ident in ('declined', 'reviewed', '03.01'):
        cli('done', ident, '-m', 'This must never become success', expected=2, pure=True)
        cli('select', ident, expected=2, pure=True)
    cli('disposition', 'declined', '--to', 'planned', '--group-only', '--reason', 'Not this task', expected=2, pure=True)
    cli('status', '--disposition', 'rejected', pure=True)
    cli('plan', pure=True)
    cli('check', '--generated', '--strict-evidence', pure=True)
    inspected = subprocess.run([str(python), '-B', str(driver), 'inspect', str(project)], cwd=root,
                              env=env, text=True, encoding='utf-8', capture_output=True, timeout=120)
    assert inspected.returncode == 0 and not inspected.stderr, (inspected.stdout, inspected.stderr)
    result = json.loads(inspected.stdout)
    assert bytes.fromhex(result['journal']) == journal
    return dict(passed=True, commands=records, operation_origin=result['operation_origin'],
                reason_origin=result['reason_origin'], creation_origin=result['creation_origin'],
                provider_guard_control=True, guarded_commands=guarded, history_preserved=True,
                explicit_rejection=True, rejected=result['rejected'], decision_count=len(result['decisions']))


if __name__ == '__main__':
    if sys.argv[1] == 'guarded-cli':
        from disposition_storage_support import forbid_providers
        with forbid_providers():
            try: __import__('queuetie.provider_worker')
            except AssertionError: pass
            else: raise AssertionError('provider guard positive control failed')
            from queuetie.cli import main
            raise SystemExit(main(sys.argv[2:]))
    print(json.dumps(inspect(Path(sys.argv[2])), ensure_ascii=True))

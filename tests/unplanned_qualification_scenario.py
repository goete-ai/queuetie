"""26.05 connected public CLI qualification, shared by every installation.

Fixture setup, mutations, refusals, previews and retries use real CLI entry points.
The selected interpreter supplies guarded inspection, deterministic-clock reads,
and one abrupt SIGKILL at an actual durable write (not an emulated success).
Every process's exact argv, stdout, stderr and exit status is retained.
"""
from __future__ import annotations
from copy import deepcopy
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys

from unplanned_review_scenario import snapshot, readonly

IDEAS = ('01.02', '05.01', '05.02', '90.01')
PAIR = {'provider': 'not-installed', 'spec': '  raw café ${MODEL}\n request 雪  '}


def provider_controls():
    """Called *inside* forbid_providers; controls must actually trip the guard."""
    import importlib.metadata
    probes = (lambda: __import__('queuetie.provider_worker'),
              lambda: importlib.metadata.entry_points())
    for probe in probes:
        try:
            probe()
        except AssertionError:
            pass
        else:
            raise AssertionError('provider guard positive control did not fire')


def inspect(root):
    from disposition_storage_support import forbid_providers
    with forbid_providers():
        provider_controls()
        from queuetie import commitments
        from queuetie.tracker import Tracker
        from queuetie.validation import check_project
        tracker = Tracker(root)
        before = snapshot(root)
        result = dict(operation_origin=str(Path(commitments.__file__).resolve()),
                      provider_guard_control=True, state=tracker.state,
                      status={i: tracker.status(i) for i in tracker.tasks},
                      sequences={n: list(s.items) for n, s in tracker.sequences.items()},
                      review=tracker.review(), done=sorted(tracker.done),
                      check=check_project(tracker, generated=True, strict_evidence=True),
                      journal=tracker.file_bytes('done').hex())
        assert snapshot(root) == before, 'guarded inspection wrote project files'
        return result


def worker_main(argv):
    mode, *args = argv
    if mode == 'inspect':
        print(json.dumps(inspect(Path(args[0])), ensure_ascii=True))
        return 0
    from contextlib import ExitStack
    from datetime import date
    from unittest import mock
    from disposition_storage_support import forbid_providers
    with forbid_providers(), ExitStack() as stack:
        provider_controls()
        from queuetie.cli import main
        if mode == 'clock-cli':
            today, *args = args
            stack.enter_context(mock.patch('queuetie.clock.today_utc', return_value=date.fromisoformat(today)))
        elif mode == 'kill-cli':
            stage, *args = args
            stage, writes = int(stage), 0
            from queuetie.storage import atomic_write
            def replace(path, text):
                nonlocal writes
                atomic_write(path, text)
                writes += 1
                if writes == stage:
                    # No raised exception can run a cleanup handler or report success.
                    os.kill(os.getpid(), signal.SIGKILL)
            stack.enter_context(mock.patch('queuetie.operations.atomic_write', side_effect=replace))
        elif mode != 'guard-cli':
            raise ValueError('unknown worker mode: ' + mode)
        return main(args)


def run_scenario(command, python, root, *, env, fixtures=None, guarded=False):
    root = Path(root)
    root.mkdir(parents=True, exist_ok=False)
    project = root / 'intake review café'
    project.mkdir()
    (project / 'queuetie.toml').write_text(
        'schema=1\n[views]\nreview="reading/REVIEW.md"\npending="reading/PENDING.md"\n', encoding='utf-8')
    driver = Path(fixtures or Path(__file__).parent) / Path(__file__).name
    command = list(map(str, command))
    normal_command = command
    if guarded:
        command = [str(python), '-B', str(driver), 'guard-cli']
    records, phases, refusals, projections = [], [], [], []

    def process(argv, *, expected=0, stdin=None):
        argv = list(map(str, argv))
        with (root / 'process-trace.jsonl').open('a', encoding='utf-8') as trace:
            trace.write(json.dumps(dict(started=argv), ensure_ascii=True) + '\n')
        result = subprocess.run(argv, cwd=root, env=env, input=stdin, text=True,
                                encoding='utf-8', capture_output=True, timeout=120)
        records.append(dict(argv=argv, exit_code=result.returncode, expected=expected,
                            stdout=result.stdout, stderr=result.stderr))
        with (root / 'process-trace.jsonl').open('a', encoding='utf-8') as trace:
            trace.write(json.dumps(records[-1], ensure_ascii=True) + '\n')
        assert result.returncode == expected, records[-1]
        return result

    def cli(*words, expected=0, pure=False, target=None, human=False, selected=None):
        target = Path(target or project)
        before = snapshot(target) if pure else None
        result = process([*(selected or command), '--root', target, *map(str, words),
                          *([] if human else ['--json'])], expected=expected)
        if pure:
            assert snapshot(target) == before, ('read/refusal wrote inputs', records[-1])
        assert not (result.stderr if expected == 0 else result.stdout), records[-1]
        if human:
            return result.stdout if expected == 0 else result.stderr
        value = json.loads(result.stdout if expected == 0 else result.stderr)
        assert {k: value[k] for k in ('schema_version', 'command', 'exit_code', 'ok')} == dict(
            schema_version=1, command=words[0], exit_code=expected, ok=expected == 0), value
        return value['data' if expected == 0 else 'error']

    def refused(name, *words):
        error = cli(*words, expected=2, pure=True)
        refusals.append(dict(name=name, code=error['code'], details=error.get('details')))
        return error

    def view(target=None):
        result = process([python, '-B', driver, 'inspect', target or project])
        assert not result.stderr, records[-1]
        return json.loads(result.stdout)

    def phase(name, expected_review, *, pristine_gate=True):
        current = view()
        assert current['review']['review_count'] == expected_review, (name, current['review'])
        assert current['journal'] == original['journal'], (name, 'completion journal was rewritten')
        assert current['state']['completions'] == original['state']['completions']
        assert current['done'] == ['01.01', 'G01.1'], (name, current['done'])
        assert current['status']['G01.1']['complete'] and pristine_gate
        assert current['sequences']['closed'] == ['01.01', 'G01.1']
        for ident, status in current['status'].items():
            if status['disposition'] == 'unplanned':
                assert status['delivery_membership'] == dict(group_gates=[], sequence=None), (name, status)
                assert not status['selectable'] and not status['complete'], (name, status)
        assert current['check']['warnings'] == []
        phases.append(dict(name=name, review_count=expected_review, done=current['done'],
                           sequences=current['sequences'], provider_guard_control=True))
        return current

    cli('init', '--optional-group', '90')
    cli('add', '01.01', '--title', 'Already implemented')
    cli('add', 'G01.1', '--title', 'Already accepted')
    cli('add', '--sequence', 'closed', '--title', 'Closed delivery', '--items', '01.01', 'G01.1')
    cli('done', '01.01', '-m', 'Retained actual success, preceding this intake.')
    cli('done', 'G01.1', '-m', 'Retained acceptance of the prior delivery only.')
    original = view()
    reference = root / 'all planned reference'
    shutil.copytree(project, reference)
    for verb in ('next', 'plan'):
        assert cli(verb, '--id', human=True, pure=True) == 'no_task\n'
    assert cli('status', pure=True)['review_count'] == 0

    # Capture below an already closed numeric gate, organization, and optional scope.
    cli('add', '05.01', '--title', 'Research parent café', '--disposition', 'unplanned',
        '--labels', 'research', '--aliases', 'parent', '--reason', 'Retain an option, not a promise')
    cli('add', '05.02', '--title', 'Research child', '--disposition', 'unplanned',
        '--parent', 'parent', '--labels', 'research', '--aliases', 'child',
        '--description', 'An uncommitted alternative.')
    cli('add', '01.02', '--title', 'Idea café 雪', '--disposition', 'unplanned', '--aliases', 'idea',
        '--labels', 'research', '--description', 'Exact raw proposal.  \n\nRetain for review.',
        '--model-provider', PAIR['provider'], '--model-spec', PAIR['spec'], '--model-validation', 'skip')
    cli('add', '90.01', '--title', 'Optional unplanned choice', '--disposition', 'unplanned')
    cli('note', 'idea', '-m', 'Reviewed without implementation or authorization.', '--request-id', 'intake:note')
    captured = phase('captured-without-commitment', 4)
    historical = root / 'historical review snapshot'
    shutil.copytree(project, historical)
    summary = cli('status', pure=True)
    assert summary['queue_status'] == 'no-planned-work' and summary['review_count'] == 4
    assert summary['done'] == 2
    overview = cli('status', pure=True, human=True)
    assert 'Unplanned review (4):' in overview and 'No authorized planned implementation work' in overview, overview
    for verb in ('next', 'plan'):
        for flags in ((), ('--include-optional',)):
            assert cli(verb, '--id', *flags, pure=True, human=True) == 'no_task\n'
    filtered = cli('status', '--review', '--search', 'cafe\u0301', '--label', 'research',
                   '--model-provider', 'not-installed', pure=True)
    assert filtered['review_count'] == 4 and filtered['matched'] == filtered['displayed'] == 1
    assert filtered['items'][0]['metadata']['model_override'] == PAIR
    children = cli('status', '--review', '--parent', 'parent', pure=True)
    assert [row['task'] for row in children['items']] == ['05.02']
    page = cli('status', '--review', '--sort', 'id', '--limit', '2', pure=True)
    assert page['matched'] == 4 and page['displayed'] == 2 and page['next_offset'] == 2
    assert cli('status', '--review', '--id', '--sort', 'id', '--limit', '2', '--offset', '2',
               pure=True, human=True) == '05.02\n90.01\n'
    assert cli('status', '--review', '--id', '--offset', '999', pure=True, human=True) == ''
    for ident in ('idea', '90.01'):
        for verb, rest in (('select', []), ('defer', ['--indefinite']), ('done', ['-m', 'Not execution'])):
            refused('off-plan-' + verb + '-' + ident, verb, ident, *rest, '--include-optional')
    refused('capture-cannot-place-in-delivery', 'add', '07.01', '--title', 'Contradictory',
            '--disposition', 'unplanned', '--in-sequence', 'closed')
    refused('closed-gate-requires-explicit-reopen', 'disposition', 'idea', '--to', 'planned',
            '--group-only', '--reason', 'Cannot silently reopen acceptance')
    assert view()['state'] == captured['state'], 'refusal silently mutated capture history'
    assert '- [ ]' not in (project / 'reading/REVIEW.md').read_text()
    with readonly(project):
        cli('status', '--review', pure=True)
        cli('status', 'idea', '--history', pure=True)
        cli('check', '--generated', '--strict-evidence', pure=True)

    # Run identical delivery-only commands in a wholly planned control and mixed inventory.
    def delivery_setup(target):
        for ident in ('02.01', '02.02', 'G02.1', '03.01'):
            cli('add', ident, '--title', 'Planned ' + ident, target=target)
        cli('add', '--sequence', 'active', '--title', 'Active delivery',
            '--items', '02.01', '02.02', 'G02.1', target=target)
        cli('add', '--sequence', 'fresh', '--title', 'Fresh placement', '--items', '03.01', target=target)
    for target in (reference, project):
        delivery_setup(target)

    def differential(name, *, clock=None, next_exit=0):
        selected = [str(python), '-B', str(driver), 'clock-cli', clock] if clock else None
        rows = []
        for target in (reference, project):
            ids = {verb: cli(verb, '--id', target=target, pure=True, human=True, selected=selected,
                             expected=next_exit if verb == 'next' else 0)
                   for verb in ('next', 'plan')}
            plan = cli('plan', '--include-optional', target=target, pure=True, selected=selected)
            rows.append(dict(ids=ids, forecast=plan['forecast']))
        assert rows[0] == rows[1], (name, rows)
        projections.append(dict(name=name, clock=clock, reference=rows[0], mixed=rows[1]))
    differential('normal-delivery')
    for target in (reference, project):
        cli('defer', '02.01', '--until', '2099-02-28', '--reason', 'Planned calendar wait', target=target)
    differential('planned-date-wait', next_exit=2)
    differential('expired-planned-wait-never-promotes-review', clock='2099-03-01')
    for target in (reference, project):
        status = cli('status', '02.01', target=target, pure=True)
        assert status['disposition'] == 'planned'
        cli('undefer', '02.01', target=target)
    cli('edit', 'child', '--priority', '0', '--requires', '05.01', '--description', 'Reviewed child scope.')
    cli('note', 'child', '-m', 'Priority and dependencies do not constitute planning.')
    differential('review-edit-does-not-promote')
    phase('mixed-inventory-and-differential-waits', 4)

    # Hostile prerequisite and closure refusals precede one explicit atomic commitment.
    refused('unplanned-prerequisite-not-promoted', 'disposition', 'child', '--to', 'planned',
            '--group-only', '--reason', 'This must not implicitly plan its prerequisite')
    plan_words = ['disposition', 'parent', '--also', 'child', '--to', 'planned',
                  '--in-sequence', 'active', '--before-item', '02.01', '--acknowledge-gate', 'G02.1',
                  '--reason', 'Explicit first delivery commitment', '--request-id', 'intake:plan']
    preview = cli(*plan_words, '--dry-run', pure=True)
    assert preview['can_apply'] and preview['changed'] and preview['event'] is None
    cli('edit', 'child', '--description', 'Changed affected scope after the preview.')
    stale = refused('affected-preview-is-stale', *plan_words, '--expected-revision', preview['revision'])
    assert stale['details']['reason'] == 'stale_revision'
    preview = cli(*plan_words, '--dry-run', pure=True)
    cli('note', '02.02', '-m', 'Unrelated concurrent observation survives acceptance.')
    planned = cli(*plan_words, '--expected-revision', preview['revision'])
    assert planned['changed'] and not planned['completion_evidence']
    retry = cli(*plan_words, '--expected-revision', preview['revision'], pure=True)
    assert retry['already_applied'] and retry['operation_id'] == planned['operation_id']
    committed = phase('explicit-atomic-commitment', 2)
    assert committed['sequences']['active'] == ['05.01', '05.02', '02.01', '02.02', 'G02.1']
    assert view(historical)['review']['review_count'] == 4
    assert cli('status', '--review', target=historical, pure=True)['matched'] == 4

    move_words = ['move', 'parent', 'child', '--source', 'parent=active:0', '--source', 'child=active:1',
                  '--to', 'fresh', '--position', '0', '--acknowledge-gates', 'G02.1',
                  '--reason', 'Explicit atomic sequence transfer', '--request-id', 'intake:move']
    move_preview = cli(*move_words, '--dry-run', pure=True)
    assert move_preview['can_apply']
    moved = cli(*move_words, '--expected-revision', move_preview['revision'])
    assert moved['changed'] and not moved['completion_evidence']
    assert cli(*move_words, pure=True)['already_applied']
    moved_state = phase('atomic-transfer-retains-planning', 2)
    assert moved_state['sequences']['fresh'] == ['05.01', '05.02', '03.01']
    cli('add', '04.01', '--title', 'Explicit dependent', '--requires', '05.02')
    cli('select', 'parent', '--reason', 'Active but not yet implemented')
    cli('defer', 'child', '--until', '2099-02-28', '--reason', 'A planned wait before withdrawal')
    withdraw = ['disposition', 'parent', '--also', 'child', '--to', 'unplanned',
                '--reason', 'Withdraw explicit delivery commitment', '--request-id', 'intake:withdraw']
    refused('partial-dependent-preview-is-invalid', *withdraw, '--dry-run')
    refused('withdrawal-requires-named-dependent-and-workflow-actions', *withdraw)
    withdrawal = ['disposition', 'parent', '--also', 'child', '04.01', '--to', 'unplanned',
                  '--detach-from-sequence', 'parent', 'child', '--clear-selection', 'parent',
                  '--cancel-deferral', 'child', '--reason', 'Withdraw complete dependent commitment',
                  '--request-id', 'intake:withdraw']
    reviewed = cli(*withdrawal, '--dry-run', pure=True)
    assert reviewed['can_apply']
    before_withdrawal = view()
    # Abruptly stop the selected installation after a real durable intent write.
    killed = process([python, '-B', driver, 'kill-cli', '1', '--root', project,
                      *withdrawal, '--expected-revision', reviewed['revision'], '--json'], expected=-signal.SIGKILL)
    assert killed.stdout == killed.stderr == '', 'killed CLI must not announce success'
    # Decode storage references so the pending event compares semantically.
    from queuetie.state_storage import decode_state
    native = decode_state((project / 'task-state.json').read_bytes(), 'task-state.json')
    pending = native['pending_planning']
    assert pending is not None and not pending['event']['completion_evidence']
    refused('partial-publication-is-not-readable-success', 'status', '--review')
    # Authored catalogue input, not a derived reading view that sync owns.
    review_file = project / 'TASKS.md'
    raw, stat = review_file.read_bytes(), review_file.stat()
    review_file.write_bytes(raw + b'\nIndependent edit must not be overwritten.\n')
    refused('changed-recovery-input-is-preserved', 'sync')
    review_file.write_bytes(raw)
    os.utime(review_file, ns=(stat.st_atime_ns, stat.st_mtime_ns))
    cli('sync')
    recovered = phase('interrupted-withdrawal-recovered-once', 5)
    assert recovered['state']['pending_planning'] is None
    assert len(recovered['state']['planning_events']) == len(before_withdrawal['state']['planning_events']) + 1
    assert recovered['state']['planning_events'][-1] == pending['event']
    assert recovered['state']['current'] is None and not recovered['state']['deferrals']
    assert recovered['state']['selections'] == before_withdrawal['state']['selections']
    assert recovered['state']['notes'] == before_withdrawal['state']['notes']
    assert recovered['sequences']['fresh'] == ['03.01']
    assert cli(*withdrawal, '--expected-revision', reviewed['revision'], pure=True)['already_applied']
    for verb in ('next', 'plan'):
        ids = cli(verb, '--id', '--include-optional', pure=True, human=True).splitlines()
        assert not set(ids) & set((*IDEAS, '04.01'))

    # Reconsider into a *new* explicit position; prior selection/wait is never restored.
    reconsider = ['disposition', 'parent', '--also', 'child', '04.01', '--to', 'planned',
                  '--in-sequence', 'fresh', '--after-item', '03.01', '--reason', 'Deliberate later commitment',
                  '--request-id', 'intake:reconsider']
    reconsider_preview = cli(*reconsider, '--dry-run', pure=True)
    assert reconsider_preview['can_apply']
    cli(*reconsider, '--expected-revision', reconsider_preview['revision'])
    assert cli(*reconsider, pure=True)['already_applied']
    refused('obsolete-withdrawal-key-cannot-overwrite-later-decision', *withdrawal)
    final = phase('reconsidered-at-fresh-position', 2)
    assert final['sequences']['fresh'] == ['03.01', '05.01', '05.02', '04.01']
    assert final['state']['current'] is None and not final['state']['deferrals']
    assert final['state']['notes'] == before_withdrawal['state']['notes']
    assert final['state']['selections'] == before_withdrawal['state']['selections']
    assert [r['task'] for r in final['review']['items']] == ['01.02', '90.01']
    assert final['status']['01.02']['model_override'] == PAIR
    # Both the untouched historical snapshot and active project must remain strict-clean.
    for target in (reference, historical, project):
        cli('check', '--generated', '--strict-evidence', target=target, pure=True)
    return dict(schema_version=1, passed=True, command=normal_command, guarded_cli=guarded,
                operation_origin=final['operation_origin'], commands=records, phases=phases,
                refusals=refusals, differential=projections,
                provider_guard_control=True, readonly_review=True, history_preserved=True,
                recovered_exactly_once=True, no_implicit_promotion=True,
                final_review_ids=['01.02', '90.01'], final_sequence=final['sequences']['fresh'],
                actual_completed_ids=final['done'], current=final['state']['current'],
                rejection_scope='not exercised or accepted; separate sequence 27')


if __name__ == '__main__':
    raise SystemExit(worker_main(sys.argv[1:]))

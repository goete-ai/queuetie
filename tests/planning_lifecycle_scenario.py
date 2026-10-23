"""27.05 connected move, unplanned and rejected lifecycle through public CLI processes.

One project travels through planned sequence moves, withdrawal to unplanned
review, explicit rejection, reconsideration back to review, fresh planning with
placement, completion and historical inspection. Every disposition direction is
exercised. An all-planned reference receives the same delivery commands so
off-plan records can be shown not to change selection or forecasts.

The selected installation also runs a worker that (a) inspects detached state
behind positive-control provider guards, (b) kills itself with SIGKILL after a
real durable write, and (c) pauses a real writer before the native lock so a
conflicting concurrent edit can land first. Every process's argv, exit status
and output digests are retained.
"""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import time

from unplanned_review_scenario import snapshot

UNRELATED = ('01.01', 'G01.1')
FINAL_REVIEW = ['05.01']
FINAL_REJECTED = ['01.02', '05.02']


def provider_controls():
    """Called inside forbid_providers; each control must actually trip the guard."""
    import importlib.metadata
    for probe in (lambda: __import__('queuetie.provider_worker'), lambda: importlib.metadata.entry_points()):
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
        from queuetie import commitments, sequence_transfer_operations
        from queuetie.tracker import Tracker
        from queuetie.validation import check_project
        tracker = Tracker(root)
        before = snapshot(root)
        result = dict(
            operation_origin=str(Path(commitments.__file__).resolve()),
            move_origin=str(Path(sequence_transfer_operations.__file__).resolve()),
            provider_guard_control=True, state=tracker.state,
            status={i: tracker.status(i) for i in tracker.tasks},
            sequences={n: list(s.items) for n, s in tracker.sequences.items()},
            review=[r['task'] for r in tracker.review(limit=None)['items']],
            rejected=[r['task'] for r in tracker.rejected(limit=None)['items']],
            forecast=[i for unit in tracker.plan()['forecast'] for i in unit['tasks']],
            done=sorted(tracker.done),
            check=check_project(tracker, generated=True, strict_evidence=True),
            journal=tracker.file_bytes('done').hex())
        assert snapshot(root) == before, 'guarded inspection wrote project files'
        return result


def worker_main(argv):
    mode, *args = argv
    if mode == 'inspect':
        print(json.dumps(inspect(Path(args[0])), ensure_ascii=True))
        return 0
    from contextlib import ExitStack, contextmanager
    from unittest import mock
    from disposition_storage_support import forbid_providers
    with forbid_providers(), ExitStack() as stack:
        provider_controls()
        from queuetie.cli import main
        if mode == 'kill-cli':
            stage, *args = args
            stage, writes = int(stage), 0
            from queuetie.storage import atomic_write

            def replace(path, text):
                nonlocal writes
                atomic_write(path, text)
                writes += 1
                if writes == stage:
                    # No exception handler or success report can run after this.
                    os.kill(os.getpid(), signal.SIGKILL)
            stack.enter_context(mock.patch('queuetie.operations.atomic_write', side_effect=replace))
        elif mode == 'barrier-cli':
            barrier, *args = args
            barrier = Path(barrier)
            from queuetie.storage import state_lock

            @contextmanager
            def paused(root):
                (barrier / 'ready').write_text('before-lock', encoding='utf-8')
                deadline = time.monotonic() + 60
                while not (barrier / 'release').exists():
                    if time.monotonic() > deadline:
                        raise AssertionError('qualification barrier was never released')
                    time.sleep(0.02)
                with state_lock(root) as held:
                    yield held
            stack.enter_context(mock.patch('queuetie.disposition_operations.state_lock', side_effect=paused))
        elif mode != 'guard-cli':
            raise ValueError('unknown worker mode: ' + mode)
        return main(args)


def run_scenario(command, python, root, *, env, fixtures=None, guarded=False, first_timeout=120):
    """`first_timeout` bounds the command's first run, which may be the first
    execution of a new launcher or installed entry point (44.07)."""
    root = Path(root)
    root.mkdir(parents=True, exist_ok=False)
    project = root / 'lifecycle project café'
    project.mkdir()
    (project / 'queuetie.toml').write_text(
        'schema=1\n[views]\nreview="reading/REVIEW.md"\npending="reading/PENDING.md"\n', encoding='utf-8')
    driver = Path(fixtures or Path(__file__).parent) / Path(__file__).name
    normal = list(map(str, command))
    command = [str(python), '-B', str(driver), 'guard-cli'] if guarded else normal
    records, phases, refusals, projections = [], [], [], []

    def record(argv, result, expected):
        records.append(dict(argv=argv, exit_code=result.returncode, expected=expected,
                            stdout_sha256=hashlib.sha256(result.stdout.encode()).hexdigest(),
                            stderr_sha256=hashlib.sha256(result.stderr.encode()).hexdigest()))
        with (root / 'process-trace.jsonl').open('a', encoding='utf-8') as trace:
            trace.write(json.dumps({**records[-1], 'stdout': result.stdout, 'stderr': result.stderr},
                                   ensure_ascii=True) + '\n')
        assert result.returncode == expected, (records[-1], result.stdout, result.stderr)

    first = [first_timeout]

    def process(argv, *, expected=0):
        argv = list(map(str, argv))
        timeout = first.pop() if first and argv[0] == str(command[0]) else 120
        result = subprocess.run(argv, cwd=root, env=env, text=True, encoding='utf-8',
                                capture_output=True, timeout=timeout)
        record(argv, result, expected)
        return result

    def cli(*words, expected=0, pure=False, target=None, human=False, selected=None):
        target = Path(target or project)
        before = snapshot(target) if pure else None
        result = process([*(selected or command), '--root', target, *map(str, words),
                          *([] if human else ['--json'])], expected=expected)
        if pure:
            assert snapshot(target) == before, ('read/refusal wrote project files', records[-1])
        assert not (result.stderr if expected == 0 else result.stdout), (records[-1], result.stdout, result.stderr)
        if human:
            return result.stdout if expected == 0 else result.stderr
        value = json.loads(result.stdout if expected == 0 else result.stderr)
        assert {k: value[k] for k in ('schema_version', 'command', 'exit_code', 'ok')} == dict(
            schema_version=1, command=words[0], exit_code=expected, ok=expected == 0), value
        return value['data' if expected == 0 else 'error']

    def refused(name, *words, target=None):
        error = cli(*words, expected=2, pure=True, target=target)
        refusals.append(dict(name=name, code=error['code'], reason=(error.get('details') or {}).get('reason')))
        return error

    def view(target=None):
        result = process([python, '-B', driver, 'inspect', target or project])
        assert not result.stderr, records[-1]
        return json.loads(result.stdout)

    def phase(name, *, review, rejected, target=None):
        current = view(target)
        assert current['review'] == review, (name, current['review'])
        assert current['rejected'] == rejected, (name, current['rejected'])
        # Earlier, unrelated success is never rewritten or extended by a decision.
        assert bytes.fromhex(current['journal']).startswith(bytes.fromhex(original['journal'])), name
        for ident in UNRELATED:
            assert current['state']['completions'][ident] == original['state']['completions'][ident], name
            assert current['status'][ident]['complete'], name
        members = {i for items in current['sequences'].values() for i in items}
        for ident, status in current['status'].items():
            if status['disposition'] != 'planned':
                assert status['delivery_membership'] == dict(group_gates=[], sequence=None), (name, status)
                assert not status['selectable'] and not status['complete'], (name, status)
                assert ident not in members and ident not in current['forecast'], (name, ident)
                assert ident not in current['state']['deferrals'], (name, ident)
                assert (current['state']['current'] or {}).get('task') != ident, (name, ident)
        assert not any(e['completion_evidence'] for e in current['state'].get('planning_events', []))
        assert current['check']['warnings'] == [], (name, current['check'])
        assert current['state']['pending_planning'] is None
        phases.append(dict(name=name, review=review, rejected=rejected, sequences=current['sequences'],
                           forecast=current['forecast'], decisions=len(current['state'].get('planning_events', [])),
                           provider_guard_control=True))
        return current

    def differential(name):
        rows = []
        for target in (reference, project):
            ids = {verb: cli(verb, '--id', target=target, pure=True, human=True) for verb in ('next', 'plan')}
            plan = cli('plan', target=target, pure=True)
            rows.append(dict(ids=ids, forecast=[(u['unit'], u['tasks']) for u in plan['forecast']]))
        assert rows[0] == rows[1], (name, rows)
        projections.append(dict(name=name, reference=rows[0], mixed=rows[1]))

    # --- Help and JSON contracts of the public lifecycle commands.
    help_text = {verb: process([*normal, verb, '--help']).stdout for verb in ('disposition', 'move', 'status', 'add')}
    for verb, needles in dict(disposition=('--to', '--amend-reason', '--detach-from-sequence', '--in-sequence'),
                              move=('--source', '--to', '--acknowledge-gates'),
                              status=('--review', '--rejected', '--history', '--disposition'),
                              add=('--disposition', '--reason')).items():
        for needle in needles:
            assert needle in help_text[verb], (verb, needle)
    general = process([*normal, '--help']).stdout
    assert 'reject or reconsider' in general, general

    # --- Earlier accepted delivery: history that every later phase must keep exactly.
    cli('init')
    cli('add', '01.01', '--title', 'Earlier delivery', '--aliases', 'earlier')
    cli('add', 'G01.1', '--title', 'Earlier acceptance')
    cli('done', '01.01', '-m', 'Actual earlier implementation passed.')
    cli('done', 'G01.1', '-m', 'Actual earlier acceptance of group 01 only.')
    original = view()
    assert cli('next', '--id', pure=True, human=True) == 'no_task\n'

    # --- Planned delivery in two sequences, plus a joint unit, identical in an all-planned reference.
    reference = root / 'all planned reference'
    shutil.copytree(project, reference)
    for target in (reference, project):
        for ident, extra in (('02.01', ()), ('02.02', ()), ('02.03', ()), ('02.04', ('--requires', '02.03')),
                             ('G02.1', ()), ('03.01', ('--unit', 'pair')), ('03.02', ('--unit', 'pair'))):
            cli('add', ident, '--title', 'Planned ' + ident, *extra, target=target)
        cli('add', '--sequence', 'alpha', '--title', 'Alpha delivery', '--items', '02.01', '02.02', target=target)
        cli('add', '--sequence', 'beta', '--title', 'Beta delivery', '--items', '02.03', '02.04', target=target)
    differential('all-planned-baseline')

    # Off-plan captures only in the mixed project: review, rejection, and one beneath a closed gate.
    cli('add', '05.01', '--title', 'Review idea café 雪', '--aliases', 'idea', '--labels', 'research',
        '--disposition', 'unplanned', '--reason', 'Retain an option, not a promise')
    cli('add', '05.02', '--title', 'Declined proposal', '--aliases', 'declined',
        '--disposition', 'rejected', '--reason', 'Not part of this product')
    cli('add', '01.02', '--title', 'Idea beneath accepted scope', '--disposition', 'unplanned',
        '--reason', 'Observed after acceptance')
    differential('mixed-inventory-does-not-change-delivery')
    phase('captured-off-plan', review=['01.02', '05.01'], rejected=['05.02'])

    # --- Planned move across sequences, interrupted by a real SIGKILL after a durable write.
    move = ['move', '02.02', '--source', '02.02=alpha:1', '--to', 'beta', '--position', '0',
            '--reason', 'Deliver alongside beta', '--request-id', 'lifecycle:move']
    preview = cli(*move, '--dry-run', pure=True)
    assert preview['can_apply'], preview
    cli(*move, target=reference)
    killed = process([python, '-B', driver, 'kill-cli', '1', '--root', project, *move, '--json'],
                     expected=-signal.SIGKILL)
    assert killed.stdout == killed.stderr == '', 'killed writer must not announce success'
    refused('interrupted-move-is-not-readable-success', 'status')
    cli('sync')
    assert cli(*move, pure=True)['already_applied']
    differential('after-recovered-move')
    moved = phase('planned-move-recovered', review=['01.02', '05.01'], rejected=['05.02'])
    assert moved['sequences'] == dict(alpha=['02.01'], beta=['02.02', '02.03', '02.04'])

    # --- Hostile commitments refuse before publication.
    refused('dependent-commitment-must-be-named', 'disposition', '02.03', '--to', 'unplanned',
            '--detach-from-sequence', '02.03', '--reason', 'Withdraw only the prerequisite')
    refused('mixed-joint-unit', 'disposition', '03.01', '--to', 'unplanned', '--reason', 'Split the unit')
    refused('closed-gate-needs-explicit-reopen', 'disposition', '01.02', '--to', 'planned', '--group-only',
            '--reason', 'Cannot silently reopen accepted scope')
    refused('review-is-not-execution', 'done', 'idea', '-m', 'Not an implementation')
    refused('rejection-is-not-execution', 'select', 'declined')
    refused('edit-cannot-change-disposition', 'edit', 'declined', '--disposition', 'planned')

    # --- Withdrawal to review, with a conflicting concurrent edit held at a real lock barrier.
    cli('defer', '02.04', '--indefinite', '--reason', 'Held before withdrawal')
    withdraw = ['disposition', '02.03', '--also', '02.04', '--to', 'unplanned',
                '--detach-from-sequence', '02.03', '02.04', '--cancel-deferral', '02.04', '--acknowledge-gate', 'G02.1',
                '--reason', 'Withdraw the beta prerequisite chain', '--request-id', 'lifecycle:withdraw']
    preview = cli(*withdraw, '--dry-run', pure=True)
    assert preview['can_apply'], preview
    barrier = root / 'barrier'
    barrier.mkdir()
    argv = [str(python), '-B', str(driver), 'barrier-cli', str(barrier), '--root', str(project),
            *withdraw, '--expected-revision', preview['revision'], '--json']
    waiting = subprocess.Popen(argv, cwd=root, env=env, text=True, encoding='utf-8',
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        deadline = time.monotonic() + 60
        while not (barrier / 'ready').exists():
            assert waiting.poll() is None and time.monotonic() < deadline, 'writer never reached the barrier'
            time.sleep(0.02)
        cli('edit', '02.04', '--description', 'Concurrent scope change lands first.')
        held = snapshot(project)
        (barrier / 'release').write_text('go', encoding='utf-8')
        stdout, stderr = waiting.communicate(timeout=120)
    finally:
        if waiting.poll() is None:
            waiting.kill()
            waiting.communicate()
    record(argv, subprocess.CompletedProcess(argv, waiting.returncode, stdout, stderr), 2)
    assert stdout == '' and json.loads(stderr)['error']['details']['reason'] == 'stale_revision', stderr
    assert snapshot(project) == held, 'stale concurrent writer published'
    refusals.append(dict(name='concurrent-edit-invalidates-held-writer', code='conflict', reason='stale_revision'))
    preview = cli(*withdraw, '--dry-run', pure=True)
    cli(*withdraw, '--expected-revision', preview['revision'])
    assert cli(*withdraw, pure=True)['already_applied']
    withdrawn = phase('withdrawn-to-review', review=['01.02', '02.03', '02.04', '05.01'], rejected=['05.02'])
    assert not withdrawn['state']['deferrals']
    assert withdrawn['sequences']['beta'] == ['02.02']

    # --- Explicit rejection from review and directly from a planned commitment.
    cli('disposition', '02.04', '--to', 'rejected', '--reason', 'Declined after review')
    cli('disposition', '01.02', '--to', 'rejected', '--reason', 'Accepted scope stays closed')
    cli('disposition', '02.01', '--to', 'rejected', '--detach-from-sequence', '02.01',
        '--acknowledge-gate', 'G02.1', '--reason', 'Planned work withdrawn as not wanted')
    rejected = phase('explicit-rejections', review=['02.03', '05.01'], rejected=['01.02', '02.01', '02.04', '05.02'])
    assert rejected['sequences']['alpha'] == []
    held_snapshot = root / 'held snapshot'
    shutil.copytree(project, held_snapshot)
    register = cli('status', '--rejected', pure=True)
    assert register['rejected_count'] == register['matched'] == 4, register
    counts = cli('status', pure=True)
    assert (counts['review_count'], counts['rejected_count']) == (2, 4), counts
    assert 'Rejected register' in cli('status', pure=True, human=True)
    assert '05.02' not in (project / 'reading/REVIEW.md').read_text(encoding='utf-8')
    assert '05.01' in (project / 'reading/REVIEW.md').read_text(encoding='utf-8')

    # --- Reconsideration back to review, then fresh planning with explicit placement.
    back = cli('disposition', '02.04', '--to', 'unplanned', '--reason', 'Worth another look')
    assert back['reconsideration'][0]['rejection_reason'] == 'Declined after review'
    phase('reconsidered-to-review', review=['02.03', '02.04', '05.01'], rejected=['01.02', '02.01', '05.02'])
    refused('fresh-plan-needs-placement', 'disposition', '02.03', '--also', '02.04', '--to', 'planned',
            '--reason', 'Commit again')
    replan = ['disposition', '02.03', '--also', '02.04', '--to', 'planned', '--in-sequence', 'alpha', '--at-end',
              '--acknowledge-gate', 'G02.1', '--reason', 'Deliberate fresh commitment', '--request-id', 'lifecycle:replan']
    preview = cli(*replan, '--dry-run', pure=True)
    cli(*replan, '--expected-revision', preview['revision'])
    refused('obsolete-withdrawal-key-cannot-overwrite', *withdraw)
    cli('disposition', '02.01', '--to', 'planned', '--in-sequence', 'beta', '--at-end',
        '--acknowledge-gate', 'G02.1', '--reason', 'Reconsidered directly into delivery')
    planned = phase('fresh-planning', review=['05.01'], rejected=FINAL_REJECTED)
    assert planned['sequences'] == dict(alpha=['02.03', '02.04'], beta=['02.02', '02.01'])
    assert not planned['state']['deferrals'], 'earlier hold must not return'

    # --- Complete all planned work in recommendation order; off-plan records never appear.
    completed = []
    for _ in range(20):
        ident = cli('next', '--id', pure=True, human=True).strip()
        if ident == 'no_task':
            break
        assert ident not in FINAL_REVIEW + FINAL_REJECTED, ident
        cli('done', ident, '-m', 'Actual completion of ' + ident)
        completed.append(ident)
    else:
        raise AssertionError('delivery did not finish')
    # Fresh placement decides order: alpha (02.03, 02.04) precedes beta (02.02, 02.01).
    assert completed == ['02.03', '02.04', '02.02', '02.01', 'G02.1', '03.01', '03.02'], completed
    summary = cli('status', pure=True)
    assert summary['queue_status'] == 'no-planned-work', summary
    assert (summary['review_count'], summary['rejected_count']) == (1, 2), summary
    overview = cli('status', pure=True, human=True)
    assert 'No authorized planned implementation work' in overview, overview
    for verb in ('next', 'plan'):
        assert cli(verb, '--id', pure=True, human=True) == 'no_task\n'
    final = phase('completed-delivery', review=FINAL_REVIEW, rejected=FINAL_REJECTED)

    # --- Historical inspection and identity: decisions, archives and the held snapshot.
    history = cli('status', '02.04', '--history', pure=True)['planning_history']
    assert [(e['change']['before'], e['change']['after'], e['reason']) for e in history] == [
        ('planned', 'unplanned', 'Withdraw the beta prerequisite chain'),
        ('unplanned', 'rejected', 'Declined after review'),
        ('rejected', 'unplanned', 'Worth another look'),
        ('unplanned', 'planned', 'Deliberate fresh commitment')], history
    cli('remove', 'declined')
    assert cli('status', '--rejected', '--id', pure=True, human=True) == '01.02\n'
    refused('archived-identity-is-reserved', 'add', '05.02', '--title', 'Reuse')
    cli('restore', '05.02')
    row = next(r for r in cli('status', '--rejected', pure=True)['items'] if r['task'] == '05.02')
    assert row['rejection']['reason'] == 'Not part of this product'
    old = view(held_snapshot)
    assert old['rejected'] == ['01.02', '02.01', '02.04', '05.02'] and old['review'] == ['02.03', '05.01']
    for target in (reference, held_snapshot, project):
        cli('check', '--generated', '--strict-evidence', target=target, pure=True)
    final = phase('historical-inspection', review=FINAL_REVIEW, rejected=FINAL_REJECTED)
    return dict(schema_version=1, passed=True, command=normal, guarded_cli=guarded,
                operation_origin=final['operation_origin'], move_origin=final['move_origin'],
                commands=records, phases=phases, refusals=refusals, differential=projections,
                completed=completed, final_review=final['review'], final_rejected=final['rejected'],
                decision_count=len(final['state']['planning_events']),
                provider_guard_control=True, history_preserved=True, recovered_exactly_once=True,
                no_resurrection=True, every_direction=True)


if __name__ == '__main__':
    raise SystemExit(worker_main(sys.argv[1:]))

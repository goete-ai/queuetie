"""Connected delivery qualification, run by the selected source/installed Python.

The disposable project is never this repository's tracker. Both the public CLI
and native callables act on the same generation; only fault injection patches a
writer. No source path is added in the installed child process.
"""
from copy import deepcopy
import io
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest import mock


def snapshot(root):
    return {str(p.relative_to(root)): (p.read_bytes(), p.stat().st_mtime_ns, p.stat().st_mode & 0o777)
            for p in root.rglob('*') if p.is_file()}


def proposal(delivery, **fields):
    result = dict(targets=[], source={}, destination=None, position=None,
                  reason='Review this delivery generation explicitly.', delivery=delivery)
    result.update(fields)
    return result


def destination(gate, task, owner):
    return dict(gate=gate, prerequisite=task, destination=dict(milestone=owner))


def legacy_contracts():
    # These retained owners exercise schemas 2-9, compact/expanded planning
    # storage, legacy journals, genuine old transfer receipts and Plymux input.
    # They use callables in this interpreter; none of these selected cases
    # invokes ProductCase.cli's source-oriented convenience launcher.
    names = [
        'test_milestones.MilestoneTests.test_all_legacy_state_schemas_and_prose_heading_read_without_mutation',
        'test_milestones.MilestoneTests.test_retained_transfer_fixtures_and_plymux_keep_legacy_meaning',
        'test_state_storage', 'test_journal', 'test_sequence_transfer_composition_compatibility',
    ]
    suite = unittest.defaultTestLoader.loadTestsFromNames(names)
    output = io.StringIO()
    result = unittest.TextTestRunner(stream=output).run(suite)
    assert result.wasSuccessful() and not result.skipped, output.getvalue()
    return dict(tests=result.testsRun, passed=True, owners=names)


def exercise(command, directory):
    import queuetie.milestone_reorganization as domain
    from queuetie.journal import read_journal
    from queuetie.milestone_ops import change_milestone
    from queuetie.operations import add_task, change_state, done_task, initialize
    from queuetie.prerequisite_ops import change_prerequisites
    from queuetie.references import inspect
    from queuetie.release_ops import change_release
    from queuetie.sequence_ops import change_sequence
    from queuetie.state_storage import decode_state
    from queuetie.storage import atomic_write
    from queuetie.tracker import Tracker

    directory = Path(directory).resolve()
    directory.mkdir(parents=True)
    root = directory / 'mixed delivery café'
    root.mkdir()
    records, phases = [], []

    def cli(*args, expected=0):
        argv = [*command, '--root', str(root), *map(str, args), '--json']
        process = subprocess.run(argv, cwd=directory, text=True, encoding='utf-8',
                                 capture_output=True, timeout=60)
        records.append(dict(command=args[0], arguments=list(map(str, args[1:])), exit_code=process.returncode))
        assert process.returncode == expected, (argv, process.stdout, process.stderr)
        assert not (process.stderr if expected == 0 else process.stdout), (process.stdout, process.stderr)
        envelope = json.loads(process.stdout if expected == 0 else process.stderr)
        assert envelope['ok'] == (expected == 0) and envelope['command'] == args[0], envelope
        return envelope['data' if expected == 0 else 'error']

    def request_path(raw):
        path = directory / 'review.json'
        path.write_text(json.dumps(raw, ensure_ascii=False), encoding='utf-8')
        return path

    def review(raw, *, reopen=(), cancel=()):
        saved = snapshot(root)
        _, called = domain.reorganize_milestones(root, raw, dry_run=True)
        native = cli('move', '--request-file', request_path(raw), '--dry-run')
        assert native == called, 'CLI/callable delivery preview differs'
        assert snapshot(root) == saved, 'preview published files'
        assert native['delivery']['decisions_valid'], native['delivery']
        assert native['required_actions']['reopen'] == sorted(reopen), native['required_actions']
        assert native['required_actions']['cancel_deferrals'] == sorted(cancel), native['required_actions']
        assert not native['required_actions']['clear_selection']
        raw = deepcopy(raw)
        raw['actions'] = native['required_actions']
        _, approved = domain.reorganize_milestones(root, raw, dry_run=True)
        assert approved['can_apply'], approved
        return raw, approved

    def definitions(tracker):
        return {i: (t.title, t.description, t.parent, t.metadata['unit'], t.metadata.get('aliases'))
                for i, t in tracker.tasks.items()}

    initialize(root)
    for ident in ('09.01', '12.01', '12.02', '12.03', '03.01', '04.01', '06.01',
                  'G12.1', 'G12.2', 'G43.1', 'G44.1'):
        add_task(root, ident, title='Retained ' + ident,
                 description='Retained café 雪 definition.  \n\nSecond paragraph.',
                 unit='pair' if ident in ('12.01', '12.02') else None,
                 requires=['09.01'] if ident in ('12.01', '12.02') else [], aliases=['alias-' + ident])
    change_sequence(root, 'add', 'checks', title='Actual verification order', items=['04.01', 'G44.1'])
    done_task(root, '03.01', message='Original historical implementation evidence.')
    initial = Tracker(root)
    original_definitions = definitions(initial)
    original_order = list(initial.tasks)
    original_history = deepcopy(initial.state['completions']['03.01'])
    original_journal = initial.config.done.read_bytes()
    assert initial.edges['G12.2']['G12.1'] == ['final group gate']
    assert initial.blockers('unit:pair') == [dict(task='09.01', kinds=['requires'])]
    assert not initial.milestones and initial.config.delivery['ownership'] == 'off'
    phases.append('legacy-scope-and-external-unit-blocker')

    conversion = proposal(dict(milestones={
        'red': dict(title='Red delivery', gate='G12.1', items=['12.01', '12.02', '03.01']),
        'blue': dict(title='Blue delivery', gate='G12.2', items=['12.03', '04.01'])},
        convert_gates=['G12.1', 'G12.2'], gates={'G12.2': dict(requires=['milestone:red:acceptance'])},
        obligations=[destination('G12.1', '12.03', 'blue'),
                     destination('G12.2', '12.01', 'red'), destination('G12.2', '12.02', 'red')]),
        request_id='qualification:conversion')
    conversion, approved = review(conversion)
    cli('move', '--request-file', request_path(conversion), '--expected-revision', approved['revision'])
    current = Tracker(root)
    assert current.edges['G12.2']['G12.1'] == ['requires', 'typed requires milestone:red:acceptance']
    assert list(current.tasks) == original_order and definitions(current) == original_definitions
    assert current.config.done.read_bytes() == original_journal
    assert current.state['completions']['03.01'] == original_history
    phases.append('atomic-legacy-final-gate-conversion')

    change_release(root, 'add', 'v1', title='Explicit delivery', gate='G43.1', convert_gate=True,
                   commitments=[dict(milestone='red'), dict(milestone='blue')],
                   requires=['milestone:red:acceptance', 'sequence:checks:acceptance'])
    # Omitted blue acceptance is diagnosed even though red's implementation
    # and the verification sequence can finish independently.
    assert cli('status', '--release', 'v1')['coverage']['missing_gates'] == ['G12.2']
    raw = dict(edits=[dict(dependent='release:v1:acceptance', requires=[
        'milestone:red:acceptance', 'milestone:blue:acceptance', 'sequence:checks:acceptance']),
        dict(dependent='milestone:red:acceptance', requires=['task:09.01:completion']),
        dict(dependent='task:alias-06.01:completion', requires=['release:v1:acceptance']),
        dict(dependent='12.03', requires=['sequence:checks:implementation'])])
    _, called = change_prerequisites(root, raw, dry_run=True)
    native = cli('prerequisites', '--request-file', request_path(raw), '--dry-run')
    assert called == native
    cli('prerequisites', '--request-file', request_path(raw), '--expected-revision', native['revision'])
    assert cli('prerequisites', 'sequence:checks:implementation') == inspect(Tracker(root), 'sequence:checks:implementation')
    change_milestone(root, 'edit', 'red', ownership='report')
    assert set(cli('status', '--milestone')['ownership']['unowned']) == {'06.01', '09.01'}
    assert {w['code'] for w in cli('check', '--generated', '--strict-evidence')['warnings']} == {'unowned-commitment'}
    assert Tracker(root).status('04.01')['prerequisite_ready'], 'acceptance created a member start barrier'
    phases.append('typed-boundaries-coverage-and-explicit-ownership-adoption')

    change_state(root, 'defer', ident='12.03', reason='Retained wait until withdrawal review.', indefinite=True)
    withdrawal = proposal(dict(milestones={'blue': dict(items=['04.01'])}, obligations=[
        dict(gate=g, prerequisite='12.03', withdrawal=dict(reason='Not in this delivery.', commitment=True))
        for g in ('G12.2', 'G43.1')]), request_id='qualification:withdrawal',
        targets=['12.03'], source={'12.03': None},
        planning=dict(targets=['12.03'], disposition='unplanned', reason='Withdraw the unsupported commitment.'))
    withdrawal, approved = review(withdrawal, cancel=['12.03'])
    cli('move', '--request-file', request_path(withdrawal), '--expected-revision', approved['revision'])
    current = Tracker(root)
    assert current.tasks['12.03'].disposition == 'unplanned' and '12.03' not in current.state['deferrals']
    assert current.config.done.read_bytes() == original_journal
    assert current.state['planning_events'][-1]['reason'] == 'Withdraw the unsupported commitment.'
    phases.append('explicit-withdrawal-and-native-hold-reconciliation')

    for ident in ('09.01', '04.01', '12.01', '12.02'):
        cli('done', ident, '-m', 'Implementation verified for ' + ident)
    assert cli('status', '--milestone', 'red')['implementation_complete']
    assert not cli('status', '--milestone', 'red')['acceptance']['accepted']
    assert cli('prerequisites', 'sequence:checks:implementation')['complete']
    assert not cli('prerequisites', 'sequence:checks:acceptance')['acceptance']['accepted']
    saved = snapshot(root)
    assert cli('done', 'G43.1', '-m', 'Premature release', expected=2)['code'] == 'unmet_prerequisites'
    assert cli('done', 'G12.1', '--no-message', expected=2)['code'] == 'invalid_arguments'
    assert snapshot(root) == saved
    for ident in ('G44.1', 'G12.1', 'G12.2', 'G43.1', '06.01'):
        cli('done', ident, '-m', 'Explicit acceptance and checks for ' + ident)
    assert cli('status', '--release', 'v1')['acceptance']['accepted']
    current = Tracker(root)
    frozen = {i: [deepcopy(r.acceptance) for r in rows] for i, rows in read_journal(current.config.done).by_task.items()}
    accepted_journal = current.config.done.read_bytes()
    cycles = deepcopy(current.state['completions'])
    phases.append('implementation-ready-explicit-acceptance-and-release-closure')

    transfer = proposal(dict(milestones={'red': dict(items=['03.01']),
                                       'blue': dict(items=['12.01', '12.02', '04.01'])},
        obligations=[destination('G12.1', i, 'blue') for i in ('12.01', '12.02')]),
        request_id='qualification:accepted-pair-transfer')
    transfer, approved = review(transfer, reopen=['06.01', 'G12.1', 'G12.2', 'G43.1'])
    assert approved['reference_changes'], 'typed completed-consumer impact is absent'
    saved = snapshot(root)
    stale = dict(transfer, expected_revision='0' * 64)
    assert cli('move', '--request-file', request_path(stale), expected=2)['code'] == 'conflict'
    assert snapshot(root) == saved

    def interrupt(path, text):
        atomic_write(path, text)
        if path.name == 'TASKS.md':
            raise OSError('qualification interruption after authoritative catalogue')

    try:
        with mock.patch('queuetie.operations.atomic_write', side_effect=interrupt):
            domain.reorganize_milestones(root, transfer, expected_revision=approved['revision'])
    except OSError as error:
        assert str(error) == 'qualification interruption after authoritative catalogue'
    else:
        raise AssertionError('native publication was not interrupted')
    pending = decode_state((root / 'task-state.json').read_bytes(), 'pending workflow state')['pending_transfer']
    assert pending is not None
    operation = pending['event']['operation_id']
    assert cli('status', expected=2)['code'] == 'recovery_pending'
    cli('sync')
    saved = snapshot(root)
    retried = cli('move', '--request-file', request_path(transfer))
    assert retried['already_applied'] and retried['operation_id'] == operation
    assert snapshot(root) == saved, 'settled exact retry wrote files'
    current = Tracker(root)
    assert current.state['pending_transfer'] is None
    assert current.state['completions'] == cycles and current.config.done.read_bytes() == accepted_journal
    assert {i: [r.acceptance for r in rows] for i, rows in read_journal(current.config.done).by_task.items()} == frozen
    assert set(('12.01', '12.02', '03.01')) <= current.done
    assert not set(('06.01', 'G12.1', 'G12.2', 'G43.1')) & current.done
    assert current.sequences['checks'].items == ('04.01', 'G44.1')
    assert list(current.tasks) == original_order and definitions(current) == original_definitions
    assert current.state['completions']['03.01'] == original_history
    phases.append('whole-unit-transfer-explicit-correction-interruption-and-exact-retry')

    for ident in ('G12.1', 'G12.2', 'G43.1', '06.01'):
        done_task(root, ident, message='Requalified the explicitly revised scope for ' + ident)
    final = cli('status', '--release', 'v1')
    assert final['coverage']['valid'] and final['acceptance']['accepted']
    current = Tracker(root)
    for ident in ('G12.1', 'G12.2', 'G43.1', '06.01'):
        assert len(current.state['completions'][ident]) == len(cycles[ident]) + 1
    assert current.config.done.read_bytes().startswith(accepted_journal[:accepted_journal.index(b'<a id="todo-g12-1"')])
    # Repeated gate sections append in place, so compare each retained snapshot
    # and cycle rather than treating the whole journal as append-only bytes.
    for ident, rows in read_journal(current.config.done).by_task.items():
        assert [r.acceptance for r in rows][:len(frozen.get(ident, []))] == frozen.get(ident, [])
    checked = cli('check', '--generated', '--strict-evidence')
    assert checked['result'] == 'ok'
    assert not checked['warnings'], checked
    phases.append('reacceptance-retains-original-native-cycles-and-snapshots')
    legacy = legacy_contracts()
    return dict(passed=True, origin=str(Path(domain.__file__).resolve()), phases=phases,
                native_commands=records, transfers=len(current.state['sequence_transfers']),
                correction_cycle=operation, legacy=legacy,
                historical_cycles=original_history, adoption_warning='unowned-commitment (explicit report policy)',
                final_warnings=checked['warnings'])


def run_scenario(command, python, root, *, env, scenario=None):
    driver = Path(scenario or __file__).resolve()
    result = subprocess.run([str(python), '-B', str(driver), json.dumps(list(map(str, command))), str(root)],
                            cwd=Path(root).parent, env=env, text=True, encoding='utf-8', capture_output=True, timeout=180)
    assert result.returncode == 0, result.stdout + result.stderr
    assert not result.stderr, result.stderr
    return json.loads(result.stdout)


if __name__ == '__main__':
    print(json.dumps(exercise(json.loads(sys.argv[1]), sys.argv[2]), ensure_ascii=False))

"""One connected 25.06 workflow, exercised by each actual CLI installation.

Only fixture construction and detached inspection use the selected interpreter's
API. Every transfer, preview, retry, rejection and generated-view check runs the
supplied public command. The fixture deliberately keeps both closed deliveries,
prior decisions, native successful cycles, a selection, holds and a joint unit
in the same project throughout the workflow.
"""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys


def inspect_project(root):
    """Read native objects through the installation being qualified."""
    import queuetie.moves
    from queuetie.tracker import Tracker

    tracker = Tracker(root)
    return dict(
        move_origin=str(Path(queuetie.moves.__file__).resolve()),
        definitions={ident: dict(id=task.id, group=task.group, title=task.title,
                                 description=task.description, parent=task.parent,
                                 metadata={key: value for key, value in task.metadata.items()
                                           if key != 'disposition'})
                     for ident, task in tracker.tasks.items()},
        dispositions={ident: task.disposition for ident, task in tracker.tasks.items()},
        done=sorted(tracker.done),
        sequences={name: list(sequence.items) for name, sequence in tracker.sequences.items()},
        sequence_definitions={name: dict(title=sequence.title, description=sequence.description)
                              for name, sequence in tracker.sequences.items()},
        state=tracker.state)


def create_project(root):
    from disposition_storage_support import PAIR, forbid_providers
    from queuetie.disposition_operations import transition_tasks
    from queuetie.notes import note_task
    from queuetie.operations import add_task, change_state
    from queuetie.sequence_ops import change_sequence
    from sequence_transfer_composition_support import rich

    with forbid_providers():
        rich(root)
        for ident in ('05.01', '05.02', '05.03', '05.04', '06.01',
                      '07.01', '07.02', '08.01', '08.02'):
            add_task(root, ident, title='Qualification café ' + ident,
                     description='Retained 雪 definition.  \n\nSecond paragraph.',
                     aliases=['alias-' + ident], model_override=deepcopy(PAIR),
                     labels=['qualification'], parent='09.01',
                     requires=['05.01'] if ident == '06.01' else [],
                     after=['05.01'] if ident == '05.04' else [],
                     unit='retained-joint-unit' if ident.startswith('08.') else None)
        change_sequence(root, 'add', 'gamma', title='Mixed workflow source',
                        description='Retain source prose café.', items=['05.01', '05.02', '05.03'])
        change_sequence(root, 'add', 'delta', title='Mixed workflow destination',
                        description='Retain destination prose 雪.', items=['06.01'])
        transition_tasks(root, ['07.01'], 'unplanned', reason='Preexisting review decision.',
                         request_id='qualification:prior-review')
        transition_tasks(root, ['07.02'], 'rejected', reason='Preexisting rejection decision.',
                         request_id='qualification:prior-rejection')
        for ident in ('01.01', '03.01', '05.01', '05.02', '05.03', '05.04', '09.01'):
            note_task(root, ident, message='Retained native note café 雪 for ' + ident,
                      request_id='qualification:note:' + ident)
        change_state(root, 'sync')
    return inspect_project(root)


def snapshot(root):
    """A refusal must preserve bytes, modes, mtimes and the complete file set."""
    return {str(path.relative_to(root)): (path.read_bytes(), path.stat().st_mtime_ns,
                                        path.stat().st_mode & 0o777)
            for path in root.rglob('*') if path.is_file()}


def run_scenario(command, python, root, *, env, fixtures=None):
    root = Path(root)
    root.mkdir(parents=True)
    project = root / 'connected mixed workflow café'
    fixtures = Path(fixtures or Path(__file__).parent)
    driver = fixtures / Path(__file__).name
    command = list(map(str, command))
    records, phases, refusals = [], [], []

    def process(argv, *, stdin=None):
        argv = list(map(str, argv))
        result = subprocess.run(argv, cwd=root, env=env, input=stdin, text=True,
                                encoding='utf-8', capture_output=True, timeout=120)
        records.append(dict(argv=argv, exit_code=result.returncode))
        return result

    def worker(mode):
        result = process([python, '-B', driver, mode, project])
        assert result.returncode == 0 and not result.stderr, (records[-1], result.stdout, result.stderr)
        return json.loads(result.stdout)

    def cli(*args, expected=0, stdin=None):
        result = process([*command, '--root', project, *args, '--json'], stdin=stdin)
        assert result.returncode == expected, (records[-1], result.stdout, result.stderr)
        assert not (result.stderr if expected == 0 else result.stdout), (result.stdout, result.stderr)
        assert 'Traceback' not in result.stdout + result.stderr
        envelope = json.loads(result.stdout if expected == 0 else result.stderr)
        assert {key: envelope[key] for key in ('schema_version', 'command', 'ok', 'exit_code')} == dict(
            schema_version=1, command=args[0], ok=expected == 0, exit_code=expected), envelope
        return envelope['data' if expected == 0 else 'error']

    initial = worker('create')
    original_journal = (project / 'DONE.md').read_bytes()
    original = initial['state']
    expected_sequences = deepcopy(initial['sequences'])
    expected_dispositions = deepcopy(initial['dispositions'])
    expected_done = list(initial['done'])
    transfers = []

    def invariant():
        observed = worker('inspect')
        assert observed['move_origin'] == initial['move_origin']
        assert observed['definitions'] == initial['definitions'], 'identity, relationships or model request changed'
        assert observed['sequence_definitions'] == initial['sequence_definitions'], 'sequence prose changed'
        assert observed['sequences'] == expected_sequences, observed['sequences']
        assert observed['dispositions'] == expected_dispositions, observed['dispositions']
        assert observed['done'] == expected_done, ('unexpected delivery claim', observed['done'])
        state = observed['state']
        for key in ('completions', 'notes', 'selections'):
            assert state[key] == original[key], ('retained history changed', key)
        for key in ('planning_events', 'lifecycle', 'deferral_events'):
            assert state[key][:len(original[key])] == original[key], ('prior evidence changed', key)
        assert state['deferrals']['09.02'] == original['deferrals']['09.02']
        assert (project / 'DONE.md').read_bytes() == original_journal, 'move fabricated or rewrote completion evidence'
        assert len(state.get('sequence_transfers', [])) == len(transfers)
        for event, applied in zip(state.get('sequence_transfers', []), transfers):
            assert event['operation_id'] == applied['operation_id']
            assert not applied['completion_evidence']
            if 'composition' in event:
                child = event['composition'].get('planning_event')
                if child is not None:
                    assert child in state['planning_events'] and not child['completion_evidence']
                    assert child['source_context']['composition']['transfer_id'] == event['operation_id']
        for name in ('TASKS.md', 'task-state.json', 'DONE.md'):
            assert (project / name).stat().st_mode & 0o777 == 0o640, name
        assert b'\n' not in (project / 'TASKS.md').read_bytes().replace(b'\r\n', b'')
        cli('check', '--generated', '--strict-evidence')
        return observed

    def accepted(name, *args, request=None):
        if request is not None:
            path = root / (name + '-request.json')
            path.write_text(json.dumps(request, ensure_ascii=False), encoding='utf-8')
            args = ('--request-file', str(path))
        before = snapshot(project)
        preview = cli('move', *args, '--dry-run')
        assert preview['can_apply'] and preview['changed'] and not preview['completion_evidence'], preview
        assert snapshot(project) == before, (name, 'preview wrote files')
        result = cli('move', *args, '--expected-revision', preview['revision'])
        assert result['changed'] and not result['already_applied'] and result['done_preserved'], result
        for key in ('memberships', 'associated_actions', 'gate_effects', 'planning_changes'):
            assert result[key] == preview[key], (name, key)
        transfers.append(result)
        phases.append(name)
        invariant()
        return result, args

    def rejected(name, *args, code, reason=None):
        before = snapshot(project)
        error = cli('move', *args, expected=2)
        assert error['code'] == code, error
        if reason is not None:
            assert error['details']['reason'] == reason, error
        assert snapshot(project) == before, (name, 'invalid proposal wrote files')
        refusals.append(name)

    invariant()
    overview = cli('status')
    assert {row['task'] for row in overview['review']} == {'07.01'}
    assert {row['task'] for row in overview['rejected']} == {'07.02'}
    assert cli('status', '--sequence', 'alpha')['closure']['closed']
    assert cli('status', '--sequence', 'beta')['closure']['closed']

    expected_sequences.update(gamma=['05.02', '05.03'], delta=['05.01', '06.01'])
    accepted('cross-sequence', 'alias-05.01', '--source', '05.01=gamma:0',
             '--to', 'delta', '--position', '0', '--request-id', 'qualification:cross')
    rejected('partial-joint-unit', '08.01', '--source', '08.01=none', '--to', 'empty',
             '--position', '0', code='conflict', reason='partial_unit')
    rejected('dependency-cycle', '05.01', '--source', '05.01=delta:0', '--to', 'delta',
             '--position', '1', code='invalid_data', reason='dependency_cycle')

    # Operand order determines the full batch, even when source assertions use
    # the opposite order. The retained joint unit remains explicitly unsequenced.
    expected_sequences.update(gamma=[], empty=['05.03', '05.02'])
    accepted('ordered-batch', 'alias-05.03', '05.02', '--source', '05.02=gamma:0',
             '--source', 'alias-05.03=gamma:1', '--to', 'empty', '--position', '0',
             '--request-id', 'qualification:batch')
    expected_sequences['empty'] = ['05.03', '05.02', '05.04']
    accepted('attach', '05.04', '--source', '05.04=none', '--to', 'empty', '--position', '2')
    expected_sequences['empty'] = ['05.04', '05.03', '05.02']
    accepted('reorder', '05.04', '--source', '05.04=empty:2', '--to', 'empty', '--position', '0')
    expected_sequences['empty'] = ['05.03', '05.02']
    accepted('detach', '05.04', '--source', '05.04=empty:0', '--detach')
    expected_sequences['gamma'] = ['05.04']
    accepted('fresh-attach', 'alias-05.04', '--source', '05.04=none',
             '--to', 'gamma', '--position', '0')

    withdrawal = dict(targets=['alias-01.01'], source={'01.01': dict(sequence='alpha', position=0)},
                      destination=None, position=None, request_id='qualification:withdraw',
                      reason='Reopen precisely the affected delivery claims.',
                      planning=dict(targets=['01.01', '03.01'], disposition='unplanned',
                                    reason='Withdraw commitments for explicit review.'),
                      actions=dict(acknowledge_gates=['G01.1'], reopen=['01.01', '04.01', 'G01.1'],
                                   clear_selection=['04.02'], cancel_deferrals=['03.01']))
    incomplete = dict(withdrawal, actions={})
    path = root / 'incomplete-companions.json'
    path.write_text(json.dumps(incomplete), encoding='utf-8')
    before = snapshot(project)
    preview = cli('move', '--request-file', str(path), '--dry-run')
    assert not preview['can_apply'] and preview['required_actions'] == withdrawal['actions']
    assert snapshot(project) == before
    rejected('missing-companion-consent', '--request-file', str(path),
             code='conflict', reason='reconciliation_required')
    expected_sequences['alpha'] = ['G01.1']
    expected_dispositions.update({'01.01': 'unplanned', '03.01': 'unplanned'})
    expected_done = sorted(set(expected_done) - set(withdrawal['actions']['reopen']))
    accepted('withdraw-closed-delivery', request=withdrawal)
    observed = worker('inspect')
    assert observed['state']['current'] is None and '03.01' not in observed['state']['deferrals']
    assert not cli('status', '--sequence', 'alpha')['closure']['closed']
    assert cli('status', '--sequence', 'beta')['closure']['closed']
    overview = cli('status')
    assert {row['task'] for row in overview['review']} == {'01.01', '03.01', '07.01'}

    expected_sequences['gamma'] = ['01.01', '03.01', '05.04']
    expected_dispositions.update({'01.01': 'planned', '03.01': 'planned'})
    accepted('fresh-delivery-commitment', request=dict(
        targets=['01.01', 'alias-03.01'], source={'01.01': None, '03.01': None},
        destination='gamma', position=0, request_id='qualification:reenter',
        planning=dict(targets=['01.01', '03.01'], disposition='planned', reason='Choose a fresh delivery.'),
        actions=dict(acknowledge_gates=['G01.1'])))
    observed = worker('inspect')
    assert observed['state']['current'] is None and '03.01' not in observed['state']['deferrals']
    assert observed['sequences']['alpha'] == ['G01.1'], 'old commitment position revived'

    expected_sequences['gamma'] = ['01.01', '03.01']
    expected_dispositions['05.04'] = 'rejected'
    accepted('reject-delivery-member', request=dict(
        targets=['05.04'], source={'05.04': dict(sequence='gamma', position=2)},
        destination=None, position=None, request_id='qualification:reject',
        planning=dict(targets=['05.04'], disposition='rejected', reason='Retain the explicit decision.')))
    overview = cli('status')
    assert {row['task'] for row in overview['rejected']} == {'05.04', '07.02'}
    assert cli('status', 'alias-05.04')['disposition'] == 'rejected'

    expected_sequences['delta'] = ['05.01', '06.01', '05.04']
    expected_dispositions['05.04'] = 'planned'
    result, args = accepted('reconsider-with-fresh-placement', request=dict(
        targets=['alias-05.04'], source={'05.04': None}, destination='delta', position=2,
        request_id='qualification:reconsider', planning=dict(
            targets=['05.04'], disposition='planned', reason='New evidence justifies a fresh commitment.')))
    before = snapshot(project)
    retry = cli('move', *args)
    assert retry['already_applied'] and not retry['changed']
    assert retry['operation_id'] == result['operation_id'] and retry['effects_basis'] == 'retained_receipt'
    assert snapshot(project) == before
    noop = cli('move', '05.04', '--source', '05.04=delta:2', '--to', 'delta', '--position', '2')
    assert not noop['changed'] and snapshot(project) == before

    rejected('invalid-mixed-batch', '05.04', '99.99', '--source', '05.04=delta:2',
             '--source', '99.99=none', '--to', 'gamma', '--position', '2', code='unknown_identity')
    rejected('closed-destination-without-consent', '05.04', '--source', '05.04=delta:2',
             '--to', 'beta', '--position', '1', '--reason', 'Review the changed destination claim.',
             code='conflict', reason='reconciliation_required')

    # Real CLI history retains the old successful cycle and note beside the
    # explicit correction. Decisions have their own append order and reasons.
    history = cli('status', 'alias-01.01', '--history')
    assert not history['complete']
    assert [event['operation'] for event in history['history']] == ['done', 'note', 'reopen']
    assert [event['reason'] for event in history['planning_history']] == [
        'Withdraw commitments for explicit review.', 'Choose a fresh delivery.']
    history = cli('status', 'alias-05.04', '--history')
    assert [event['operation'] for event in history['history']] == ['note']
    assert [event['reason'] for event in history['planning_history']] == [
        'Retain the explicit decision.', 'New evidence justifies a fresh commitment.']
    final = invariant()
    assert len(final['state']['planning_events']) == len(original['planning_events']) + 4
    assert len(final['state']['lifecycle']) == len(original['lifecycle']) + 1
    assert len(final['state']['deferral_events']) == len(original['deferral_events']) + 1
    assert cli('status', '--sequence', 'beta')['closure']['closed']
    assert not cli('status', '--sequence', 'alpha')['closure']['closed']
    for name in ('TODO.md', 'Full Pending.md', 'Full Complete.md'):
        assert (project / name).is_file(), name
    return dict(passed=True, project=str(project), move_origin=initial['move_origin'],
                phases=phases, refusals=refusals, records=records,
                preserved_completion_cycles=len(original['completions']),
                preserved_notes=len(original['notes']), prior_decisions=len(original['planning_events']),
                final_sequences=final['sequences'], successful_transfers=len(transfers))


if __name__ == '__main__':
    assert len(sys.argv) == 3 and sys.argv[1] in ('create', 'inspect')
    function = create_project if sys.argv[1] == 'create' else inspect_project
    print(json.dumps(function(Path(sys.argv[2])), ensure_ascii=True, sort_keys=True))

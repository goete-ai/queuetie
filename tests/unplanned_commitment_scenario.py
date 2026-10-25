"""Connected 26.02 CLI workflow reused by source, wrappers and installed wheel.

Only native fixture construction and detached inspection use the selected
interpreter. All commitment changes, previews, refusals and retries use its
actual public executable, with no source path injected into installed mode.
"""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys


def inspect_project(root):
    from disposition_storage_support import forbid_providers
    with forbid_providers():
        import queuetie.commitments
        from queuetie.tracker import Tracker
        tracker = Tracker(root)
        return dict(operation_origin=str(Path(queuetie.commitments.__file__).resolve()),
                    definitions={ident: dict(description=task.description, title=task.title,
                                    parent=task.parent, group=task.group,
                                    metadata={k: v for k, v in task.metadata.items() if k != 'disposition'})
                                 for ident, task in tracker.tasks.items()},
                    dispositions={i: t.disposition for i, t in tracker.tasks.items()},
                    sequences={n: list(s.items) for n, s in tracker.sequences.items()},
                    state=tracker.state, done=sorted(tracker.done))


def create_project(root):
    from disposition_storage_support import PAIR, forbid_providers
    from queuetie.operations import initialize, add_task, change_state, done_task
    from queuetie.sequence_ops import change_sequence
    from queuetie.notes import note_task
    with forbid_providers():
        initialize(root)
        for ident in ('01.01', '01.02', '01.03', '02.01', 'G01.1'):
            add_task(root, ident, title='Retain café ' + ident,
                     description='Exact definition.  \n\nPreserve 雪.',
                     aliases=['alias-' + ident], labels=['review'], model_override=deepcopy(PAIR))
        change_sequence(root, 'add', 'old', title='Old delivery', items=['01.01', '01.02', '01.03', 'G01.1'])
        change_sequence(root, 'add', 'new', title='Fresh delivery', items=['02.01'])
        note_task(root, '01.01', message='Native observation retained.')
        done_task(root, '01.01', message='Real successful implementation retained.')
        change_state(root, 'select', ident='01.02')
        change_state(root, 'defer', ident='01.03', indefinite=True, reason='Current explicit hold')
    return inspect_project(root)


def snapshot(root):
    return {str(p.relative_to(root)): (p.read_bytes(), p.stat().st_mtime_ns, p.stat().st_mode & 0o777)
            for p in root.rglob('*') if p.is_file()}


def run_scenario(command, python, root, *, env, fixtures=None, first_timeout=120):
    """`first_timeout` bounds the command's first run, which may be the first
    execution of an installed entry point (44.08)."""
    root = Path(root)
    root.mkdir(parents=True)
    project = root / 'commitment review café'
    fixtures = Path(fixtures or Path(__file__).parent)
    driver = fixtures / Path(__file__).name
    command = list(map(str, command))
    first_runs = [first_timeout]
    records, refusals, decisions = [], [], []

    def process(argv, stdin=None):
        argv = list(map(str, argv))
        launched = argv[:len(command)] == command
        result = subprocess.run(argv, cwd=root, env=env, input=stdin, text=True, encoding='utf-8',
                                capture_output=True, timeout=first_runs.pop() if launched and first_runs else 120)
        records.append(dict(argv=argv, exit_code=result.returncode))
        return result

    def worker(mode):
        result = process([python, '-B', driver, mode, project])
        assert result.returncode == 0 and not result.stderr, (records[-1], result.stdout, result.stderr)
        return json.loads(result.stdout)

    def cli(*words, expected=0, stdin=None):
        result = process([*command, '--root', project, *words, '--json'], stdin)
        assert result.returncode == expected, (records[-1], result.stdout, result.stderr)
        assert not (result.stderr if expected == 0 else result.stdout), (result.stdout, result.stderr)
        data = json.loads(result.stdout if expected == 0 else result.stderr)
        assert {k: data[k] for k in ('schema_version', 'command', 'exit_code', 'ok')} == dict(
            schema_version=1, command=words[0], exit_code=expected, ok=expected == 0), data
        return data['data' if expected == 0 else 'error']

    def refuse(name, *words):
        before = snapshot(project)
        error = cli(*words, expected=2)
        assert snapshot(project) == before, (name, 'refusal wrote files')
        refusals.append(name)
        return error

    initial = worker('create')
    journal = (project / 'DONE.md').read_bytes()
    retained = initial['state']

    def invariant():
        data = worker('inspect')
        assert data['definitions'] == initial['definitions'], 'identity or authored definition changed'
        assert data['operation_origin'] == initial['operation_origin']
        for key in ('notes', 'completions', 'selections'):
            assert data['state'][key] == retained[key], ('history changed', key)
        for key in ('deferral_events', 'lifecycle'):
            assert data['state'][key][:len(retained.get(key, []))] == retained.get(key, [])
        assert (project / 'DONE.md').read_bytes() == journal, 'planning manufactured a completion'
        assert data['done'] == []
        assert data['state']['current'] is None and not data['state']['deferrals']
        assert len(data['state']['planning_events']) == len(decisions)
        for event, decision in zip(data['state']['planning_events'], decisions):
            assert event['operation_id'] == decision['operation_id'] and not event['completion_evidence']
        cli('check', '--generated', '--strict-evidence')
        return data

    def accept(words, stdin=None):
        before = snapshot(project)
        preview = cli(*words, '--dry-run', stdin=stdin)
        assert preview['can_apply'] and preview['changed'] and len(preview['revision']) == 64
        assert snapshot(project) == before and preview['event'] is None
        result = cli(*words, '--expected-revision', preview['revision'], stdin=stdin)
        assert result['changed'] and not result['completion_evidence']
        assert result['changes'] == preview['changes'] and result['placement'] == preview['placement']
        decisions.append(result)
        invariant()
        before = snapshot(project)
        retry = cli(*words, '--expected-revision', preview['revision'], stdin=stdin)
        assert retry['already_applied'] and retry['operation_id'] == result['operation_id']
        assert snapshot(project) == before
        return result

    reason = root / 'withdraw reason.txt'
    reason.write_text('Review the explicit delivery batch.\n', encoding='utf-8')
    base = ['disposition', '01.03', '--also', 'alias-01.01', '01.02', '--to', 'unplanned', '--reason-file', str(reason)]
    before = snapshot(project)
    preview = cli(*base, '--dry-run')
    assert not preview['can_apply'] and snapshot(project) == before
    assert preview['required_actions'] == dict(clear_selection=['01.02'], cancel_deferrals=['01.03'],
        detach=['01.03', '01.01', '01.02'], acknowledge_gates=['G01.1'], reopen=['01.01']), preview['required_actions']
    refuse('missing-consent', *base)
    withdraw = base + ['--clear-selection', '01.02', '--cancel-deferral', '01.03',
                      '--detach-from-sequence', '01.03', '01.02', '01.01', '--reopen', '01.01',
                      '--acknowledge-gate', 'G01.1', '--request-id', 'public:withdraw']
    refuse('stale-incomplete-preview', *withdraw, '--expected-revision', preview['revision'])
    accept(withdraw)
    data = invariant()
    assert data['sequences']['old'] == ['G01.1']
    assert all(data['dispositions'][i] == 'unplanned' for i in ('01.01', '01.02', '01.03'))
    for verb in ('select', 'defer', 'done'):
        extra = ['-m', 'No false completion'] if verb == 'done' else ['--reason', 'Not planning']
        refuse('unplanned-' + verb, verb, '01.02', *extra)
    before = snapshot(project)
    cli('plan')
    assert snapshot(project) == before
    refuse('missing-placement', 'disposition', '01.02', '--to', 'planned', '--reason', 'New delivery')
    planned = ['disposition', '01.02', '--also', '01.01', '01.03', '--to', 'planned',
               '--in-sequence', 'new', '--before-item', '02.01', '--acknowledge-gate', 'G01.1',
               '--reason-file', '-', '--request-id', 'public:plan']
    accept(planned, stdin='Fresh explicit commitment.\n')
    data = invariant()
    assert data['sequences']['new'] == ['01.02', '01.01', '01.03', '02.01']
    assert data['sequences']['old'] == ['G01.1']
    refuse('stale-old-retry', *withdraw)
    before = snapshot(project)
    unchanged = cli('disposition', '01.02', '--to', 'planned')
    assert not unchanged['changed'] and snapshot(project) == before
    refuse('same-state-not-move', 'disposition', '01.02', '--to', 'planned', '--group-only')
    refuse('rejection-is-separate', 'disposition', '01.02', '--to', 'rejected', '--reason', 'Separate scope')
    cli('sync')
    invariant()
    return dict(passed=True, operation_origin=initial['operation_origin'], commands=records,
                decisions=len(decisions), refusals=refusals, native_completion_cycles=len(retained['completions']),
                journal_preserved=True, definitions_preserved=True, fresh_order=data['sequences']['new'])


if __name__ == '__main__':
    mode, root = sys.argv[1:]
    print(json.dumps(create_project(Path(root)) if mode == 'create' else inspect_project(Path(root)), ensure_ascii=True))

"""One native unplanned intake workflow, reused by actual CLI installations.

All creation, editing, notes, completion of the original delivery, validation,
and import adoption use the supplied public command. The selected interpreter
only supplies detached inspection, with provider execution explicitly forbidden.
"""
import json
from pathlib import Path
import subprocess
import sys


RAW_PAIR = {'provider': 'uninstalled-capture-provider',
            'spec': '  Preserve café\u0301 雪\r\n\t${MODEL} 🧠  '}
EMPTY_MEMBERSHIP = {'group_gates': [], 'sequence': None}


def inspect_project(root):
    from disposition_storage_support import forbid_providers
    with forbid_providers():
        import queuetie.operations
        from queuetie.tracker import Tracker
        tracker = Tracker(root)
        return dict(operation_origin=str(Path(queuetie.operations.__file__).resolve()),
                    definitions={ident: dict(description=task.description, metadata=task.metadata,
                                             parent=task.parent, done=task.done, title=task.title)
                                 for ident, task in tracker.tasks.items()},
                    state=tracker.state)


def snapshot(root):
    return {str(path.relative_to(root)): (path.read_bytes(), path.stat().st_mtime_ns,
                                        path.stat().st_mode & 0o777)
            for path in root.rglob('*') if path.is_file()}


def run_scenario(command, python, root, *, env, fixtures=None, first_timeout=120):
    """`first_timeout` bounds the command's first run, which may be the first
    execution of an installed entry point (44.08)."""
    root = Path(root)
    root.mkdir(parents=True)
    project = root / 'captured review café'
    home = root / 'isolated home'
    home.mkdir(mode=0o700)
    env = dict(env, HOME=str(home), XDG_CONFIG_HOME=str(home / 'config'),
               XDG_STATE_HOME=str(home / 'state'))
    fixtures = Path(fixtures or Path(__file__).parent)
    driver = fixtures / Path(__file__).name
    command = list(map(str, command))
    first_runs = [first_timeout]
    records, refusals, captured = [], [], []

    def process(argv, *, stdin=None):
        argv = list(map(str, argv))
        launched = argv[:len(command)] == command
        result = subprocess.run(argv, cwd=root, env=env, input=stdin, text=True, encoding='utf-8',
                                capture_output=True, timeout=first_runs.pop() if launched and first_runs else 120)
        records.append(dict(argv=argv, exit_code=result.returncode))
        return result

    def cli(*args, expected=0, stdin=None, target=None):
        result = process([*command, '--root', target or project, *args, '--json'], stdin=stdin)
        assert result.returncode == expected, (records[-1], result.stdout, result.stderr)
        assert not (result.stderr if expected == 0 else result.stdout), (result.stdout, result.stderr)
        assert 'Traceback' not in result.stdout + result.stderr
        envelope = json.loads(result.stdout if expected == 0 else result.stderr)
        assert {key: envelope[key] for key in ('schema_version', 'command', 'ok', 'exit_code')} == dict(
            schema_version=1, command=args[0], ok=expected == 0, exit_code=expected), envelope
        return envelope['data' if expected == 0 else 'error']

    def inspect(target=None):
        result = process([python, '-B', driver, 'inspect', target or project])
        assert result.returncode == 0 and not result.stderr, (records[-1], result.stdout, result.stderr)
        return json.loads(result.stdout)

    def refused(name, *args, code='conflict'):
        before = snapshot(project)
        error = cli(*args, expected=2)
        assert error['code'] == code, error
        assert snapshot(project) == before, (name, 'refusal changed files')
        refusals.append(dict(name=name, code=error['code']))
        return error

    def capture(*args, **options):
        row = cli('add', *args, '--disposition', 'unplanned', **options)
        assert row['disposition'] == 'unplanned' and not row['complete'] and not row['selectable'], row
        assert row['delivery_membership'] == EMPTY_MEMBERSHIP, row
        assert row['planning_decision']['kind'] == 'creation', row
        assert row['planning_decision']['completion_evidence'] is False, row
        captured.append(row['task'])
        return row

    cli('init', '--optional-group', '90')
    original_empty_done = (project / 'DONE.md').read_bytes()
    description = root / 'intake description.md'
    description.write_text('Intake café 雪.  \n\nKeep this in review.', encoding='utf-8')
    reason = root / 'intake reason.txt'
    reason.write_text('  Native intake requires no delivery promise.  \n', encoding='utf-8')
    idea = capture('05.001', '--title', 'Retained idea café', '--description-file', description,
                   '--reason-file', reason, '--aliases', 'idea', '--labels', 'Research', 'review',
                   '--model-provider', RAW_PAIR['provider'], '--model-spec', RAW_PAIR['spec'],
                   '--model-validation', 'skip', '--priority', '0')
    assert idea['model_override'] == RAW_PAIR
    assert idea['planning_decision']['reason'] == 'Native intake requires no delivery promise.'
    auto = capture('--title', 'Automatically allocated review')
    assert auto['task'] == '01.01', auto
    assert (project / 'DONE.md').read_bytes() == original_empty_done
    plan = cli('plan')
    assert plan['forecast'] == [] and plan['queue_status'] == 'no-planned-work', plan
    assert cli('next')['task'] is None
    for name in ('plan', 'next'):
        result = process([*command, '--root', project, name, '--id', '--include-optional'])
        assert result.returncode == 0 and result.stdout == 'no_task\n' and not result.stderr

    # The delivered scope is real native history before later review is captured
    # under that same numeric group and organizational parent.
    parent = cli('add', '10.01', '--title', 'Actually implemented parent', '--aliases', 'parent',
                 '--unit', 'delivered-unit')
    assert parent['disposition'] == 'planned'
    cli('add', 'G10.1', '--title', 'Accepted original scope')
    cli('add', '--sequence', 'delivered', '--title', 'Completed original delivery',
        '--items', '10.01', 'G10.1')
    cli('done', '10.01', '--message', 'The original implementation passed.')
    cli('done', 'G10.1', '--message', 'The original delivery acceptance passed.')
    original = inspect()
    original_journal = (project / 'DONE.md').read_bytes()
    original_closure = cli('status', '--sequence', 'delivered')['closure']
    assert original_closure['closed']
    grouped = capture('--group', '10', '--title', 'Review in a closed numeric group')
    child = capture('--parent', 'parent', '--title', 'Organizational child only', '--aliases', 'child')
    assert grouped['task'] == '10.02' and child['task'] == '10.01.01'
    assert child['parent'] == '10.01'
    first = capture('--group', '90', '--title', 'Optional review unit first', '--unit', 'review-unit')
    second = capture('--group', '90', '--title', 'Optional review unit second', '--unit', 'review-unit')
    assert (first['task'], second['task']) == ('90.01', '90.02')

    refused('delivery-placement', 'add', '11.01', '--title', 'Contradictory delivery',
            '--disposition', 'unplanned', '--in-sequence', 'delivered', code='invalid_arguments')
    refused('gate-object', 'add', 'G11.1', '--title', 'Contradictory gate', '--disposition', 'unplanned',
            code='invalid_arguments')
    refused('mixed-unit', 'add', '11.01', '--title', 'Contradictory unit', '--disposition', 'unplanned',
            '--unit', 'delivered-unit', code='invalid_data')
    refused('attach-review', 'edit', '--sequence', 'delivered', '--items', '10.01', 'G10.1', 'idea')
    for ident in ('idea', '90.01'):
        refused('select-' + ident, 'select', ident, '--reason', 'Override priority', '--include-optional')
        refused('defer-' + ident, 'defer', ident, '--reason', 'Cannot emulate capture with a wait',
                '--indefinite', '--include-optional')
        refused('done-' + ident, 'done', ident, '--message', 'Cannot claim implementation', '--include-optional')
    refused('force-does-not-commit', 'select', 'idea', '--force', code='invalid_arguments')

    error = refused('missing-required-provider', 'add', '06.01', '--title', 'Provider policy refusal',
                    '--disposition', 'unplanned', '--model-provider', RAW_PAIR['provider'],
                    '--model-spec', RAW_PAIR['spec'], '--model-validation', 'required',
                    code='model_validation_failed')
    assert error['details']['publication'] == 'not-started'
    allowed = capture('06.01', '--title', 'Auto policy retains raw missing-provider request',
                      '--model-provider', RAW_PAIR['provider'], '--model-spec', RAW_PAIR['spec'],
                      '--model-validation', 'auto')
    outcome, = allowed['model_validation']['results']
    assert outcome['model_resolution']['reason'] == 'provider_missing'
    assert allowed['model_override'] == RAW_PAIR

    pre_edit = inspect()
    cli('edit', 'idea', '--description-file', '-', '--labels', 'reviewed', '--priority', '0',
        '--parent', 'parent', stdin='Edited intake café.\n\nStill in review.')
    cli('note', 'idea', '--message', 'Progress observation is not an implementation commitment.')
    cli('note', 'child', '--message', 'Parent grouping remains organizational.')
    updated = inspect()
    assert updated['state']['planning_events'] == pre_edit['state']['planning_events']
    assert updated['definitions']['05.001']['metadata']['model_override'] == RAW_PAIR
    assert updated['definitions']['05.001']['parent'] == '10.01'
    assert updated['definitions']['05.001']['description'] == 'Edited intake café.\n\nStill in review.'
    assert updated['state']['completions'] == original['state']['completions']
    assert updated['state'].get('lifecycle', []) == original['state'].get('lifecycle', [])
    assert (project / 'DONE.md').read_bytes() == original_journal
    assert cli('status', '--sequence', 'delivered')['closure'] == original_closure
    inventory = cli('status', '--disposition', 'unplanned', '--include-optional')
    assert {row['task'] for row in inventory['items']} == set(captured)
    for ident in captured:
        row = cli('status', ident)
        assert not row['complete'] and not row['selectable'] and row['delivery_membership'] == EMPTY_MEMBERSHIP
    history = cli('status', 'idea', '--history')
    assert len(history['planning_history']) == 1 and history['planning_history'][0]['kind'] == 'creation'
    assert history['history'][0]['operation'] == 'note'
    assert cli('next', '--include-optional')['task'] is None

    # A genuine planned hold remains the only advisory fallback candidate.
    cli('add', '20.01', '--title', 'Actual future planned delivery', '--priority', '1000')
    cli('defer', '20.01', '--reason', 'Explicit external wait', '--indefinite')
    forecast = cli('plan', '--include-optional')['forecast']
    assert len(forecast) == 1 and forecast[0]['tasks'] == ['20.01'] and forecast[0]['fallback']
    blocked = cli('next', '--include-optional', expected=2)
    assert blocked['details']['task'] == '20.01' and blocked['details']['selection_status'] == 'deferred'
    cli('check', '--generated', '--strict-evidence')

    # Init adopts the actual exported catalogue, state and journal. It must not
    # synthesize another creation event or lose the native notes and raw request.
    final = inspect()
    imported = root / 'imported capture and evidence'
    imported.mkdir()
    names = ('TASKS.md', 'task-state.json', 'DONE.md', 'task-policy.json')
    for name in names:
        (imported / name).write_bytes((project / name).read_bytes())
    original_import = {name: (imported / name).read_bytes() for name in names}
    cli('init', target=imported)
    adopted = inspect(imported)
    assert adopted == final
    assert {name: (imported / name).read_bytes() for name in names} == original_import
    cli('check', '--generated', '--strict-evidence', target=imported)
    repeated = snapshot(imported)
    cli('init', target=imported)
    assert snapshot(imported) == repeated
    assert (project / 'DONE.md').read_bytes() == original_journal
    assert all(not final['definitions'][ident]['done'] for ident in captured)
    assert len(final['state']['planning_events']) == len(captured)
    return dict(passed=True, task='26.01', captured=captured, refusals=refusals, commands=records,
                operation_origin=final['operation_origin'], import_preserved=True,
                original_gate_closed=True, preserved_completion_cycles=len(original['state']['completions']),
                preserved_notes=len(final['state']['notes']),
                model_policies=['skip', 'required', 'auto'])


if __name__ == '__main__':
    if len(sys.argv) != 3 or sys.argv[1] != 'inspect':
        raise SystemExit('usage: unplanned_capture_scenario.py inspect PROJECT')
    print(json.dumps(inspect_project(Path(sys.argv[2])), ensure_ascii=False))

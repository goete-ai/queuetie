"""38.05 connected scope-history scenario in source or installed Python.

Runs the maintained example (public API only), then the CLI: report and
baseline parity with the API, read-only reports, an interrupted publication
caught up by sync, an interrupted baseline recorded by its exact retry key, and
legacy adoption of a recorded Plymux catalogue. The CLI runs through
QUEUETIE_SCOPE_CLI (a JSON argv prefix, for example a launcher) or, by
default, the same interpreter's `-m queuetie`.
"""
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from unittest import mock


def files(root):
    return {p.relative_to(root).as_posix(): (p.read_bytes(), p.stat().st_mtime_ns)
            for p in root.rglob('*') if p.is_file() and not p.name.endswith('.lock')}


def exercise(directory, example_path, fixture):
    import queuetie.api as api
    import queuetie.operations as operations
    directory = Path(directory).resolve()
    directory.mkdir(parents=True)
    spec = importlib.util.spec_from_file_location('maintained_scope_history', example_path)
    example = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(example)
    project = example.initialize(directory / 'history café')
    root = Path(project.root)
    maintained = example.execute(project)
    assert maintained['passed'], maintained
    prefix = json.loads(os.environ['QUEUETIE_SCOPE_CLI']) if 'QUEUETIE_SCOPE_CLI' in os.environ \
        else [sys.executable, '-B', '-m', 'queuetie']
    commands = []

    def cli(*args, at=None, expected=0, json_mode=True):
        process = subprocess.run([*prefix, '--root', str(at or root), *args, *(['--json'] if json_mode else [])],
                                 cwd=directory, capture_output=True, text=True, encoding='utf-8', timeout=120)
        commands.append(dict(arguments=list(args), exit_code=process.returncode))
        assert process.returncode == expected, (args, process.stdout, process.stderr)
        if not json_mode:
            return process.stdout if expected == 0 else process.stderr
        envelope = json.loads(process.stdout if expected == 0 else process.stderr)
        assert envelope['ok'] == (expected == 0)
        return envelope['data' if expected == 0 else 'error']

    # 1. CLI and API agree, and reports never write.
    before = files(root)
    options = dict(since='review-1', labels=['ui'], milestones=['parser'], releases=['v1'], project=True)
    report = cli('baseline', 'report', '--since', 'review-1', '--label', 'ui', '--milestone', 'parser',
                 '--release', 'v1', '--project')
    assert report == project.capture().scope_report(**options).data, 'CLI and API reports differ'
    assert cli('baseline', 'list', '--all') == project.capture().baseline_status(include_retired=True).data
    human = cli('baseline', 'report', '--since', 'review-1', '--project', json_mode=False)
    assert 'nothing earlier is known' in human
    cli('baseline', 'report', '--since-time', '2000-01-01', expected=2, json_mode=False)
    assert files(root) == before, 'reports wrote files'

    # 2. An interrupted publication (catalogue written, state not) is caught up by sync.
    def stop_after_catalogue(path, text):
        original(path, text)
        if path.name == 'TASKS.md':
            raise OSError('injected interruption after the catalogue')
    original = operations.atomic_write
    with mock.patch.object(operations, 'atomic_write', side_effect=stop_after_catalogue):
        try:
            project.command('edit_task', dict(ident='01.04', changes={'add_labels': ['core']}))
        except api.ApiError:
            pass
        else:
            raise AssertionError('interruption was not injected')
    warnings = {w['code'] for w in cli('check')['warnings']}
    assert 'unrecorded-scope-change' in warnings, warnings
    assert cli('baseline', 'report', '--label', 'core')['unrecorded_changes'] == 1
    cli('sync')
    caught = cli('baseline', 'report', '--from-position', str(maintained['position']), '--label', 'core',
                 '--identities')
    core = caught['scopes'][0]['added']
    assert core['identities'] == ['01.04'] and core['causes']['01.04']['operation'] == 'unattributed'
    assert caught['unrecorded_changes'] == 0
    assert 'unrecorded-scope-change' not in {w['code'] for w in cli('check')['warnings']}

    # 3. An interrupted baseline record leaves nothing; its exact retry records it once.
    def stop_before_state(path, text):
        if path.name == 'task-state.json':
            raise OSError('injected interruption before the state')
        original(path, text)
    with mock.patch.object(operations, 'atomic_write', side_effect=stop_before_state):
        try:
            project.command('record_baseline', dict(name='review-2', request_id='scenario:review-2'))
        except api.ApiError:
            pass
        else:
            raise AssertionError('interruption was not injected')
    assert cli('baseline', 'list')['baselines'] == []
    cli('baseline', 'record', 'review-2', '--request-id', 'scenario:review-2')
    again = cli('baseline', 'record', 'review-2', '--request-id', 'scenario:review-2')
    assert again['already_applied'] and [b['name'] for b in cli('baseline', 'list')['baselines']] == ['review-2']
    assert cli('check', '--generated', '--strict-evidence')['result'] == 'ok'

    # 4. A recorded legacy catalogue adopts history at its first membership change.
    legacy = directory / 'adopted plymux'
    legacy.mkdir()
    for name in ('TASKS.md', 'TODO.md', 'DONE.md', 'task-state.json'):
        shutil.copy2(Path(fixture) / name, legacy / name)
    cli('init', '--optional-group', '13', at=legacy)
    unknown = cli('baseline', 'report', at=legacy)
    assert unknown['history_id'] is None and 'Nothing earlier' in unknown['notice']
    done = sum(row['complete'] for row in cli('status', '--all', '--limit', '1000', at=legacy)['items']
               if row['state'] != 'removed')
    cli('edit', '06.99', '--also', '06.100', '--add-labels', 'review', at=legacy)
    adopted = cli('baseline', 'report', '--project', '--label', 'review', at=legacy)
    project_row, review = adopted['scopes']
    before_observation = project_row['completed_before_observation']
    assert before_observation['tasks'] + before_observation['gates'] == done
    assert project_row['completed'] == dict(tasks=0, gates=0, cycles=0)
    assert review['added']['tasks'] == 2 and review['since']['members'] == dict(tasks=0, gates=0)
    assert cli('check', at=legacy)['result'] == 'ok'
    origins = {name: module.__file__ for name, module in sorted(sys.modules.items())
               if name.startswith('queuetie') and getattr(module, '__file__', None)}
    return dict(passed=True, python=sys.version, executable=sys.executable, api_origin=api.__file__,
                origins=origins, cli=prefix, example=str(example_path), example_result=maintained,
                commands=commands, adopted_completed_before_observation=done,
                phases=['maintained-public-api-example', 'cli-api-parity-read-only',
                        'interrupted-publication-caught-up', 'interrupted-baseline-retried', 'legacy-adoption'])


def run_scenario(python, directory, *, env, scenario=None, example=None, fixture=None):
    scenario = Path(scenario or Path(__file__).resolve())
    example = Path(example or scenario.parents[1] / 'docs/examples/scope_history.py')
    fixture = Path(fixture or scenario.parent / 'fixtures/plymux')
    result = subprocess.run([str(python), '-B', str(scenario), str(directory), str(example), str(fixture)],
                            cwd=Path(directory).parent, env=env, capture_output=True, text=True,
                            encoding='utf-8', timeout=600)
    assert result.returncode == 0, result.stdout + result.stderr
    assert not result.stderr, result.stderr
    return json.loads(result.stdout)


if __name__ == '__main__':
    print(json.dumps(exercise(sys.argv[1], sys.argv[2], sys.argv[3]), ensure_ascii=True))

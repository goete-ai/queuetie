"""Explicit batch editing through the ordinary source/wrapper/installed CLI."""
from __future__ import annotations
import json
import os
from pathlib import Path
import subprocess


def run_scenario(command, root, *, env=None):
    root = Path(root)
    root.mkdir(parents=True, exist_ok=False)
    environment = dict(os.environ if env is None else env)
    records = []

    def run(*args, expected=0, text=None):
        argv = [*map(str, command), '--root', str(root), *args, '--json']
        result = subprocess.run(argv, cwd=root, env=environment, input=text, text=True,
                                encoding='utf-8', capture_output=True, timeout=90)
        records.append(dict(argv=argv, expected=expected, exit_code=result.returncode,
                            stdout=result.stdout, stderr=result.stderr))
        assert result.returncode == expected, records[-1]
        row = json.loads(result.stdout if expected == 0 else result.stderr)
        assert row['schema_version'] == 1 and row['command'] == args[0]
        if expected == 0:
            assert not result.stderr or args[0] == 'init' and all(
                line.startswith('queuetie: creating virtual environment at ') for line in result.stderr.splitlines())
        else:
            assert not result.stdout
        return row['data'] if row['ok'] else row['error']

    def files():
        return {str(p.relative_to(root)): (p.read_bytes(), p.stat().st_mtime_ns)
                for p in root.rglob('*') if p.is_file() and p.name != '.task-state.lock'}

    run('init', '--tasks-file', 'planning/Work.md', '--todo-file', 'views/Next.md',
        '--done-file', 'history/Done.md', '--state-file', '.qt/state.json', '--optional-group', '90')
    journal = root / 'history/Done.md'
    journal.write_bytes(journal.read_bytes() + b'\nHandwritten history remains unchanged.\n')
    config = root / 'queuetie.toml'
    config.write_text(config.read_text().replace('forecast_length = 10', 'forecast_length = 2'))
    for ident in ['01.01', '01.02', '01.03', '02.01', '90.01']:
        run('add', ident, '--title', 'Original ' + ident, '--description', 'Keep ' + ident)
    run('add', '--sequence', 'delivery', '--title', 'Sequential work', '--items', '01.01', '01.02')
    run('add', 'G01.1', '--title', 'Group acceptance')
    run('note', '01.01', '-m', 'Preserve this observation.')
    run('select', '01.01')
    run('defer', '01.03', '--reason', 'Explicit wait')
    before = files()
    preview = run('edit', '01.01', '--also', '01.02', '--priority', '4', '--dry-run')
    assert preview['tasks'] == ['01.01', '01.02']
    assert set(preview['fields']) == {'01.01', '01.02'}
    assert files() == before
    applied = run('edit', '01.01', '--also', '01.02', '--priority', '4')
    assert applied['tasks'] == preview['tasks']
    assert all(i['priority'] == 4 for i in applied['items'])
    assert files()['.qt/state.json'] == before['.qt/state.json']
    assert files()['history/Done.md'] == before['history/Done.md']
    before = files()
    assert run('edit', '01.01', '--also', '99.99', '--priority', '2', expected=2)['code'] == 'unknown_identity'
    assert files() == before
    assert run('edit', '01.01', '--also', '01.01', '--priority', '2', expected=2)['code'] == 'invalid_arguments'
    assert files() == before
    assert run('edit', '01.01', '--also', '01.02', '--after', '01.02', expected=2)['code'] == 'invalid_data'
    assert files() == before
    run('edit', '01.01', '--also', '01.02', '--description-file', '-', text='One shared acceptance criterion: 雪.\n')
    assert run('status', '01.02')['description'] == 'One shared acceptance criterion: 雪.'
    run('edit', '01.01', '--also', '90.01', '--priority', '9')
    assert run('status', '90.01')['status'] == 'excluded'
    # Editing completed claims is not implicit permission to reopen them.
    for ident in ['01.01', '01.02', '01.03', 'G01.1']:
        run('done', ident, '-m', 'Explicit evidence for ' + ident)
    evidence = journal.read_bytes()
    before = files()
    assert run('edit', '01.01', '--also', '01.02', '--requires', '02.01', expected=2)['code'] == 'unmet_prerequisites'
    assert files() == before
    impact = run('reopen', '01.01', '--reason', 'Add new scope', '--dry-run')
    assert set(impact['required_also']) == {'01.02', 'G01.1'}
    assert not impact['can_apply']
    run('reopen', '01.01', '--reason', 'Add new scope', '--also', '01.02', 'G01.1')
    run('edit', '01.01', '--also', '01.02', '--requires', '02.01')
    assert journal.read_bytes() == evidence
    assert run('status', '01.01')['status'] == 'blocked'
    assert run('status', '01.03')['complete']
    run('remove', '90.01')
    before = files()
    assert run('edit', '01.01', '--also', '90.01', '--priority', '1', expected=2)['code'] == 'conflict'
    assert files() == before
    run('restore', '90.01', '--include-optional')
    run('edit', '01.01', '--also', '90.01', '--priority', '1')
    run('sync')
    run('check', '--generated', '--strict-evidence')
    history = run('status', '01.01', '--history')['history']
    assert [e['operation'] for e in history] == ['note', 'done', 'reopen']
    assert journal.read_bytes() == evidence
    assert run('status', '--sequence', 'delivery')['items'] == ['01.01', '01.02']
    return dict(passed=True, commands=len(records), records=records, explicit_sets_only=True,
                whole_request_validation=True, previews_preserve_inputs=True,
                notes_and_completion_evidence_preserved=True)

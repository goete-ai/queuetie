"""The same narrow label workflow for source, Bash wrapper and installed wheel."""
from __future__ import annotations
import json
import os
from pathlib import Path
import subprocess


def run_scenario(command, root, *, env=None):
    root = Path(root)
    root.mkdir(parents=True, exist_ok=False)
    records = []
    environment = dict(os.environ if env is None else env)

    def run(*args, expected=0):
        argv = [*map(str, command), '--root', str(root), *args, '--json']
        result = subprocess.run(argv, cwd=root, env=environment, text=True,
                                encoding='utf-8', capture_output=True, timeout=90)
        records.append(dict(argv=argv, exit_code=result.returncode, expected=expected,
                            stdout=result.stdout, stderr=result.stderr))
        assert result.returncode == expected, records[-1]
        envelope = json.loads(result.stdout if expected in (0, 1) else result.stderr)
        assert envelope['schema_version'] == 1 and envelope['command'] == args[0]
        if expected == 2:
            assert not result.stdout
            return envelope['error']
        assert envelope['ok'] is True
        return envelope['data']

    def files():
        return {str(p.relative_to(root)): (p.read_bytes(), p.stat().st_mtime_ns)
                for p in root.rglob('*') if p.is_file() and p.name != '.task-state.lock'}

    run('init', '--tasks-file', 'plan/Tasks.md', '--todo-file', 'views/Todo.md',
        '--done-file', 'history/Done.md', '--state-file', 'history/state.json', '--optional-group', '90')
    journal = root / 'history/Done.md'
    journal.write_bytes(journal.read_bytes() + b'\nHandwritten review notes stay intact.\n')
    first = run('add', '--title', 'Publish catalogue', '--labels', 'Catalogue-Writer', 'Cafe\u0301')['task']
    second = run('add', '--group', '02', '--title', 'Restore catalogue', '--labels', 'catalogue-writer')['task']
    run('add', '90.01', '--title', 'Optional reader', '--labels', 'reader')
    run('add', '--sequence', 'delivery', '--title', 'Delivery', '--items', first, second)
    run('note', first, '-m', 'Do not lose this observation.')
    run('select', first)
    run('defer', second, '--reason', 'Await independent review')
    before = files()
    forecast = run('plan')
    page = run('status', '--label', 'Catalogue-Writer', '--state', 'pending', '--limit', '1')
    assert page['matched'] == 2 and page['next_offset'] == 1
    assert page['items'][0]['labels'] == ['café', 'catalogue-writer']
    assert [i['task'] for i in run('status', '--label', 'catalogue-writer', '--offset', '1')['items']] == [second]
    assert files() == before
    preview = run('edit', first, '--also', second, '--labels', 'review', 'café', '--dry-run')
    assert preview['dependencies'] == {'added': [], 'removed': []}
    assert preview['eligibility_changes'] == [] and files() == before
    run('edit', first, '--also', second, '--labels', 'review', 'café')
    assert run('plan') == forecast
    for name in ('history/Done.md', 'views/Todo.md'):
        assert files()[name] == before[name]
    # Label changes are recorded only by scope history (38.02).
    unrecorded = lambda raw: {k: v for k, v in json.loads(raw).items() if k != 'scope_history'}
    assert unrecorded(files()['history/state.json'][0]) == unrecorded(before['history/state.json'][0])
    original = root / 'incoming.md'
    original.write_bytes(before['plan/Tasks.md'][0])
    differences = run('compare', str(original), expected=1)
    assert {i['task'] for i in differences['metadata_changes']} == {first, second}
    assert all(set(i['fields']) == {'labels'} for i in differences['metadata_changes'])
    assert not differences['definition_changes']
    assert run('status', '--label', 'not-present')['matched'] == 0
    before = files()
    assert run('edit', first, '--labels', '<invalid>', expected=2)['code'] == 'invalid_arguments'
    assert files() == before
    run('done', first, '-m', 'Verified catalogue publication.')
    completed_journal = journal.read_bytes()
    run('edit', '--sequence', 'delivery', '--items', second)
    run('remove', first, '--allow-done')
    archived = run('status', '--label', 'CAFÉ', '--state', 'removed')
    assert archived['matched'] == 1 and archived['items'][0]['task'] == first
    run('restore', first)
    run('reopen', first, '--reason', 'Recheck behavior')
    run('edit', first, '--labels')
    assert run('status', first)['labels'] == []
    assert run('status', first, '--history')['history'][0]['operation'] == 'note'
    assert run('status', second)['labels'] == ['café', 'review']
    assert run('status', '90.01')['status'] == 'excluded'
    assert journal.read_bytes() == completed_journal
    run('check', '--generated', '--strict-evidence')
    return dict(passed=True, commands=len(records), records=records,
                labels_never_changed_scheduling=True, handwritten_history_retained=True,
                archived_labels_restored=True, canonical_verbs_unchanged=True)

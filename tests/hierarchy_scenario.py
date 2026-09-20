"""Identical public-CLI hierarchy acceptance for source and isolated installed wheel."""
from __future__ import annotations
import json
from pathlib import Path
import subprocess


def run_scenario(command, root, *, env=None):
    root = Path(root)
    root.mkdir(parents=True)
    calls = []
    def run(*args, expected=0):
        completed = subprocess.run([*command, '--root', str(root), *args, '--json'],
                                   cwd=root, env=env, text=True, capture_output=True, timeout=30)
        assert completed.returncode == expected, (args, completed.stdout, completed.stderr)
        payload = json.loads(completed.stdout if expected == 0 else completed.stderr)
        assert payload['schema_version'] == 1 and payload['ok'] == (expected == 0), payload
        calls.append({'args': list(args), 'exit_code': completed.returncode})
        return payload['data'] if expected == 0 else payload['error']
    def snapshot():
        return {p.relative_to(root).as_posix(): (p.read_bytes(), p.stat().st_mtime_ns)
                for p in root.rglob('*') if p.is_file() and p.name != '.task-state.lock'}
    run('init', '--tasks-file', 'planning/TASKS.md', '--todo-file', 'views/QUEUE.md',
        '--done-file', 'history/DONE.md')
    run('add', '01.01', '--title', 'Parent café', '--aliases', 'ROOT')
    child = run('add', '02.77', '--title', 'Child 雪', '--parent', 'ROOT')
    grandchild = run('add', '--title', 'Grandchild', '--parent', '02.77')
    assert child['parent'] == '01.01' and not child['dependencies'], child
    assert grandchild['task'] == '02.77.01' and grandchild['depth'] == 2, grandchild
    before = snapshot()
    cycle = run('edit', 'ROOT', '--parent', '02.77.01', expected=2)
    assert cycle['details']['relationship'] == 'parent', cycle
    assert before == snapshot()
    before = snapshot()
    preview = run('edit', '02.77', '--clear-parent', '--dry-run')
    assert not preview['dependencies']['added'] and not preview['dependencies']['removed'], preview
    assert not preview['eligibility_changes'], preview
    assert before == snapshot()
    run('edit', '01.01', '--requires', '02.77')
    dependencies = run('status', '01.01', '--dependencies')
    assert dependencies['blockers'][0]['task'] == '02.77', dependencies
    # Opposite parent and dependency directions are allowed: these are two graphs.
    run('done', '02.77', '--message', 'Child completed independently.')
    assert run('status', '01.01')['state'] == 'pending'
    run('done', '01.01', '--message', 'Parent work independently accepted.')
    assert run('status', '02.77.01')['state'] == 'pending'
    run('edit', '02.77', '--clear-parent')
    tree = run('status', '--tree')
    assert tree['roots'] == ['01.01', '02.77'], tree
    assert [row['depth'] for row in tree['items']] == [0, 0, 1], tree
    before = snapshot()
    run('remove', '02.77', '--allow-done', expected=2)
    assert before == snapshot()
    run('edit', '01.01', '--requires')
    run('remove', '02.77', '02.77.01', '--allow-done')
    assert run('status', '02.77.01')['parent'] == '02.77'
    run('restore', '02.77')
    run('restore', '02.77.01')
    before = snapshot()
    subtree = run('status', '02.77', '--tree')
    assert [r['task'] for r in subtree['items']] == ['02.77', '02.77.01'], subtree
    assert before == snapshot()
    run('check', '--generated', '--strict-evidence')
    return {'passed': True, 'calls': calls, 'independent_dependencies': True,
            'cycle_rejected_without_writes': True, 'archive_parent_restored': True,
            'root': str(root)}

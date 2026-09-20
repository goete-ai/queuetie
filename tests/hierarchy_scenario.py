"""Identical public-CLI hierarchy acceptance for source and isolated installed wheel."""
from __future__ import annotations
import json
import os
import shlex
import shutil
import sys
from pathlib import Path
import subprocess


def run_scenario(command, root, *, env=None):
    root = Path(root)
    root.mkdir(parents=True)
    calls = []
    def run(*args, expected=0, environment=None):
        completed = subprocess.run([*command, '--root', str(root), *args, '--json'],
                                   cwd=root, env=env if environment is None else environment, text=True, capture_output=True, timeout=30)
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
    run('edit', '02.77', '--clear-parent')
    assert run('status', '02.77')['parent'] is None
    run('edit', '02.77', '--parent', 'ROOT')
    assert run('status', '02.77')['parent'] == '01.01'
    before = snapshot()
    run('edit', '02.77', '--parent', '02.77.01', expected=2)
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
    # Exercise the editor race through the same console command, including from
    # the sdist-built wheel. The editor needs only the Python standard library.
    editor = root / 'parent-alias-editor.py'
    commands = [[*map(str, command), '--root', str(root), 'edit', '01.01', '--aliases'],
                [*map(str, command), '--root', str(root), 'edit', '02.77', '--aliases', 'ROOT']]
    editor.write_text('from pathlib import Path\nimport subprocess, sys\n'
                      'Path(sys.argv[1]).write_text("Retain reviewed parent draft.")\n'
                      f'for argv in {commands!r}:\n'
                      '    subprocess.run(argv, check=True, capture_output=True, timeout=20)\n')
    environment = dict(os.environ if env is None else env,
                       VISUAL='', EDITOR=shlex.join([sys.executable, str(editor)]))
    state = (root / 'task-state.json').read_bytes()
    journal = (root / 'history/DONE.md').read_bytes()
    error = run('add', '03.01', '--title', 'Unpublished', '--parent', 'ROOT', '--editor',
                expected=2, environment=environment)
    assert error['code'] == 'conflict' and error['details']['relationship'] == 'parent', error
    draft = Path(error['details']['draft_path'])
    try:
        assert draft.read_text() == 'Retain reviewed parent draft.'
    finally:
        shutil.rmtree(draft.parent)
    assert (root / 'task-state.json').read_bytes() == state
    assert (root / 'history/DONE.md').read_bytes() == journal
    assert '03.01' not in [r['task'] for r in run('status', '--tree')['items']]
    run('check', '--generated', '--strict-evidence')
    return {'passed': True, 'calls': calls, 'independent_dependencies': True,
            'parent_edge_add_clear_readd': True, 'parent_editor_alias_conflict': True,
            'cycle_rejected_without_writes': True, 'archive_parent_restored': True,
            'root': str(root)}

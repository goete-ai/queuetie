"""Shared source-free subprocess acceptance for strict workflows and native views."""
from __future__ import annotations
import json
from pathlib import Path
import subprocess


def run_scenario(command, root, *, env=None):
    root = Path(root)
    root.mkdir(parents=True, exist_ok=False)
    (root / 'queuetie.toml').write_text('''schema = 1
[files]
todo = ".queuetie/QUEUE.md"
done = "COMPLETIONS.md"
[views]
pending = "TODO.md"
completed = "DONE.md"
deferred = "DEFERRED.md"
''')
    records = []

    def run(*args, expected=0):
        argv = [*map(str, command), '--root', str(root), *args, '--json']
        result = subprocess.run(argv, env=env, cwd=root, text=True, encoding='utf-8',
                                capture_output=True, timeout=60)
        records.append(dict(argv=argv, exit_code=result.returncode,
                            stdout=result.stdout, stderr=result.stderr))
        assert result.returncode == expected, records[-1]
        assert not (result.stderr if expected == 0 else result.stdout), records[-1]
        value = json.loads(result.stdout if expected == 0 else result.stderr)
        assert value['ok'] == (expected == 0), value
        return value['data'] if expected == 0 else value['error']

    run('init', '--optional-group', '90')
    run('add', '01.01', '--title', 'Implement', '--aliases', 'OLD-1',
        '--description', 'Original requirement.')
    run('add', 'G01.1', '--title', 'Accept', '--description', 'Integration contract.')
    run('add', '--epoch', 'delivery', '--title', 'Delivery', '--description', 'Shared scope.',
        '--items', 'OLD-1', 'G01.1')
    run('add', '90.01', '--title', 'Optional', '--aliases', 'OPTIONAL-1')
    run('defer', 'OPTIONAL-1', '--include-optional', '--reason', 'Separately authorized')
    assert run('next', '--id')['task'] == '01.01'
    assert run('status', 'OLD-1', '--context')['sequence_context']['gate']['task'] == 'G01.1'
    run('done', '--epoch', 'delivery', '-m', 'Too early', expected=2)
    run('note', 'OLD-1', '-m', 'Progress is not acceptance.', '--request-id', 'note-1')
    run('done', 'OLD-1', '-m', 'Implementation verified.')
    assert run('next')['task'] == 'G01.1'
    run('done', '--epoch', 'delivery', '-m', 'Integration verified.')
    before = (root / 'COMPLETIONS.md').read_bytes()
    run('done', '--series', 'delivery', '-m', 'Integration verified.')
    assert (root / 'COMPLETIONS.md').read_bytes() == before
    assert run('next')['task'] is None
    assert run('next', '--include-optional', expected=2)['details']['selection_status'] == 'deferred'
    assert run('status', '--epoch', 'delivery')['closure']['closed']
    done = (root / 'DONE.md').read_text()
    for value in ('Original requirement.', 'Integration contract.', 'Shared scope.',
                  'Implementation verified.', 'Integration verified.'):
        assert value in done, value
    assert 'Progress is not acceptance.' not in done
    assert 'OPTIONAL-1' in (root / 'DEFERRED.md').read_text()
    run('check', '--generated', '--strict-evidence')
    (root / 'TODO.md').unlink()
    run('check', '--generated', expected=2)
    run('sync')
    run('check', '--generated', '--strict-evidence')
    assert not (root / '.queuetie' / 'views.json').exists()
    assert not (root / 'migration').exists()
    return dict(passed=True, canonical_ids=True, optional_never_selected=True,
                epoch_commentary_preserved=True, native_views_without_adapter=True,
                exact_retry_preserved_journal=True, records=records)

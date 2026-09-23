"""Native storage acceptance shared by source, fresh launcher and installed wheel.

Authoring flags are 13.03. This scenario supplies native metadata directly, then
exercises the existing read/check/edit publication paths without provider code.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import stat
import subprocess


def run_scenario(command, root, *, env=None):
    root = Path(root)
    root.mkdir(parents=True, exist_ok=False)
    environment = dict(os.environ if env is None else env)
    records = []

    def run(*args, expected=0):
        argv = [*map(str, command), '--root', str(root), *args, '--json']
        result = subprocess.run(argv, cwd=root, env=environment, text=True,
                                encoding='utf-8', capture_output=True, timeout=90)
        records.append(dict(argv=argv, exit_code=result.returncode, expected=expected,
                            stdout=result.stdout, stderr=result.stderr))
        assert result.returncode == expected, records[-1]
        envelope = json.loads(result.stdout if expected == 0 else result.stderr)
        assert envelope['schema_version'] == 1 and envelope['command'] == args[0]
        if expected:
            assert not result.stdout and not envelope['ok']
            return envelope['error']
        assert envelope['ok']
        return envelope['data']

    def files():
        return {str(path.relative_to(root)): (path.read_bytes(), path.stat().st_mtime_ns,
                                              stat.S_IMODE(path.stat().st_mode))
                for path in root.rglob('*') if path.is_file() and path.name != '.task-state.lock'}

    run('init')
    run('add', '01.01', '--title', 'Model storage café')
    run('add', '01.02', '--title', 'Unrelated task')
    path = root / 'TASKS.md'
    # The test embeds JSON independently, not through the serializer under test.
    meta = dict(requires=[], after=[], priority=100, unit=None,
                model_override=dict(provider='unknown-local',
                                    spec='  模型\r\n<!-- task: {} -->\n```\n\x1b\ufeffcafe\u0301 🧠  '))
    encoded = json.dumps(meta, ensure_ascii=True).replace('<', r'\u003c').replace('>', r'\u003e')
    original = path.read_bytes().decode('utf-8')
    old = json.dumps(dict(requires=[], after=[], priority=100, unit=None))
    assert original.count(old) == 2
    original = original.replace(old, encoded, 1).replace('\n', '\r\n')
    path.write_bytes(original.encode('utf-8'))
    path.chmod(0o640)
    run('sync')
    before = files()
    assert run('status', '01.01')['metadata']['model_override'] == meta['model_override']
    assert run('check', '--generated')['result'] == 'ok'
    run('plan')
    assert files() == before

    # Exercise actual metadata reserialization and exact surrounding-byte checks.
    run('edit', '01.01', '--priority', '7')
    replacement = json.dumps(dict(meta, priority=7), ensure_ascii=True)
    replacement = replacement.replace('<', r'\u003c').replace('>', r'\u003e')
    assert path.read_bytes().decode('utf-8') == original.replace(encoded, replacement, 1)
    assert stat.S_IMODE(path.stat().st_mode) == 0o640
    assert run('status', '01.01')['metadata']['model_override'] == meta['model_override']
    run('check', '--generated')

    # Wrong storage null is a data error, not delegation or a lossy repair.
    good = path.read_bytes()
    invalid = json.dumps(dict(meta, priority=7, model_override=None))
    path.write_bytes(good.replace(replacement.encode('ascii'), invalid.encode('ascii'), 1))
    before = files()
    for args in (('status', '01.01'), ('edit', '01.02', '--priority', '3'), ('sync',)):
        assert run(*args, expected=2)['code'] == 'invalid_data'
        assert files() == before
    path.write_bytes(good)
    run('check', '--generated')
    return dict(passed=True, commands=len(records), records=records,
                exact_raw_pair=True, localized_ascii_comment=True, crlf_mode_preserved=True,
                malformed_input_publishes_nothing=True, provider_not_required=True)

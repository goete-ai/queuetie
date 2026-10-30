"""The documented newcomer/maintainer walkthrough, through all canonical verbs."""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess


def run_scenario(command, root, *, env=None, cwd=None, runner=None):
    root = Path(root)
    root.mkdir(parents=True, exist_ok=False)
    environment = dict(os.environ if env is None else env)
    records = []
    def run(*args, expected=0, input=None):
        argv = [*map(str, command), '--root', str(root), *map(str, args), '--json']
        if runner is None:
            p = subprocess.run(argv, cwd=root if cwd is None else cwd, env=environment,
                               text=True, encoding='utf-8', input=input,
                               capture_output=True, timeout=90)
        else:
            p = runner(argv, cwd=root if cwd is None else cwd, env=environment,
                       expected=expected, input=input)
        records.append(dict(argv=argv, exit_code=p.returncode, expected=expected,
                            stdout=p.stdout, stderr=p.stderr))
        assert p.returncode == expected, (argv, p.stdout, p.stderr)
        value = json.loads(p.stdout if expected in (0, 1, 3) else p.stderr)
        assert value['schema_version'] == 1 and value['exit_code'] == expected
        return value['data'] if value['ok'] else value['error']
    def bytes_():
        return {str(p.relative_to(root)): (p.read_bytes(), p.stat().st_mtime_ns)
                for p in root.rglob('*') if p.is_file()}

    run('init', '--tasks-file', 'planning/TASKS.md', '--todo-file', 'queue/TODO.md',
        '--done-file', 'history/DONE.md', '--optional-group', '90')
    before_providers = bytes_()
    providers = run('providers', 'list', '--no-user-config', '--no-user-directory', '--no-entry-points',
                    '--trust-store', root.parent / (root.name + '-provider-trust'))
    assert providers['metadata_only'] and before_providers == bytes_()
    before_model = bytes_()
    described = run('model', 'describe', '--provider', 'missing', '--spec', 'opaque',
                    '--no-user-config', '--no-user-directory', '--no-entry-points',
                    '--trust-store', root.parent / (root.name + '-provider-trust'))
    assert described['model_override'] == {'provider': 'missing', 'spec': 'opaque'}
    assert described['model_resolution']['status'] == 'unvalidated'
    assert described['model_resolution']['reason'] == 'provider_missing'
    assert before_model == bytes_()
    journal = root / 'history/DONE.md'
    handwritten = journal.read_bytes() + b'\nHandwritten release notes remain verbatim.\n'
    journal.write_bytes(handwritten)
    run('add', '--sequence', 'delivery', '--title', 'Deliver a change')
    first = run('add', '--title', 'Implement the change', '--in-sequence', 'delivery',
                '--description-file', '-', input='Handle empty input and café.\n')
    assert first['task'] == '01.01'
    second = run('add', '--title', 'Review the change', '--in-sequence', 'delivery')
    assert second['task'] == '01.02'
    before_prerequisites = bytes_()
    prerequisites = run('prerequisites', 'sequence:delivery:implementation')
    assert prerequisites['targets'] == ['01.01', '01.02']
    assert prerequisites['prerequisites']['01.02']['01.01'] == ['sequence delivery']
    assert not prerequisites['complete'] and before_prerequisites == bytes_()
    run('add', '02.01', '--title', 'Independent work')
    run('add', '90.01', '--title', 'Optional experiment')
    before_move = bytes_()
    noop = run('move', '02.01', '--source', '02.01=none', '--detach')
    assert not noop['changed'] and not noop['completion_evidence']
    assert bytes_() == before_move
    observation = run('note', '02.01', '--message', 'Recorded progress, not completion.', '--request-id', 'release-note')
    assert observation['note']['completion_evidence'] is False
    # Commitment changes are planning decisions, not successful implementation.
    prior_planning_state = json.loads((root / 'task-state.json').read_text())
    withdrawal = ['disposition', '02.01', '--to', 'unplanned',
                  '--reason', 'Retain independent work for review', '--request-id', 'release-unplan']
    before_withdrawal = bytes_()
    preview = run(*withdrawal, '--dry-run')
    assert preview['can_apply'] and preview['changed'] and bytes_() == before_withdrawal
    withdrawn = run(*withdrawal, '--expected-revision', preview['revision'])
    assert withdrawn['changed'] and not withdrawn['completion_evidence']
    offplan = run('status', '02.01')
    assert offplan['disposition'] == 'unplanned' and not offplan['selectable']
    before_retry = bytes_()
    replay = run(*withdrawal, '--expected-revision', preview['revision'])
    assert replay['already_applied'] and replay['operation_id'] == withdrawn['operation_id']
    assert bytes_() == before_retry
    committed = run('disposition', '02.01', '--to', 'planned', '--group-only',
                    '--reason', 'Fresh independent commitment', '--request-id', 'release-plan')
    assert committed['changed'] and not committed['completion_evidence']
    fresh = run('status', '02.01')
    assert fresh['disposition'] == 'planned' and not fresh['deferred']
    planning_state = json.loads((root / 'task-state.json').read_text())
    assert planning_state['current'] is None and not planning_state['deferrals']
    assert planning_state['notes'] == prior_planning_state['notes']
    assert planning_state['completions'] == prior_planning_state['completions']
    assert len(planning_state['planning_events']) == len(prior_planning_state.get('planning_events', [])) + 2
    assert journal.read_bytes() == handwritten
    before = bytes_()
    run('edit', '01.01', '--priority', '0', '--dry-run')
    assert before == bytes_()
    run('edit', '01.01', '--priority', '0')
    assert run('status', '01.01')['priority'] == 0
    assert run('status', '--search', 'café')['matched'] == 1
    dependencies = run('status', '01.02', '--dependencies')
    assert dependencies['task'] == '01.02'
    assert run('next', '--id')['task'] == '01.01'
    plan = run('plan')
    assert all('90.01' not in row['tasks'] for row in plan['forecast'])
    run('select', '01.01')
    assert run('done', '01.02', '--no-message', expected=2)['code'] == 'unmet_prerequisites'
    run('done', '01.01', '--message', 'Implemented; focused tests passed.')
    run('done', '01.02', '--no-message')
    before_journal = journal.read_bytes()
    run('reopen', '01.01', '--reason', 'Regression found', '--also', '01.02')
    assert journal.read_bytes() == before_journal
    run('done', '01.01', '--message', 'Implemented; focused tests passed.')
    run('done', '01.02', '--no-message')
    history = run('status', '01.01', '--history')['history']
    assert [entry['operation'] for entry in history] == ['done', 'reopen', 'done']
    assert history[0]['cycle'] != history[2]['cycle']
    run('defer', '02.01', '--reason', 'Waiting on an external decision')
    assert run('status', '02.01')['deferred']
    run('undefer', '02.01')
    # Cooperative claims (36.02) coordinate who works on a unit; they never complete it.
    claimed = run('claim', '02.01', '--claimant', 'alice', '--lease', '1h')
    assert not claimed.get('completion_evidence')
    run('renew', '02.01', '--claimant', 'alice', '--lease', '2h')
    run('takeover', '02.01', '--claimant', 'bob', '--force', '--reason', 'Alice is away')
    run('release', '02.01', '--claimant', 'bob')
    assert not run('status', '02.01')['complete']
    # Change detection (45.01): a revision probe and a bounded watch write nothing.
    before_watch = bytes_()
    probe = run('revision')
    started = run('watch', '--timeout', '0.2', '--interval', '0.05')
    assert started['event'] == 'start' and started['revision'] == probe['revision']
    # A captured read (01.16) carries the identity of its own single capture.
    captured = run('read', '--method', 'status', '--args', '["02.01"]')
    assert captured['snapshot']['revision'] == probe['revision'] and captured['report']['task'] == '02.01'
    assert bytes_() == before_watch
    # Review baselines (38.03) report scope changes since a named point.
    run('baseline', 'record', 'release-review', '--note', 'Walkthrough review point')
    run('add', '02.02', '--title', 'Scope added after the review')
    report = run('baseline', 'report', '--since', 'release-review', '--identities')
    assert '02.02' in json.dumps(report)
    run('select', '02.01')
    run('select', '--clear')
    run('remove', '02.01')
    assert run('status', '02.01')['status'] == 'removed'
    run('restore', '02.01')
    assert run('status', '02.01')['status'] == 'ready'
    catalogue = root / 'planning/TASKS.md'
    incoming = root / 'incoming.md'
    incoming.write_bytes(catalogue.read_bytes())
    run('compare', incoming)
    incoming.write_bytes(incoming.read_bytes().replace(b'"priority": 0', b'"priority": 1', 1))
    run('compare', incoming, expected=1)
    run('sync')
    run('check', '--generated', '--strict-evidence')
    assert journal.read_bytes().startswith(handwritten)
    summary = run('status')
    assert summary['current'] is None and summary['optional_excluded_pending'] == 1
    assert not any(value for key, value in json.loads((root/'task-state.json').read_text()).items()
                   if key.startswith('pending_'))
    return dict(passed=True, commands=len(records), records=records,
                all_canonical_verbs_exercised=True, previews_preserved_files=True,
                handwritten_history_preserved=True, optional_work_excluded=True,
                lifecycle_cycles_preserved=True, no_unresolved_receipts=True)

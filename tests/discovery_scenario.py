"""Reusable G03.1 acceptance over an actual source or installed CLI executable."""
from __future__ import annotations
import json
from pathlib import Path
import subprocess


def run_scenario(command: list[str], root: Path, *, env=None) -> dict:
    """Create a fresh owned fixture and retain every actual command result.

    Refuse existing targets; the caller owns cleanup. No test-only runtime API
    or direct task/state edit is used. The one manual journal paragraph exercises
    supported handwritten history, not an inferred completion.
    """
    root.mkdir(parents=True, exist_ok=False)
    commands = []

    def run(*args, expected=0):
        result = subprocess.run([*command, *args], cwd=root, env=env, text=True,
                                capture_output=True, timeout=90)
        record = dict(args=list(args), exit=result.returncode, expected=expected,
                      stdout=result.stdout, stderr=result.stderr)
        commands.append(record)
        if result.returncode != expected:
            raise AssertionError(record)
        return result.stdout

    def query(*args):
        return json.loads(run('status', *args, '--json'))['data']

    def ids(report):
        return [row['task'] for row in report['items']]

    def files():
        return {str(p.relative_to(root)): (p.read_bytes(), p.stat().st_mtime_ns)
                for p in root.rglob('*') if p.is_file()}

    run('init', '--optional-group', '90', '--tasks-file', 'planning/WORK.md',
        '--todo-file', 'views/TODO.md', '--done-file', 'history/DONE.md')
    run('add', '--sequence', 'delivery', '--title', 'Discovery path')
    run('add', '01.01', '--title', 'Café parser', '--description', 'Find a forgotten phrase.',
        '--priority', '5', '--in-sequence', 'delivery')
    run('add', '01.02', '--title', 'Render UI', '--description', 'Focus repaint.',
        '--priority', '8', '--in-sequence', 'delivery')
    run('add', '01.03', '--title', 'Independent prerequisite', '--priority', '20')
    run('edit', '01.02', '--requires', '01.03')
    run('add', 'G01.1', '--title', 'Combined delivery')
    run('add', '02.01', '--title', 'Completed record', '--description', 'Earlier café decision.')
    run('add', '02.02', '--title', 'Immediate follower', '--requires', '01.01', '--priority', '30')
    run('add', '03.01', '--title', 'Retired record', '--description', 'Archived CAFÉ résumé.')
    run('add', '03.02', '--title', 'Retired completion')
    run('add', '90.01', '--title', 'Optional follow-up', '--requires', '01.01')
    journal = root / 'history/DONE.md'
    prefix = journal.read_bytes() + '\nHandwritten café history is retained.\n'.encode()
    journal.write_bytes(prefix)
    run('done', '02.01', '-m', 'Completion was explicitly recorded.')
    run('done', '03.02', '--no-message')
    run('remove', '03.01', '03.02', '--allow-done')
    run('select', '01.01')
    run('check', '--generated', '--strict-evidence')
    before = files()
    plan_before = json.loads(run('plan', '--json'))['data']
    all_rows = query('--all')
    assert all_rows['total'] == all_rows['matched'] == all_rows['displayed'] == 9
    assert all_rows['totals'] == dict(pending=6, done=1, removed=2)
    assert ids(query('--search', 'CAFE\u0301')) == ['01.01', '02.01', '03.01']
    assert ids(query('--search', 'forgotten phrase')) == ['01.01']
    assert ids(query('--state', 'pending', '--group', '01', '--max-priority', '10')) == ['01.01', '01.02']
    assert ids(query('--state', 'done')) == ['02.01']
    retired = query('--state', 'removed')
    assert ids(retired) == ['03.01', '03.02']
    assert retired['items'][1]['complete'] and retired['items'][1]['current_complete'] is None
    paged = []
    for offset in (0, 4, 8):
        page = query('--sort', 'id', '--limit', '4', '--offset', str(offset))
        paged.extend(ids(page))
        assert page['next_offset'] == (offset + 4 if offset < 8 else None)
    assert paged == ids(query('--sort', 'id'))
    assert len(paged) == len(set(paged)) == 9
    assert query('--search', 'no such phrase')['matched'] == 0
    assert '4 displayed / 9 matched / 9 total' in run('status', '--all', '--limit', '4')
    report = query('01.01', '--dependencies')
    followers = {row['task']: row for row in report['dependants']}
    assert followers['01.02']['direct'] and not followers['01.02']['newly_selectable']
    assert [b['task'] for b in followers['01.02']['blockers_after']] == ['01.03']
    assert followers['90.01']['prerequisite_ready_after'] and not followers['90.01']['selectable_after']
    assert not followers['G01.1']['newly_selectable']
    assert report['sequence_detail']['position'] == 1
    assert report['sequence_detail']['next_pending_after'] == '01.02'
    effect = report['hypothetical_completion']
    predicted = {row['unit'] for row in effect['newly_selectable_units']}
    assert predicted == {'02.02'} and effect['allowed_now']
    assert 'Still waiting for: 01.03' in run('status', '01.01', '--dependencies')
    assert query('03.01', '--dependencies')['live'] is False
    run('status', '--group', '99', expected=2)
    run('status', '--limit', '0', expected=2)
    run('status', '01.01', '--search', 'café', expected=2)
    assert json.loads(run('plan', '--json'))['data'] == plan_before
    assert files() == before, 'inspection changed a file or mtime'
    # A real completion verifies the hypothetical result against a new real plan.
    run('done', '01.01', '-m', 'The acceptance fixture completed this task only.')
    plan_after = json.loads(run('plan', '--json'))['data']
    ready_before = {r['unit'] for r in plan_before['ready']}
    ready_after = {r['unit'] for r in plan_after['ready']}
    assert ready_after - ready_before == predicted
    assert query('01.02')['status'] == 'blocked'
    assert query('90.01')['status'] == 'excluded'
    assert query('--state', 'removed')['items'] == retired['items']
    assert journal.read_bytes().startswith(prefix)
    run('check', '--generated', '--strict-evidence')
    return {'passed': True, 'commands': commands, 'command_count': len(commands),
            'inventory_totals': all_rows['totals'], 'inspections_preserved_bytes_and_mtimes': True,
            'hypothetical_matches_actual_ready_delta': True, 'predicted_units': sorted(predicted),
            'handwritten_history_preserved': True}

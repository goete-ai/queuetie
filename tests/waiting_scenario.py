"""Bounded waiting acceptance shared by source, wrapper, and installed-wheel tests."""
from __future__ import annotations
import json
import os
from pathlib import Path
import subprocess


def run_scenario(command, root, *, env=None):
    root = Path(root)
    root.mkdir(parents=True)
    environment = dict(os.environ if env is None else env)
    environment = {k: v for k, v in environment.items() if not k.startswith('GIT_')}
    environment.update(GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull)
    records = []

    def invoke(argv, cwd, expected=0):
        result = subprocess.run(list(map(str, argv)), cwd=cwd, env=environment,
                                text=True, encoding='utf-8', capture_output=True, timeout=60)
        records.append(dict(argv=list(map(str, argv)), cwd=str(cwd), expected=expected,
                            exit=result.returncode, stdout=result.stdout, stderr=result.stderr))
        assert result.returncode == expected, result.stdout + result.stderr
        assert 'Traceback' not in result.stderr
        return result

    def run(*args, cwd=root, expected=0):
        return invoke([*command, '--root', cwd, *args], cwd, expected)

    def row(*args, **kwargs):
        return json.loads(run(*args, '--json', **kwargs).stdout)['data']

    def git(cwd, *args):
        return invoke(['git', '-c', 'user.name=Waiting Test', '-c', 'user.email=wait@example.invalid',
                       '-c', 'commit.gpgsign=false', '-c', 'core.hooksPath=/dev/null', *args], cwd).stdout.strip()

    def managed(cwd):
        return {name: ((cwd/name).read_bytes(), (cwd/name).stat().st_mtime_ns)
                for name in ('TASKS.md','TODO.md','DONE.md','task-state.json','queuetie.toml','task-policy.json')
                if (cwd/name).exists()}

    run('init', '--optional-group', '90')
    run('add', '--sequence', 'delivery', '--title', 'Ordered delivery')
    for ident in ('01.01', '01.02'):
        run('add', ident, '--title', 'Deliver '+ident, '--in-sequence', 'delivery')
    run('add', '02.01', '--title', 'Independent')
    run('add', '90.01', '--title', 'Optional wait')
    journal = root/'DONE.md'
    handwritten = journal.read_bytes() + b'\nHandwritten waiting acceptance notes.\n'
    journal.write_bytes(handwritten)
    definitions = (root/'TASKS.md').read_bytes()
    run('defer', '01.01', '--reason', 'Waiting for external review café.')
    first = row('status', '01.01')['deferrals'][0]
    assert first['mode']=='indefinite' and first['remaining_commits'] is None and first['at_commit'] is None
    plan = row('plan')
    assert [r['tasks'] for r in plan['forecast']]==[['02.01'],['01.01']]
    assert plan['forecast'][1]['fallback'] and not plan['forecast'][1]['ready_now']
    assert row('status','01.02')['blockers'][0]['task']=='01.01'
    run('select','01.01',expected=2)
    run('done','01.02','--no-message',expected=2)
    run('defer','02.01','--for-commits','2','--reason','Needs commits',expected=2)
    run('defer','02.01','--indefinite','--for-commits','2','--reason','Contradiction',expected=2)
    run('defer','90.01','--reason','Optional',expected=2)
    run('defer','90.01','--reason','Optional','--include-optional')
    run('sync')
    run('check','--generated','--strict-evidence')
    before = managed(root)
    for args in [('plan',), ('plan','--ready'), ('status','01.01'), ('status','01.01','--context'),
                 ('status','01.01','--history'), ('status','01.01','--dependencies'), ('status','--all'),
                 ('status','--sequence','delivery')]:
        out = run(*args).stdout
        assert 'None commits' not in out
    assert before==managed(root)
    assert 'until explicitly undeferred' in (root/'TODO.md').read_text()
    assert (root/'TASKS.md').read_bytes()==definitions and journal.read_bytes()==handwritten
    run('select','02.01')
    run('defer','02.01','--reason','Do not abandon active work',expected=2)
    run('done','02.01','-m','Independent work completed; it does not age the wait.')
    assert row('status','01.01')['deferrals'][0]==first
    assert row('plan')['pending_tasks']==2
    run('undefer','01.01')
    assert row('status','01.01')['selectable']
    assert [r['operation'] for r in row('status','01.01','--history')['deferral_history']]==['defer','undefer']
    run('done','01.01','-m','Review resolved and work completed.')
    assert row('status','01.02')['selectable']
    run('undefer','90.01')
    run('defer','01.02','--indefinite','--reason','Retain this reason after removal.')
    # Sequence membership must be edited explicitly before retirement.
    run('edit','--sequence','delivery','--items','01.01')
    run('remove','01.02')
    history=row('status','01.02','--history')
    assert history['retained_deferral']['reason']=='Retain this reason after removal.'
    assert history['deferral_history'][0]['mode']=='indefinite'
    run('restore','01.02')
    assert row('status','01.02')['selectable']
    assert row('status','01.02','--history')['retained_deferral'] is None
    assert journal.read_bytes().startswith(handwritten)
    run('check','--generated','--strict-evidence')
    assert not (root/'.git').exists()

    repository = root/'git project'
    repository.mkdir()
    git(repository,'init','-q','-b','test-main')
    run('init',cwd=repository)
    for ident in ('01.01','01.02','01.03'):
        run('add',ident,'--title','Git '+ident,cwd=repository)
    run('defer','01.03','--reason','Unborn default is manual',cwd=repository)
    assert row('status','01.03',cwd=repository)['deferrals'][0]['mode']=='indefinite'
    run('defer','01.01','--reason','Cannot invent HEAD','--for-commits','2',cwd=repository,expected=2)
    git(repository,'commit','-q','--allow-empty','-m','Actual initial commit')
    run('defer','01.01','--reason','Two integrated commits','--for-commits','2',cwd=repository)
    run('done','01.02','--no-message',cwd=repository)
    assert row('status','01.01',cwd=repository)['deferrals'][0]['remaining_commits']==2
    git(repository,'checkout','-q','-b','side')
    for n in range(2):git(repository,'commit','-q','--allow-empty','-m',f'Side {n}')
    git(repository,'checkout','-q','test-main')
    git(repository,'merge','-q','--no-ff','side','-m','One first-parent merge')
    assert row('status','01.01',cwd=repository)['deferrals'][0]['remaining_commits']==1
    git(repository,'commit','-q','--allow-empty','-m','Second integrated commit')
    assert row('status','01.01',cwd=repository)['deferrals'][0]['state']=='reconsider now'
    assert row('status','01.03',cwd=repository)['deferrals'][0]['mode']=='indefinite'
    run('defer','01.01','--reason','Switch to indefinite',cwd=repository)
    run('defer','01.01','--reason','Switch back to commits','--for-commits','3',cwd=repository)
    git(repository,'commit','-q','--allow-empty','--amend','-m','Rewritten anchor')
    before=managed(repository)
    wait=row('status','01.01',cwd=repository)['deferrals'][0]
    assert wait['state']=='reconsider now' and wait['history_note']
    assert before==managed(repository)
    run('sync',cwd=repository)
    run('check','--generated','--strict-evidence',cwd=repository)
    run('undefer','01.01',cwd=repository)
    events=row('status','01.01','--history',cwd=repository)['deferral_history']
    assert [e['mode'] for e in events]==['commits','indefinite','commits','commits']
    assert events[-1]['operation']=='undefer'
    run('check','--generated','--strict-evidence',cwd=repository)
    assert not any(json.loads((repository/'task-state.json').read_text())[field]
                   for field in ('pending_completion','pending_removal','pending_lifecycle'))
    return dict(passed=True, command_count=len(records), commands=records,
                no_git_waiting_verified=True, first_parent_and_rewrite_verified=True,
                sequence_filler_did_not_unlock_dependants=True,
                inspections_preserved_bytes_and_mtimes=True, handwritten_journal_preserved=True,
                deferral_history_survives_cancel_remove_restore=True)

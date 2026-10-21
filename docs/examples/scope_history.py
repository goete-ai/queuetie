"""Public API scope-history example: baselines and reports over recorded history.

python scope_history.py /absolute/path/to/new-scope-history-example
Completion messages below are this example's claims, not tests run by queuetie.
"""
import argparse
import json
from pathlib import Path

from queuetie.api import Project


def initialize(root):
    """A small release plan: milestone parser in release v1, labels ui and core."""
    root = Path(root)
    if not root.is_absolute() or root.exists():
        raise ValueError('choose a fresh absolute example root')
    project = Project(root)
    project.command('initialize')
    for ident, labels in (('01.01', ['ui']), ('01.02', ['ui']), ('01.03', ['core']), ('01.04', []),
                          ('G42.1', []), ('G50.1', [])):
        project.command('add_task', dict(ident=ident, title='Example ' + ident, labels=labels))
    project.command('change_milestone', dict(operation='add', ident='parser', title='Parser',
                                             items=['01.01', '01.02'], gate='G42.1', convert_gate=True))
    project.command('change_release', dict(operation='add', ident='v1', title='Version one', gate='G50.1',
                                           convert_gate=True, commitments=[{'milestone': 'parser'}],
                                           requires=['G42.1']))
    return project


def rows(report):
    return {row['scope']: row for row in report['scopes']}


def execute(project):
    phases = []

    # 1. History began with the first membership change; nothing earlier exists.
    history = project.capture().scope_report(project=True).data
    start = history['observation']
    assert start['position'] == 0 and history['interval']['since']['observation_start']
    assert rows(history)['project']['since']['members'] == dict(tasks=0, gates=0)
    phases.append('observation-start')

    # 2. A named, shared baseline pins the current history position.
    preview = project.command('record_baseline', dict(name='review-1', note='Before the parser work'),
                              dry_run=True)
    recorded = project.command('record_baseline', dict(name='review-1', note='Before the parser work',
                                                       request_id='example:review-1'))
    assert recorded.data['baseline']['position'] == preview.data['baseline']['position']
    again = project.command('record_baseline', dict(name='review-1', note='Before the parser work',
                                                    request_id='example:review-1'))
    assert again.data['already_applied'] and not again.changed
    phases.append('baseline-recorded')

    # 3. Scope changes and progress after the baseline.
    project.command('done_task', dict(ident='01.01', message='Example parser front end verified.'))
    project.command('reopen_task', dict(ident='01.01', reason='Example regression found'))
    project.command('done_task', dict(ident='01.01', message='Example regression fixed.'))
    project.command('edit_task', dict(ident='01.03', changes={'add_labels': ['ui']}))
    project.command('change_milestone', dict(operation='edit', ident='parser', items=['01.01', '01.02', '01.03']))
    project.command('disposition_tasks', dict(targets=['01.04'], disposition='unplanned', reason='Not this release'))
    project.command('done_task', dict(ident='01.02', message='Example parser back end verified.'))

    # 4. The report since the baseline: what changed, per scope, tasks and gates apart.
    report = project.capture().scope_report(since='review-1', labels=['ui'], milestones=['parser'],
                                            releases=['v1'], project=True, identities=True).data
    found = rows(report)
    ui, parser, release = found['label:ui'], found['milestone:parser'], found['release:v1']
    assert ui['added']['identities'] == ['01.03'] and ui['added']['causes']['01.03']['operation'] == 'edit'
    assert parser['completed']['identities'] == ['01.01', '01.02'] and parser['completed']['cycles'] == 3
    assert parser['reopened']['identities'] == ['01.01']
    assert release['until']['committed'] == dict(tasks=3, gates=0)  # derived from the milestone commitment
    assert release['until']['done'] == dict(tasks=2, gates=0)
    assert found['project']['withdrawn']['identities'] == ['01.04']
    # 01.01 is in ui, parser, v1 and the project: rows overlap; the combined total counts it once.
    assert report['combined']['completed']['identities'] == ['01.01', '01.02']
    assert 'Do not sum rows' in report['notice']
    phases.append('report-since-baseline')

    # 5. Report ends match the project as it is now.
    snapshot = project.capture()
    members = snapshot.milestone_status('parser').data['members']
    assert parser['until']['members'] == dict(tasks=len(members), gates=0)
    assert parser['until']['done'] == dict(tasks=sum(m['complete'] for m in members), gates=0)
    series = snapshot.scope_report(milestones=['parser'], series=True).data['series']
    assert series['history_begins'] == start['recorded_at'][:10]
    assert series['scopes'][0]['points'][-1]['done'] == dict(tasks=2, gates=0)
    phases.append('daily-series')

    # 6. Retiring the baseline never changes history or the comparison.
    before = snapshot.scope_report(since='review-1', milestones=['parser']).data
    project.command('retire_baseline', dict(name='review-1', reason='Review held'))
    after = project.capture()
    assert after.scope_report(since='review-1', milestones=['parser']).data == before
    assert after.baseline_status().data['baselines'] == []
    assert after.baseline_status(include_retired=True).data['baselines'][0]['status'] == 'retired'
    after.check(generated=True, strict_evidence=True)
    phases.append('baseline-retired')
    return dict(passed=True, phases=phases, history_id=report['history_id'],
                position=report['interval']['until']['position'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    args = parser.parse_args()
    project = initialize(args.root.resolve())
    print(json.dumps(execute(project), indent=2))


if __name__ == '__main__':
    main()

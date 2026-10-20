"""Public API example: run on a fresh absolute root, never on your real backlog.

python python_bulk.py /absolute/path/to/new-example
The evidence strings are this example's caller claims, not tests run by queuetie.
"""
import argparse
import json
from pathlib import Path

from queuetie.api import ApiError, Project


def initialize(root):
    root = Path(root)
    if not root.is_absolute() or root.exists():
        raise ValueError('choose a fresh absolute example root')
    project = Project(root)
    project.command('initialize')
    for ident in ('09.01', '01.01', '01.02', '02.01', 'G41.1', 'G42.1', 'G43.1', 'G44.1'):
        project.command('add_task', dict(ident=ident, title='Retained '+ident,
            description='Contract café 雪; literal $parser.',
            requires=['09.01'] if ident=='01.02' else [],
            aliases=['compiler'] if ident=='01.01' else [],
            labels=['visible'] if ident=='01.01' else ['other']))
    for name, items, gate in (('infra',['09.01'],'G41.1'), ('red',['01.01','01.02'],'G42.1'),
                              ('blue',['02.01'],'G43.1')):
        project.command('change_milestone', dict(operation='add', ident=name, title=name,
                                                items=items, gate=gate, convert_gate=True))
    project.command('change_milestone', dict(operation='edit', ident='red', ownership='required'))
    project.command('change_sequence', dict(operation='add', ident='base', title='Base', items=['01.01']))
    project.command('change_release', dict(operation='add', ident='v1', title='First release', gate='G44.1',
        convert_gate=True, commitments=[{'milestone':'red'},{'milestone':'blue'}],
        requires=['milestone:red:acceptance']))
    return project


def proposal():
    return dict(schema_version=1, request_id='example:parser', operations=[
        dict(kind='create', ref='parser', title='Parse input', labels=['parser'],
             requires=['sequence:base:implementation']),
        dict(kind='edit', target='compiler', changes={'priority':7}),
        dict(kind='edit', target='01.02', changes={'description':'Different per-item contract.'}),
        dict(kind='sequence', operation='add', id='build', fields={'title':'Build','items':['$parser','G42.1']}),
        dict(kind='delivery', request=dict(targets=[], source={}, destination=None, position=None,
            reason='Include the parser and cover both delivery scopes.',
            delivery=dict(milestones={'red':{'items':['01.01','01.02','$parser']}},
                gates={'G44.1':{'requires':['milestone:red:acceptance','milestone:blue:acceptance']}}),
            actions={'acknowledge_gates':['G42.1','G44.1']}))])


def correction():
    return dict(schema_version=1, request_id='example:ownership', operations=[
        dict(kind='edit', target='01.02', changes={'priority':5}),
        dict(kind='delivery', request=dict(targets=[], source={}, destination=None, position=None,
            reason='Transfer this obligation and explicitly reopen affected acceptance.',
            delivery=dict(milestones={'red':{'items':['01.01','01.03']},'blue':{'items':['01.02','02.01']}},
                gates={'G42.1':{'requires':['task:09.01:completion']}},
                obligations=[dict(gate='G42.1', prerequisite='01.02', destination={'milestone':'blue'})])) )])


def execute(project):
    captured = project.capture()
    retained = {i:captured.status(i).data for i in
                ('09.01','01.01','01.02','02.01','G41.1','G42.1','G43.1','G44.1')}
    # Per-member rows with paths are the explicit frontier level (39.01); the
    # default summary lists each outside blocker once.
    filtered = captured.release_status('v1', labels=['visible'], limit=1, blocker_detail='frontier').data
    assert filtered['coverage']['missing_gates']==['G43.1']
    blocker = next(row for row in filtered['blockers'] if row['member']=='01.02' and row['task']=='09.01')
    assert blocker['outside_filter'] and blocker['outside_scope']
    request = proposal()
    preview = project.preview(request, snapshot=captured)
    assert preview.can_apply and preview.created_ids=={'parser':'01.03'}
    assert preview.required_actions['acknowledge_gates']==['G42.1','G44.1']
    applied = project.apply(request, expected_revision=preview.revision)
    replay = project.apply(request, expected_revision=preview.revision)
    assert replay.already_applied and replay.created_ids==applied.created_ids
    assert replay.data['operation_id']==applied.data['operation_id']
    assert captured.status('compiler').data['priority']==100
    assert project.refresh(captured).status('compiler').data['priority']==7
    snapshot = project.capture()
    assert snapshot.release_status('v1').data['coverage']['valid']
    assert snapshot.milestone_status().data['ownership']['valid']
    assert snapshot.sequence_status('build').data['items']==['01.03','G42.1']
    assert snapshot.prerequisite('sequence:base:implementation').data['targets']==['01.01']
    assert snapshot.status('01.01').data['description']=='Contract café 雪; literal $parser.'
    for ident in ('09.01','01.01','01.02','01.03','G41.1','G42.1','02.01','G43.1','G44.1'):
        project.command('done_task', dict(ident=ident, message='Example verification '+ident))
    accepted = project.capture()
    assert accepted.release_status('v1').data['acceptance']['accepted']
    original = {i:accepted.status(i,history=True).data['history'] for i in ('01.02','G42.1','G43.1','G44.1')}

    # Generic field replacement cannot smuggle in a planning/lifecycle action.
    try:
        project.preview(dict(schema_version=1, request_id='example:invalid', operations=[
            dict(kind='edit', target='01.02', changes={'disposition':'unplanned'})]))
    except ApiError as error:
        assert error.reason=='unsupported_field' and error.publication=='not-started'
    else:
        raise AssertionError('generic edit accepted lifecycle consent')
    change = correction()
    incomplete = project.preview(change)
    assert not incomplete.can_apply
    revision = project.capture().revision
    try:
        project.apply(change, expected_revision=incomplete.revision)
    except ApiError as error:
        assert error.reason=='reconciliation_required' and error.publication=='not-started'
    else:
        raise AssertionError('missing explicit correction consent was accepted')
    assert project.capture().revision==revision

    # These literal decisions authorize this fixture's actual, inspected impact.
    # Never replace this review with automatic approval of arbitrary impact.
    actions = dict(acknowledge_gates=['G42.1','G43.1','G44.1'], reopen=['G42.1','G43.1','G44.1'],
                   clear_selection=[], cancel_deferrals=[])
    assert incomplete.required_actions==actions
    native = project.command('move_tasks', {'request':change['operations'][1]['request']}, dry_run=True)
    assert native.data['required_actions']==actions
    change['operations'][1]['request']['actions']=actions
    approved = project.preview(change)
    assert approved.can_apply
    moved = project.apply(change, expected_revision=approved.revision)
    assert project.apply(change, expected_revision=approved.revision).already_applied
    corrected = project.capture()
    assert corrected.status('01.02').data['complete']
    assert corrected.milestone_status('blue').data['items']==['01.02','02.01']
    assert not corrected.release_status('v1').data['acceptance']['accepted']
    for ident in ('G42.1','G43.1','G44.1'):
        old = corrected.status(ident,history=True).data['history']
        assert old[:len(original[ident])]==original[ident]
        project.command('done_task', dict(ident=ident, message='Requalified example '+ident))
    final = project.capture()
    assert final.release_status('v1').data['acceptance']['accepted']
    assert final.milestone_status().data['ownership']['valid']
    for ident, old in retained.items():
        current = final.status(ident).data
        assert all(current[k]==old[k] for k in ('task','title','parent','unit'))
        assert current['metadata'].get('aliases')==old['metadata'].get('aliases')
    assert final.status('01.02').data['metadata']['requires']==['09.01']
    assert final.sequence_status('build').data['items']==['01.03','G42.1']
    assert final.status('01.02',history=True).data['history']==original['01.02']
    for ident in ('G42.1','G43.1','G44.1'):
        history = [r for r in final.status(ident,history=True).data['history'] if r['operation']=='done']
        assert len(history)==2 and history[0]['cycle']!=history[1]['cycle']
        assert history[0]['acceptance']==original[ident][0]['acceptance']
        assert history[0]['message']=='Example verification '+ident+'\n'
        assert all(r['acceptance_digest'] for r in history)
    try:
        project.apply(change, expected_revision=approved.revision)
    except ApiError as error:
        assert error.reason=='stale_retry'
    else:
        raise AssertionError('historical retry crossed a later acceptance cycle')
    final.check(generated=True, strict_evidence=True)
    return dict(passed=True, created_ids=applied.created_ids, first_operation=applied.data['operation_id'],
        correction_operation=moved.data['operation_id'],
        filtered_before=dict(displayed=filtered['pagination']['displayed'],
                             missing_gates=filtered['coverage']['missing_gates'], blocker=blocker),
        phases=['captured-preview-and-exact-retry','typed-order-ownership-and-release-coverage',
                'outside-filter-blocker','explicit-acceptance-and-reconciliation',
                'retained-original-and-new-acceptance-cycles','stale-historical-retry'],
        root=project.root)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root',type=Path)
    args=parser.parse_args()
    print(json.dumps(execute(initialize(args.root)),ensure_ascii=True))

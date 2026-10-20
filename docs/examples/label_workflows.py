"""Public API label navigation example; choose a fresh absolute root.

python label_workflows.py /absolute/path/to/new-label-example
Completion messages below are this example's claims, not tests run by queuetie.
"""
import argparse
import json
from pathlib import Path

from queuetie.api import Project


def initialize(root):
    root = Path(root)
    if not root.is_absolute() or root.exists():
        raise ValueError('choose a fresh absolute example root')
    project = Project(root)
    project.command('initialize')
    # Configuration is authored input; tracker files/views remain native outputs.
    config = root/'queuetie.toml'
    config.write_text(config.read_text(encoding='utf-8')+
        '\n[views]\nlabels = "views/Labels.md"\nlabels_filters = { scope = "all" }\n', encoding='utf-8')
    project.command('sync')
    for ident, labels in (('09.01',['external']), ('01.01',['kept','obsolete']),
                         ('01.02',['other','obsolete']), ('01.03',['kept','obsolete']),
                         ('05.01',['archived','kept']), ('G42.1',[]), ('G43.1',[]), ('G44.1',[])):
        project.command('add_task', dict(ident=ident, title='Example '+ident,
            labels=labels, requires=['09.01'] if ident=='01.02' else []))
    project.command('change_sequence', dict(operation='add', ident='build', title='Build order',
                                            items=['01.01','01.02']))
    for ident in ('01.01','01.03','05.01'):
        project.command('done_task', dict(ident=ident, message='Example verified implementation '+ident))
    project.command('remove_tasks', dict(identifiers=['05.01'], allow_done=True))
    project.command('change_milestone', dict(operation='add', ident='delivery', title='Current delivery',
        items=['01.01','01.02'], gate='G42.1', convert_gate=True))
    # This scope is newly declared around completed implementation. Its own gate
    # still needs a separate acceptance record; labels cannot supply that record.
    project.command('change_milestone', dict(operation='add', ident='review', title='New completed-work review',
        items=['01.03'], gate='G43.1', convert_gate=True))
    project.command('change_release', dict(operation='add', ident='v1', title='Example release',
        gate='G44.1', convert_gate=True, commitments=[{'milestone':'delivery'},{'milestone':'review'}],
        requires=['G42.1','G43.1']))
    project.command('add_task', dict(ident='03.01', title='Retained idea', disposition='unplanned', labels=['research']))
    return project


def execute(project):
    root = Path(project.root)
    before = project.capture()
    histories = {i:before.status(i, history=True).data['history'] for i in ('01.01','01.03','05.01')}
    journal = (root/'DONE.md').read_bytes()
    graph = {i:before.status(i).data['dependencies'] for i in
             ('09.01','01.01','01.02','01.03','G42.1','G43.1','G44.1','03.01')}
    ownership = before.milestone_status().data['ownership']
    assert before.milestone_status('review').data['implementation_finished_acceptance_pending']

    # Compatible whole-set replacement and its no-op remain explicit choices.
    replacement = project.command('edit_task', dict(ident='01.03', changes={'labels':['kept','obsolete']}))
    assert not replacement.changed
    preview = project.command('edit_task', dict(ident='01.03',
        changes=dict(add_labels=['review','Cafe\u0301','CAFÉ'], remove_labels=['obsolete'])), dry_run=True)
    assert preview.data['fields']['01.03']['labels'] == dict(before=['kept','obsolete'], after=['café','kept','review'])
    project.command('edit_task', dict(ident='01.03',
        changes=dict(add_labels=['review','café'], remove_labels=['obsolete'])), expected_revision=preview.revision)
    request = dict(schema_version=1, request_id='example:label-navigation', operations=[
        dict(kind='edit', target='01.01', changes=dict(add_labels=['bulk','review'], remove_labels=['obsolete'])),
        dict(kind='edit', target='01.02', changes=dict(add_labels=['review'], remove_labels=['obsolete'])),
        dict(kind='edit', target='03.01', changes=dict(add_labels=['classified'])),
        dict(kind='edit', target='G43.1', changes=dict(add_labels=['acceptance']))])
    reviewed = project.preview(request)
    assert reviewed.can_apply and not any(reviewed.required_actions.values())
    result = project.apply(request, expected_revision=reviewed.revision)
    replay = project.apply(request, expected_revision=reviewed.revision)
    assert replay.already_applied and replay.data['operation_id']==result.data['operation_id']
    snapshot = project.capture()
    assert snapshot.status('01.01').data['labels']==['bulk','kept','review']
    assert snapshot.status('01.02').data['labels']==['other','review']
    assert snapshot.status('03.01').data['labels']==['classified','research']

    any_rows = snapshot.inventory(labels=['review','kept']).data
    explicit_any = snapshot.inventory(labels=['review','kept'], label_mode='any').data
    all_rows = snapshot.inventory(labels=['review','kept'], label_mode='all').data
    assert any_rows==explicit_any
    assert [r['task'] for r in all_rows['items']]==['01.01','01.03']
    assert any_rows['matched']>all_rows['matched']
    grouped = snapshot.label_status(scope='live', dispositions=['planned'], labels=['review'], limit=1).data
    assert grouped['matched_task_counts']['total']==3 and grouped['matched']>grouped['displayed']
    archived = snapshot.label_status(scope='archived').data
    assert archived['matched_task_counts']['total']==1
    assert snapshot.label_status(dispositions=['unplanned']).data['matched_task_counts']['total']==1
    # Per-member rows with paths are the explicit frontier level; the default
    # summary lists each outside blocker once.
    for report in (snapshot.milestone_status('delivery', labels=['review','kept'], label_mode='all',
                                             blocker_detail='frontier').data,
                   snapshot.release_status('v1', labels=['review','kept'], label_mode='all', limit=1,
                                           blocker_detail='frontier').data):
        blocker = next(b for b in report['blockers'] if b['task']=='09.01' and b['member']=='01.02')
        assert blocker['outside_filter'] and blocker['outside_scope']
    text = (root/'views/Labels.md').read_text(encoding='utf-8')
    projected = json.loads(text.split('```json\n',1)[1].split('\n```',1)[0])
    assert projected==snapshot.label_status(scope='all').data
    assert 'status 05.01 --history' in text

    current = snapshot.milestone_status('review').data
    assert current['implementation_complete'] and current['implementation_finished_acceptance_pending']
    assert not current['acceptance']['accepted'] and not snapshot.status('G43.1').data['complete']
    assert snapshot.sequence_status('build').data['items']==['01.01','01.02']
    assert snapshot.milestone_status().data['ownership']==ownership
    assert snapshot.status('03.01').data['disposition']=='unplanned'
    for ident, dependencies in graph.items():
        assert snapshot.status(ident).data['dependencies']==dependencies
    for ident, history in histories.items():
        assert snapshot.status(ident, history=True).data['history']==history
    assert (root/'DONE.md').read_bytes()==journal
    snapshot.check(generated=True, strict_evidence=True)
    return dict(passed=True, root=project.root, original_cycle=histories['01.03'][0]['cycle'],
        completed_labels=snapshot.status('01.03').data['labels'],
        acceptance_pending=current['implementation_finished_acceptance_pending'],
        any_matches=any_rows['matched'], all_matches=all_rows['matched'],
        grouped=dict(matched=grouped['matched'], displayed=grouped['displayed'],
                     distinct_tasks=grouped['matched_task_counts']['total']),
        phases=['incremental-and-compatible-replacement','heterogeneous-and-exact-retry',
                'all-any-scope-and-prepage-counts','delivery-outside-filter-blockers',
                'generated-current-view','completed-cycle-new-acceptance-pending'])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root',type=Path)
    args=parser.parse_args()
    print(json.dumps(execute(initialize(args.root)),ensure_ascii=True))

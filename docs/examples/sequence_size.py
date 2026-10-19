"""Sequence size policy through the supported API, in a fresh absolute root.

python sequence_size.py /absolute/path/to/new-size-example
The completion message is this example's claim, not a test run by queuetie.
"""
import argparse
import json
from pathlib import Path

from queuetie.api import ApiError, Project


def configure(project, original, maximum, *, basis='unfinished', mode='warn'):
    """Replace only this disposable example's appended policy table.

    `original` is its initial configuration, before any policy or concurrent edit.
    In an existing project, edit the table in place and preserve other settings.
    """
    table = '\n[sequence_size]\n'
    if maximum is not None:
        table += f'max_members = {maximum}\n'
    table += f'basis = "{basis}"\nmode = "{mode}"\n'
    (Path(project.root)/'queuetie.toml').write_text(original+table, encoding='utf-8')


def initialize(root):
    root = Path(root)
    if not root.is_absolute() or root.exists():
        raise ValueError('choose a fresh absolute example root')
    project = Project(root)
    project.command('initialize')
    for ident in ('09.01','01.01','01.02','01.03','01.04','01.05','G41.1','G42.1','G43.1'):
        project.command('add_task', dict(ident=ident, title='Example '+ident,
            labels=['v1'] if ident.startswith('01.') else [],
            requires=['09.01'] if ident=='01.02' else []))
    project.command('change_sequence', dict(operation='add', ident='steps', title='Real execution order',
        items=['01.01','01.02','G41.1']))
    project.command('change_milestone', dict(operation='add', ident='delivery', title='Unordered delivery',
        items=['01.01','01.02','01.03'], gate='G42.1', convert_gate=True))
    project.command('change_release', dict(operation='add', ident='v1', title='Declared delivery scope',
        gate='G43.1', convert_gate=True, commitments=[{'milestone':'delivery'}], requires=['G42.1']))
    project.command('add_task', dict(ident='02.01', title='Uncommitted idea', disposition='unplanned'))
    project.command('done_task', dict(ident='01.01', message='Example verified foundation'))
    return project


def files(root):
    return {p.relative_to(root).as_posix():p.read_bytes() for p in root.rglob('*')
            if p.is_file() and not p.name.endswith('.lock')}


def refuse(project, callback):
    before = files(Path(project.root))
    try:
        callback()
    except ApiError as error:
        assert error.reason == 'sequence_size_exceeded' and error.publication == 'not-started'
        assert files(Path(project.root)) == before
        return error.details['sequence_size']
    raise AssertionError('growth should have been refused')


def execute(project):
    root = Path(project.root)
    original = (root/'queuetie.toml').read_text(encoding='utf-8')
    before = project.capture()
    assert 'size_policy' not in before.sequence_status('steps').data
    journal = (root/'DONE.md').read_bytes()
    history = before.status('01.01', history=True).data['history']
    membership = {i:{k:v for k,v in before.status(i).data['delivery_membership'].items() if k!='primary_owner'}
                  for i in ('01.01','01.02','01.03')}
    assert before.status('01.01').data['delivery_membership']['primary_owner'] is None
    requires = before.status('01.02').data['metadata']['requires']
    release = before.release_status('v1').data
    observations = []

    def observe(phase):
        row = project.capture().sequence_status('steps').data['size_policy']
        observations.append(dict(phase=phase, **row))
        return row

    configure(project, original, 2)
    assert observe('at-cap')['count'] == 2  # Three total, including the completed prefix and gate.
    grown = project.command('change_sequence', dict(operation='edit', ident='steps',
        items=['01.01','01.02','01.04','G41.1']))
    assert grown.data['warnings'] and observe('warn-growth')['count'] == 3

    configure(project, original, 1, mode='enforce')
    assert observe('lowered-cap')['over_limit']
    project.command('edit_task', dict(ident='01.01', changes=dict(add_labels=['reviewed'])))
    assert project.capture().status('01.01', history=True).data['history'] == history
    refuse(project, lambda: project.command('add_task', dict(title='Refused allocation', in_sequence='steps')))

    # Explicit no-growth exchange: the final catalogue is assessed once.
    exchange = dict(schema_version=1, request_id='example:size-exchange', operations=[
        dict(kind='sequence', operation='edit', id='steps',
             fields=dict(items=['01.01','01.02','01.05','G41.1']))])
    reviewed = project.preview(exchange)
    assert reviewed.can_apply and not any(reviewed.required_actions.values())
    applied = project.apply(exchange, expected_revision=reviewed.revision)
    assert applied.data['warnings']
    assert project.apply(exchange, expected_revision=reviewed.revision).already_applied

    # Only an explicit author decision removes this temporary member's order.
    # This does not remove its labels, delivery membership or explicit prerequisites.
    move = dict(targets=['01.05'], source={'01.05':dict(sequence='steps', position=2)},
        destination=None, position=None, reason='This example member is independent', request_id='example:size-reduce')
    reviewed = project.command('move_tasks', dict(request=move), dry_run=True)
    assert reviewed.data['required_actions'] == dict(acknowledge_gates=['G41.1'], reopen=[],
        clear_selection=[], cancel_deferrals=[]), reviewed.data['required_actions']
    move['actions'] = dict(acknowledge_gates=['G41.1'])
    reviewed = project.command('move_tasks', dict(request=move), dry_run=True)
    assert reviewed.data['can_apply']
    project.command('move_tasks', dict(request=move), expected_revision=reviewed.revision)
    assert observe('reduced-still-oversized')['count'] == 2

    placement = dict(targets=['02.01'], disposition='planned', reason='Reviewed explicit placement',
        in_sequence='steps', at_end=True, request_id='example:size-placement')
    assert not project.command('disposition_tasks', placement, dry_run=True).data['can_apply']
    refuse(project, lambda: project.command('disposition_tasks', placement))
    growth = dict(schema_version=1, request_id='example:size-growth', operations=[
        dict(kind='create', ref='new', title='Refused bulk allocation'),
        dict(kind='sequence', operation='edit', id='steps',
             fields=dict(items=['01.01','01.02','$new','G41.1']))])
    reviewed = project.preview(growth)
    assert not reviewed.can_apply
    refuse(project, lambda: project.apply(growth, expected_revision=reviewed.revision))

    configure(project, original, 1, basis='total', mode='enforce')
    assert observe('total-basis')['count'] == 3
    configure(project, original, 1, mode='enforce')
    reopened = project.command('reopen_task', dict(ident='01.01', reason='Example truthful correction'))
    assert reopened.data['warnings'] and observe('truthful-reopen')['count'] == 3

    final = project.capture()
    assert final.sequence_status('steps').data['items'] == ['01.01','01.02','G41.1']
    assert final.status('01.02').data['metadata']['requires'] == requires == ['09.01']
    assert {i:{k:v for k,v in final.status(i).data['delivery_membership'].items() if k!='primary_owner'}
            for i in membership} == membership
    # Current prospective ownership includes this work again after truthful reopen.
    assert final.status('01.01').data['delivery_membership']['primary_owner'] == 'delivery'
    current_release = final.release_status('v1').data
    assert current_release['items'] == release['items'] == ['01.01','01.02','01.03']
    assert current_release['coverage'] == release['coverage']
    assert current_release['gate']['task'] == release['gate']['task'] == 'G43.1'
    assert final.status('02.01').data['disposition'] == 'unplanned'
    assert (root/'DONE.md').read_bytes() == journal
    assert final.status('01.01', history=True).data['history'][0]['cycle'] == history[0]['cycle']
    assert not final.status('01.01').data['complete']
    assert not final.status('G43.1').data['complete']
    assert final.status('01.03').data['labels'] == ['v1']
    assert final.check(generated=True, strict_evidence=True).data['warnings']
    return dict(passed=True, root=project.root, observations=observations,
        original_cycle=history[0]['cycle'], acceptance_pending=True,
        phases=['disabled-and-independent-scope','warning-growth','lower-cap-and-refuse-growth',
                'final-exchange-and-explicit-reduction','planning-and-bulk-refusal','both-bases-and-truthful-correction'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    args = parser.parse_args()
    print(json.dumps(execute(initialize(args.root)), ensure_ascii=True))

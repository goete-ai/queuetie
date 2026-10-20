"""Public API roadmap example: releases, milestones, members and gates.

python roadmap_views.py /absolute/path/to/new-roadmap-example
Completion messages below are this example's claims, not tests run by queuetie.
"""
import argparse
import json
from pathlib import Path

from queuetie.api import Project


def initialize(root):
    """Release v1 commits to parser and adapter; extra is in no release."""
    root = Path(root)
    if not root.is_absolute() or root.exists():
        raise ValueError('choose a fresh absolute example root')
    project = Project(root)
    project.command('initialize')
    # Configuration is authored input; the roadmap document is a native output.
    config = root/'queuetie.toml'
    config.write_text(config.read_text(encoding='utf-8') +
        '\n[views]\nroadmap = "views/Roadmap.md"\nroadmap_filters = { member_limit = 20 }\n', encoding='utf-8')
    project.command('sync')
    for ident, labels in (('01.01', ['core']), ('01.02', ['core']), ('02.01', []), ('03.01', []),
                          ('04.01', []), ('G42.1', []), ('G43.1', []), ('G44.1', []), ('G50.1', [])):
        project.command('add_task', dict(ident=ident, title='Example ' + ident, labels=labels))
    project.command('add_task', dict(ident='05.01', title='Retained idea', disposition='unplanned',
                                     reason='Review before committing'))
    project.command('add_task', dict(ident='05.02', title='Declined proposal', disposition='rejected',
                                     reason='Outside this product'))
    # Separate gate groups: two legacy gates in one group would keep a real
    # final-group-gate edge until it is explicitly replaced.
    project.command('change_milestone', dict(operation='add', ident='parser', title='Parser',
        items=['01.01', '01.02'], gate='G42.1', convert_gate=True))
    project.command('change_milestone', dict(operation='add', ident='adapter', title='Adapter',
        items=['02.01'], gate='G43.1', convert_gate=True))
    project.command('change_milestone', dict(operation='add', ident='extra', title='Extra',
        items=['03.01'], gate='G44.1', convert_gate=True))
    project.command('change_release', dict(operation='add', ident='v1', title='Version one', gate='G50.1',
        convert_gate=True, commitments=[{'milestone': 'parser'}, {'milestone': 'adapter'}],
        requires=['G42.1', 'G43.1']))
    # The only real order between the milestones: 02.01 follows 01.02.
    project.command('change_sequence', dict(operation='add', ident='flow', title='Flow', items=['01.02', '02.01']))
    return project


def milestones(report):
    found = {m['milestone']: m for r in report['releases'] for m in r['milestones']}
    found.update({m['milestone']: m for m in report['unreleased_milestones']})
    return found


def execute(project):
    root = Path(project.root)
    phases = []
    view = root/'views/Roadmap.md'

    # 1. The tree: release, then milestones, then members and gate; the rest apart.
    report = project.capture().roadmap_status().data
    assert [r['release'] for r in report['releases']] == ['v1']
    assert [m['milestone'] for m in report['releases'][0]['milestones']] == ['parser', 'adapter']
    assert [m['milestone'] for m in report['unreleased_milestones']] == ['extra']
    assert [r['task'] for r in report['unowned']['items']] == ['04.01']
    assert (report['unplanned']['count'], report['rejected']['count']) == (1, 1)
    phases.append('release-milestone-member-tree')

    # 2. Display order is presentation; real order carries its provenance.
    found = milestones(report)
    assert found['adapter']['members'][0]['constraints'] == [
        dict(task='01.02', title='Example 01.02', kinds=['sequence flow'], via=[])]
    assert all(not m['constraints'] for m in found['parser']['members'])
    project.command('change_milestone', dict(operation='edit', ident='parser', items=['01.02', '01.01']))
    reordered = milestones(project.capture().roadmap_status().data)
    assert [c for m in reordered['adapter']['members'] for c in m['constraints']] == \
           [c for m in found['adapter']['members'] for c in m['constraints']]
    phases.append('display-order-implies-no-dependency')

    # 3. Implementation complete is not acceptance; only the gate accepts.
    for ident in ('01.01', '01.02', '02.01'):
        project.command('done_task', dict(ident=ident, message='Example verified ' + ident))
    adapter = milestones(project.capture().roadmap_status().data)['adapter']
    assert adapter['implementation_complete'] and adapter['acceptance']['state'] == 'pending'
    project.command('done_task', dict(ident='G43.1', message='Example adapter accepted.'))
    adapter = milestones(project.capture().roadmap_status().data)['adapter']
    assert adapter['acceptance']['state'] == 'accepted'
    phases.append('implementation-separate-from-acceptance')

    # 4. Changing accepted scope needs an explicit reopen; the change stays visible.
    project.command('add_task', dict(ident='02.02', title='Example 02.02'))
    project.command('reopen_task', dict(ident='G43.1', reason='Adapter scope grows'))
    project.command('change_milestone', dict(operation='edit', ident='adapter', items=['02.01', '02.02']))
    adapter = milestones(project.capture().roadmap_status().data)['adapter']
    assert adapter['acceptance']['state'] == 'pending'
    assert (adapter['last_accepted']['members'], adapter['last_accepted']['added']) == (['02.01'], ['02.02'])
    phases.append('changed-accepted-scope')

    # 5. Filters select rows; counts keep describing whole scopes.
    snapshot = project.capture()
    narrow = snapshot.roadmap_status(milestones=['adapter'], member_limit=1).data
    adapter = milestones(narrow)['adapter']
    assert (len(adapter['members']), adapter['members_matched'], adapter['members_truncated']) == (1, 2, True)
    assert adapter['implementation']['total'] == 2
    labelled = milestones(snapshot.roadmap_status(labels=['core']).data)
    assert [m['task'] for m in labelled['adapter']['members']] == [] and labelled['adapter']['members_total'] == 2
    phases.append('filters-and-bounds')

    # 6. The generated document follows every native write.
    text = view.read_text(encoding='utf-8')
    assert text.startswith('<!-- Generated by queuetie; do not edit. -->')
    assert 'Display order is presentation only and implies no dependency.' in text
    assert 'Last accepted scope: 02.01 (added since: 02.02).' in text
    snapshot.check(generated=True, strict_evidence=True)
    phases.append('generated-view-current')
    return dict(passed=True, phases=phases, view_bytes=len(text.encode('utf-8')))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    args = parser.parse_args()
    project = initialize(args.root.resolve())
    print(json.dumps(execute(project), indent=2))


if __name__ == '__main__':
    main()

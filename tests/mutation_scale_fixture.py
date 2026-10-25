"""A Plymux-shaped tracker for mutation-cost budgets (46.03), built only through native operations.

Plymux's tracker has about 1,435 tasks, 105 milestones and 13 releases, with
typed references, completion history and notes. `build` reproduces that shape at
a chosen size: groups of tasks with intra-group dependencies, one milestone
per group (with its gate), releases committing to several milestones, typed
`milestone:...:acceptance` references and some completed and noted work.
"""
from pathlib import Path

from queuetie.api import Project


def build(root, *, groups=12, tasks=10, releases=3):
    project = Project(Path(root).resolve())
    project.command('initialize')
    rows = []
    for g in range(1, groups + 1):
        for t in range(1, tasks + 1):
            ident = f'{g:02}.{t:02}'
            rows.append(dict(kind='create', ref=f'g{g}t{t}', id=ident, title=f'Task {ident}',
                             description=f'Synthetic work item {ident} in group {g}.',
                             priority=100 + t, labels=['scale', f'kind-{t % 3}'],
                             requires=[f'{g:02}.{t - 1:02}'] if t > 1 and t % 4 else []))
        rows.append(dict(kind='create', ref=f'gate{g}', id=f'G{g:02}.1', title=f'Accept group {g}'))
    request = dict(schema_version=1, request_id='scale.fixture', operations=rows)
    project.apply(request, expected_revision=project.preview(request).revision)
    for g in range(1, groups + 1):
        project.command('change_milestone', dict(operation='add', ident=f'm{g}', title=f'Milestone {g}',
            items=[f'{g:02}.{t:02}' for t in range(1, tasks + 1)], gate=f'G{g:02}.1', convert_gate=True))
    per = max(1, groups // releases)
    for r in range(releases):
        members = [f'm{g}' for g in range(r * per + 1, min(groups, (r + 1) * per) + 1)]
        gate = f'G{90 + r:02}.1'
        project.command('add_task', dict(ident=gate, title=f'Release gate {r}'))
        project.command('change_release', dict(operation='add', ident=f'v{r}', title=f'Release {r}', gate=gate,
            convert_gate=True, commitments=[dict(milestone=m) for m in members],
            requires=[f'milestone:{m}:acceptance' for m in members]))
    # Typed references from ordinary work to earlier milestones, as Plymux uses them.
    for g in range(2, groups + 1):
        project.command('edit_task', dict(ident=f'{g:02}.01', changes=dict(requires=[f'milestone:m{g - 1}:acceptance'])))
    # Completion history and notes on the first group's leading tasks.
    for t in range(1, min(tasks, 3) + 1):
        project.command('done_task', dict(ident=f'01.{t:02}', message=f'Completed 01.{t:02}.'))
        project.command('note_task', dict(ident=f'01.{t + 3:02}', message='Progress observation.'))
    return project

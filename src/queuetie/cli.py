"""Maintain a Markdown task catalogue, pending queue, and completion journal."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import re
import sys
from . import __version__
from .catalogue import META, read_tasks
from .config import discover_root
from .errors import TaskError
from .operations import add_task, complete_task, edit_task, initialize, mutate, render
from .tracker import DEFAULT_DEFERRAL_COMMITS, Tracker


def _common(parser, *, suppress=False):
    default = argparse.SUPPRESS if suppress else None
    parser.add_argument('--root', type=Path, default=default,
                        help='project directory (default: discover from the working directory)')
    parser.add_argument('--json', action='store_true', default=argparse.SUPPRESS if suppress else False,
                        help='write machine-readable JSON')
    parser.add_argument('--include-optional', action='store_true',
                        default=argparse.SUPPRESS if suppress else False,
                        help='include explicitly optional groups in selection/planning/completion')


def _fields(parser, *, add=False):
    parser.add_argument('--title', required=add, help='single-line task title')
    description = parser.add_mutually_exclusive_group()
    description.add_argument('--description', help='Markdown description; an empty string clears it')
    description.add_argument('--description-file', type=Path, help='UTF-8 Markdown description file')
    parser.add_argument('--priority', type=int, default=100 if add else None,
                        help='nonnegative integer; lower numbers are more urgent (default for new tasks: 100)')
    for name in ('requires', 'after'):
        parser.add_argument('--' + name, nargs='*', metavar='ID',
                            help=f'replace {name} dependencies; pass no IDs to clear')
    unit = parser.add_mutually_exclusive_group()
    unit.add_argument('--unit', help='joint work-unit name (lowercase kebab-case)')
    if not add:
        unit.add_argument('--clear-unit', action='store_true', help='remove joint work-unit membership')


def build_parser():
    parser = argparse.ArgumentParser(prog='queuetie', description=__doc__, allow_abbrev=False)
    parser.add_argument('--version', action='version', version=f'queuetie {__version__}')
    _common(parser)
    commands = parser.add_subparsers(dest='command', required=True)
    help_text = {
        'init': 'initialize a project or adopt an existing catalogue without resetting it',
        'add': 'add a new pending task with a stable ID',
        'status': 'inspect an item’s status, or summarize the project',
        'edit': 'change a task title, description, priority, or dependency metadata',
        'done': 'mark an item done and record a required message (or explicitly omit it)',
        'plan': 'forecast the next advisory work units',
        'list': 'alias for plan', 'next': 'print the next recommended task ID',
        'ready': 'list prerequisite-ready work units and any deferrals',
        'why': 'explain an item’s prerequisites and deferrals',
        'show': 'show complete task/unit definitions and linked working context',
        'check': 'validate catalogue, policy, state, and optionally generated TODO',
        'render': 'regenerate the pending TODO view',
        'sync': 'reconcile task state and regenerate TODO after manual catalogue edits',
        'select': 'record the chosen ready work item',
        'defer': 'temporarily defer work for a number of Git commits',
        'undefer': 'remove an explicit deferral',
        'clear-current': 'clear the active selection without completing it',
        'compare': 'compare another canonical catalogue without modifying either file',
    }
    for name, help_ in help_text.items():
        aliases = ['complete'] if name == 'done' else ['update', 'mutate'] if name == 'edit' else []
        sub = commands.add_parser(name, aliases=aliases, help=help_, description=help_, allow_abbrev=False)
        _common(sub, suppress=True)
        if name in {'plan', 'list', 'render', 'check'}:
            sub.add_argument('--next', type=int, default=10, help='forecast length in work units (default: 10)')
        if name in {'why', 'show', 'select', 'defer', 'undefer', 'edit', 'done', 'add'}:
            sub.add_argument('task', help='stable task ID, such as 01.01')
        if name == 'status':
            sub.add_argument('task', nargs='?', help='task ID; omit for a project summary')
        if name == 'init':
            for field in ('tasks', 'todo', 'done', 'state', 'policy'):
                sub.add_argument('--' + field + '-file', '--' + field, dest=field + '_file',
                                 help='relative project path, persisted in queuetie.toml')
            sub.add_argument('--optional-group', action='append', metavar='NN',
                             help='declare an optional two-digit group; repeat for more groups')
        if name in {'edit', 'add'}:
            _fields(sub, add=name == 'add')
        if name == 'done':
            message = sub.add_mutually_exclusive_group(required=True)
            message.add_argument('-m', '--message', help='nonempty completion message (Markdown)')
            message.add_argument('--message-file', '--evidence-file', type=Path, dest='message_file',
                                 help='nonempty UTF-8 Markdown completion message file')
            message.add_argument('--no-message', '--allow-empty-message', action='store_true',
                                 help='explicitly omit the completion message; the journal records that omission')
        if name in {'select', 'defer'}:
            sub.add_argument('--reason', default='', help='rationale for the selection or deferral')
        if name == 'defer':
            sub.add_argument('--for-commits', type=int, default=DEFAULT_DEFERRAL_COMMITS,
                             help='expire after N first-parent commits (default: 5)')
        if name == 'check':
            sub.add_argument('--generated', action='store_true', help='also require TODO to match this forecast')
        if name == 'compare':
            sub.add_argument('catalogue', type=Path)
    return parser


def _summary(tracker):
    plan = tracker.plan()
    return {'tasks': len(tracker.tasks), 'done': len(tracker.done),
            'pending': plan['total_pending_tasks'], 'enabled_pending': plan['pending_tasks'],
            'optional_excluded_pending': plan['optional_excluded_pending'],
            'queue_status': plan['queue_status'], 'current': tracker.active(), 'head': tracker.head,
            'root': str(tracker.root), 'files': dict(tracker.config.names)}


def _human_status(result):
    if 'task' not in result:
        print(f'{result["tasks"]} tasks: {result["done"]} done, {result["pending"]} pending '
              f'({result["optional_excluded_pending"]} optional excluded).')
        print('Queue:', result['queue_status'])
        print('Current:', result['current']['task'] if result['current'] else 'none')
        print('Git HEAD:', result['head'] or 'unavailable (ordinary task operations still work)')
        return
    print(f'{result["task"]} — {result["title"]}')
    print(f'Status: {result["status"]}; priority: {result["priority"]}; work unit: {result["unit"]}')
    print('Prerequisites:', ', '.join(x['task'] for x in result['blockers']) or 'none outstanding')
    for entry in result['deferrals']:
        print(f'Deferral {entry["task"]}: {entry["state"]}; {entry["remaining_commits"]} commits remaining; {entry["reason"]}')
        if entry['history_note']:
            print(entry['history_note'])
    if result['description']:
        print('\n' + result['description'])


def _human_plan(result):
    print('Current:', result['current']['task'] if result['current'] else 'none')
    print(f'Remaining: {result["pending_tasks"]}; Git HEAD: {(result["head"] or "unavailable")[:12]}')
    print('\nRecommended next work (advisory; later rows assume earlier completions):')
    for index, row in enumerate(result['forecast'], 1):
        label = ' + '.join(f'{ident} — {title}' for ident, title in zip(row['tasks'], row['titles']))
        availability = 'ready now' if row['ready_now'] else 'after prior forecast work'
        if row['fallback']:
            availability = f'still deferred; {row["remaining_commits"]} commits remaining'
        if row['blockers']:
            availability += '; waiting for ' + ', '.join(x['task'] for x in row['blockers'])
        if any(x['state'] == 'reconsider now' for x in row['deferrals']):
            availability += '; deferral expired — reconsider now'
        print(f'{index}. {label} [{availability}]')
    if not result['forecast'] or result['after_forecast'] in {'all ready work deferred', 'unmet prerequisites'}:
        print('Forecast status:', result['after_forecast'])
    print('\nTemporary deferrals:')
    for row in result['deferred']:
        print(f'{row["task"]}: {row["reason"]} ({row["remaining_commits"]} commits remaining; {row["state"]})')
        if row['history_note']:
            print(row['history_note'])
    if not result['deferred']:
        print('None.')


def _human_show(result):
    print('Canonical catalogue:', result['catalogue'])
    print(f'Work unit: {result["unit"]}; requested task: {result["task"]}')
    if result['current']:
        print('Current:', result['current']['task'])
    if result['group_context']:
        print('\n' + result['group_context'])
    for member in result['members']:
        print('\n' + member['definition'])
        print('\nPrerequisite status for', member['task'] + ':')
        for dependency in member['dependencies']:
            state = 'complete' if dependency['complete'] else 'pending'
            print(f'- {dependency["task"]}: {state} ({", ".join(dependency["kinds"])})')
        if not member['dependencies']:
            print('None.')
        if not member['enabled']:
            print('Optional work: excluded from default selection.')
    print('\nOutstanding work-unit prerequisites:', ', '.join(x['task'] for x in result['blockers']) or 'none')
    for entry in result['deferrals']:
        print(f'Deferral {entry["task"]}: {entry["reason"]} ({entry["remaining_commits"]} commits remaining; {entry["state"]})')
    print('\nLinked documents (relative to the catalogue):')
    for link in result['documents']:
        print(f'- {link["label"]}: {link["target"]}')
    if not result['documents']:
        print('None.')


def main(argv=None):
    args = build_parser().parse_args(argv)
    command = {'complete': 'done', 'update': 'edit', 'mutate': 'edit'}.get(args.command, args.command)
    root = (args.root or (Path.cwd() if command == 'init' else discover_root())).resolve()
    try:
        if command == 'init':
            paths = {key: getattr(args, key + '_file') for key in ('tasks', 'todo', 'done', 'state', 'policy')
                     if getattr(args, key + '_file') is not None}
            tracker = initialize(root, paths=paths, optional_groups=args.optional_group)
            result = {'operation': 'init', 'result': 'ok', **_summary(tracker)}
        elif command == 'done':
            tracker = complete_task(root, args.task, args.message_file, message=args.message,
                                    no_message=args.no_message, include_optional=args.include_optional)
            result = {'operation': 'done', 'task': args.task, 'result': 'ok',
                      'current': tracker.state['current'], 'head': tracker.head}
        elif command == 'edit':
            changes = {key: getattr(args, key) for key in ('title', 'priority', 'description', 'requires', 'after', 'unit')
                       if getattr(args, key) is not None}
            if args.clear_unit:
                changes['unit'] = None
            tracker = edit_task(root, args.task, changes=changes, description_file=args.description_file,
                                include_optional=args.include_optional)
            result = {'operation': 'edit', 'result': 'ok', **tracker.status(args.task)}
        elif command == 'add':
            tracker = add_task(root, args.task, title=args.title, description=args.description or '',
                               description_file=args.description_file, priority=args.priority,
                               requires=args.requires or [], after=args.after or [], unit=args.unit,
                               include_optional=args.include_optional)
            result = {'operation': 'add', 'result': 'ok', **tracker.status(args.task)}
        elif command in {'sync', 'select', 'defer', 'undefer', 'clear-current'}:
            tracker = mutate(root, command, ident=getattr(args, 'task', None), reason=getattr(args, 'reason', ''),
                             interval=getattr(args, 'for_commits', DEFAULT_DEFERRAL_COMMITS),
                             include_optional=args.include_optional)
            result = {'operation': command, 'head': tracker.head, 'current': tracker.state['current'], 'result': 'ok'}
        elif command == 'render':
            tracker = render(root, count=args.next, include_optional=args.include_optional)
            result = {'operation': 'render', 'result': 'ok', 'output': str(tracker.config.todo)}
        else:
            tracker = Tracker(root, include_optional=args.include_optional)
            if command == 'status':
                result = tracker.status(args.task) if args.task else _summary(tracker)
            elif command in {'plan', 'list', 'next'}:
                result = tracker.plan(1 if command == 'next' else args.next)
                if command == 'next' and not args.json:
                    if result['forecast']:
                        if result['forecast'][0]['fallback']:
                            print('Deferred candidate: inspect plan/why and undefer before selection.', file=sys.stderr)
                        print(result['forecast'][0]['tasks'][0])
                        return 0
                    if result['pending_tasks'] == 0:
                        print('no_task')
                        return 0
                    print('No recommendation: ' + result['after_forecast'], file=sys.stderr)
                    return 3
            elif command == 'ready':
                result = tracker.ready()
            elif command == 'why':
                result = tracker.why(args.task)
            elif command == 'show':
                result = tracker.show(args.task)
            elif command == 'check':
                if args.generated and (not tracker.config.todo.exists() or
                                       tracker.config.todo.read_bytes() != tracker.markdown(args.next).encode('utf-8')):
                    raise TaskError(f'{tracker.config.todo.name} is stale; run queuetie render (or sync after manual completion)')
                result = {'result': 'ok', 'tasks': len(tracker.tasks), 'work_units': len(tracker.units),
                          'head': tracker.head, 'cycles': 0}
            elif command == 'compare':
                other = read_tasks(args.catalogue, metadata=False)
                def normalized(body):
                    return re.sub(r'\s+', ' ', META.sub('', body).replace('TODO.md', 'TASKS.md')).strip()
                shared = tracker.tasks.keys() & other.keys()
                result = {'only_local': sorted(tracker.tasks.keys() - other.keys()),
                          'only_incoming': sorted(other.keys() - tracker.tasks.keys()),
                          'state_changes': [{'task': x, 'local_complete': tracker.tasks[x].done,
                                             'incoming_complete': other[x].done} for x in other if x in shared
                                            and tracker.tasks[x].done != other[x].done],
                          'definition_changes': [x for x in other if x in shared and (
                              tracker.tasks[x].title != other[x].title or
                              normalized(tracker.tasks[x].body).split('**', 2)[-1] !=
                              normalized(other[x].body).split('**', 2)[-1])]}
                print(json.dumps(result, indent=2, ensure_ascii=False))
                return int(any(result.values()))
        if args.json:
            print(json.dumps(result, indent=2, ensure_ascii=False))
        elif command == 'status':
            _human_status(result)
        elif command == 'show':
            _human_show(result)
        elif command in {'plan', 'list'}:
            _human_plan(result)
        elif command in {'add', 'edit'}:
            print(f'{command.capitalize()}ed {args.task}: {result["title"]} (priority {result["priority"]}).'
                  if command == 'edit' else f'Added {args.task}: {result["title"]}.')
        elif command == 'done':
            print(f'Completed {args.task}; recorded in {tracker.config.names["done"]} and refreshed {tracker.config.names["todo"]}.')
        elif command == 'init':
            print(f'Initialized queuetie at {root}; {len(tracker.tasks)} tasks. Existing definitions and completion notes retained.')
        else:
            print(json.dumps(result, indent=2, ensure_ascii=False))
        return 3 if command == 'next' and not result['forecast'] and result['pending_tasks'] else 0
    except BrokenPipeError:
        return 0
    except (TaskError, OSError, UnicodeError) as error:
        print(f'queuetie: {error}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())

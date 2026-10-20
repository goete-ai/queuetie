"""Read-only Bash completion lookup. Never dispatch a task operation or bootstrap a venv."""
from __future__ import annotations
import argparse
from pathlib import Path
import sys

# Run the packaged helper by its absolute path using Python -I -B. Resolve only
# this installation's package, never a module in the user's current project.
if __name__ == '__main__' and not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from queuetie.shell_completion import main
    raise SystemExit(main())

from .cli import build_parser, COMMANDS, PROVIDER_ACTIONS, MODEL_ACTIONS
from .config import discover_root
from .errors import TaskError
from .tracker import Tracker


def _options(parser):
    return {name: action for action in parser._actions for name in action.option_strings}


def _context(words):
    parser = build_parser()
    commands = next(a.choices for a in parser._actions if isinstance(a, argparse._SubParsersAction))
    command, values, positional, expected, literal = None, {}, [], None, False
    options = _options(parser)
    def remember(action, value):
        if isinstance(action, (argparse._AppendAction, argparse._ExtendAction)) or action.nargs in ('*', '+'):
            values.setdefault(action.dest, []).append(value)
        else:
            values[action.dest] = value

    for word in words:
        if expected is not None:
            # nargs '*' and '+' continue until the next option; scalar options
            # consume one word, including a title which happens to name a verb.
            if expected.nargs not in ('*', '+') or not word.startswith('-'):
                remember(expected, word)
                if expected.nargs not in ('*', '+'):
                    expected = None
                continue
            expected = None
        if word == '--' and not literal:
            literal = True
        elif not literal and word.startswith('-'):
            key, sep, value = word.partition('=')
            action = options.get(key)
            if action is None:
                return None
            if action.nargs == 0:
                if sep: return None
                values[action.dest] = action.const if action.const is not None else True
            elif sep:
                if action.nargs in ('*', '+') and not isinstance(action, argparse._ExtendAction):
                    values[action.dest] = []
                remember(action, value)
            else:
                if isinstance(action, (argparse._AppendAction, argparse._ExtendAction)):
                    values.setdefault(action.dest, [])
                else:
                    values[action.dest] = [] if action.nargs in ('*', '+') else None
                expected = action
        elif command is None:
            if word not in commands: return None
            command = word
            options = _options(commands[command])
        elif command in {'providers', 'model'} and ('provider_action' if command == 'providers' else 'model_action') not in values:
            actions_by_name = PROVIDER_ACTIONS if command == 'providers' else MODEL_ACTIONS
            if word not in actions_by_name: return None
            values[('provider_action' if command == 'providers' else 'model_action')] = word
            actions = next(a.choices for a in commands[command]._actions if isinstance(a, argparse._SubParsersAction))
            options = _options(actions[word])
        else:
            positional.append(word)
    return command, values, positional, expected, literal, options


def suggest(words):
    """Words exclude executable name and include the current (possibly empty) word."""
    if not words: words = ['']
    current = words[-1]
    context = _context(words[:-1])
    if context is None: return []
    command, values, positional, expected, literal, options = context
    prefix = ''
    if not literal and current.startswith('--') and '=' in current:
        name, current = current.split('=', 1)
        expected = options.get(name)
        if expected is None or expected.nargs == 0: return []
        prefix = name + '='
    elif not literal and current.startswith('-'):
        names = list(options)
        if values.get('sequence'):
            forbidden = {'priority','requires','after','unit','clear_unit','clear_parent','tree','in_sequence','group','parent',
                         'include_optional','context','history','impact','dependencies','all','review','id','search','state','disposition',
                         'model_provider','model_spec','model_spec_file','model_validation','clear_model','has_model',
                         'min_priority','max_priority','sort','limit','offset','allow_done','also','labels','add_labels','remove_labels','label','label_mode','label_scope','aliases',
                         'milestone','release','delivery','commitments_file','gate','convert_gate','ownership','expected_revision','in_milestone'}
            forbidden.update({'resolution', 'resolution_target', 'evidence_note', 'evidence_message', 'amend_resolution'})
            if command == 'add':
                forbidden.update({'reason', 'reason_file', 'reason_editor', 'request_id'})
            if command == 'done':
                forbidden.discard('include_optional')
            names = [n for n in names if options[n].dest not in forbidden]
        elif values.get('milestone') or values.get('release') or values.get('delivery'):
            allowed = {'help','root','json','title','description','description_file','items','gate',
                       'convert_gate','ownership','expected_revision','requires','after','dry_run','milestone'}
            if command == 'status':
                allowed = {'help','root','json','milestone','release','delivery','search','state','disposition','parent','group',
                           'label','label_mode','model_provider','has_model','min_priority','max_priority','sort','limit','offset'}
            elif values.get('release'):
                allowed = (allowed - {'milestone','items','ownership'}) | {'release','commitments_file'}
            names = [n for n in names if options[n].dest in allowed]
        else:
            names = [n for n in names if options[n].dest != 'items']
        if values.get('id') or command == 'select' and values.get('clear'):
            names = [n for n in names if options[n].dest != 'resolve_model']
        if values.get('resolve_model'):
            names = [n for n in names if options[n].dest not in {'id', 'clear', 'resolve_model'}]
        if command == 'add':
            if values.get('disposition') in ('unplanned', 'rejected'):
                names = [n for n in names if options[n].dest not in {'in_sequence', 'in_milestone'}]
            elif values.get('disposition') == 'planned':
                names = [n for n in names if options[n].dest not in {'reason', 'reason_file', 'reason_editor'}]
            if values.get('reason') is not None:
                names = [n for n in names if options[n].dest not in {'reason_file', 'reason_editor'}]
            if values.get('reason_file') is not None:
                names = [n for n in names if options[n].dest not in {'reason', 'reason_editor'}]
        if command == 'disposition':
            if values.get('to') in ('unplanned', 'rejected'):
                names = [n for n in names if options[n].dest not in
                         {'group_only', 'in_sequence', 'at_start', 'at_end', 'before_item', 'after_item'}]
            if values.get('group_only'):
                names = [n for n in names if options[n].dest not in
                         {'in_sequence', 'at_start', 'at_end', 'before_item', 'after_item'}]
            if values.get('in_sequence') is not None:
                names = [n for n in names if options[n].dest != 'group_only']
            chosen = {k for k in ('at_start', 'at_end', 'before_item', 'after_item') if values.get(k)}
            if chosen:
                names = [n for n in names if options[n].dest not in
                         {'at_start', 'at_end', 'before_item', 'after_item'} - chosen]
            if values.get('reason') is not None:
                names = [n for n in names if options[n].dest not in {'reason_file', 'reason_editor'}]
            if values.get('reason_file') is not None:
                names = [n for n in names if options[n].dest not in {'reason', 'reason_editor'}]
        if command in {'add', 'disposition'}:
            destination = values.get('disposition' if command == 'add' else 'to')
            if destination in ('planned', 'unplanned'):
                names = [n for n in names if options[n].dest not in
                         {'resolution', 'resolution_target', 'evidence_note', 'evidence_message', 'amend_resolution'} |
                         ({'request_id', 'expected_revision'} if command == 'add' else set())]
            if destination in ('planned', 'unplanned') or values.get('dry_run') or values.get('editor'):
                names = [n for n in names if options[n].dest != 'reason_editor']
            if values.get('reason_editor'):
                names = [n for n in names if options[n].dest not in {'reason', 'reason_file', 'editor', 'dry_run'}]
        if command == 'move':
            if values.get('request_file') is not None:
                names = [n for n in names if options[n].dest in {'help', 'root', 'json', 'dry_run', 'expected_revision'}]
            elif positional or any(values.get(k) is not None for k in
                    ('source', 'to', 'position', 'reason', 'request_id', 'acknowledge_gates',
                     'reopen', 'clear_selection', 'cancel_deferrals')) or values.get('detach') or values.get('include_optional'):
                names = [n for n in names if options[n].dest != 'request_file']
            if values.get('detach'):
                names = [n for n in names if options[n].dest not in {'to', 'position'}]
            elif values.get('to') is not None or values.get('position') is not None:
                names = [n for n in names if options[n].dest != 'detach']
        if command == 'status':
            if values.get('labels'):
                names = [n for n in names if options[n].dest not in
                         {'all', 'tree', 'review', 'rejected', 'id', 'context', 'history', 'impact', 'dependencies',
                          'sequence', 'milestone', 'release', 'delivery', 'resolve_model'}]
            elif positional or any(values.get(k) for k in ('all', 'tree', 'review', 'rejected', 'id', 'context', 'history', 'impact', 'dependencies')):
                names = [n for n in names if options[n].dest not in {'labels', 'label_scope'}]
            # Bare-command discovery reflects the actual parser, including
            # conditional flags. Once review or review IDs are requested, hide
            # incompatible views but keep --review discoverable after --id.
            if values.get('review') or values.get('id'):
                names = [n for n in names if options[n].dest not in
                         {'all', 'tree', 'labels', 'label_scope', 'context', 'history', 'impact', 'dependencies', 'sequence'}]
            if positional or any(values.get(k) for k in ('all', 'tree', 'context', 'history', 'impact', 'dependencies')):
                names = [n for n in names if options[n].dest not in {'review', 'id'}]
            if any(v != 'unplanned' for v in values.get('disposition', ())) or 'removed' in values.get('state', ()):
                names = [n for n in names if options[n].dest not in {'review', 'id'}]
            if values.get('has_model') is False:
                names = [n for n in names if n not in {'--has-model', '--model-provider'}]
            elif values.get('has_model') is True or values.get('model_provider'):
                names = [n for n in names if n != '--no-model']
        return sorted(n for n in names if n.startswith(current))
    if command in {'claim', 'renew', 'release', 'takeover'}:
        dest = expected.dest if expected is not None else 'task'
        if dest not in {'task','claimant'} or dest == 'task' and positional: return []
        root = Path(values['root']) if values.get('root') is not None else discover_root()
        tracker = Tracker(root, include_optional=bool(values.get('include_optional')))
        from .claim_state import claim_for, expired
        if dest == 'claimant':
            candidates = sorted({e['request']['claimant'] for e in tracker.state.get('claim_events', []) if e['request'] is not None})
        else:
            candidates=[]
            for ident,task in tracker.tasks.items():
                lease=claim_for(tracker,ident)
                if command == 'claim':
                    if lease is None and tracker.status(ident)['selectable']: candidates.append(ident)
                elif lease is not None and (command not in {'renew','release'} or not values.get('claimant') or lease['claimant']==values['claimant']):
                    if command=='release' or command=='renew' and not expired(lease,tracker.now) or command=='takeover' and (expired(lease,tracker.now) or values.get('force')):
                        candidates.append(ident)
        return [prefix+c for c in candidates if c.startswith(current)]
    if command == 'disposition':
        candidates = list(expected.choices) if expected is not None and expected.choices else _commitment_candidates(values, positional, expected)
        return [prefix + candidate for candidate in candidates if candidate.startswith(current)]
    if command == 'move':
        return [prefix + candidate for candidate in _move_candidates(values, positional, expected)
                if candidate.startswith(current)]
    provider_value = expected is not None and expected.dest in {'provider', 'model_provider', 'candidate'}
    provider_operand = (command == 'providers' and expected is None and not positional
                        and values.get('provider_action') in {'show', 'check', 'approve', 'revoke'}
                        and not values.get('trust_directory'))
    if provider_value or provider_operand:
        if values.get('sequence') or command == 'status' and values.get('has_model') is False:
            return []
        from .provider_completion import provider_candidates
        candidates = provider_candidates(command, values, positional,
                                         identities=expected is not None and expected.dest == 'candidate')
        if command == 'status':
            # Stored names can be unknown/uninstalled. Inventory filtering must
            # remain useful for exactly those requests; never resolve them.
            root = Path(values['root']) if values.get('root') is not None else discover_root()
            tracker = Tracker(root)
            candidates = sorted(set(candidates) | {task.model_override['provider']
                for task in [*tracker.tasks.values(), *tracker._archived_tasks.values()]
                if task.model_override is not None})
            candidates = [c for c in candidates if c not in values.get('model_provider', ())]
        return [prefix+c for c in candidates if c.startswith(current)]
    if command in {'providers', 'model'}:
        if expected is not None and expected.choices:
            candidates = [str(v) for v in expected.choices]
        elif expected is None and ('provider_action' if command == 'providers' else 'model_action') not in values:
            candidates = list(PROVIDER_ACTIONS if command == 'providers' else MODEL_ACTIONS)
        else:
            return []
        return [prefix+c for c in candidates if c.startswith(current)]
    if command == 'add' and expected is not None and expected.dest in {'disposition', 'reason', 'reason_file'} and values.get('sequence'):
        return []
    if command == 'add' and expected is not None and expected.dest == 'in_sequence' and values.get('disposition') in ('unplanned', 'rejected'):
        return []
    if expected is not None and expected.choices:
        candidates = list(expected.choices)
        if command == 'status' and values.get('review'):
            if expected.dest == 'disposition':
                candidates = ['unplanned']
            elif expected.dest == 'state':
                candidates = ['pending', 'done']
        if command == 'add' and expected.dest == 'disposition':
            if values.get('in_sequence') is not None or positional and positional[0].startswith('G'):
                candidates = ['planned']
            if values.get('reason') is not None or values.get('reason_file') is not None:
                candidates = [c for c in candidates if c in ('unplanned', 'rejected')]
            if values.get('reason_editor'):
                candidates = [c for c in candidates if c == 'rejected']
    elif command is None and expected is None:
        candidates = list(COMMANDS)
    else:
        dest = expected.dest if expected is not None else 'task'
        identity_fields = {'task','items','also','requires','after','parent','in_sequence','in_milestone','gate','unit','group','optional_group','labels','add_labels','remove_labels','label','resolution_target'}
        if dest not in identity_fields: return []
        if dest == 'task' and command == 'add': return []  # A new identity, never an existing task/name.
        if dest == 'task' and command in {'init','plan','next','sync','check','compare'}: return []
        if dest == 'task' and positional and (command != 'remove' or values.get('sequence')): return []
        if dest == 'task' and values.get('delivery'): return []
        if dest == 'task' and command == 'status' and not (values.get('milestone') or values.get('release')) and any(k in values for k in
                ('all','review','search','state','disposition','parent','group','label','model_provider','has_model','min_priority','max_priority','sort','limit','offset')): return []
        root = Path(values['root']) if values.get('root') is not None else discover_root()
        tracker = Tracker(root, include_optional=bool(values.get('include_optional')))
        if command == 'prerequisites' or dest in {'requires', 'after', 'start_requires', 'start_after'} and ':' in current:
            from .references import candidates as reference_candidates
            boundary = command == 'prerequisites' and dest not in {'requires', 'after'}
            candidates = reference_candidates(tracker, dependent=boundary and any(k in values for k in ('requires', 'after')),
                                               start=boundary)
        elif dest == 'in_milestone' or dest == 'task' and values.get('milestone'):
            candidates = list(tracker.milestones)
        elif dest == 'task' and values.get('release'):
            candidates = list(tracker.releases)
        elif dest == 'gate':
            candidates = [i for i,t in tracker.tasks.items() if t.gate and not t.done and i not in tracker.scoped_gates]
        elif dest == 'in_sequence' or dest == 'task' and values.get('sequence'):
            candidates = list(tracker.sequences)
            if dest == 'task' and command == 'done':
                candidates = [name for name in candidates if tracker.sequences[name].items
                    and tracker.tasks[tracker.sequences[name].items[-1]].gate
                    and tracker.status(tracker.sequences[name].items[-1])['selectable']]
        elif dest in {'group','optional_group'}:
            candidates = sorted({t.group for t in tracker.tasks.values()} | set(tracker.optional_groups) |
                                {tracker.config.defaults['group']})
        elif dest in {'labels', 'add_labels', 'remove_labels', 'label'}:
            candidates = sorted({label for task in [*tracker.tasks.values(), *tracker._archived_tasks.values()]
                                 for label in task.labels})
        elif dest == 'unit':
            candidates = sorted({t.metadata['unit'] for t in tracker.tasks.values() if t.metadata['unit']})
        elif dest == 'also':
            candidates = ([i for i in tracker.tasks if i not in positional] if command == 'edit' else
                          tracker.reopen_impact(positional[0])['required_also'] if positional else [])
        elif dest == 'resolution_target':
            candidates = [i for i,t in tracker.tasks.items() if not t.gate and i not in positional]
        elif dest in {'items','requires','after','start_requires','start_after','parent'}:
            tasks = {**tracker.tasks, **tracker._archived_tasks} if dest == 'parent' and command == 'status' else tracker.tasks
            candidates = [i for i,t in tasks.items()
                          if (dest != 'items' or t.disposition == 'planned' and (not values.get('milestone') or not t.gate)) and
                          (dest != 'parent' or command != 'add' or positional or not t.gate)]
            if dest == 'parent' and command == 'edit':
                from .hierarchy import walk_tree
                targets = [tracker.resolve_id(i) for i in [*positional, *values.get('also', [])]]
                excluded = {i for target in targets if target in tracker.tasks for i, _ in walk_tree(tracker, target)}
                candidates = [i for i in candidates if i not in excluded]
            if dest in {'requires','after'}:
                candidates += sorted({'G'+t.group for t in tracker.tasks.values() if t.gate})
                candidates = [i for i in candidates if i not in positional]
        elif command == 'restore':
            candidates = list(tracker.state.get('removed', {}))
        elif command == 'undefer':
            candidates = list(tracker.state['deferrals'])
        else:
            candidates=[]
            for ident, task in tracker.tasks.items():
                enabled = tracker.enabled(ident)
                if command in {'select', 'done', 'defer'} and task.disposition != 'planned': continue
                if command == 'select' and not tracker.status(ident)['selectable']: continue
                if command == 'done' and (task.done or not enabled or tracker.blockers(task.key)): continue
                if command == 'reopen' and (not task.done or not enabled): continue
                if command == 'remove' and task.done and not values.get('allow_done'): continue
                if command == 'defer':
                    active = tracker.active()
                    if task.done or not enabled or active and tracker.tasks[active['task']].key == task.key: continue
                candidates.append(ident)
            if command == 'status': candidates.extend(tracker.state.get('removed', {}))
        used = values.get(dest, []) if expected is not None and (expected.nargs in ('*','+') or
                    isinstance(expected, (argparse._AppendAction, argparse._ExtendAction))) else positional
        candidates = [c for c in candidates if c not in used]
    return [prefix+c for c in candidates if c.startswith(current)]



def _commitment_candidates(values, positional, expected):
    """Suggest native identities; never run a proposal or grant effect consent."""
    dest = expected.dest if expected is not None else 'task'
    identities = {'task', 'also', 'in_sequence', 'before_item', 'after_item',
                  'clear_selection', 'cancel_deferrals', 'detach', 'acknowledge_gates', 'reopen', 'resolution_target'}
    if dest not in identities or dest == 'task' and positional:
        return []
    if values.get('to') in ('unplanned', 'rejected') and dest in {'in_sequence', 'before_item', 'after_item'}:
        return []
    root = Path(values['root']) if values.get('root') is not None else discover_root()
    tracker = Tracker(root)
    named = [*positional, *values.get('also', [])]
    excluded = {tracker.resolve_id(i) for i in named}
    raw_used = values.get(dest)
    used = {tracker.resolve_id(i) for i in raw_used} if isinstance(raw_used, list) else set()
    if dest == 'in_sequence':
        return list(tracker.sequences)
    if dest == 'resolution_target':
        candidates = [i for i, task in tracker.tasks.items() if not task.gate and i not in excluded]
    elif dest in {'task', 'also'}:
        candidates = [i for i, task in tracker.tasks.items() if not task.gate and (task.disposition != 'rejected' or values.get('to') in (None, 'rejected')) and i not in excluded]
    elif dest in {'before_item', 'after_item'}:
        seq = tracker.sequences.get(values.get('in_sequence'))
        candidates = [i for i in seq.items if i not in excluded] if seq else []
    elif dest == 'acknowledge_gates':
        candidates = [i for i, task in tracker.tasks.items() if task.gate]
    elif dest == 'reopen':
        candidates = [i for i in tracker.tasks if i in tracker.done]
    elif dest == 'clear_selection':
        candidates = [tracker.state['current']['task']] if tracker.state['current'] else []
    elif dest == 'cancel_deferrals':
        candidates = list(tracker.state['deferrals'])
    else:
        candidates = list(tracker.sequence_membership)
    return [i for i in candidates if i not in used]


def _move_candidates(values, positional, expected):
    """Advisory native identities only, never infer or authorize companion sets."""
    if values.get('request_file') is not None:
        return []
    dest = expected.dest if expected is not None else 'targets'
    if dest not in {'targets', 'source', 'to', 'acknowledge_gates', 'reopen', 'clear_selection', 'cancel_deferrals'}:
        return []
    if dest == 'to' and values.get('detach'):
        return []
    root = Path(values['root']) if values.get('root') is not None else discover_root()
    tracker = Tracker(root, include_optional=bool(values.get('include_optional')))
    def canonical(value):
        return tracker.aliases.get(value, value)
    if dest == 'to':
        return list(tracker.sequences)
    if dest == 'source':
        used = {canonical(v.partition('=')[0]) for v in values.get('source', ())}
        targets = positional or list(tracker.tasks)
        candidates = []
        for reference in targets:
            ident = canonical(reference)
            task = tracker.tasks.get(ident)
            if task is None or task.gate or ident in used:
                continue
            name = tracker.sequence_membership.get(ident)
            locator = 'none' if name is None else name + ':' + str(tracker.sequences[name].items.index(ident))
            candidates.append(reference + '=' + locator)
        return candidates
    if dest == 'acknowledge_gates':
        candidates = [i for i, task in tracker.tasks.items() if task.gate]
    elif dest == 'reopen':
        candidates = [i for i, task in tracker.tasks.items() if task.done]
    elif dest == 'clear_selection':
        candidates = [tracker.state['current']['task']] if tracker.state['current'] else []
    elif dest == 'cancel_deferrals':
        candidates = list(tracker.state['deferrals'])
    else:
        candidates = [i for i, task in tracker.tasks.items() if not task.gate and task.disposition == 'planned']
        candidates += [a for a, i in tracker.aliases.items() if i in candidates]
    used = {canonical(v) for v in (positional if dest == 'targets' else values.get(dest, ()))}
    return [v for v in candidates if canonical(v) not in used]

def main(argv=None):
    try:
        words = list(sys.argv[1:] if argv is None else argv)
        if words[:1] == ['--readline-context']:
            if len(words) != 4:
                return 0
            from .shell_words import readline_context
            prefix, arguments = readline_context(*words[1:])
            sys.stdout.write('\0'.join([prefix, *arguments]) + '\0')
            return 0
        for candidate in suggest(words):
            print(candidate)
    except (TaskError, OSError, UnicodeError, ValueError):
        # A partial or corrupt project is not permission to initialize or recover.
        return 0
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

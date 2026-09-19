"""Validated, locked mutations over the same catalogue used by read-only commands."""
from __future__ import annotations
from copy import deepcopy
import json
from pathlib import Path
import re
from .catalogue import HEADER, ID, META, read_tasks, structure_text
from .config import Config, DEFAULT_FILES, validate_policy
from .errors import TaskError, require
from .evidence import completion_evidence
from .storage import atomic_write, decode_json, publish, snapshot, state_lock
from .tracker import DEFAULT_DEFERRAL_COMMITS, Tracker, empty_state


def _json(value) -> str:
    return json.dumps(value, indent=2, ensure_ascii=False) + '\n'


def _policy(config, files):
    raw = files[config.policy]
    value = {'schema': 1, 'optional_groups': []} if raw is None else decode_json(raw, str(config.policy))
    return validate_policy(value, str(config.policy)), raw


def _load(root):
    config = Config.load(root)
    files = snapshot(config.managed_paths())
    require(files[config.config_file] == config.raw, 'configuration changed while reading; retry')
    require(files[config.tasks] is not None, f'{config.tasks}: missing catalogue; run queuetie init')
    text = files[config.tasks].decode('utf-8')
    require(files[config.state] is not None, f'{config.state}: missing task state; run queuetie init')
    state = decode_json(files[config.state], str(config.state))
    tracker = Tracker(root, config=config, policy=_policy(config, files),
                      catalogue_text=text, state=state)
    return tracker, files


def _updated(tracker, *, state=None, catalogue=None):
    result = Tracker(tracker.root, include_optional=tracker.include_optional,
                     config=tracker.config, policy=(tracker.optional_policy, tracker.policy_bytes),
                     state=deepcopy(tracker.state) if state is None else state,
                     catalogue_text=tracker.catalogue_text if catalogue is None else catalogue)
    # Publication reflects one captured history identity even if HEAD moves meanwhile.
    result.head = tracker.head
    return result


def _state_text(tracker, files):
    raw = files[tracker.config.state]
    if raw is not None and decode_json(raw, 'task state') == tracker.state:
        return raw.decode('utf-8')
    return _json(tracker.state)


def _publish(tracker, files, outputs):
    publish(outputs, files, writer=atomic_write, validate_paths=tracker.config.validate_paths)


def initialize(root, *, paths=None, optional_groups=None):
    """Create missing files, adopt a valid existing catalogue, and never reset state.

    No Git repository or initial commit is created. An existing completion journal
    and existing catalogue/state bytes are retained exactly. TODO is derived.
    """
    root = Path(root).resolve()
    existing = Config.load(root)
    paths = paths or {}
    require(set(paths) <= set(DEFAULT_FILES), 'unknown configured file field')
    names = {**existing.names, **paths}
    require(existing.raw is None or names == existing.names,
            'project is already initialized with different paths; edit queuetie.toml explicitly')
    config = Config(root, names, existing.raw)
    root.mkdir(parents=True, exist_ok=True)
    with state_lock(root):
        # Another initializer may have published its configuration while we waited.
        current = Config.load(root)
        require(current.raw is None or current.names == names,
                'project was initialized with different paths; reload its configuration')
        config = Config(root, names, current.raw)
        files = snapshot(config.managed_paths())
        require(files[config.config_file] == config.raw, 'configuration changed during init; retry')
        require(files[config.tasks] is not None or
                (files[config.state] is None and files[config.todo] is None),
                'catalogue is missing but state or TODO already exists; restore the catalogue or choose distinct paths')
        catalogue = (files[config.tasks].decode('utf-8') if files[config.tasks] is not None else
                     '# Task catalogue\n\nThis file owns task definitions and completion checkboxes.\n'
                     'Use `queuetie add`, `queuetie edit`, `queuetie remove`, and `queuetie done` to maintain it.\n\n')
        policy = _policy(config, files)
        if optional_groups is not None:
            selected = validate_policy({'schema': 1, 'optional_groups': optional_groups})
            require(policy[1] is None or selected == policy[0],
                    'existing optional-group policy differs; edit the policy file explicitly')
            policy = (selected, policy[1])
        state = empty_state() if files[config.state] is None else decode_json(files[config.state], str(config.state))
        tracker = Tracker(root, config=config, state=state, catalogue_text=catalogue, policy=policy)
        done = files[config.done].decode('utf-8') if files[config.done] is not None else '# Completed work\n'
        outputs = [(config.config_file, config.raw.decode('utf-8') if config.raw else config.text()),
                   (config.tasks, catalogue), (config.state, _state_text(tracker, files)), (config.done, done)]
        if optional_groups is not None and files[config.policy] is None:
            outputs.append((config.policy, _json(policy[0])))
        outputs.append((config.todo, tracker.markdown()))
        _publish(tracker, files, outputs)
        return tracker


def _text_file(path, config, kind):
    path = Path(path).resolve()
    managed = [*config.managed_paths(), config.root / '.task-state.lock']
    require(not any(path == item.resolve() or (path.exists() and item.exists() and path.samefile(item))
                    for item in managed), f'{kind} file must be separate from tracker output files')
    try:
        return path.read_bytes().decode('utf-8')
    except (OSError, UnicodeError) as error:
        raise TaskError(f'{kind} file: {error}') from error


def _description(value):
    require(isinstance(value, str) and '\0' not in value, 'description must be UTF-8 text without NUL')
    visible = structure_text(value)
    require(not META.search(visible) and not HEADER.search(visible) and
            not re.search(r'<!--\s*/?(?:task|sequence):|^<a id=|^## Sequence |^#{2,3} (?:G)?[0-9]{2} — ', visible, re.M),
            'description contains reserved task structure; put examples inside fenced code blocks')
    return value


def _title(value):
    require(isinstance(value, str) and value.strip() and not any(c in value for c in '\0\r\n')
            and '**' not in value and '<!--' not in value,
            'title must be nonempty, on one line, without ** or reserved comments')
    return value.strip()


def edit_task(root, ident, *, changes=None, description_file=None, include_optional=False):
    """Replace selected fields, keeping IDs, checkboxes, other tasks, and notes intact."""
    changes = dict(changes or {})
    require(set(changes) <= {'title', 'description', 'priority', 'requires', 'after', 'unit'},
            'unknown editable field')
    require(changes or description_file is not None, 'edit requires at least one field change')
    require(description_file is None or 'description' not in changes,
            'choose a description or description file, not both')
    with state_lock(Path(root).resolve()):
        tracker, files = _load(root)
        tracker.include_optional = include_optional
        require(ident in tracker.tasks, f'unknown task {ident}')
        if description_file is not None:
            changes['description'] = _text_file(description_file, tracker.config, 'description')
        task = tracker.tasks[ident]
        text = tracker.catalogue_text
        replacements = []
        if 'title' in changes:
            replacements.append((task.title_start, task.title_end, _title(changes['title'])))
        metadata = deepcopy(task.metadata)
        for field in ('priority', 'requires', 'after', 'unit'):
            if field in changes:
                metadata[field] = changes[field]
        if metadata != task.metadata:
            replacements.append((task.metadata_start, task.metadata_end,
                                 json.dumps(metadata, ensure_ascii=False)))
        if 'description' in changes:
            value = _description(changes['description'])
            if value.strip() != task.description:
                match = META.search(structure_text(task.body))
                start = task.start + match.end()
                newline = '\r\n' if '\r\n' in task.body else '\n'
                value = value.replace('\r\n', '\n').replace('\r', '\n').strip('\n')
                value = value.replace('\n', newline)
                replacements.append((start, task.end, newline * 2 + value + newline * 2))
        for start, end, value in sorted(replacements, reverse=True):
            text = text[:start] + value + text[end:]
        updated = _updated(tracker, catalogue=text)
        require(updated.tasks.keys() == tracker.tasks.keys(), 'edit cannot add, remove, or rename task IDs')
        _publish(updated, files, [(updated.config.tasks, text),
                                 (updated.config.todo, updated.markdown())])
        return updated


def add_task(root, ident, *, title, description='', description_file=None, priority=100,
             requires=(), after=(), unit=None, in_sequence=None, include_optional=False):
    require(isinstance(ident, str) and re.fullmatch(ID, ident),
            'ID must use a stable numbered form such as 01.01, 01.01.1, or G01.1')
    title = _title(title)
    require(description_file is None or not description, 'choose description or description file, not both')
    with state_lock(Path(root).resolve()):
        tracker, files = _load(root)
        tracker.include_optional = include_optional
        require(ident not in tracker.tasks, f'duplicate task {ident}; use edit to change an existing item')
        require(ident not in tracker.state.get('removed', {}), f'{ident} is a retired ID; use a fresh task ID')
        if description_file is not None:
            description = _text_file(description_file, tracker.config, 'description')
        description = _description(description)
        metadata = {'requires': list(requires), 'after': list(after), 'priority': priority, 'unit': unit}
        newline = '\r\n' if '\r\n' in tracker.catalogue_text else '\n'
        anchor = 'todo-' + ident.lower().replace('.', '-')
        require(not re.search(r'<a id="' + re.escape(anchor) + r'"></a>',
                              structure_text(tracker.catalogue_text)),
                f'{ident}: canonical anchor already exists; use a fresh task ID')
        block = (f'<a id="{anchor}"></a>\n\n- [ ] **{ident} — {title}**\n\n'
                 '<!-- task: ' + json.dumps(metadata, ensure_ascii=False) + ' -->\n\n' +
                 description.replace('\r\n', '\n').strip('\n') + '\n\n').replace('\n', newline)
        group = ident.lstrip('G').split('.')[0]
        same = [t for t in tracker.tasks.values() if t.group == group]
        text = tracker.catalogue_text
        if same:
            gate = next((t for t in same if t.gate), None)
            offset = (text.rfind(f'<a id="{gate.anchor}"></a>', 0, gate.start)
                      if gate and not ident.startswith('G') else same[-1].end)
            text = text[:offset] + block + text[offset:]
        else:
            # A removed group's heading/prose/retired anchors may still exist.
            # Reuse that section instead of emitting another heading for its ID.
            visible = structure_text(text)
            heading = re.search(r'^## ' + re.escape(group) + r' — .*$', visible, re.M)
            if heading:
                following = re.search(r'^## (?:[0-9]{2} — |Sequence )', visible[heading.end():], re.M)
                offset = heading.end() + following.start() if following else len(text)
                before = text[:offset]
                separator = newline * max(0, 2 - (len(before) - len(before.rstrip('\r\n'))) // len(newline))
                text = before + separator + block + text[offset:]
            else:
                text = text.rstrip('\r\n') + newline * 2 + f'## {group} — Tasks' + newline * 2 + block
        if in_sequence is not None:
            from .sequences import append_item
            text = append_item(text, in_sequence, ident)
        updated = _updated(tracker, catalogue=text)
        require(ident in updated.tasks and len(updated.tasks) == len(tracker.tasks) + 1,
                'new task was not parsed as a distinct canonical block')
        _publish(updated, files, [(updated.config.tasks, text),
                                 (updated.config.todo, updated.markdown())])
        return updated


def done_task(root, ident, *, message_file=None, message=None, no_message=False, include_optional=False):
    """Write completion evidence first, then the checkbox, state, and pending view."""
    require(sum((message_file is not None, message is not None, bool(no_message))) == 1,
            'done requires one of --message, --message-file, or explicit --no-message')
    with state_lock(Path(root).resolve()):
        tracker, files = _load(root)
        tracker.include_optional = include_optional
        payload = (_text_file(message_file, tracker.config, 'message') if message_file is not None
                   else '*No completion message supplied (--no-message).*\n' if no_message else message)
        require(isinstance(payload, str) and payload.strip(), 'completion message must contain a nonempty Markdown body')
        require('\0' not in payload and not re.search(r'<!-- /?task-completion:', payload),
                'message contains a reserved completion marker or NUL')
        require(not re.search(r'^<a id="todo-|^## (' + ID + r') — ', structure_text(payload), re.M),
                'message contains reserved task-section structure; use a fenced code block for examples')
        payload = payload.rstrip('\r\n') + '\n'
        require(ident in tracker.tasks, f'unknown task {ident}')
        task = tracker.tasks[ident]
        require(tracker.enabled(ident), f'{ident} is optional; explicitly enable optional work')
        blockers = {target for member in tracker.units[task.key] for target in tracker.edges[member]
                    if target not in tracker.done and target not in tracker.units[task.key]}
        require(not blockers, f'{ident} has unmet prerequisites: {", ".join(sorted(blockers))}')
        done_raw = files[tracker.config.done]
        done_text = done_raw.decode('utf-8') if done_raw is not None else ''
        new_done, _ = completion_evidence(done_text, task, payload, tracker.head,
                                          catalogue_link=tracker.config.link('tasks', 'done'),
                                          done_name=tracker.config.names['done'])
        catalogue = tracker.catalogue_text
        new_catalogue = catalogue[:task.checkbox_offset] + 'x' + catalogue[task.checkbox_offset + 1:]
        state = deepcopy(tracker.state)
        if state['current'] and (state['current']['task'] == ident or state['current']['task'] in tracker.done):
            state['current'] = None
        updated = _updated(tracker, state=state, catalogue=new_catalogue)
        _publish(updated, files, [(updated.config.done, new_done), (updated.config.tasks, new_catalogue),
                                 (updated.config.state, _state_text(updated, files)),
                                 (updated.config.todo, updated.markdown())])
        return updated


def change_state(root, operation, *, ident=None, clear=False, reason='',
                 interval=DEFAULT_DEFERRAL_COMMITS, include_optional=False, count=10):
    """Apply sync/select/defer/undefer; clear is a mode of select, not an operation."""
    require(operation in {'sync', 'select', 'defer', 'undefer'}, f'unknown state operation {operation}')
    require(type(clear) is bool, 'clear must be a boolean')
    require(not clear or operation == 'select', 'only select accepts clear')
    require(not clear or ident is None, 'select with clear cannot also name a task')
    require(not clear or not reason, 'select with clear does not accept a reason')
    root = Path(root).resolve()
    with state_lock(root):
        require(type(count) is int and count > 0, 'next count must be positive')
        if operation == 'sync':
            from .removal import recover_removal
            recover_removal(root, count=count, include_optional=include_optional)
        tracker, files = _load(root)
        tracker.include_optional = include_optional
        state = deepcopy(tracker.state)
        if state['current'] and state['current']['task'] in tracker.done:
            state['current'] = None
        if not clear and operation in ('select', 'defer', 'undefer'):
            require(ident in tracker.tasks, f'unknown task {ident}')
        if not clear and operation in ('select', 'defer'):
            require(ident not in tracker.done, f'{ident} is already complete')
            require(tracker.enabled(ident), f'{ident} is optional; explicitly enable optional work')
        if operation == 'select' and clear:
            state['current'] = None
        elif operation == 'select':
            blockers = tracker.blockers(tracker.tasks[ident].key)
            require(not blockers, f'{ident} has unmet prerequisites: {", ".join(x["task"] for x in blockers)}')
            deferrals = tracker.unit_deferrals(tracker.tasks[ident].key)
            require(not any(x['state'] == 'deferred' for x in deferrals),
                    'remove or expire this work unit’s deferral before selecting it')
            plan = tracker.plan(1)['forecast']
            recommendation = plan[0]['tasks'] if plan else []
            require(ident in recommendation or reason.strip(), 'choosing another ready task requires a brief reason')
            selection = {'task': ident, 'reason': reason.strip(), 'at_commit': tracker.head}
            if state['current'] != selection:
                state['selections'].append(selection)
            state['current'] = selection
        elif operation == 'defer':
            require(tracker.head is not None, 'commit-based deferral requires Git history with an existing HEAD')
            require(reason.strip(), 'deferral requires a reason')
            require(type(interval) is int and interval > 0, 'deferral lifetime must be positive')
            active = tracker.active()
            require(not active or tracker.tasks[active['task']].key != tracker.tasks[ident].key,
                    'cannot defer an active work unit; finish it or explicitly clear its selection')
            previous = state['deferrals'].get(ident)
            history = previous['history'] + [{k: v for k, v in previous.items() if k != 'history'}] if previous else []
            state['deferrals'][ident] = {'reason': reason.strip(), 'at_commit': tracker.head,
                                        'for_commits': interval, 'history': history}
        elif operation == 'undefer':
            require(ident in state['deferrals'], f'{ident} has no deferral')
            del state['deferrals'][ident]
        updated = _updated(tracker, state=state)
        _publish(updated, files, [(updated.config.state, _state_text(updated, files)),
                                 (updated.config.todo, updated.markdown(count))])
        return updated


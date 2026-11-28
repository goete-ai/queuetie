"""Validated, locked mutations over the same catalogue used by read-only commands."""
from __future__ import annotations
from copy import deepcopy
from contextlib import nullcontext
import json
from pathlib import Path
import re
from .catalogue import HEADER, ID, META, read_tasks, serialize_metadata, structure_text
from .config import Config, DEFAULT_FILES, validate_policy
from .errors import TaskError, require
from .labels import normalize_labels, normalize_label_changes, label_edit, LABEL_DELTAS
from .identities import normalize_aliases, TOKEN
from .storage import atomic_write, decode_json, publish, snapshot, state_lock
from .tracker import Tracker, empty_state
from .progress import phase, phased
from .state_storage import decode_state, expand_state, encode_state, dumps_state, layout, ProposedState


def _json(value) -> str:
    return json.dumps(value, indent=2, ensure_ascii=False) + '\n'


def _policy(config, files):
    raw = files[config.policy]
    value = {'schema': 1, 'optional_groups': []} if raw is None else decode_json(raw, str(config.policy))
    return validate_policy(value, str(config.policy)), raw


def _load(root, *, read_only=False, allow_pending=False, decoded=None):
    if read_only:
        tracker = Tracker(root)
        return tracker, dict(tracker._files)
    config = Config.load(root)
    files = snapshot(config.managed_paths())
    require(files[config.config_file] == config.raw, 'configuration changed while reading; retry', code='conflict')
    require(files[config.tasks] is not None, f'{config.tasks}: missing catalogue; run queuetie init')
    text = files[config.tasks].decode('utf-8')
    require(files[config.state] is not None, f'{config.state}: missing task state; run queuetie init')
    state = (decoded[1] if decoded is not None and decoded[0] == files[config.state] else
             decode_state(files[config.state], str(config.state)))
    tracker = Tracker(root, config=config, policy=_policy(config, files),
                      catalogue_text=text, state=state,
                      _allow_pending_completion=allow_pending, _allow_pending_lifecycle=allow_pending,
                      _allow_pending_removal=allow_pending, _allow_pending_planning=allow_pending,
                      _allow_pending_transfer=allow_pending, _allow_pending_claim=allow_pending)
    tracker._files = dict(files)
    return tracker, files


def _resolve_requested(root, ids, *, dry_run=False):
    if all(isinstance(i, str) and re.fullmatch(ID, i) for i in ids):
        return list(ids)
    tracker, _ = _load(root, read_only=dry_run, allow_pending=not dry_run)
    return [tracker.resolve_id(i) for i in ids]


@phased('validation')
def _updated(tracker, *, state=None, catalogue=None):
    result = Tracker(tracker.root, include_optional=tracker.include_optional,
                     config=tracker.config, policy=(tracker.optional_policy, tracker.policy_bytes),
                     state=deepcopy(tracker.state) if state is None else state,
                     catalogue_text=tracker.catalogue_text if catalogue is None else catalogue,
                     _head=tracker.head, _today=tracker.today, _now=tracker.now, _settled=tracker)
    # Publication reflects one captured history identity even if HEAD moves meanwhile.
    result.head = tracker.head
    from .milestones import require_ownership
    require_ownership(result)
    from .milestone_ops import validate_completed_scopes, validate_active_scope
    validate_completed_scopes(tracker, result)
    validate_active_scope(tracker, result)
    return result


def _require_planned(tracker, ident, *, operation):
    """Implementation actions require a delivery commitment from the whole unit.

    Optional-policy inclusion does not create that commitment. Check the native
    disposition before changing eligibility or producing completion evidence,
    including on readable legacy states that predate planning event storage.
    """
    require(ident in tracker.tasks, f'unknown task {ident}', code='unknown_identity')
    members = tracker.units[tracker.tasks[ident].key]
    from .milestones import require_ownership
    require_ownership(tracker, members)
    off_plan = [member for member in members if tracker.tasks[member].disposition != 'planned']
    require(not off_plan,
            f'{ident}: {operation} requires planned work; an explicit planning transition is required for ' +
            ', '.join(f'{member} ({tracker.tasks[member].disposition})' for member in off_plan),
            code='conflict', details={'task': ident, 'operation': operation, 'off_plan': off_plan})


def _state_text(tracker, files, *, compact=False):
    """Preserve unchanged inputs, or losslessly compact them during native sync.

    Sync also rewrites an unchanged state whose bytes are not the canonical
    encoding and layout; other writers keep semantically unchanged bytes.
    """
    raw = files[tracker.config.state]
    if compact:
        text = layout(encode_state(tracker.state))
        return raw.decode('utf-8') if raw == text.encode('utf-8') else text
    if raw is not None and expand_state(decode_json(raw, 'task state')) == tracker.state:
        return raw.decode('utf-8')
    return dumps_state(tracker.state)


def _proposed_state(tracker, files, *, compact=False):
    """`_state_text` for a publication, which encodes it only once scope history is recorded (46.05)."""
    return ProposedState(tracker.state, lambda: _state_text(tracker, files, compact=compact))


def _encoded(text, decoded):
    if not isinstance(text, ProposedState):
        return text
    encoded = text.encode()
    decoded[encoded] = text.state
    return encoded


def _write(tracker, files, outputs):
    """Publish outputs in order, reporting authoritative files and the trailing generated views as phases (46.04)."""
    generated = {tracker.config.todo, *(tracker._rendered_views or ())}
    split = len(outputs)
    while split and outputs[split - 1][0] in generated:
        split -= 1
    expected = dict(files)
    for name, part in (('publication', outputs[:split]), ('views', outputs[split:])):
        if part:
            with phase(name):
                publish(part, expected, writer=atomic_write, validate_paths=tracker.config.validate_paths)
            expected.update((path, None if text is None else text.encode('utf-8')) for path, text in part)


def _publish(tracker, files, outputs, *, operation=None, _model_receipt=None, renames=None):
    from .scope_history import record_publication
    from .views import publication_outputs
    decoded = {}  # the final state text, decoded once for both steps
    with phase('publication'):  # recording scope history and encoding the state to write
        outputs = record_publication(tracker, files, list(outputs), operation, decoded=decoded, renames=renames)
        outputs = [(path, _encoded(text, decoded)) for path, text in outputs]
    tracker._rendered_views = None
    outputs = publication_outputs(tracker, files, outputs, decoded=decoded)
    if _model_receipt is not None:
        # Last host-only precondition after rendering and before any publication.
        # Keep outside the recovery catch: a stale receipt has written nothing.
        from .provider_publication import assert_publication_current
        assert_publication_current(_model_receipt)
    try:
        _write(tracker, files, outputs)
    except (TaskError, OSError) as error:
        error.details = {**getattr(error, 'details', {}), 'publication': 'may-have-started',
                         'files': [str(p.relative_to(tracker.root)) for p, _ in outputs],
                         'recovery': 'inspect task status; run sync for a pending receipt or stale generated views'}
        raise
    tracker._files = {**files, **{path: None if text is None else text.encode('utf-8') for path, text in outputs}}
    # Views rendered from this tracker and generation, which a report need not render again (46.05).
    tracker._published_views = (None if tracker._rendered_views is None else
                                {path: text for path, text in tracker._rendered_views.items() if text is not None})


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
    config = Config(root, names, existing.raw, existing.defaults, existing.views, existing.providers, existing.delivery, existing.sequence_size, existing.planning)
    root.mkdir(parents=True, exist_ok=True)
    with state_lock(root):
        # Another initializer may have published its configuration while we waited.
        current = Config.load(root)
        require(current.raw is None or current.names == names,
                'project was initialized with different paths; reload its configuration')
        config = Config(root, names, current.raw, current.defaults, current.views, current.providers, current.delivery, current.sequence_size, current.planning)
        files = snapshot(config.managed_paths())
        require(files[config.config_file] == config.raw, 'configuration changed during init; retry', code='conflict')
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
        state = empty_state() if files[config.state] is None else decode_state(files[config.state], str(config.state))
        tracker = Tracker(root, config=config, state=state, catalogue_text=catalogue, policy=policy)
        done = files[config.done].decode('utf-8') if files[config.done] is not None else '# Completed work\n'
        from .validation import validate_journal
        validate_journal(tracker, files[config.done] if state.get('completions') else done.encode('utf-8'))
        outputs = [(config.config_file, config.raw.decode('utf-8') if config.raw else config.text()),
                   (config.tasks, catalogue), (config.state, _state_text(tracker, files)), (config.done, done)]
        if optional_groups is not None and files[config.policy] is None:
            outputs.append((config.policy, _json(policy[0])))
        outputs.append((config.todo, tracker.markdown()))
        _publish(tracker, files, outputs)
        return tracker


def _text_file(path, config, kind):
    from .text_input import read_text_file
    return read_text_file(path, config, kind)


def _description(value):
    require(isinstance(value, str) and '\0' not in value, 'description must be UTF-8 text without NUL')
    visible = structure_text(value)
    require(not META.search(visible) and not HEADER.search(visible) and
            not re.search(r'<!--\s*/?(?:task|sequence|milestone):|^<a id=|^## Sequence |^#{2,3} (?:G)?[0-9]{2} — ', visible, re.M),
            'description contains reserved task structure; put examples inside fenced code blocks')
    return value


def _title(value):
    require(isinstance(value, str) and value.strip() and not any(c in value for c in '\0\r\n')
            and '**' not in value and '<!--' not in value,
            'title must be nonempty, on one line, without ** or reserved comments')
    return value.strip()


def _edit_targets(ident, also=()):
    """Resolve an explicit finite set, never a search expression or wildcard."""
    require(not isinstance(also, (str, bytes, dict, set, frozenset)),
            'also must be an ordered sequence of task IDs', code='invalid_arguments')
    try:
        ids = [ident, *also]
    except TypeError as error:
        raise TaskError('also must be an ordered sequence of task IDs', code='invalid_arguments') from error
    require(all(isinstance(i, str) and re.fullmatch(TOKEN, i) for i in ids),
            'edit targets must be explicit numbered task IDs or aliases', code='invalid_arguments')
    require(len(set(ids)) == len(ids), 'duplicate edit target; name each task exactly once', code='invalid_arguments')
    return ids


def _task_replacements(tracker, ids, changes):
    """Build all replacements against one source, then validate only the final graph.

    Parsing intermediate members would incorrectly reject valid joint-unit or
    dependency updates. Offsets remain relative to the same immutable catalogue.
    """
    replacements = []
    for ident in ids:
        task = tracker.tasks[ident]
        fields = label_edit(task.labels, changes)
        if 'title' in changes:
            replacements.append((task.title_start, task.title_end, _title(changes['title'])))
        metadata = deepcopy(task.metadata)
        for field in ('priority', 'requires', 'after', 'unit'):
            if field in changes:
                metadata[field] = changes[field]
        if 'test_guidance' in changes:
            if changes['test_guidance'] is None:
                metadata.pop('test_guidance', None)
            else:
                metadata['test_guidance'] = deepcopy(changes['test_guidance'])
        if 'model_override' in changes:
            if changes['model_override'] is None:
                metadata.pop('model_override', None)
            else:
                metadata['model_override'] = deepcopy(changes['model_override'])
        if 'parent' in changes:
            if changes['parent'] is None:
                metadata.pop('parent', None)
            else:
                metadata['parent'] = changes['parent']
        if 'aliases' in changes:
            if changes['aliases']:
                metadata['aliases'] = list(changes['aliases'])
            else:
                metadata.pop('aliases', None)
        if 'labels' in fields:
            if fields['labels']:
                metadata['labels'] = list(fields['labels'])
            else:
                metadata.pop('labels', None)
        if metadata != task.metadata:
            replacements.append((task.metadata_start, task.metadata_end,
                                 serialize_metadata(metadata, ident=ident)))
        if 'description' in changes:
            value = _description(changes['description'])
            if value.strip() != task.description:
                start = task.description_start
                newline = '\r\n' if '\r\n' in task.body else '\n'
                value = value.replace('\r\n', '\n').replace('\r', '\n').strip('\n')
                value = value.replace('\n', newline)
                replacements.append((start, task.end, newline * 2 + value + newline * 2))
    return replacements


def _edited_catalogue(tracker, ids, changes):
    replacements = _task_replacements(tracker, ids, changes)
    text = tracker.catalogue_text
    if not replacements:
        return text
    # All offsets address the same immutable catalogue. Copy each untouched span
    # once instead of rebuilding the entire string for every changed field.
    # Construction is O(source + output) after O(K log K) ordering of K edits.
    parts, cursor = [], 0
    for start, end, value in sorted(replacements):
        require(cursor <= start <= end <= len(text), 'overlapping catalogue edit spans')
        parts.extend((text[cursor:start], value))
        cursor = end
    parts.append(text[cursor:])
    return ''.join(parts)


def _prepare_task_edit(tracker, requested_ids, changes, *, source=None, expected_revision=None, _model_input=None):
    """Validate one complete proposed generation, without publication or providers."""
    if _model_input is not None:
        _model_input.validate(tracker.config)
        _model_input.validate_target(tracker, operation="edit", targets=requested_ids)
    ids = list(requested_ids)
    ident = ids[0]
    changes = deepcopy(changes)
    ids = [tracker.resolve_id(i) for i in ids]
    require(len(set(ids)) == len(ids), 'duplicate edit target through alias', code='invalid_arguments')
    for field in ('requires', 'after'):
        if field in changes and isinstance(changes[field], (list, tuple)):
            changes[field] = [tracker.resolve_reference(i) for i in changes[field]]
    missing = [i for i in ids if i not in tracker.tasks and i not in tracker.state.get('removed', {})]
    require(not missing, 'unknown task ' + ', '.join(missing), code='unknown_identity', details={'tasks': missing})
    removed = [i for i in ids if i in tracker.state.get('removed', {})]
    require(not removed, 'removed edit targets must be restored first: ' + ', '.join(removed),
            code='conflict', details={'tasks': removed})
    if expected_revision is not None:
        expected_revision.validate(tracker, operation='edit', ident=ident)
    if 'parent' in changes:
        from .hierarchy import resolve_parent
        changes['parent'] = resolve_parent(tracker, changes['parent'])
    if source is not None:
        source.validate(tracker.config)
        changes['description'] = source.text
    if 'description' in changes and any(tracker.tasks[i].disposition == 'unplanned' for i in ids):
        from .text_input import bounded_text, CAPTURE_DESCRIPTION_MAX_BYTES
        bounded_text(changes['description'], CAPTURE_DESCRIPTION_MAX_BYTES, 'unplanned description')
    text = _edited_catalogue(tracker, ids, changes)
    updated = _updated(tracker, catalogue=text)
    require(updated.tasks.keys() == tracker.tasks.keys(), 'edit cannot add, remove, or rename task IDs')
    # Joint-unit changes can affect a completed peer not named in this request.
    # Do not silently invalidate a recorded claim; callers reopen the explicit
    # affected set first. Already-existing imported inconsistencies are not new edits.
    # Only these fields can change effective prerequisites in an item edit.
    # The entire proposed catalogue, parent forest and dependency graph have
    # still been validated by _updated above. Parent/title/prose/label edits
    # cannot introduce completion prerequisites, even for large joint units.
    if {'requires', 'after', 'unit'} & changes.keys():
        from .impact import effective_dependencies
        for done in tracker.done:
            before = {e['prerequisite'] for e in effective_dependencies(tracker, done)}
            after = {e['prerequisite'] for e in effective_dependencies(updated, done)}
            missing = (after - before) - updated.done
            require(not missing, f'{done}: edit would invalidate a completed claim; reopen affected work first',
                    code='unmet_prerequisites', details={'task': done, 'blockers': sorted(missing)})
    from .sequence_size import admit
    admit(tracker, updated)
    return updated, ids


def edit_task(root, ident, *, also=(), changes=None, description_file=None, include_optional=False, expected_revision=None, dry_run=False, _model_input=None, _model_validator=None):
    """Apply the same explicitly supplied fields to an explicitly named set.

    All targets and the final graph validate before one atomic TASKS replacement;
    TODO follows. No per-item loop publishes a successful subset. State and DONE
    are never written. After an interrupted derived write, sync repairs TODO.
    """
    ids = _edit_targets(ident, also)
    changes = deepcopy(dict(changes or {}))
    if _model_input is not None:
        from .model_authoring import ModelInput
        require(isinstance(_model_input, ModelInput) and 'model_override' not in changes,
                'choose a model override or captured model input, not both', code='invalid_arguments')
        changes['model_override'] = _model_input.value
    if changes.get('model_override') is not None:
        from .model_overrides import validate_model_override
        validate_model_override(changes['model_override'])
    if changes.get('test_guidance') is not None:
        from .test_guidance import validate
        changes['test_guidance'] = validate(changes['test_guidance'], code='invalid_arguments')
    require(set(changes) <= {'title', 'description', 'priority', 'requires', 'after', 'unit', 'labels', 'aliases', 'parent', 'model_override', 'test_guidance'} | LABEL_DELTAS,
            'unknown editable field')
    if 'aliases' in changes:
        changes['aliases'] = normalize_aliases(changes['aliases'])
    changes = normalize_label_changes(changes)
    require(changes or description_file is not None, 'edit requires at least one field change')
    require(description_file is None or 'description' not in changes,
            'choose a description or description file, not both')
    require(len(ids) == 1 or expected_revision is None,
            'batch edit cannot use a single-item editor revision; use shared inline text or a file', code='invalid_arguments')
    from .text_input import acquire_text, CAPTURE_DESCRIPTION_MAX_BYTES
    source = None
    if description_file is not None:
        captured, _ = _load(root, read_only=True)
        resolved = [captured.resolve_id(i) for i in ids]
        bounded = any(i in captured.tasks and captured.tasks[i].disposition == 'unplanned' for i in resolved)
        source = (acquire_text(root, description_file, 'description', max_utf8_bytes=CAPTURE_DESCRIPTION_MAX_BYTES)
                  if bounded else acquire_text(root, description_file, 'description'))
    require(type(dry_run) is bool, 'dry_run must be a boolean', code='invalid_arguments')
    requested_ids = tuple(ids)
    prepared_revision = proposal = publication_receipt = None
    if _model_validator is not None:
        require(callable(_model_validator), 'model pre-publication hook must be callable', code='invalid_arguments')
    if _model_validator is not None and changes.get('model_override') is not None:
        from .model_publication import ModelProposal, ModelPublicationRevision, run_model_prepublication
        captured, _ = _load(root, read_only=True)
        captured.include_optional = include_optional
        proposed, resolved = _prepare_task_edit(captured, requested_ids, changes, source=source,
                                               expected_revision=expected_revision, _model_input=_model_input)
        references = [v for key in ('requires', 'after') for v in changes.get(key, ())]
        if changes.get('parent') is not None:
            references.append(changes['parent'])
        fields = {('labels' if field in LABEL_DELTAS else field) for field in changes} | ({'description'} if source is not None else set())
        prepared_revision = ModelPublicationRevision.capture(captured, operation='edit', targets=requested_ids,
                                                              fields=fields, references=references)
        proposal = ModelProposal.capture(proposed, 'edit', resolved)
        publication_receipt = run_model_prepublication(_model_validator, proposal)
    with (nullcontext() if dry_run else state_lock(Path(root).resolve())):
        tracker, files = _load(root, read_only=dry_run)
        tracker.include_optional = include_optional
        if prepared_revision is not None:
            prepared_revision.validate(tracker, operation='edit', targets=requested_ids)
        updated, ids = _prepare_task_edit(tracker, requested_ids, changes, source=source,
                                        expected_revision=expected_revision, _model_input=_model_input)
        if proposal is not None:
            require(ModelProposal.capture(updated, 'edit', ids) == proposal,
                    'prepared model request changed before publication; review and retry', code='conflict')
        text = updated.catalogue_text
        outputs = [(updated.config.tasks, text), (updated.config.todo, updated.markdown())]
        if dry_run:
            from .preview import describe
            updated.preview = describe(tracker, updated, outputs, operation='edit', tasks=ids)
            if publication_receipt is not None:
                from .provider_publication import assert_publication_current
                assert_publication_current(publication_receipt)
        else:
            try:
                _publish(updated, files, outputs, operation='edit', **({} if publication_receipt is None else
                         {'_model_receipt': publication_receipt}))
            except (TaskError, OSError) as error:
                error.details = {**getattr(error, 'details', {}), 'tasks': ids,
                                 'recovery': 'inspect the entire named set; TASKS is replaced as one file, never per item; '
                                             'run sync to repair stale TODO without reapplying fields'}
                raise
        updated.edited_tasks = ids
        return updated


def _prepare_task_add(tracker, ident, *, title, description, source, priority, requires, after, unit,
                      labels, aliases, in_sequence, group, parent, expected_revision, model_override, _model_input,
                      disposition='planned', reason=None, in_milestone=None, test_guidance=None,
                      resolution=None, resolution_target=None, evidence_notes=(), evidence_message=None, request_id=None):
    """Build and validate an addition without reserving an ID or writing files."""
    automatic = ident is None
    if expected_revision is not None:
        expected_revision.validate(tracker, operation='add', ident=ident)
    if _model_input is not None:
        _model_input.validate(tracker.config)
        _model_input.validate_target(tracker, operation="add")
    from .hierarchy import resolve_parent
    parent = resolve_parent(tracker, parent)
    requires = [tracker.resolve_reference(i) for i in requires]
    after = [tracker.resolve_reference(i) for i in after]
    if automatic:
        from .allocation import allocate_id
        ident = allocate_id(tracker, group=group, parent=parent)
    require(ident not in tracker.tasks, f'duplicate task {ident}; use edit to change an existing item', code='conflict')
    require(ident not in tracker.state.get('removed', {}), f'{ident} is a retired ID; use a fresh task ID', code='conflict')
    from .resolutions import canonical
    resolution_value = canonical(tracker, disposition, resolution, target=resolution_target,
                                 evidence_notes=evidence_notes, evidence_message=evidence_message, targets=[ident])
    if source is not None:
        source.validate(tracker.config)
        description = source.text
    if disposition in ('unplanned', 'rejected'):
        from .text_input import bounded_text, CAPTURE_DESCRIPTION_MAX_BYTES
        bounded_text(description, CAPTURE_DESCRIPTION_MAX_BYTES, 'off-plan description')
    description = _description(description)
    priority = tracker.config.defaults['priority'] if priority is None else priority
    metadata = {'requires': list(requires), 'after': list(after), 'priority': priority, 'unit': unit}
    if disposition in ('unplanned', 'rejected'):
        metadata['disposition'] = disposition
    if test_guidance is not None:
        metadata['test_guidance'] = deepcopy(test_guidance)
    if model_override is not None:
        metadata['model_override'] = model_override
    if parent is not None:
        metadata['parent'] = parent
    if labels:
        metadata['labels'] = labels
    if aliases:
        metadata['aliases'] = aliases
    newline = '\r\n' if '\r\n' in tracker.catalogue_text else '\n'
    anchor = 'todo-' + ident.lower().replace('.', '-')
    require(not re.search(r'<a id="' + re.escape(anchor) + r'"></a>',
                          structure_text(tracker.catalogue_text)),
            f'{ident}: canonical anchor already exists; use a fresh task ID')
    block = (f'<a id="{anchor}"></a>\n\n- [ ] **{ident} — {title}**\n\n'
             '<!-- task: ' + serialize_metadata(metadata, ident=ident) + ' -->\n\n' +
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
            from .catalogue import MILESTONE_START
            following = re.search(r'^## (?:[0-9]{2} — |Sequence )|' + MILESTONE_START, visible[heading.end():], re.M)
            offset = heading.end() + following.start() if following else len(text)
            before = text[:offset]
            separator = newline * max(0, 2 - (len(before) - len(before.rstrip('\r\n'))) // len(newline))
            text = before + separator + block + text[offset:]
        else:
            text = text.rstrip('\r\n') + newline * 2 + f'## {group} — Tasks' + newline * 2 + block
    if in_sequence is not None:
        from .sequences import append_item
        text = append_item(text, in_sequence, ident)
    if in_milestone is not None:
        from .milestones import append_member
        text = append_member(text, in_milestone, ident)
    if disposition in ('unplanned', 'rejected'):
        from .unplanned_creation import candidate_creation
        updated = candidate_creation(tracker, text, ident, disposition=disposition)
        updated.creation_arguments = dict(title=title, description=description, priority=priority,
            requires=list(requires), after=list(after), unit=unit, labels=list(labels), aliases=list(aliases),
            parent=parent, model_override=deepcopy(model_override), disposition=disposition,
            **({'test_guidance': deepcopy(test_guidance)} if test_guidance is not None else {}),
            **({'resolution': resolution_value} if resolution_value is not None else {}),
            **({'request_id': request_id} if request_id is not None else {}))
    else:
        updated = _updated(tracker, catalogue=text)
    if in_sequence is not None:
        from .sequence_transfer_state import track_sequence_edit
        updated = track_sequence_edit(tracker, updated)
    require(ident in updated.tasks and len(updated.tasks) == len(tracker.tasks) + 1,
            'new task was not parsed as a distinct canonical block')
    from .sequence_size import admit
    admit(tracker, updated)
    return updated, ident


def add_task(root, ident=None, *, title, description='', description_file=None, priority=None,
             requires=(), after=(), unit=None, labels=(), aliases=(), in_sequence=None, group=None, parent=None, include_optional=False, expected_revision=None, dry_run=False, model_override=None, _model_input=None, _model_validator=None,
             disposition='planned', reason=None, reason_file=None, in_milestone=None, test_guidance=None,
             resolution=None, resolution_target=None, evidence_notes=(), evidence_message=None, request_id=None,
             _editor_revision=None):
    """Create planned work by default, or capture a native off-plan identity.

    Off-plan creation publishes a common planning intent and creation decision;
    it never creates a temporary delivery commitment or a completion record.
    """
    require(isinstance(disposition, str) and disposition in {'planned', 'unplanned', 'rejected'},
            'add disposition must be planned, unplanned or rejected', code='invalid_arguments',
            details={'reason': 'unsupported_disposition'})
    require(disposition != 'planned' or reason is None and reason_file is None,
            'a capture reason requires --disposition unplanned or rejected', code='invalid_arguments')
    require(reason is None or reason_file is None, 'choose a reason or reason file, not both', code='invalid_arguments')
    require(disposition != 'rejected' or reason is not None or reason_file is not None,
            'rejected creation requires a nonblank reason', code='invalid_arguments')
    from .disposition_state import validate_request_id
    validate_request_id(request_id)
    require(request_id is None or disposition == 'rejected',
            'creation retry keys require rejected disposition', code='invalid_arguments')
    creation_revision = expected_revision if isinstance(expected_revision, str) else None
    if creation_revision is not None:
        from .commitments import validate_revision
        validate_revision(creation_revision)
        require(disposition == 'rejected', 'creation review tokens require rejected disposition', code='invalid_arguments')
        expected_revision = _editor_revision
    require(disposition == 'planned' or in_sequence is None,
            'off-plan capture cannot have delivery sequence placement', code='invalid_arguments',
            details={'reason': 'incompatible_placement'})
    require(disposition == 'planned' or in_milestone is None,
            'off-plan capture cannot have milestone placement', code='invalid_arguments')
    require(disposition == 'planned' or not isinstance(ident, str) or not ident.startswith('G'),
            'gate objects must remain planned', code='conflict', details={'reason': 'gate_target'})
    require(not (isinstance(description_file, str) and description_file == '-'
                 and isinstance(reason_file, str) and reason_file == '-'),
            'description and reason cannot both consume stdin', code='invalid_arguments')
    require(disposition == 'planned' or type(include_optional) is bool,
            'include_optional must be a boolean', code='invalid_arguments')
    if test_guidance is not None:
        from .test_guidance import validate
        test_guidance = validate(test_guidance, code='invalid_arguments')
    labels = normalize_labels(labels)
    aliases = normalize_aliases(aliases)
    if _model_input is not None:
        from .model_authoring import ModelInput
        require(isinstance(_model_input, ModelInput) and model_override is None,
                'choose a model override or captured model input, not both', code='invalid_arguments')
        model_override = _model_input.value
    model_override = deepcopy(model_override)
    if model_override is not None:
        from .model_overrides import validate_model_override
        validate_model_override(model_override)
    automatic = ident is None
    require(automatic or group is None, 'explicit ID cannot be combined with group')
    require(group is None or parent is None, 'choose group or parent, not both')
    require(automatic or isinstance(ident, str) and re.fullmatch(ID, ident),
            'ID must use a stable numbered form such as 01.01, 01.01.1, or G01.1')
    title = _title(title)
    require(description_file is None or not description, 'choose description or description file, not both')
    from .text_input import acquire_text, bounded_text, CAPTURE_DESCRIPTION_MAX_BYTES, CAPTURE_REASON_MAX_BYTES
    source = None
    if description_file is not None:
        source = (acquire_text(root, description_file, 'description', max_utf8_bytes=CAPTURE_DESCRIPTION_MAX_BYTES)
                  if disposition in ('unplanned', 'rejected') else acquire_text(root, description_file, 'description'))
    reason_source = (acquire_text(root, reason_file, 'planning reason', max_utf8_bytes=CAPTURE_REASON_MAX_BYTES)
                     if reason_file is not None else None)
    if reason_source is not None:
        reason = reason_source.text
    if reason is not None:
        bounded_text(reason, CAPTURE_REASON_MAX_BYTES, 'planning reason')
    from .disposition_transitions import normalize_reason
    reason = normalize_reason(reason, required=disposition == 'rejected')
    require(type(dry_run) is bool, 'dry_run must be a boolean', code='invalid_arguments')
    arguments = dict(title=title, description=description, source=source, priority=priority,
                     requires=tuple(requires), after=tuple(after), unit=unit, labels=labels, aliases=aliases,
                     in_sequence=in_sequence, group=group, parent=parent, expected_revision=expected_revision,
                     model_override=model_override, _model_input=_model_input, disposition=disposition, reason=reason,
                     in_milestone=in_milestone, test_guidance=test_guidance, resolution=resolution,
                     resolution_target=resolution_target, evidence_notes=deepcopy(evidence_notes),
                     evidence_message=evidence_message, request_id=request_id)
    prepared_revision = proposal = publication_receipt = None
    if _model_validator is not None:
        require(callable(_model_validator), 'model pre-publication hook must be callable', code='invalid_arguments')
    if _model_validator is not None and model_override is not None:
        from .model_publication import ModelProposal, ModelPublicationRevision, run_model_prepublication
        try:
            captured, _ = _load(root, read_only=True)
        except TaskError as error:
            if error.code != 'recovery_pending' or request_id is None or dry_run:
                raise
            captured = None
        retained = captured is not None and request_id is not None and any(
            event['request_id'] == request_id for event in captured.state.get('planning_events', []))
        if captured is not None and not retained:
            captured.include_optional = include_optional
            if reason_source is not None:
                reason_source.validate(captured.config)
            proposed, candidate = _prepare_task_add(captured, ident, **arguments)
            references = [*arguments['requires'], *arguments['after']]
            if parent is not None:
                references.append(parent)
            prepared_revision = ModelPublicationRevision.capture(captured, operation='add', references=references,
                                                                  candidate=candidate)
            proposal = ModelProposal.capture(proposed, 'add', [candidate])
            publication_receipt = run_model_prepublication(_model_validator, proposal)
    with (nullcontext() if dry_run else state_lock(Path(root).resolve())):
        try:
            tracker, files = _load(root, read_only=dry_run)
        except TaskError as error:
            if error.code != 'recovery_pending' or request_id is None or dry_run:
                raise
            tracker, files = _load(root, allow_pending=True)
            tracker.include_optional = include_optional
            if reason_source is not None:
                reason_source.validate(tracker.config)
            from .unplanned_creation import retry_creation
            repeated = retry_creation(tracker, ident, arguments, files, recover=True)
            require(repeated is not None, 'another operation is pending; run sync', code='recovery_pending')
            return repeated
        tracker.include_optional = include_optional
        if reason_source is not None:
            reason_source.validate(tracker.config)
        if prepared_revision is not None:
            prepared_revision.validate(tracker, operation='add')
        if request_id is not None:
            from .unplanned_creation import retry_creation
            repeated = retry_creation(tracker, ident, arguments, files)
            if repeated is not None:
                if dry_run:
                    from .preview import describe
                    repeated.preview = describe(tracker, repeated, [], operation='add', tasks=[repeated.added_task])
                    repeated.preview['already_applied'] = True
                return repeated
        updated, ident = _prepare_task_add(tracker, ident, **arguments)
        if proposal is not None:
            require(ModelProposal.capture(updated, 'add', [ident]) == proposal,
                    'prepared add candidate changed before publication; review and retry', code='conflict')
        text = updated.catalogue_text
        try:
            if disposition in ('unplanned', 'rejected'):
                from .unplanned_creation import describe_creation, publish_creation
                if creation_revision is not None:
                    review = describe_creation(tracker, files, updated, ident, reason=reason)
                    require(review['revision'] == creation_revision, 'creation proposal changed since review', code='conflict',
                            details={'reason': 'stale_revision', 'publication': 'not-started'})
                if dry_run:
                    updated.preview = describe_creation(tracker, files, updated, ident, reason=reason)
                    updated.preview['candidate_id'] = ident
                    if publication_receipt is not None:
                        from .provider_publication import assert_publication_current
                        assert_publication_current(publication_receipt)
                else:
                    updated = publish_creation(tracker, files, updated, ident, reason=reason,
                                               _model_receipt=publication_receipt)
                updated.added_task = ident
                return updated
            outputs = [(updated.config.tasks, text), (updated.config.todo, updated.markdown())]
            if updated.state != tracker.state:
                # An appended task must exist before schema-9 epoch state may
                # reference its identity. If publication stops here, the old
                # counters with the new catalogue remain readable; the changed
                # list already invalidates old transfer postconditions.
                outputs.insert(1, (updated.config.state, dumps_state(updated.state) if dry_run else
                                   ProposedState(updated.state)))
            if dry_run:
                from .preview import describe
                updated.preview = describe(tracker, updated, outputs, operation='add', tasks=[ident])
                updated.preview['candidate_id'] = ident
                if publication_receipt is not None:
                    from .provider_publication import assert_publication_current
                    assert_publication_current(publication_receipt)
            else:
                _publish(updated, files, outputs, operation='add', **({} if publication_receipt is None else
                         {'_model_receipt': publication_receipt}))
        except (OSError, TaskError) as error:
            if getattr(error, 'details', {}).get('publication') == 'not-started':
                error.details = {**error.details, 'candidate_id': ident}
                raise
            if not automatic:
                raise
            message = (f'add candidate {ident}: {error}; publication may have succeeded. '
                       f'Inspect status {ident} and run sync before adding again; '
                       'another automatic add is a new request.')
            wrapped = (TaskError(message, code=error.code) if isinstance(error, TaskError)
                       else OSError(message))
            wrapped.details = {**getattr(error, 'details', {}), 'candidate_id': ident,
                               'publication': 'may-have-started', 'recovery': 'inspect status and run sync'}
            raise wrapped from error
        # Operation result on the returned snapshot, not persistent state.
        updated.added_task = ident
        return updated


def done_task(root, ident, *, message_file=None, message=None, no_message=False, include_optional=False, expected_revision=None, dry_run=False, sequence=False, expected_acceptance=None, claimant=None):
    """Record one identified completion; exact retries never create a new cycle."""
    from .completion import record_completion
    return record_completion(root, ident, message_file=message_file, message=message,
                             no_message=no_message, include_optional=include_optional, expected_revision=expected_revision,
                             dry_run=dry_run, sequence=sequence, expected_acceptance=expected_acceptance, claimant=claimant)


# Each recovery finishes its own receipt and returns early when that receipt is absent.
_RECOVERIES = (('pending_claim', 'claim_operations', 'recover_claim'),
               ('pending_transfer', 'sequence_transfer_operations', 'recover_transfer'),
               ('pending_planning', 'disposition_operations', 'recover_planning'),
               ('pending_lifecycle', 'lifecycle', 'recover_lifecycle'),
               ('pending_completion', 'completion', 'recover_completion'),
               ('pending_removal', 'removal', 'recover_removal'))


def _pending_receipts(root):
    """Receipt keys set in the published state, and the (bytes, state) of that one decode."""
    config = Config.load(root)
    raw = snapshot([config.state])[config.state]
    if raw is None:
        return set(), None
    state = decode_state(raw, str(config.state))
    if not isinstance(state, dict):
        return {key for key, _, _ in _RECOVERIES}, None  # each recovery reports the invalid state as before
    return {key for key, _, _ in _RECOVERIES if state.get(key) is not None}, (raw, state)


def _recover_pending(root, *, count, include_optional):
    """Run sync's recoveries in their fixed order, decoding the state once when none is pending.

    Returns the last decode, which no one else holds, for `_load` to reuse when
    the published bytes are still the same.
    """
    from importlib import import_module
    pending, decoded = _pending_receipts(root)
    for key, module, name in _RECOVERIES:
        if key in pending:
            getattr(import_module('.' + module, __package__), name)(root, count=count, include_optional=include_optional)
            pending, decoded = _pending_receipts(root)
    return decoded


def change_state(root, operation, *, ident=None, clear=False, reason='',
                 interval=None, indefinite=False, until=None, include_optional=False, count=None, claimant=None,
                 dry_run=False, expected_revision=None):
    """Apply sync/select/defer/undefer; clear is a mode of select, not an operation.

    `claimant` opts into claim-aware admission (45.04): another claimant's live
    lease on the unit refuses the change under the writer lock. `dry_run`
    previews select/defer/undefer without a lock or writes (45.02); its
    `revision` is the token `expected_revision` requires under the lock.
    """
    require(operation in {'sync', 'select', 'defer', 'undefer'}, f'unknown state operation {operation}')
    require(type(dry_run) is bool, 'dry_run must be a boolean', code='invalid_arguments')
    require(expected_revision is None or isinstance(expected_revision, str) and re.fullmatch(r'[0-9a-f]{64}', expected_revision),
            'expected revision must be a SHA-256 token from a preview', code='invalid_arguments')
    require(operation != 'sync' or not dry_run and expected_revision is None,
            'sync has no preview or reviewed revision; inspect with check', code='invalid_arguments')
    if claimant is not None:
        from .claim_state import claimant_name
        claimant_name(claimant)
        require(operation != 'sync' and not clear, 'claimant guards a named select, defer or undefer',
                code='invalid_arguments')
    require(type(clear) is bool, 'clear must be a boolean')
    require(type(indefinite) is bool, 'indefinite must be a boolean')
    require(sum((indefinite, interval is not None, until is not None)) <= 1,
            'choose exactly one of indefinite, for-commits or until', code='invalid_arguments')
    require(operation == 'defer' or interval is None and not indefinite and until is None,
            'only defer accepts a lifetime', code='invalid_arguments')
    if until is not None:
        from .deferrals import parse_until
        parse_until(until, code='invalid_arguments')
    if operation == 'defer':
        require(isinstance(reason, str) and reason.strip() and '\0' not in reason,
                'deferral requires a nonempty reason without NUL')
        require(interval is None or type(interval) is int and interval > 0,
                'deferral lifetime must be positive')
    require(not clear or operation == 'select', 'only select accepts clear')
    require(not clear or ident is None, 'select with clear cannot also name a task')
    require(not clear or not reason, 'select with clear does not accept a reason')
    root = Path(root).resolve()
    with (nullcontext() if dry_run else state_lock(root)):
        require(count is None or type(count) is int and count > 0, 'next count must be positive')
        decoded = None
        if operation == 'sync':
            decoded = _recover_pending(root, count=count, include_optional=include_optional)
        tracker, files = _load(root, read_only=dry_run, decoded=decoded)
        tracker.include_optional = include_optional
        from .changes import revision_of
        revision = revision_of(tracker.root, include_optional, tracker.head, tracker.today, files,
                               tracker.state.get('claims'), tracker.now)
        require(expected_revision is None or expected_revision == revision,
                'project changed since the reviewed preview (including Git, UTC date or lease expiry); preview again',
                code='conflict', details={'reason': 'stale_revision', 'publication': 'not-started', 'recovery': 'none'})
        state = deepcopy(tracker.state)
        if state['current'] and state['current']['task'] in tracker.done and \
                tracker.tasks[state['current']['task']].disposition == 'planned':
            state['current'] = None
        if not clear and operation in ('select', 'defer', 'undefer'):
            ident = tracker.resolve_id(ident)
            require(ident in tracker.tasks, f'unknown task {ident}', code='unknown_identity')
            from .claim_state import admit
            admit(tracker, ident, claimant, operation=operation)
        if not clear and operation in ('select', 'defer'):
            _require_planned(tracker, ident, operation=operation)
            require(ident not in tracker.done, f'{ident} is already complete', code='conflict')
            require(tracker.enabled(ident), f'{ident} is optional; explicitly enable optional work', code='conflict')
        if operation == 'select' and clear:
            state['current'] = None
        elif operation == 'select':
            blockers = tracker.blockers(tracker.tasks[ident].key)
            require(not blockers, f'{ident} has unmet prerequisites: {", ".join(x["task"] for x in blockers)}', code='unmet_prerequisites')
            deferrals = tracker.unit_deferrals(tracker.tasks[ident].key)
            require(not any(x['state'] == 'deferred' for x in deferrals),
                    'remove or expire this work unit’s deferral before selecting it', code='conflict')
            plan = tracker.plan(1)['forecast']
            recommendation = plan[0]['tasks'] if plan else []
            require(ident in recommendation or reason.strip(), 'choosing another ready task requires a brief reason')
            selection = {'task': ident, 'reason': reason.strip(), 'at_commit': tracker.head}
            if state['current'] != selection:
                state['selections'].append(selection)
            state['current'] = selection
        elif operation in ('defer', 'undefer'):
            if operation == 'defer':
                require(interval is None or tracker.head is not None,
                        'commit-based deferral requires Git history with an existing HEAD')
                active = tracker.active()
                require(not active or tracker.tasks[active['task']].key != tracker.tasks[ident].key,
                        'cannot defer an active work unit; finish it or explicitly clear its selection', code='conflict')
            from .validation import validate_journal
            from .deferrals import change
            journal = validate_journal(tracker, files[tracker.config.done])
            state = change(tracker, state, journal, ident, reason=reason,
                           interval=interval, until=until, cancel=operation == 'undefer')
        updated = _updated(tracker, state=state)
        outputs = [(updated.config.state, (_state_text if dry_run else _proposed_state)(
                       updated, files, compact=operation == 'sync')), (updated.config.todo, updated.markdown(count))]
        if dry_run:
            updated.preview = _state_preview(tracker, updated, outputs, operation, ident, revision)
            return updated
        _publish(updated, files, operation=operation, outputs=outputs)
        return updated


def _state_preview(before, after, outputs, operation, ident, revision):
    """The native diff plus the deferral and recommendation consequences of one state change."""
    from .preview import describe
    result = describe(before, after, outputs, operation=operation, tasks=[] if ident is None else [ident])
    if ident is not None:
        result['deferral'] = {'before': before.deferral(ident), 'after': after.deferral(ident)}
    def recommendations(tracker):
        plan = tracker.plan()
        return {'queue_status': plan['queue_status'], 'forecast': [row['tasks'] for row in plan['forecast']],
                'next': plan['forecast'][0]['tasks'] if plan['forecast'] else []}
    result['recommendations'] = {'before': recommendations(before), 'after': recommendations(after)}
    result['revision'] = result['generation_revision'] = revision
    result['time'] = {'today': before.today.isoformat(), 'head': before.head,
                      'note': 'the revision binds the Git HEAD, UTC date and lease phases; a change refuses the reviewed apply'}
    return result

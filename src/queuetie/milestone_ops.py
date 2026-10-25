"""Shared milestone authoring using native snapshots, validation and publication."""
from __future__ import annotations

from contextlib import nullcontext
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import re

from .errors import require
from .milestones import metadata, ownership_coverage, require_ownership
from .operations import _description, _load, _publish, _title
from .sequences import SEQUENCE_ID
from .storage import state_lock
from .tracker import Tracker


def _revision(tracker, request):
    files = {str(p.relative_to(tracker.root)): None if raw is None else hashlib.sha256(raw).hexdigest()
             for p, raw in tracker._files.items()}
    return hashlib.sha256(json.dumps(dict(files=files, request=request), sort_keys=True,
                                    ensure_ascii=True).encode('utf-8')).hexdigest()


def _config(tracker, ownership):
    require(isinstance(ownership, str) and ownership in {'off', 'report', 'required'},
            'ownership must be off, report or required', code='invalid_arguments')
    if ownership == tracker.config.delivery['ownership']:
        return tracker.config
    # Preserve all unrelated TOML spans. Native configuration has one explicit
    # table; reject ambiguous dotted/inline spellings rather than overwriting them.
    text = (tracker.config.raw.decode('utf-8') if tracker.config.raw is not None else tracker.config.text())
    newline = '\r\n' if '\r\n' in text else '\n'
    table = re.search(r'^\[delivery\][ \t]*(?:#[^\r\n]*)?\r?$', text, re.M)
    value = 'ownership = ' + json.dumps(ownership)
    if table:
        boundary = re.search(r'^\[', text[table.end():], re.M)
        end = table.end() + boundary.start() if boundary else len(text)
        body = text[table.end():end]
        setting = re.search(r'^[ \t]*ownership[ \t]*=[^\r\n]*', body, re.M)
        if setting:
            start, finish = table.end() + setting.start(), table.end() + setting.end()
            text = text[:start] + value + text[finish:]
        else:
            text = text[:table.end()] + newline + value + text[table.end():]
    else:
        require(not re.search(r'^(?:["\']?delivery["\']?\s*[.=]|\[["\']delivery)', text, re.M),
                'use a plain [delivery] table for native policy authoring', code='conflict')
        text = text.rstrip('\r\n') + newline * 2 + '[delivery]' + newline + value + newline
    return replace(tracker.config, raw=text.encode('utf-8'), delivery={'ownership': ownership})


def _reachable(tracker, root):
    found, pending = set(), [root]
    while pending:
        current = pending.pop()
        for member in tracker.units[tracker.tasks[current].key]:
            for target in tracker.edges[member]:
                if target not in found:
                    found.add(target)
                    pending.append(target)
    return found


def _effects(before, after):
    changed = [i for i, task in before.tasks.items() if task.gate and before.edges[i] != after.edges[i]]
    return {i: dict(before=[dict(task=t, kinds=list(k)) for t, k in before.edges[i].items()],
                    after=[dict(task=t, kinds=list(k)) for t, k in after.edges[i].items()]) for i in changed}


def validate_completed_scopes(before, after):
    """Ordinary field edits cannot silently revise an already completed scope."""
    if (after.catalogue_text == before.catalogue_text and after.config is before.config and
            after.include_optional == before.include_optional and
            all(after.state.get(key) == before.state.get(key) for key in ('completions', 'removed'))):
        # Scopes and bindings read only the catalogue, configuration, optional policy,
        # completion records (acceptance gates) and archives: a note, selection or
        # deferral changes none of them (46.03).
        return
    from .acceptance import scope_changes
    from .disposition_transitions import _closure
    changed = scope_changes(before, after, fingerprints=False)  # only which gates changed is needed
    from .references import changes
    changed.update(changes(before, after))
    if not changed:
        return
    affected = [i for i in _closure(before, after, changed) if i in after.done]
    require(not affected, 'reopen the completed scoped gate and affected claims before changing acceptance requirements: ' +
            ', '.join(affected), code='conflict', details={'reason': 'completed_claims', 'tasks': affected})


def validate_active_scope(before, after):
    active = before.active()
    if not active:
        return
    scoped = before.scoped_gates | after.scoped_gates
    if not any(before.edges.get(gate) != after.edges.get(gate) for gate in scoped):
        return
    key = before.tasks[active['task']].key
    prior = {row['task'] for row in before.blockers(key)}
    added = [row['task'] for row in after.blockers(after.tasks[active['task']].key) if row['task'] not in prior]
    require(not added, 'milestone change would block active work; clear selection explicitly first', code='conflict',
            details={'reason': 'active_work', 'task': active['task'], 'blockers': added})


def change_milestone(root, operation, ident, *, title=None, description=None, description_file=None,
                     items=None, gate=None, convert_gate=False, requires=None, after=None,
                     ownership=None, dry_run=False, expected_revision=None, start_requires=None, start_after=None):
    """Create/edit one unordered scope; no completion or implicit reconciliation.

    A conservative foundation refuses lost acceptance obligations and affected
    completed claims. Broader transfers/withdrawals belong to 31.06, which will
    compose this same definition and graph rather than a second writer.
    """
    require(isinstance(operation, str) and operation in {'add', 'edit'},
            'milestone operation must be add or edit', code='invalid_arguments')
    require(isinstance(ident, str) and re.fullmatch(SEQUENCE_ID, ident), 'milestone ID must be lowercase kebab-case', code='invalid_arguments')
    require(type(dry_run) is bool and type(convert_gate) is bool, 'milestone flags must be booleans', code='invalid_arguments')
    require(items is None or isinstance(items, (list, tuple)), 'milestone items must be a list', code='invalid_arguments')
    for name, values in (('requires', requires), ('after', after), ('start_requires', start_requires), ('start_after', start_after)):
        require(values is None or isinstance(values, (list, tuple)) and all(isinstance(i, str) for i in values),
                name + ' must be a list of references', code='invalid_arguments')
    require(description is None or description_file is None, 'choose one description source', code='invalid_arguments')
    require(operation != 'edit' or any(v is not None for v in (title, description, description_file, items, gate, requires, after, ownership,
                                                               start_requires, start_after)),
            'edit milestone requires at least one change', code='invalid_arguments')
    from .text_input import acquire_text
    source = acquire_text(root, description_file, 'description') if description_file is not None else None
    with (nullcontext() if dry_run else state_lock(Path(root).resolve())):
        tracker, files = _load(root, read_only=dry_run)
        old = tracker.milestones.get(ident)
        require(old is None if operation == 'add' else old is not None,
                f'duplicate milestone {ident}' if operation == 'add' else f'unknown milestone {ident}',
                code='conflict' if operation == 'add' else 'unknown_identity')
        if source is not None:
            source.validate(tracker.config)
            description = source.text
        title = _title(title) if title is not None else old.title if old else None
        require(title is not None, 'add milestone requires a title', code='invalid_arguments')
        description = _description(description) if description is not None else old.description if old else ''
        members = [tracker.resolve_id(i) for i in items] if items is not None else list(old.items) if old else []
        require(len(members) == len(set(members)), 'duplicate milestone member or alias', code='invalid_arguments')
        gate = tracker.resolve_id(gate) if gate is not None else old.gate if old else None
        require(gate in tracker.tasks and tracker.tasks[gate].gate, 'name an existing gate with --gate', code='unknown_identity')
        require(old is None or gate == old.gate, 'changing the acceptance identity requires explicit reorganization', code='conflict')
        converting = gate not in tracker.milestone_gates
        require(convert_gate == converting, 'new scope requires --convert-gate; an already scoped gate must not be converted again',
                code='conflict', details={'reason': 'gate_conversion_required', 'gate': gate, 'converting': converting})
        require(not converting or not tracker.tasks[gate].done, 'reopen a completed legacy gate before conversion; old evidence is retained', code='conflict')
        request = dict(operation=operation, milestone=ident, title=title, description=description,
                       items=sorted(members), gate=gate, convert_gate=convert_gate,
                       requires=requires, after=after, ownership=ownership)
        if start_requires is not None or start_after is not None:
            request.update(start_requires=start_requires, start_after=start_after)
        revision = _revision(tracker, request)
        from .barriers import assign
        start = assign(tracker, old.start_barrier if old else {}, start_requires, start_after)
        require(expected_revision is None or isinstance(expected_revision, str) and expected_revision == revision,
                'milestone proposal changed; preview again before applying', code='conflict', details={'reason': 'stale_revision'})
        text = tracker.catalogue_text
        newline = '\r\n' if '\r\n' in text else '\n'
        replacements = []
        if old is None:
            ending = (len(text) - len(text.rstrip('\r\n'))) // len(newline)
            text = text + newline * max(0, 2 - ending) + (
                f'## Milestone {ident} — {title}\n\n<!-- milestone: {metadata(members, gate, start)} -->\n\n' +
                description.replace('\r\n', '\n').replace('\r', '\n').strip('\n') + '\n\n').replace('\n', newline)
        else:
            if title != old.title:
                replacements.append((old.title_start, old.title_end, title))
            if set(members) != set(old.items) or start != old.start_barrier:
                replacements.append((old.metadata_start, old.metadata_end, metadata(members, gate, start)))
            if description != old.description:
                value = description.replace('\r\n', '\n').replace('\r', '\n').strip('\n').replace('\n', newline)
                replacements.append((old.description_start, old.end, newline * 2 + value + newline * 2))
        if requires is not None or after is not None:
            from .catalogue import serialize_metadata
            from copy import deepcopy
            task = tracker.tasks[gate]
            data = deepcopy(task.metadata)
            for name, values in (('requires', requires), ('after', after)):
                if values is not None:
                    require(isinstance(values, (list, tuple)), name + ' must be a list', code='invalid_arguments')
                    data[name] = [tracker.resolve_reference(i) for i in values]
            replacements.append((task.metadata_start, task.metadata_end, serialize_metadata(data, ident=gate)))
        for start, end, value in sorted(replacements, reverse=True):
            text = text[:start] + value + text[end:]
        config = _config(tracker, ownership) if ownership is not None else tracker.config
        updated = Tracker(tracker.root, config=config, policy=(tracker.optional_policy, tracker.policy_bytes),
                          catalogue_text=text, state=tracker.state, _head=tracker.head, _today=tracker.today, _now=tracker.now)
        require_ownership(updated)
        validate_completed_scopes(tracker, updated)
        effects = _effects(tracker, updated)
        # Any lost implicit final-gate obligation must be authored explicitly.
        for owner in tracker.edges:
            for target, kinds in tracker.edges[owner].items():
                if 'final group gate' in kinds and 'final group gate' not in updated.edges[owner].get(target, ()):
                    require(any(kind in {'requires', 'after'} for kind in updated.edges[owner].get(target, ())),
                            f'{owner}: explicitly replace final-group-gate prerequisite {target} before conversion', code='conflict')
        for owner in effects:
            missing = _reachable(tracker, owner) - _reachable(updated, owner)
            require(not missing, f'{owner}: scope removes acceptance obligations {sorted(missing)}; preserve explicit prerequisites or use a reconciled reorganization',
                    code='conflict', details={'reason': 'lost_obligations', 'gate': owner, 'tasks': sorted(missing)})
        scope_changed = old is None or set(old.items) != set(members) or old.description != description or bool(effects)
        if scope_changed:
            from .disposition_transitions import _closure
            affected = _closure(tracker, updated, {gate, *effects})
            require(not affected, 'reopen affected completed claims before changing milestone scope: ' + ', '.join(affected),
                    code='conflict', details={'reason': 'completed_claims', 'tasks': affected})
        validate_active_scope(tracker, updated)
        outputs = [(config.tasks, text)]
        if config.raw != tracker.config.raw:
            output = (config.config_file, config.raw.decode('utf-8'))
            outputs.insert(0, output) if tracker.config.delivery['ownership'] == 'required' else outputs.append(output)
        outputs.append((config.todo, updated.markdown()))
        from .preview import describe
        report = describe(tracker, updated, outputs, operation=operation, tasks=sorted(set(members) | set(old.items if old else ())))
        report.update(milestone=ident, revision=revision, gate_effects=effects,
                      ownership=ownership_coverage(updated), completion_evidence=False,
                      changed=text != tracker.catalogue_text or config.raw != tracker.config.raw, dry_run=dry_run)
        if not dry_run:
            _publish(updated, files, outputs, operation='milestone-' + operation)
        return updated, report

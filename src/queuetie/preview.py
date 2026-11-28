"""Explain an already validated proposal without reserving identities or writing files."""
from __future__ import annotations
from contextlib import contextmanager
from contextvars import ContextVar
from copy import deepcopy
import difflib
from .progress import phased
from .catalogue import read_tasks

# Previews are compact unless detail is requested (46.01): explanations of
# unchanged entities are omitted, never computed and then discarded.
_DETAIL = ContextVar('queuetie_preview_detail', default=False)


@contextmanager
def detailed(flag):
    """Request full preview detail for native previews made within this block."""
    token = _DETAIL.set(bool(flag))
    try:
        yield
    finally:
        _DETAIL.reset(token)


def detail_requested():
    return _DETAIL.get()


def _record(tracker, ident):
    task = tracker.tasks.get(ident)
    if task is None:
        archived = tracker.state.get('removed', {}).get(ident)
        if archived is None:
            return None
        task = read_tasks(tracker.config.tasks, text=archived['block'])[ident]
        state = 'removed'
    else:
        state = 'done' if task.done else 'pending'
    return {'title': task.title, 'description': task.description,
            **deepcopy(task.metadata), 'labels': task.labels, 'state': state,
            'model_override': task.model_override, 'disposition': task.disposition,
            'sequence': tracker.sequence_membership.get(ident)}


def _status(tracker, ident):
    """The status row's label without building the row: live eligibility, or an archived identity."""
    from .inventory import eligibility_fields
    return eligibility_fields(tracker, ident)['status'] if ident in tracker.tasks else 'removed'


def _edges(tracker):
    return {(owner, target, kind) for owner, targets in tracker.edges.items()
            for target, kinds in targets.items() for kind in kinds}


@phased('report')
def describe(before, after, outputs, *, operation, tasks=(), sequence=None, completion=None, detail=None):
    """The caller supplies the *same* proposed generation used by execution.

    Typed references are expanded for owners whose bindings change or that the
    operation authors; `detail` (default: the requested detail) expands all.

    UUIDs and timestamps can be created in memory for full proposal validation;
    they are intentionally not promises, receipts or externally usable IDs.
    """
    ids = list(dict.fromkeys([*before.tasks, *after.tasks,
                             *before.state.get('removed', {}), *after.state.get('removed', {})]))
    fields = {}
    eligibility = []
    for ident in ids:
        old, new = _record(before, ident), _record(after, ident)
        delta = {key: {'before': old.get(key) if old else None, 'after': new.get(key) if new else None}
                 for key in dict.fromkeys([*(old or {}), *(new or {})])
                 if (old.get(key) if old else None) != (new.get(key) if new else None)}
        if delta:
            fields[ident] = delta
        old_status = _status(before, ident) if old else None
        new_status = _status(after, ident) if new else None
        if old_status != new_status:
            eligibility.append({'task': ident, 'before': old_status, 'after': new_status})
    sequences = {}
    for name in dict.fromkeys([*before.sequences, *after.sequences]):
        def value(tracker):
            s = tracker.sequences.get(name)
            return None if s is None else dict(title=s.title, description=s.description, items=list(s.items))
        old, new = value(before), value(after)
        if old != new:
            sequences[name] = {'before': old, 'after': new}
    old_edges, new_edges = _edges(before), _edges(after)
    def edge_rows(edges):
        return [dict(task=owner, prerequisite=target, kind=kind) for owner, target, kind in sorted(edges)]
    # Use the execution renderer and ownership checks, without publishing.
    from .views import publication_outputs
    outputs = publication_outputs(after, before._files, list(outputs))
    # Final outputs only: intermediate recovery receipts are not proposed user data.
    files = {p: text for p, text in outputs}
    result = dict(operation=operation, dry_run=True, can_apply=True, tasks=list(tasks),
                  fields=fields, sequences=sequences,
                  selection={'before': deepcopy(before.state['current']), 'after': deepcopy(after.state['current'])},
                  files=[{'path': str(p.relative_to(before.root)),
                          'changed': before._files.get(p) != (None if text is None else text.encode('utf-8')),
                          **({'removed': True} if text is None else {})}
                         for p, text in files.items()],
                  dependencies={'added': edge_rows(new_edges-old_edges), 'removed': edge_rows(old_edges-new_edges)},
                  eligibility_changes=eligibility,
                  catalogue_diff=''.join(difflib.unified_diff(before.catalogue_text.splitlines(keepends=True),
                            after.catalogue_text.splitlines(keepends=True),
                            fromfile=before.config.names['tasks'], tofile=after.config.names['tasks'])),
                  revalidate_on_apply=True, event_identity_reserved=False)
    if sequence is not None:
        result['sequence'] = sequence
    if before.milestones or after.milestones:
        def membership(tracker):
            return {name: dict(title=m.title, description=m.description, items=sorted(m.items), gate=m.gate)
                    for name, m in tracker.milestones.items()}
        old, new = membership(before), membership(after)
        result['milestones'] = {name: dict(before=old.get(name), after=new.get(name))
                                for name in dict.fromkeys([*old, *new]) if old.get(name) != new.get(name)}
    if completion is not None:
        result['completion'] = completion
    from .references import changes, bindings, inspect
    typed, previous = bindings(after), bindings(before)
    if typed or previous:
        detail = _DETAIL.get() if detail is None else detail
        result['reference_changes'] = changed = changes(before, after, old=previous, new=typed)
        shown = typed if detail else {owner: rows for owner, rows in typed.items()
                                      if owner in changed or owner in tasks}
        result['references'] = {owner: [dict(inspect(after, row['reference']), relation=row['relation'])
                                       for row in rows] for owner, rows in shown.items()}
        if not detail:
            result['references_scope'] = 'changed'  # absent from a detailed report, whose shape predates 46.01
    from .barriers import preview as barriers
    # Absent unless either generation declares a barrier: membership changes
    # through any authoring path show exactly which barriers members gain/lose.
    result.update(barriers(before, after))
    if before.releases or after.releases:
        from .releases import coverage
        def releases(tracker):
            return {name:dict(title=r.title,description=r.description,gate=r.gate,
                    commitments=deepcopy(list(r.commitments)),coverage=coverage(tracker,name),
                    **({} if r.version is None else {'version': r.version}))
                    for name,r in tracker.releases.items()}
        old,new = releases(before),releases(after)
        result['releases'] = {name:dict(before=old.get(name),after=new.get(name))
                              for name in dict.fromkeys([*old,*new]) if old.get(name) != new.get(name)}
    from .sequence_size import review, annotate
    if not hasattr(after, '_sequence_size'):
        kind = 'completion' if operation == 'done' else 'correction' if operation in {'reopen','restore'} else 'authoring'
        review(before, after, kind=kind, reopened=before.done-after.done)
    return annotate(after, result)

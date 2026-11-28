"""Read-only semantic catalogue comparison, including scheduling and sequences."""
from __future__ import annotations
from pathlib import Path
from copy import deepcopy
from .config import Config, discover_root
from .errors import TaskError
from .dispositions import DEFAULT_DISPOSITION
from .tracker import Tracker, empty_state
from .snapshots import capture_catalogue


def _prose(value):
    # Source delimiters are trimmed by the catalogue parser. Inside definitions,
    # only equivalent line endings are ignored: Markdown spacing can be meaningful.
    return value.replace('\r\n', '\n')


def _incoming_text(local, path):
    path = Path(path).resolve()
    if path == local.config.tasks:
        return local.catalogue_text
    root = discover_root(path.parent)
    config = Config.load(root)
    if config.tasks == path and config.config_file.exists():
        return capture_catalogue(root, path).decode('utf-8')
    for _ in range(3):
        raw = path.read_bytes()
        if path.read_bytes() == raw:
            return raw.decode('utf-8')
    raise TaskError(f'{path}: incoming catalogue changed repeatedly while reading; retry comparison', code='conflict')


def compare_catalogues(local, path):
    """Validate incoming definitions under the local optional-group policy.

    This compares catalogue content, not the other project's journal/selection
    history. Standalone incoming catalogues need no task state or Git checkout.
    Dependency lists are sets. Every order that selection or ranking reads is
    meaningful: task document order (catalogue position), sequence member order,
    sequence declaration order (strict ``next`` walks sequences as declared) and
    release declaration order (``[planning] order = "release"`` ranks by it).
    Milestone declaration order feeds neither and JSON object-key order is cosmetic.
    """
    return compare_captured(local, _incoming_text(local, path))


def compare_captured(local, text):
    """Compare captured catalogue text using the existing local-policy semantics."""
    incoming = Tracker(local.root, catalogue_text=text, state=empty_state(), config=local.config,
                       policy=(local.optional_policy, local.policy_bytes), _head=local.head, _today=local.today, _now=local.now)
    shared = sorted(local.tasks.keys() & incoming.tasks.keys())
    metadata_changes = []
    for ident in shared:
        fields = {}
        for field in ('priority', 'requires', 'after', 'unit', 'labels', 'aliases', 'parent', 'model_override', 'disposition', 'test_guidance'):
            default = (DEFAULT_DISPOSITION if field == 'disposition' else
                       None if field in ('parent', 'model_override', 'test_guidance') else [])
            left = local.tasks[ident].metadata.get(field, default)
            right = incoming.tasks[ident].metadata.get(field, default)
            if field in ('requires', 'after'):
                left, right = sorted(left), sorted(right)
            if left != right:
                fields[field] = {'local': deepcopy(left), 'incoming': deepcopy(right)}
        if fields:
            metadata_changes.append({'task': ident, 'fields': fields})

    def barrier(container):
        # A start barrier (37.01) gates every member, so it changes selection.
        # Its reference lists are sets, like requires/after; the key is present
        # only when barriers exist, as in the declaration itself.
        start = {relation: sorted(refs) for relation, refs in sorted(container.start_barrier.items()) if refs}
        return {'start': start} if start else {}

    def definition(sequence):
        return {'title': sequence.title, 'description': _prose(sequence.description), 'items': list(sequence.items),
                **barrier(sequence)}
    sequence_changes = []
    for ident in sorted(local.sequences.keys() | incoming.sequences.keys()):
        left = definition(local.sequences[ident]) if ident in local.sequences else None
        right = definition(incoming.sequences[ident]) if ident in incoming.sequences else None
        if left != right:
            sequence_changes.append({'sequence': ident, 'local': left, 'incoming': right})
    local_order = [ident for ident in local.tasks if ident in incoming.tasks]
    incoming_order = [ident for ident in incoming.tasks if ident in local.tasks]

    def declaration_order(left, right):
        # Relative order of names declared on both sides; added and removed
        # containers are already reported by their definition changes.
        shared_names = left.keys() & right.keys()
        before = [name for name in left if name in shared_names]
        after = [name for name in right if name in shared_names]
        return [{'local': before, 'incoming': after}] if before != after else []

    result = {
        'only_local': sorted(local.tasks.keys() - incoming.tasks.keys()),
        'only_incoming': sorted(incoming.tasks.keys() - local.tasks.keys()),
        'state_changes': [{'task': ident, 'local_complete': local.tasks[ident].done,
                           'incoming_complete': incoming.tasks[ident].done} for ident in shared
                          if local.tasks[ident].done != incoming.tasks[ident].done],
        'definition_changes': [ident for ident in shared
                               if local.tasks[ident].title != incoming.tasks[ident].title or
                               _prose(local.tasks[ident].description) != _prose(incoming.tasks[ident].description)],
        'metadata_changes': metadata_changes,
        'task_order_changes': [{'local': local_order, 'incoming': incoming_order}] if local_order != incoming_order else [],
        'sequence_changes': sequence_changes,
        'sequence_order_changes': declaration_order(local.sequences, incoming.sequences),
    }
    if local.milestones or incoming.milestones:
        def milestone_definition(item):
            return dict(title=item.title, description=_prose(item.description), items=sorted(item.items), gate=item.gate,
                        **barrier(item))
        result['milestone_changes'] = []
        for name in sorted(local.milestones.keys() | incoming.milestones.keys()):
            left = milestone_definition(local.milestones[name]) if name in local.milestones else None
            right = milestone_definition(incoming.milestones[name]) if name in incoming.milestones else None
            if left != right:
                result['milestone_changes'].append(dict(milestone=name, local=left, incoming=right))
    if local.releases or incoming.releases:
        from .releases import coverage
        result['release_changes'] = []
        for name in sorted(local.releases.keys() | incoming.releases.keys()):
            def release_definition(tracker):
                item = tracker.releases.get(name)
                return None if item is None else dict(title=item.title,description=_prose(item.description),
                    gate=item.gate,commitments=deepcopy(list(item.commitments)),**barrier(item),
                    **({} if item.version is None else {'version': item.version}))
            left,right = release_definition(local),release_definition(incoming)
            if left != right: result['release_changes'].append(dict(release=name,local=left,incoming=right))
        result['release_order_changes'] = declaration_order(local.releases, incoming.releases)
        result['release_coverage_changes'] = []
        for name in sorted(local.releases.keys() | incoming.releases.keys()):
            left = coverage(local,name) if name in local.releases else None
            right = coverage(incoming,name) if name in incoming.releases else None
            if left != right:result['release_coverage_changes'].append(dict(release=name,local=left,incoming=right))
    if local.acceptance_gates or incoming.acceptance_gates:
        from .acceptance import scope_changes
        result['acceptance_scope_changes'] = [dict(gate=gate,**row) for gate,row in sorted(scope_changes(local,incoming).items())]
    from .references import changes as reference_changes
    references = reference_changes(local, incoming)
    if references:
        result['reference_changes'] = [dict(task=i, **row) for i, row in references.items()]
    # Keep the established change-only result contract: every value remains
    # empty for equivalent catalogues, including absent versus explicit planned.
    # These are captured definitions, not the incoming project's decision log.
    result['disposition_changes'] = [
        {'task': ident, 'local_disposition': local.tasks[ident].disposition,
         'incoming_disposition': incoming.tasks[ident].disposition,
         'local_complete': local.tasks[ident].done, 'incoming_complete': incoming.tasks[ident].done}
        for ident in shared if local.tasks[ident].disposition != incoming.tasks[ident].disposition]
    changed = (set(result['only_local']) | set(result['only_incoming']) |
               set(result['definition_changes']) | {row['task'] for row in result['state_changes']} |
               {row['task'] for row in metadata_changes})

    def task_definition(tracker, ident):
        task = tracker.tasks.get(ident)
        return (None if task is None else
                dict(title=task.title, description=task.description, complete=task.done,
                     disposition=task.disposition, metadata=deepcopy(task.metadata)))

    result['item_changes'] = [dict(task=ident, local=task_definition(local, ident),
                                  incoming=task_definition(incoming, ident),
                                  comparison_basis='catalogue-definitions', decision_history_compared=False)
                              for ident in sorted(changed)]

    def disposition_counts(tracker):
        counts = dict(planned=0, unplanned=0, rejected=0)
        for task in tracker.tasks.values():
            counts[task.disposition] += 1
        return counts

    left_counts, right_counts = disposition_counts(local), disposition_counts(incoming)
    result['disposition_count_changes'] = ([] if left_counts == right_counts else
                                            [dict(local=left_counts, incoming=right_counts)])
    return result

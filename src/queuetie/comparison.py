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
    Dependency lists are sets; task document order and sequence member order are
    meaningful. Sequence declaration order and JSON object-key order are not.
    """
    text = _incoming_text(local, path)
    incoming = Tracker(local.root, catalogue_text=text, state=empty_state(), config=local.config,
                       policy=(local.optional_policy, local.policy_bytes), _head=local.head, _today=local.today)
    shared = sorted(local.tasks.keys() & incoming.tasks.keys())
    metadata_changes = []
    for ident in shared:
        fields = {}
        for field in ('priority', 'requires', 'after', 'unit', 'labels', 'aliases', 'parent', 'model_override', 'disposition'):
            default = (DEFAULT_DISPOSITION if field == 'disposition' else
                       None if field in ('parent', 'model_override') else [])
            left = local.tasks[ident].metadata.get(field, default)
            right = incoming.tasks[ident].metadata.get(field, default)
            if field in ('requires', 'after'):
                left, right = sorted(left), sorted(right)
            if left != right:
                fields[field] = {'local': deepcopy(left), 'incoming': deepcopy(right)}
        if fields:
            metadata_changes.append({'task': ident, 'fields': fields})
    def definition(sequence):
        return {'title': sequence.title, 'description': _prose(sequence.description), 'items': list(sequence.items)}
    sequence_changes = []
    for ident in sorted(local.sequences.keys() | incoming.sequences.keys()):
        left = definition(local.sequences[ident]) if ident in local.sequences else None
        right = definition(incoming.sequences[ident]) if ident in incoming.sequences else None
        if left != right:
            sequence_changes.append({'sequence': ident, 'local': left, 'incoming': right})
    local_order = [ident for ident in local.tasks if ident in incoming.tasks]
    incoming_order = [ident for ident in incoming.tasks if ident in local.tasks]
    return {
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
    }

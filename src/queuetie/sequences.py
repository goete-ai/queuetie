"""Named ordered task lists, stored once in the authoritative Markdown catalogue.

A sequence is not a task group or a joint work unit. It contributes ordinary
ordering edges to the same dependency graph; it does not execute any work.
"""
from __future__ import annotations
from dataclasses import dataclass, field
import json
import re
from .catalogue import ID, SCOPE_START, structure_text
from .storage import decode_json
from .errors import TaskError, require

SEQUENCE_ID = r'[a-z][a-z0-9]*(?:-[a-z0-9]+)*'
SEQUENCE_HEADER = re.compile(r'^## Sequence (' + SEQUENCE_ID + r') — (.+?)[ \t]*\r?$', re.M)
SEQUENCE_META = re.compile(r'<!-- sequence:\s*(\{.*?\})\s*-->', re.S)


@dataclass(frozen=True)
class Sequence:
    id: str
    title: str
    items: tuple[str, ...]
    description: str
    start: int
    end: int
    metadata_start: int
    metadata_end: int
    description_start: int
    title_start: int
    title_end: int
    start_barrier: dict = field(default_factory=dict)


def metadata(items, start=None, *, ensure_ascii=True) -> str:
    """Serialize a declaration; ``start`` is present only when barriers exist."""
    from .barriers import field as barrier
    return json.dumps({'items': list(items), **barrier(start)}, ensure_ascii=ensure_ascii)


def read_sequences(text: str) -> dict[str, Sequence]:
    visible = structure_text(text)
    headers = list(SEQUENCE_HEADER.finditer(visible))
    require(len(headers) == len(re.findall(r'^## Sequence ', visible, re.M)),
            'malformed sequence heading; use a lowercase kebab-case ID and a title')
    sequences = {}
    consumed = 0
    for match in headers:
        ident = match[1]
        require(ident not in sequences, f'duplicate sequence {ident}', code='conflict')
        # A sequence description cannot swallow the next task/group/sequence.
        boundary = re.search(r'^<a id=|^## Sequence |' + SCOPE_START + r'|^#{2,3} (?:G)?[0-9]{2} — ',
                             visible[match.end():], re.M)
        end = match.end() + boundary.start() if boundary else len(text)
        matches = list(SEQUENCE_META.finditer(visible, match.end(), end))
        require(len(matches) == 1, f'{ident}: exactly one sequence metadata block required')
        metadata = matches[0]
        require(not visible[match.end():metadata.start()].strip(),
                f'{ident}: sequence metadata must precede its description')
        try:
            value = decode_json(text[metadata.start(1):metadata.end(1)], f'{ident}: sequence metadata')
        except TaskError as error:
            raise TaskError(f'{ident}: malformed sequence metadata: {error}') from error
        require(isinstance(value, dict) and {'items'} <= set(value) <= {'items', 'start'},
                f'{ident}: sequence metadata must contain items and optional start barriers')
        items = value['items']
        require(isinstance(items, list) and all(isinstance(i, str) and re.fullmatch(ID, i) for i in items),
                f'{ident}: sequence items must be a list of numbered task IDs')
        require(len(items) == len(set(items)), f'{ident}: duplicate sequence item', code='conflict')
        sequences[ident] = Sequence(ident, text[match.start(2):match.end(2)], tuple(items),
                                   text[metadata.end():end].strip(), match.start(), end,
                                   metadata.start(1), metadata.end(1), metadata.end(),
                                   match.start(2), match.end(2), _start(value, ident))
        consumed += 1
    require(len(SEQUENCE_META.findall(visible)) == consumed and
            len(re.findall(r'<!--\s*sequence:', visible)) == consumed,
            'orphan sequence metadata outside a sequence block')
    return sequences


def _start(value, ident):
    if 'start' not in value:
        return {}
    from .barriers import validate
    return validate(value['start'], ident)


def validate_sequences(sequences, tasks) -> dict[str, str]:
    membership = {}
    unit_sizes = {}
    for task in tasks.values():
        unit_sizes[task.key] = unit_sizes.get(task.key, 0) + 1
    for sequence in sequences.values():
        pending = None
        units = set()
        for ident in sequence.items:
            require(ident in tasks, f'{sequence.id}: unknown sequence task {ident}', code='unknown_identity')
            require(ident not in membership, f'{ident}: task belongs to more than one sequence')
            membership[ident] = sequence.id
            task = tasks[ident]
            require(unit_sizes[task.key] == 1 and task.key not in units, f'{sequence.id}: joint work-unit members cannot be individual sequence steps')
            units.add(task.key)
            require(not (task.done and pending),
                    f'{sequence.id}: completed task {ident} follows unfinished {pending}; '
                    'reconcile completion order explicitly')
            if not task.done and pending is None:
                pending = ident
    return membership


def replace_items(text: str, ident: str, items) -> str:
    sequences = read_sequences(text)
    require(ident in sequences, f'unknown sequence {ident}', code='unknown_identity')
    sequence = sequences[ident]
    return (text[:sequence.metadata_start] + metadata(items, sequence.start_barrier, ensure_ascii=False) +
            text[sequence.metadata_end:])


def append_item(text: str, ident: str, item: str) -> str:
    sequences = read_sequences(text)
    require(ident in sequences, f'unknown sequence {ident}', code='unknown_identity')
    return replace_items(text, ident, [*sequences[ident].items, item])

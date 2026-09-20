"""Lossless catalogue parsing and stable task identities.

Only explicit metadata defines scheduling edges. Markdown links are never dependencies.
"""
from __future__ import annotations
from dataclasses import dataclass
from bisect import bisect_right
import re
from .errors import TaskError, require
from .labels import normalize_labels
from .storage import decode_json

ID = r'(?:G)?[0-9]{2}\.[0-9]+(?:\.[0-9]+)*'
HEADER = re.compile(r'^- \[([ xX])\] \*\*(' + ID + r') — (.+?)\*\*[ \t]*\r?$', re.M)
META = re.compile(r'<!-- task:\s*(\{.*?\})\s*-->', re.S)
FIELDS = {'requires', 'after', 'priority', 'unit'}


def structure_text(text: str) -> str:
    """Mask fenced code while retaining exact character offsets and line endings."""
    lines = []
    fence = None
    for line in text.splitlines(keepends=True):
        marker = re.match(r'^ {0,3}(`{3,}|~{3,})(.*)', line)
        if fence:
            lines.append(''.join(c if c in '\r\n' else ' ' for c in line))
            if marker and marker[1][0] == fence[0] and len(marker[1]) >= len(fence) and not marker[2].strip():
                fence = None
        elif marker:
            fence = marker[1]
            lines.append(''.join(c if c in '\r\n' else ' ' for c in line))
        else:
            lines.append(line)
    require(fence is None, 'unclosed fenced code block in Markdown')
    return ''.join(lines)


@dataclass(frozen=True)
class Task:
    id: str
    title: str
    done: bool
    position: int
    body: str
    metadata: dict
    checkbox_offset: int
    start: int
    end: int
    title_start: int
    title_end: int
    metadata_start: int
    metadata_end: int
    description_start: int

    @property
    def description(self):
        # The parser already validated the exact closing-marker position. Reuse
        # that span rather than masking and scanning all prose on each access.
        return self.body[self.description_start - self.start:].strip() if self.description_start >= 0 else ''

    @property
    def labels(self):
        return list(self.metadata.get('labels', []))

    @property
    def parent(self):
        return self.metadata.get('parent')

    @property
    def group(self):
        return self.id.lstrip('G').split('.')[0]

    @property
    def gate(self):
        return self.id.startswith('G')

    @property
    def key(self):
        return 'unit:' + self.metadata['unit'] if self.metadata['unit'] else self.id

    @property
    def anchor(self):
        return 'todo-' + self.id.lower().replace('.', '-')


def read_tasks(path, *, metadata=True, text=None):
    try:
        if text is None:
            text = path.read_bytes().decode('utf-8')
    except (OSError, UnicodeError) as error:
        raise TaskError(str(error), code='io_error' if isinstance(error, OSError) else 'invalid_data') from error
    visible = structure_text(text)
    headers = list(HEADER.finditer(visible))
    require(bool(headers) or not re.search(r'^- \[|<!-- task:', visible, re.M),
            f'{path}: no canonical task blocks found; check task headings and metadata')
    tasks = {}
    all_anchors = list(re.finditer(r'<a id="([^"]+)"></a>', visible))
    anchor_ends = [a.end() for a in all_anchors]
    header_positions = {h.start() for h in headers}
    # Only explicit task blocks count; references, indexes and nested checkboxes do not.
    for index, match in enumerate(headers):
        ident = match[2]
        require(ident not in tasks, f'duplicate task {ident}')
        end = headers[index + 1].start() if index + 1 < len(headers) else len(text)
        tail = visible[match.end():end]
        # A subsequent heading/anchor ends the body; metadata directly follows its header.
        boundary = re.search(r'^<a id=|^## Sequence |^#{2,3} (?:G)?[0-9]{2} — ', tail, re.M)
        end = match.end() + (boundary.start() if boundary else len(tail))
        body = text[match.start():end]
        anchor_index = bisect_right(anchor_ends, match.start()) - 1
        expected = 'todo-' + ident.lower().replace('.', '-')
        require(anchor_index >= 0 and all_anchors[anchor_index][1] == expected,
                f'{ident}: missing canonical anchor {expected}')
        matches = list(META.finditer(visible[match.start():end]))
        if metadata:
            require(len(matches) == 1, f'{ident}: exactly one task metadata block required')
            require(not body[match.end() - match.start():matches[0].start()].strip(),
                    f'{ident}: metadata must precede the task description')
            try:
                value = decode_json(matches[0][1], f'{path}: {ident}: metadata')
            except TaskError as error:
                raise TaskError(f'{ident}: malformed task metadata: {error}') from error
            require(isinstance(value, dict) and FIELDS <= set(value) <= FIELDS | {'labels', 'aliases', 'parent'},
                    f'{ident}: metadata fields must be {sorted(FIELDS)} with optional labels, aliases and parent')
            parent = value.get('parent')
            require(parent is None or isinstance(parent, str) and re.fullmatch(ID, parent),
                    f'{ident}: parent must be a canonical task ID or null')
            if 'aliases' in value:
                from .identities import normalize_aliases
                value['aliases'] = normalize_aliases(value['aliases'], code='invalid_data')
            if 'labels' in value:
                require(isinstance(value['labels'], list), f'{ident}: labels must be a list of strings')
                value['labels'] = normalize_labels(value['labels'], code='invalid_data')
            for field in ('requires', 'after'):
                require(isinstance(value[field], list) and all(isinstance(x, str) for x in value[field]),
                        f'{ident}: {field} must be a list of IDs')
                require(len(value[field]) == len(set(value[field])), f'{ident}: duplicate {field} edge')
            require(type(value['priority']) is int and value['priority'] >= 0,
                    f'{ident}: priority must be a nonnegative integer')
            require(value['unit'] is None or isinstance(value['unit'], str) and
                    re.fullmatch(r'[a-z][a-z0-9-]*', value['unit']), f'{ident}: invalid work unit')
        else:
            value = {'requires': [], 'after': [], 'priority': 100, 'unit': None}
        item_meta = matches[0] if matches else None
        tasks[ident] = Task(ident, text[match.start(3):match.end(3)], match[1].lower() == 'x',
                            index, body.rstrip(), value, match.start(1), match.start(), end,
                            match.start(3), match.end(3),
                            match.start() + item_meta.start(1) if item_meta else -1,
                            match.start() + item_meta.end(1) if item_meta else -1,
                            match.start() + item_meta.end() if item_meta else -1)
    malformed = [m.start() for m in re.finditer(r'^- \[[ xX]\] \*\*', visible, re.M)
                 if m.start() not in header_positions]
    require(not malformed, f'{path}: malformed canonical task heading')
    if metadata:
        require(len(META.findall(visible)) == len(tasks), 'orphan task metadata outside a task block')
    return tasks


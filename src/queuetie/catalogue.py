"""Lossless catalogue parsing and stable task identities.

Only explicit metadata defines scheduling edges. Markdown links are never dependencies.
"""
from __future__ import annotations
from dataclasses import dataclass
from bisect import bisect_right
import json
import re
from .errors import TaskError, require
from .dispositions import DEFAULT_DISPOSITION, validate_disposition
from .labels import normalize_labels
from .model_overrides import validate_model_override
from .storage import decode_json

ID = r'(?:G)?[0-9]{2}\.[0-9]+(?:\.[0-9]+)*'
HEADER = re.compile(r'^- \[([ xX])\] \*\*(' + ID + r') — (.+?)\*\*[ \t]*\r?$', re.M)
# Never scan through a literal comment terminator to find a later JSON brace.
# An embedded delimiter must be JSON-escaped by serialize_metadata.
META = re.compile(r'<!-- task:[ \t\r\n]*(\{(?:(?!-->).)*?\})[ \t\r\n]*-->', re.S)
MILESTONE_START = r'^## Milestone [^\r\n]+(?=\r?\n(?:[ \t]*\r?\n)*<!-- milestone:)'
RELEASE_START = r'^## Release [^\r\n]+(?=\r?\n(?:[ \t]*\r?\n)*<!-- release:)'
SCOPE_START = MILESTONE_START + '|' + RELEASE_START
FIELDS = {'requires', 'after', 'priority', 'unit'}


def structure_text(text: str) -> str:
    """Mask fenced code while retaining exact character offsets and line endings."""
    lines = []
    fence = None
    # Unicode/C0 separators inside a hand-edited JSON string are data, not
    # physical Markdown lines on which a fence can open. Preserve CR/LF exactly.
    for line_match in re.finditer(r'[^\r\n]*(?:\r\n?|\n|$)', text):
        line = line_match[0]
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
    def disposition(self):
        """The value captured in this definition, including legacy planned defaults."""
        return self.metadata.get('disposition', DEFAULT_DISPOSITION)

    @property
    def labels(self):
        return list(self.metadata.get('labels', []))

    @property
    def model_override(self):
        """A detached raw request; absence delegates without inventing a default."""
        value = self.metadata.get('model_override')
        return None if value is None else dict(value)

    @property
    def test_guidance(self):
        from .test_guidance import report
        return report(self.metadata.get('test_guidance'))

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


def validate_metadata(value, *, ident: str = 'task metadata') -> dict:
    """Validate one task metadata object, detached from Markdown and providers.

    The returned top-level mapping is new; existing label/alias normalization
    retains its established behavior without changing a serializer caller.
    """
    require(isinstance(value, dict) and FIELDS <= set(value) <= FIELDS | {'labels', 'aliases', 'parent', 'model_override', 'disposition', 'test_guidance'},
            f'{ident}: metadata fields must be {sorted(FIELDS)} with optional labels, aliases, parent, model_override, disposition and test_guidance')
    value = dict(value)
    if 'disposition' in value:
        validate_disposition(value['disposition'], name=f'{ident}: disposition')
    if 'test_guidance' in value:
        from .test_guidance import validate
        value['test_guidance'] = validate(value['test_guidance'], name=f'{ident}: test_guidance')
    if 'model_override' in value:
        validate_model_override(value['model_override'], name=f'{ident}: model_override')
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
    return value


def serialize_metadata(value, *, ident: str = 'task metadata') -> str:
    """Return validated single-line, comment-safe ASCII JSON (without delimiters).

    Escape encoding is not specification normalization. Callers splice only the
    captured metadata span, leaving catalogue line endings and prose untouched.
    """
    value = validate_metadata(value, ident=ident)
    # Only an authored metadata span is canonicalized. Readers preserve explicit
    # defaults and unrelated source bytes; absence is the single written default.
    if value.get('disposition') == DEFAULT_DISPOSITION:
        value.pop('disposition')
    try:
        encoded = json.dumps(value, ensure_ascii=True, allow_nan=False)
    except (TypeError, ValueError, RecursionError) as error:
        raise TaskError(f'{ident}: metadata is not JSON-serializable: {error}') from error
    return encoded.replace('<', r'\u003c').replace('>', r'\u003e')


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
        boundary = re.search(r'^<a id=|^## Sequence |' + SCOPE_START + r'|^#{2,3} (?:G)?[0-9]{2} — ', tail, re.M)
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
                raw = body[matches[0].start(1):matches[0].end(1)]
                require('<!--' not in raw, f'{ident}: nested comment opener in task metadata; escape angle brackets')
                value = decode_json(raw, f'{path}: {ident}: metadata')
            except TaskError as error:
                raise TaskError(f'{ident}: malformed task metadata: {error}') from error
            value = validate_metadata(value, ident=ident)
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
        require(len(META.findall(visible)) == len(tasks) == visible.count('<!-- task:'),
                'orphan or malformed task metadata outside a task block')
    return tasks


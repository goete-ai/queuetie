"""Lossless, read-only interpretation of managed completion evidence.

Digests cover exactly the UTF-8 payload between marker lines. No Unicode, CRLF,
trailing-space, or prose normalization is applied. Older digest-identified records
are retained as such; missing provenance is unknown, never reconstructed.
"""
from __future__ import annotations
from dataclasses import dataclass, field, replace
from types import MappingProxyType
from typing import Mapping
from datetime import date, datetime
import hashlib
from pathlib import Path
import re
from .catalogue import ID, structure_text
from .errors import TaskError, require

_ANCHOR = re.compile(r'<a id="todo-((?:g)?[0-9]{2}-[0-9]+(?:-[0-9]+)*)"></a>[ \t]*')
_HEADING = re.compile(r'## (' + ID + r') — (.+?)[ \t]*')
_MARKER = re.compile(r'<!-- (/?)task-completion: (' + ID + r') (?:cycle=([0-9a-f]{32}) )?([0-9a-f]{64}) -->[ \t]*')
_RESERVED = re.compile(r'<!--\s*/?task-completion\b')
_ACCEPTANCE = re.compile(r'<!-- task-acceptance: ([0-9a-f]{64}) (.+) -->[ \t]*')


@dataclass(frozen=True)
class CompletionRecord:
    task: str
    digest: str
    payload: str
    start: int
    end: int
    payload_start: int
    payload_end: int
    line: int
    recorded_at: str | None
    head: str | None
    provenance: str
    cycle: str | None = None
    acceptance_digest: str | None = None
    acceptance: dict | None = None


@dataclass(frozen=True)
class JournalSection:
    task: str
    title: str | None
    start: int
    end: int
    line: int


@dataclass(frozen=True)
class Journal:
    text: str
    sections: dict[str, JournalSection]
    records: tuple[CompletionRecord, ...]
    by_task: Mapping[str, tuple[CompletionRecord, ...]] = field(init=False, repr=False, compare=False)
    by_cycle: Mapping[str, CompletionRecord] = field(init=False, repr=False, compare=False)

    def __post_init__(self):
        # Index only this parsed generation. Records are immutable and referenced,
        # never duplicated or persisted; chronological order is retained per task.
        grouped, cycles = {}, {}
        for record in self.records:
            grouped.setdefault(record.task, []).append(record)
            if record.cycle is not None:
                cycles[record.cycle] = record
        object.__setattr__(self, 'by_task', MappingProxyType({k: tuple(v) for k, v in grouped.items()}))
        object.__setattr__(self, 'by_cycle', MappingProxyType(cycles))


def _provenance(context: str, location: str):
    headers = list(re.finditer(r'^### Completion recorded ([^\r\n]+)', context, re.M))
    recorded_at = headers[-1][1] if headers else None
    if headers:
        # Older handwritten commentary in this section is not this event's provenance.
        context = context[headers[-1].start():]
    if recorded_at is not None:
        try:
            if 'T' in recorded_at:
                require(re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}\+00:00', recorded_at),
                        f'{location}: invalid completion timestamp {recorded_at!r}')
                datetime.fromisoformat(recorded_at)
            else:
                require(re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}', recorded_at),
                        f'{location}: invalid completion date {recorded_at!r}')
                date.fromisoformat(recorded_at)
        except ValueError as error:
            raise TaskError(f'{location}: invalid completion date {recorded_at!r}') from error
    commits = re.findall(r'Recorded at HEAD `([^`\r\n]*)`\.', context)
    head = commits[-1] if commits else None
    if head is not None:
        require(re.fullmatch(r'(?:[0-9a-f]{40}|[0-9a-f]{64})', head),
                f'{location}: invalid recorded commit {head!r}')
    no_git = 'Recorded without Git history.' in context
    require(not (head and no_git), f'{location}: conflicting commit provenance', code='conflict')
    return recorded_at, head, 'git' if head else 'no-git' if no_git else 'unknown'


def parse_journal(text: str, *, name: str = 'DONE.md') -> Journal:
    """Validate sections/markers/digests, returning exact source offsets and text."""
    require(isinstance(text, str), f'{name}: journal must be text')
    try:
        text.encode('utf-8')
    except UnicodeError as error:
        raise TaskError(f'{name}: invalid UTF-8 text: {error}') from error
    try:
        visible = structure_text(text)
    except TaskError as error:
        raise TaskError(f'{name}:1: {error}') from error
    sections: dict[str, JournalSection] = {}
    records = []
    identities = set()
    current = None
    active = None
    offset = 0
    context_start = 0
    acceptance = None
    for number, line in enumerate(visible.splitlines(keepends=True), 1):
        value = line.rstrip('\r\n')
        location = f'{name}:{number}'
        anchor = _ANCHOR.fullmatch(value)
        heading = _HEADING.fullmatch(value)
        if anchor or heading:
            require(acceptance is None, f'{location}: orphan acceptance snapshot')
            ident = anchor[1].replace('-', '.').replace('g', 'G', 1) if anchor else heading[1]
            require(active is None, f'{location}: {ident}: task section inside managed completion record')
            if heading and current == ident and sections[ident].title is None:
                sections[ident] = replace(sections[ident], title=heading[2])
            else:
                require(not (heading and current and sections[current].title is None),
                        f'{location}: {ident}: task heading does not match preceding anchor {current}')
                require(ident not in sections, f'{location}: {ident}: duplicate task section or anchor', code='conflict')
                if current is not None:
                    sections[current] = replace(sections[current], end=offset)
                sections[ident] = JournalSection(ident, heading[2] if heading else None,
                                                offset, len(text), number)
                current = ident
            context_start = offset + len(line)
        accepted = _ACCEPTANCE.fullmatch(value)
        if re.search(r'<!--\s*/?task-acceptance\b', value):
            require(accepted is not None and active is None and acceptance is None and current is not None,
                    f'{location}: malformed, nested or orphan acceptance snapshot')
            from .acceptance import fingerprint, validate_snapshot
            from .storage import decode_json
            frozen = decode_json(accepted[2], location)
            validate_snapshot(frozen)
            require(fingerprint(frozen) == accepted[1], f'{location}: acceptance snapshot digest mismatch')
            acceptance = (accepted[1], frozen, offset)
        marker = _MARKER.fullmatch(value)
        if _RESERVED.search(value):
            require(marker is not None, f'{location}: malformed managed completion marker: {value.strip()}')
        if marker:
            closing, ident, cycle, digest = marker.groups()
            identity = cycle if cycle else (ident, digest)
            location += f': {ident}'
            require(current == ident, f'{location}: completion must belong to its task section (found {current})')
            if not closing:
                require(active is None, f'{location}: nested managed completion marker')
                require(identity not in identities, f'{location}: duplicate managed completion identity')
                require(line.endswith('\n'), f'{location}: opening marker must end with a newline')
                provenance = _provenance(visible[context_start:offset], location)
                if acceptance is not None:
                    event = acceptance[1]['event']
                    require(acceptance[1]['scope']['gate'] == ident and event == dict(cycle=cycle, digest=digest,
                            recorded_at=provenance[0], head=provenance[1]), f'{location}: acceptance event differs from completion')
                active = (ident, digest, acceptance[2] if acceptance else offset,
                          offset + len(line), number, provenance, cycle)
            else:
                require(active is not None, f'{location}: unmatched closing completion marker')
                owner, wanted, start, payload_start, opening_line, provenance, wanted_cycle = active
                require((ident, digest, cycle) == (owner, wanted, wanted_cycle), f'{location}: mismatched closing completion marker for {owner}')
                payload = text[payload_start:offset]
                require(hashlib.sha256(payload.encode('utf-8')).hexdigest() == digest,
                        f'{name}:{opening_line}: {ident}: recorded payload was altered (SHA-256 digest mismatch)')
                require(bool(payload.strip()), f'{location}: managed completion payload is empty')
                records.append(CompletionRecord(ident, digest, payload, start, offset + len(line),
                                                payload_start, offset, opening_line, *provenance, cycle,
                                                acceptance[0] if acceptance else None, acceptance[1] if acceptance else None))
                identities.add(identity)
                active = None
                acceptance = None
                context_start = offset + len(line)
        offset += len(line)
    if active:
        raise TaskError(f'{name}:{active[4]}: {active[0]}: unterminated managed completion record')
    require(acceptance is None, f'{name}: orphan acceptance snapshot')
    return Journal(text, sections, tuple(records))


def decode_journal(raw: bytes, *, name: str = 'DONE.md') -> Journal:
    try:
        text = raw.decode('utf-8')
    except UnicodeDecodeError as error:
        raise TaskError(f'{name}: invalid UTF-8 at byte {error.start}: {error.reason}') from error
    return parse_journal(text, name=name)


def read_journal(path: Path) -> Journal:
    path = Path(path)
    try:
        raw = path.read_bytes()
    except OSError as error:
        raise TaskError(f'{path}: cannot read completion journal: {error}') from error
    return decode_journal(raw, name=str(path))

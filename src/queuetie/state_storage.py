"""Lossless storage for repeated historical planning evidence.

The semantic state schema and public records remain expanded. Only the named
planning evidence lists below may reference this file's self-contained sequence
table; arbitrary task/plugin data is never interpreted as a reference. Ordered
deltas refer backwards, so decoding needs neither Git nor the current catalogue.
"""
from __future__ import annotations

from copy import deepcopy
import json

from .errors import require
from .storage import decode_json


_TABLE = 'planning_evidence'
_REF = '$planning_sequence'
_EDGE_FIELDS = {'task', 'prerequisite', 'member', 'kinds'}


def _dict(value):
    return value if isinstance(value, dict) else {}


def _planning_events(state):
    events = state.get('planning_events')
    if isinstance(events, list):
        yield from events
    pending = _dict(state.get('pending_planning'))
    if 'event' in pending:
        yield pending['event']
    transfers = state.get('sequence_transfers')
    if isinstance(transfers, list):
        for transfer in transfers:
            yield _dict(_dict(transfer).get('composition')).get('planning_event')
    transfer = _dict(_dict(state.get('pending_transfer')).get('event'))
    yield _dict(transfer.get('composition')).get('planning_event')


def _pairs(rows, kind):
    for owner, pair in _dict(rows).items():
        if isinstance(owner, str) and isinstance(pair, dict):
            for side in ('before', 'after'):
                if side in pair:
                    yield pair, side, kind, owner


def _slots(state):
    """An explicit schema path allowlist, not a recursive JSON transformation."""
    for event in _planning_events(state):
        event = _dict(event)
        effects = _dict(_dict(event.get('actions')).get('effects'))
        yield from _pairs(effects.get('acknowledge_gates'), 'members')
        impact = _dict(_dict(event.get('source_context')).get('impact'))
        yield from _pairs(impact.get('gates'), 'members')
        yield from _pairs(impact.get('dependency_changes'), 'edges')
        for owner, pair in _dict(impact.get('targets')).items():
            if not isinstance(owner, str):
                continue
            for side in ('before', 'after'):
                context = _dict(_dict(pair).get(side))
                if 'effective_dependencies' in context:
                    yield context, 'effective_dependencies', 'edges', owner


def _valid_items(items, kind, *, stored):
    if not isinstance(items, list):
        return False
    if kind == 'members':
        return all(isinstance(item, str) for item in items)
    if kind != 'edges':
        return False
    return all(
        isinstance(item, dict) and set(item) == _EDGE_FIELDS and
        isinstance(item['prerequisite'], str) and
        all(isinstance(item[key], str) or stored and item[key] is None
            for key in ('task', 'member')) and
        isinstance(item['kinds'], list) and
        all(isinstance(value, str) for value in item['kinds'])
        for item in items)


def _text(value):
    return json.dumps(value, indent=2, ensure_ascii=False) + '\n'


def _key(value):
    # Preserve dictionary key order too: factoring must not silently rewrite
    # differently ordered historical rows, even where dict equality ignores it.
    return json.dumps(value, ensure_ascii=False, separators=(',', ':'))


def _normalized(items, kind, owner):
    value = deepcopy(items)
    if kind == 'edges':
        for edge in value:
            for key in ('task', 'member'):
                if edge[key] == owner:
                    edge[key] = None
    return value


def _materialized(items, kind, owner):
    value = deepcopy(items)
    if kind == 'edges':
        for edge in value:
            for key in ('task', 'member'):
                if edge[key] is None:
                    edge[key] = owner
    return value


def _sequence_table(table):
    require(isinstance(table, dict) and set(table) == {'schema', 'sequences'} and
            type(table['schema']) is int and table['schema'] == 1 and
            isinstance(table['sequences'], list), 'invalid planning evidence storage table')
    result = []
    for index, entry in enumerate(table['sequences']):
        require(isinstance(entry, dict) and
                set(entry) in ({'kind', 'items'}, {'kind', 'base', 'prefix', 'suffix', 'items'}),
                'invalid planning evidence sequence fields')
        kind, items = entry['kind'], entry['items']
        require(isinstance(kind, str) and kind in ('members', 'edges') and
                _valid_items(items, kind, stored=True), 'invalid planning evidence sequence items')
        if 'base' in entry:
            base, prefix, suffix = (entry[key] for key in ('base', 'prefix', 'suffix'))
            require(type(base) is int and 0 <= base < index,
                    'planning evidence base must reference an earlier sequence')
            base_kind, previous = result[base]
            require(base_kind == kind and type(prefix) is int and type(suffix) is int and
                    prefix >= 0 and suffix >= 0 and prefix + suffix <= len(previous),
                    'invalid planning evidence delta kind or counts')
            # No recursion or externally imposed content cap. Each retained row
            # is expanded once here; consumers get independent mutable copies.
            items = previous[:prefix] + items + (previous[len(previous) - suffix:] if suffix else [])
        result.append((kind, items))
    return result


def expand_state(value):
    """Expand storage references; leave ordinary semantic state untouched.

    This validates the storage envelope, not task-state semantics. Existing state
    validators still reject malformed legacy events after expansion. Legacy input
    keeps its ownership contract; encoded references become independent lists.
    """
    if not isinstance(value, dict) or _TABLE not in value:
        return value
    result = deepcopy(value)
    sequences = _sequence_table(result.pop(_TABLE))
    for container, key, kind, owner in _slots(result):
        reference = container[key]
        if isinstance(reference, list):
            continue
        require(isinstance(reference, dict) and set(reference) == {_REF} and
                type(reference[_REF]) is int and 0 <= reference[_REF] < len(sequences),
                'invalid planning evidence sequence reference')
        stored_kind, items = sequences[reference[_REF]]
        require(stored_kind == kind, 'planning evidence reference has the wrong sequence kind')
        container[key] = _materialized(items, kind, owner)
    return result


def decode_state(raw, name):
    """Strict JSON input followed by the explicit task-state storage boundary."""
    return expand_state(decode_json(raw, name))


def encode_state(value):
    """Return compact JSON data only when it is smaller than expanded storage."""
    expanded = expand_state(value)
    if not isinstance(expanded, dict):
        return expanded
    result = deepcopy(expanded)
    sequences = []
    values = []
    identities = {}
    latest = {}
    for container, key, kind, owner in _slots(result):
        original = container[key]
        if not _valid_items(original, kind, stored=False):
            # In particular, absent/null task/member fields are NOT interpreted
            # as owner shorthand in legacy rows and made valid by this codec.
            continue
        items = _normalized(original, kind, owner)
        fingerprint = _key(items)
        if len(fingerprint) < 80:
            # An encoding choice only: short evidence remains ordinary JSON.
            continue
        identity = (kind, fingerprint)
        index = identities.get(identity)
        if index is None:
            entry = dict(kind=kind, items=items)
            if kind in latest:
                base = latest[kind]
                previous = values[base]
                prefix = 0
                # JSON spelling preserves row key order as well as list order.
                while prefix < min(len(previous), len(items)) and _key(previous[prefix]) == _key(items[prefix]):
                    prefix += 1
                suffix = 0
                while suffix < min(len(previous), len(items)) - prefix and _key(previous[-suffix - 1]) == _key(items[-suffix - 1]):
                    suffix += 1
                stop = len(items) - suffix if suffix else len(items)
                delta = dict(kind=kind, base=base, prefix=prefix, suffix=suffix, items=items[prefix:stop])
                if len(_text(delta)) < len(_text(entry)):
                    entry = delta
            index = len(sequences)
            sequences.append(entry)
            values.append(items)
            identities[identity] = index
            latest[kind] = index
        container[key] = {_REF: index}
    if not sequences:
        return expanded
    result[_TABLE] = dict(schema=1, sequences=sequences)
    return result if len(_text(result)) < len(_text(expanded)) else expanded


def dumps_state(value):
    """Write the canonical physical task-state representation, with a newline."""
    return _text(encode_state(value))

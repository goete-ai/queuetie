"""Lossless storage for repeated historical planning and reorganization evidence.

The semantic state schema and public records remain expanded. Only the named
evidence lists below may reference this file's self-contained sequence table;
arbitrary task/plugin data is never interpreted as a reference. Ordered deltas
refer backwards, so decoding needs neither Git nor the current catalogue.

Table schema 1 covers planning evidence. Schema 2 adds the milestone
reorganization evidence retained by sequence transfers: closures, ownership,
ordering and milestone items as `members`, and obligation decisions as
`obligations` items that share their decision through the table's `values`.
It also adds splice deltas. Planning-only states keep their schema-1 encoding.

Schema 3 (43.07) also stores retained per-task context without repeating
defaults, and unchanged before/after pairs once. A cycle-context or
postcondition map becomes {"$defaulted": kind, "items": [...]}, whose items are a
task ID (that kind's default record, in its exact spelling) or [task, record],
in the original order. A map of before/after pairs (gate prerequisites,
sequence order, holds) becomes {"$unchanged": value, "items": [...]}, whose
items are an owner (an unchanged pair of that common value) or [owner, entry],
an entry being a pair or {"$same": value} for another unchanged one. An
unchanged acceptance closure becomes {"$same": {"members", "gates"}}, and an
unchanged milestone declaration's after side {"$same": "before"}. Decoding restores the identical
records before anything reads them.
"""
from __future__ import annotations

from copy import deepcopy
from difflib import SequenceMatcher
import json
import re

from .errors import require
from .storage import decode_json


_TABLE = 'planning_evidence'
_REF = '$planning_sequence'
_EDGE_FIELDS = {'task', 'prerequisite', 'member', 'kinds'}
_KINDS = {1: ('members', 'edges'), 2: ('members', 'edges', 'obligations'), 3: ('members', 'edges', 'obligations')}
_DEFAULTED = '$defaulted'
_SAME = '$same'
_UNCHANGED = '$unchanged'
_PAIR_FIELDS = ('gate_prerequisites', 'sequence_order', 'holds')
# Per-task records of a task with no history, in the spelling writers produce.
_DEFAULTS = {
    'cycle': dict(completion_count=0, cycles=[], lifecycle_count=0, complete=False),
    'post': dict(complete=False, selection=None, deferral=None, membership=None, selection_count=0,
                 deferral_count=0, lifecycle_count=0, completion_cycles=[]),
}
_DECISIONS = {'withdrawal': 'w', 'destination': 'd'}
_IDENT = re.compile(r'\S+')
_OBLIGATION = re.compile(r'(\S+) (\S+) ([wd])(0|[1-9][0-9]*)')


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


def _pairs(rows, kind, sides=('before', 'after'), prefix=''):
    for owner, pair in _dict(rows).items():
        if isinstance(owner, str) and isinstance(pair, dict):
            for side in sides:
                if side in pair:
                    yield pair, side, kind, prefix + owner


def _planning_slots(state):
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


def _transfer_events(state):
    transfers = state.get('sequence_transfers')
    if isinstance(transfers, list):
        yield from transfers
    yield _dict(state.get('pending_transfer')).get('event')


def _delivery_slots(state):
    """Milestone reorganization evidence retained by (pending) sequence transfers.

    Owners name the gate, task, sequence or milestone, so a list can be stored
    as a delta against the same owner's list in an earlier reorganization.
    """
    for event in _transfer_events(state):
        event = _dict(event)
        request = _dict(_dict(event.get('request')).get('delivery'))
        if 'obligations' in request:
            yield request, 'obligations', 'obligations', 'obligations'
        record = _dict(_dict(event.get('composition')).get('delivery'))
        if 'obligations' in record:
            yield record, 'obligations', 'obligations', 'obligations'
        closures = record.get('acceptance_closure')
        yield from _pairs(closures, 'members', ('before', 'after'), 'closure:')
        yield from _pairs(closures, 'members', ('gates_before', 'gates_after'), 'closure-gates:')
        yield from _pairs(record.get('ownership'), 'members', prefix='ownership:')
        yield from _pairs(record.get('sequence_order'), 'members', prefix='sequence:')
        for side in ('before', 'after'):
            yield from _pairs(_dict(record.get('milestones')).get(side), 'members', ('items',), 'milestone:')


def _valid_items(items, kind, *, stored, values=()):
    if not isinstance(items, list):
        return False
    if kind == 'members':
        return all(isinstance(item, str) for item in items)
    if kind == 'obligations':
        if stored:
            return all(isinstance(item, str) and (match := _OBLIGATION.fullmatch(item)) is not None and
                       int(match[4]) < len(values) for item in items)
        return all(isinstance(item, dict) and len(item) == 3 and list(item)[:2] == ['gate', 'prerequisite'] and
                   list(item)[2] in _DECISIONS and
                   all(isinstance(item[key], str) and _IDENT.fullmatch(item[key]) for key in ('gate', 'prerequisite'))
                   for item in items)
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
    # The size measure behind encoding choices; the written layout is layout().
    return json.dumps(value, indent=2, ensure_ascii=False) + '\n'


def _compact(value):
    return json.dumps(value, ensure_ascii=False)


def _layout(value, indent):
    pad = '  ' * indent
    if isinstance(value, dict):
        if not value:
            return '{}'
        rows = (f'{pad}  {_compact(key)}: {_layout(item, indent + 1)}' for key, item in value.items())
        return '{\n' + ',\n'.join(rows) + '\n' + pad + '}'
    if isinstance(value, list):
        if not any(isinstance(item, (dict, list)) for item in value):
            return _compact(value)
        return '[\n' + ',\n'.join(f'{pad}  {_compact(item)}' for item in value) + '\n' + pad + ']'
    return _compact(value)


def layout(value):
    """The canonical written text of task state, with a final newline (43.06).

    Mappings are indented as before. A list of scalars is written on one line,
    and a list of records (mappings or lists), such as history events, has one
    compact record per line, so an appended record is a one-line change. The
    text is one JSON document whose decoded value is independent of layout.
    """
    return _layout(value, 0) + '\n'


def _key(value):
    # Preserve dictionary key order too: factoring must not silently rewrite
    # differently ordered historical rows, even where dict equality ignores it.
    return json.dumps(value, ensure_ascii=False, separators=(',', ':'))


def _normalized(items, kind, owner, values):
    if kind == 'obligations':
        # One line per obligation; its decision object is stored once in `values`.
        rows = []
        for row in items:
            field = list(row)[2]
            rows.append(f"{row['gate']} {row['prerequisite']} {_DECISIONS[field]}{values.index(row[field])}")
        return rows
    if kind == 'members':
        return list(items)
    value = deepcopy(items)
    if kind == 'edges':
        for edge in value:
            for key in ('task', 'member'):
                if edge[key] == owner:
                    edge[key] = None
    return value


def _materialized(items, kind, owner, values):
    # Every reference gets its own lists and rows; strings are immutable.
    if kind == 'members':
        return list(items)
    if kind == 'obligations':
        fields = {letter: field for field, letter in _DECISIONS.items()}
        rows = []
        for item in items:
            gate, prerequisite, letter, index = _OBLIGATION.fullmatch(item).groups()
            rows.append({'gate': gate, 'prerequisite': prerequisite, fields[letter]: deepcopy(values[int(index)])})
        return rows
    value = [{**edge, 'kinds': list(edge['kinds'])} for edge in items]  # kind 'edges'
    for edge in value:
        for key in ('task', 'member'):
            if edge[key] is None:
                edge[key] = owner
    return value


class _Values:
    """Distinct decision values in first-use order, compared by exact JSON spelling."""

    def __init__(self):
        self.items, self._indexes = [], {}

    def index(self, value):
        key = _key(value)
        if key not in self._indexes:
            self._indexes[key] = len(self.items)
            self.items.append(deepcopy(value))
        return self._indexes[key]


def _sequence_table(table):
    version = _dict(table).get('schema')
    require(not (type(version) is int and version > max(_KINDS)),
            f'unsupported task-state storage schema {version}; this queuetie reads schemas 1-{max(_KINDS)}, so upgrade queuetie',
            code='invalid_data', details={'reason': 'unsupported_storage_schema', 'schema': version})
    fields = {'schema', 'sequences'} | ({'values'} if _dict(table).get('schema') in (2, 3) else set())
    require(isinstance(table, dict) and set(table) == fields and
            type(table['schema']) is int and table['schema'] in _KINDS and
            isinstance(table['sequences'], list) and isinstance(table.get('values', []), list),
            'invalid planning evidence storage table')
    schema, values = table['schema'], table.get('values', [])
    kinds = _KINDS[schema]
    shapes = [{'kind', 'items'}, {'kind', 'base', 'prefix', 'suffix', 'items'}] + ([{'kind', 'base', 'splices'}] if schema >= 2 else [])
    result = []
    for index, entry in enumerate(table['sequences']):
        require(isinstance(entry, dict) and set(entry) in shapes, 'invalid planning evidence sequence fields')
        kind = entry['kind']
        require(isinstance(kind, str) and kind in kinds, 'invalid planning evidence sequence items')
        if 'splices' in entry:
            items = _spliced(result, index, entry, values)
        else:
            items = entry['items']
            require(_valid_items(items, kind, stored=True, values=values), 'invalid planning evidence sequence items')
        if 'prefix' in entry:
            previous = _base(result, index, entry)
            prefix, suffix = entry['prefix'], entry['suffix']
            require(type(prefix) is int and type(suffix) is int and
                    prefix >= 0 and suffix >= 0 and prefix + suffix <= len(previous),
                    'invalid planning evidence delta kind or counts')
            # No recursion or externally imposed content cap. Each retained row
            # is expanded once here; consumers get independent mutable copies.
            items = previous[:prefix] + items + (previous[len(previous) - suffix:] if suffix else [])
        result.append((kind, items))
    return schema, values, result


def _base(result, index, entry):
    base = entry['base']
    require(type(base) is int and 0 <= base < index, 'planning evidence base must reference an earlier sequence')
    base_kind, previous = result[base]
    require(base_kind == entry['kind'], 'invalid planning evidence delta kind or counts')
    return previous


def _spliced(result, index, entry, values):
    """Replace ascending, non-overlapping [start, stop) ranges of the base."""
    previous, splices = _base(result, index, entry), entry['splices']
    require(isinstance(splices, list) and splices, 'invalid planning evidence splices')
    items, position = [], 0
    for splice in splices:
        require(isinstance(splice, list) and len(splice) == 3 and type(splice[0]) is int and type(splice[1]) is int and
                position <= splice[0] <= splice[1] <= len(previous) and
                _valid_items(splice[2], entry['kind'], stored=True, values=values), 'invalid planning evidence splices')
        items += previous[position:splice[0]] + splice[2]
        position = splice[1]
    return items + previous[position:]


def expand_state(value):
    """Expand storage references; leave ordinary semantic state untouched.

    This validates the storage envelope, not task-state semantics. Existing state
    validators still reject malformed legacy events after expansion. Legacy input
    keeps its ownership contract; encoded references become independent lists.
    """
    if not isinstance(value, dict) or _TABLE not in value:
        return value
    return _expand(deepcopy(value))


def _expand(result):
    """Expand `result` in place; callers pass a value no one else holds."""
    schema, values, sequences = _sequence_table(result.pop(_TABLE))
    if schema == 3:
        _unfactor(result)  # restores the structure the reference slots below are found in
    slots = [(1, slot) for slot in _planning_slots(result)]
    if schema >= 2:
        slots += [(2, slot) for slot in _delivery_slots(result)]
    for family, (container, key, kind, owner) in slots:
        reference = container[key]
        if isinstance(reference, list) or family == 2 and reference is None:
            continue
        require(isinstance(reference, dict) and set(reference) == {_REF} and
                type(reference[_REF]) is int and 0 <= reference[_REF] < len(sequences),
                'invalid planning evidence sequence reference')
        stored_kind, items = sequences[reference[_REF]]
        require(stored_kind == kind, 'planning evidence reference has the wrong sequence kind')
        container[key] = _materialized(items, kind, owner, values)
    return result


def decode_state(raw, name):
    """Strict JSON input followed by the explicit task-state storage boundary."""
    value = decode_json(raw, name)
    # The freshly parsed value is private, so it is expanded without a copy.
    return _expand(value) if isinstance(value, dict) and _TABLE in value else value


def encode_state(value):
    """Return compact JSON data only when it is smaller than expanded storage."""
    expanded = expand_state(value)
    if not isinstance(expanded, dict):
        return expanded
    result = deepcopy(expanded)
    sequences = []
    stored = []
    identities = {}
    latest = {}
    values = _Values()
    schema = 1
    slots = [*((1, slot) for slot in _planning_slots(result)), *((2, slot) for slot in _delivery_slots(result))]
    for family, (container, key, kind, owner) in slots:
        original = container[key]
        if not _valid_items(original, kind, stored=False):
            # In particular, absent/null task/member fields are NOT interpreted
            # as owner shorthand in legacy rows and made valid by this codec.
            continue
        if len(_key(original if kind == 'obligations' else _normalized(original, kind, owner, values))) < 80:
            # An encoding choice only: short evidence remains ordinary JSON.
            continue
        items = _normalized(original, kind, owner, values)
        identity = (kind, _key(items))
        index = identities.get(identity)
        if index is None:
            entry = dict(kind=kind, items=items)
            # Planning evidence deltas against the latest list of its kind, as
            # schema 1 always has; reorganization evidence also against the
            # latest list of the same owner (a gate or milestone in an earlier
            # reorganization, or the before side of the same pair).
            bases = {latest.get(kind)} | ({latest.get((kind, owner))} if family == 2 else set())
            deltas = [_delta(kind, base, stored[base], items) for base in sorted(bases - {None})]
            if (kind, owner) in latest and family == 2:
                deltas.append(_splices(kind, latest[(kind, owner)], stored[latest[(kind, owner)]], items))
            for delta in deltas:
                if len(_text(delta)) < len(_text(entry)):
                    entry = delta
            index = len(sequences)
            sequences.append(entry)
            stored.append(items)
            identities[identity] = index
            latest[kind] = index
        if family == 2:
            latest[(kind, owner)] = index
            # Readers of schema 1 never expand reorganization fields.
            schema = 2
        container[key] = {_REF: index}
    if _factor(result):
        schema = 3
    elif not sequences:
        return expanded
    result[_TABLE] = (dict(schema=1, sequences=sequences) if schema == 1 else
                      dict(schema=schema, values=values.items, sequences=sequences))
    return result if len(_text(result)) < len(_text(expanded)) else expanded


def _context_slots(state):
    """Per-task cycle context and postcondition maps: (container, key, kind)."""
    for event in _planning_events(state):
        event = _dict(event)
        if 'cycle_context' in event:
            yield event, 'cycle_context', 'cycle'
        source = _dict(event.get('source_context'))
        if 'postconditions' in source:
            yield source, 'postconditions', 'post'
    for event in _transfer_events(state):
        composition = _dict(_dict(event).get('composition'))
        if 'cycle_context' in composition:
            yield composition, 'cycle_context', 'cycle'
        if 'postconditions' in composition:
            yield composition, 'postconditions', 'post'


def _delivery_records(state):
    for event in _transfer_events(state):
        yield _dict(_dict(_dict(event).get('composition')).get('delivery'))


def _unchanged_pair(value):
    return isinstance(value, dict) and list(value) == ['before', 'after'] and _key(value['before']) == _key(value['after'])


def _pair_slots(state):
    """Closures and milestone declarations of retained delivery records: (container, key, kind, before-map)."""
    for record in _delivery_records(state):
        rows = _dict(record.get('acceptance_closure'))
        for owner in rows:
            yield rows, owner, 'closure', None
        milestones = _dict(record.get('milestones'))
        before, after = _dict(milestones.get('before')), _dict(milestones.get('after'))
        for name in after:
            yield after, name, 'milestone', before


def _factor(result):
    """Schema 3: drop repeated defaults and unchanged pair sides in place; True if any."""
    factored = False
    defaults = {kind: _key(value) for kind, value in _DEFAULTS.items()}
    for container, key, kind in _context_slots(result):
        rows = container[key]
        if not isinstance(rows, dict) or not any(_key(row) == defaults[kind] for row in rows.values()):
            continue
        container[key] = {_DEFAULTED: kind, 'items': [ident if _key(row) == defaults[kind] else [ident, row]
                                                      for ident, row in rows.items()]}
        factored = True
    for record in _delivery_records(result):
        for field in _PAIR_FIELDS:
            rows = record.get(field)
            if not isinstance(rows, dict) or not rows:
                continue
            spellings = [_key(value['before']) for value in rows.values() if _unchanged_pair(value)]
            if not spellings:
                continue
            common = max(set(spellings), key=lambda spelling: (spellings.count(spelling), spelling))
            value = next(v['before'] for v in rows.values() if _unchanged_pair(v) and _key(v['before']) == common)
            items = []
            for owner, row in rows.items():
                if _unchanged_pair(row):
                    items.append(owner if _key(row['before']) == common else [owner, {_SAME: row['before']}])
                else:
                    items.append([owner, row])
            record[field] = {_UNCHANGED: value, 'items': items}
            factored = True
    for container, key, kind, before in _pair_slots(result):
        value = container[key]
        if kind == 'milestone':
            if key in before and _key(value) == _key(before[key]):
                container[key] = {_SAME: 'before'}
                factored = True
        elif kind == 'closure' and isinstance(value, dict) and \
                list(value) == ['before', 'after', 'gates_before', 'gates_after'] and \
                _key(value['before']) == _key(value['after']) and _key(value['gates_before']) == _key(value['gates_after']):
            container[key] = {_SAME: {'members': value['before'], 'gates': value['gates_before']}}
            factored = True
    return factored


def _unfactor(result):
    """Restore schema-3 factored records exactly; malformed forms are refused."""
    for container, key, kind in _context_slots(result):
        rows = container[key]
        if not (isinstance(rows, dict) and _DEFAULTED in rows):
            continue
        require(set(rows) == {_DEFAULTED, 'items'} and rows[_DEFAULTED] == kind and isinstance(rows['items'], list),
                'invalid defaulted task context')
        restored = {}
        for item in rows['items']:
            if isinstance(item, str):
                ident, row = item, deepcopy(_DEFAULTS[kind])
            else:
                require(isinstance(item, list) and len(item) == 2 and isinstance(item[0], str), 'invalid defaulted task context')
                ident, row = item
            require(ident not in restored, 'duplicate task in defaulted context')
            restored[ident] = row
        container[key] = restored
    for record in _delivery_records(result):
        for field in _PAIR_FIELDS:
            rows = record.get(field)
            if not (isinstance(rows, dict) and _UNCHANGED in rows):
                continue
            require(set(rows) == {_UNCHANGED, 'items'} and isinstance(rows['items'], list), 'invalid unchanged delivery entries')
            restored = {}
            for item in rows['items']:
                if isinstance(item, str):
                    owner, row = item, {'before': deepcopy(rows[_UNCHANGED]), 'after': deepcopy(rows[_UNCHANGED])}
                else:
                    require(isinstance(item, list) and len(item) == 2 and isinstance(item[0], str) and
                            isinstance(item[1], dict), 'invalid unchanged delivery entries')
                    owner, row = item
                    if _SAME in row:
                        require(set(row) == {_SAME}, 'invalid unchanged delivery entry')
                        row = {'before': row[_SAME], 'after': deepcopy(row[_SAME])}
                require(owner not in restored, 'duplicate owner in unchanged delivery entries')
                restored[owner] = row
            record[field] = restored
    for container, key, kind, before in _pair_slots(result):
        value = container[key]
        if not (isinstance(value, dict) and _SAME in value):
            continue
        require(set(value) == {_SAME}, 'invalid unchanged delivery entry')
        same = value[_SAME]
        if kind == 'milestone':
            require(same == 'before' and key in before, 'invalid unchanged milestone declaration')
            container[key] = deepcopy(before[key])
        else:
            require(isinstance(same, dict) and set(same) == {'members', 'gates'}, 'invalid unchanged acceptance closure')
            container[key] = {'before': same['members'], 'after': deepcopy(same['members']),
                              'gates_before': same['gates'], 'gates_after': deepcopy(same['gates'])}


def _delta(kind, base, previous, items):
    prefix = 0
    # JSON spelling preserves row key order as well as list order.
    while prefix < min(len(previous), len(items)) and _key(previous[prefix]) == _key(items[prefix]):
        prefix += 1
    suffix = 0
    while suffix < min(len(previous), len(items)) - prefix and _key(previous[-suffix - 1]) == _key(items[-suffix - 1]):
        suffix += 1
    stop = len(items) - suffix if suffix else len(items)
    return dict(kind=kind, base=base, prefix=prefix, suffix=suffix, items=items[prefix:stop])


def _splices(kind, base, previous, items):
    # Member and obligation items are strings; edge rows compare by exact spelling.
    spelling = (lambda item: item) if kind != 'edges' else _key
    matcher = SequenceMatcher(None, [spelling(item) for item in previous], [spelling(item) for item in items],
                              autojunk=False)
    splices = [[i1, i2, items[j1:j2]] for tag, i1, i2, j1, j2 in matcher.get_opcodes() if tag != 'equal']
    return dict(kind=kind, base=base, splices=splices)


def dumps_state(value):
    """Write the canonical physical task-state representation, with a newline."""
    return layout(encode_state(value))


class ProposedState:
    """A final task state that its publication encodes once (46.05).

    A publication output may carry this instead of text. Scope history records
    into `state` before anything is encoded, and the publication then calls
    `encode()` once for the bytes to write: by default the canonical encoding.
    The state is the caller's; it is not changed in place.
    """
    __slots__ = ('state', 'encode')

    def __init__(self, state, encode=None):
        self.state = state
        self.encode = encode or (lambda: dumps_state(state))

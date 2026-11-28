"""Bounded, exact-data admission for version-1 heterogeneous proposals."""
from __future__ import annotations

import json
import math
import re

from .errors import TaskError
from .labels import LABEL_DELTAS, normalize_label_changes

MAX_BYTES = 1_048_576
MAX_DEPTH = 32
MAX_OPERATIONS = 1000
MAX_REFERENCES = 10_000
FIELDS = frozenset({'title', 'description', 'priority', 'requires', 'after', 'unit',
                    'parent', 'labels', 'aliases', 'model_override', 'test_guidance'})
# A release declaration's fields, as for native `change_release` (48.04).
RELEASE_FIELDS = frozenset({'title', 'description', 'commitments', 'gate', 'convert_gate', 'requires', 'after',
                            'start_requires', 'start_after', 'version'})
# Create-only planning fields, as for native `add` (46.02).
CREATION_FIELDS = frozenset({'disposition', 'reason', 'resolution', 'resolution_target',
                             'evidence_notes', 'evidence_message'})


def need(condition, reason='invalid_request', **details):
    if not condition:
        code = 'unknown_identity' if reason in ('unknown_identity', 'unresolved_reference') else 'invalid_arguments'
        raise TaskError('bulk proposal: ' + reason.replace('_', ' '), code=code,
                        details=dict(reason=reason, publication='not-started', **details))


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)


def admit(value):
    """Stream a canonical UTF-8 budget before detaching; never call user hooks."""
    active, output = set(), bytearray()

    def emit(text):
        need(len(text) <= MAX_BYTES - len(output), 'limit_exceeded', limit='bytes')
        raw = text.encode('utf-8')
        need(len(raw) <= MAX_BYTES - len(output), 'limit_exceeded', limit='bytes')
        output.extend(raw)

    def string(text):
        need(not any(0xD800 <= ord(c) <= 0xDFFF for c in text))
        need(len(text) <= MAX_BYTES - len(output), 'limit_exceeded', limit='bytes')
        emit(json.dumps(text, ensure_ascii=False))

    def visit(node, depth):
        need(depth <= MAX_DEPTH, 'limit_exceeded', limit='depth')
        kind = type(node)
        need(kind in (dict, list, str, int, float, bool, type(None)))
        if kind in (dict, list):
            need(id(node) not in active)
            need(len(node) <= MAX_BYTES - len(output), 'limit_exceeded', limit='bytes')
            active.add(id(node))
            if kind is dict:
                need(all(type(k) is str for k in node))
                need(sum(len(k) + 4 for k in node) <= MAX_BYTES - len(output), 'limit_exceeded', limit='bytes')
                emit('{')
                for index, key in enumerate(sorted(node)):
                    if index: emit(',')
                    need(depth + 1 <= MAX_DEPTH, 'limit_exceeded', limit='depth')
                    string(key)
                    emit(':')
                    visit(node[key], depth + 1)
                emit('}')
            else:
                emit('[')
                for index, item in enumerate(node):
                    if index: emit(',')
                    visit(item, depth + 1)
                emit(']')
            active.remove(id(node))
        elif kind is str:
            string(node)
        else:
            need(kind is not float or math.isfinite(node))
            # Avoid CPython conversion exceptions or unbounded integer work.
            need(kind is not int or -10 ** 640 < node < 10 ** 640)
            emit(json.dumps(node, allow_nan=False))

    visit(value, 0)
    request = json.loads(output)
    need(type(request) is dict and not set(request) - {'schema_version', 'request_id', 'operations', 'model_validation'})
    need(type(request.get('schema_version')) is int and request['schema_version'] == 1)
    key = request.get('request_id')
    need(type(key) is str and len(key) <= 128 and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._:-]*', key))
    rows = request.get('operations')
    need(type(rows) is list and bool(rows))
    need(len(rows) <= MAX_OPERATIONS, 'limit_exceeded', limit='operations')
    mutations, delivery, pairs, renamed, structural = len(rows), False, [], False, True
    for index, row in enumerate(rows):
        need(type(row) is dict, operation=index)
        kind = row.get('kind')
        structural = structural and kind in ('rename', 'reorder')
        if kind == 'create':
            need(not set(row) - (FIELDS | CREATION_FIELDS | {'kind', 'ref', 'id', 'in_milestone'}) and 'title' in row,
                 operation=index)
            need(type(row.get('ref')) is str and re.fullmatch(r'[a-z][a-z0-9-]{0,63}', row['ref']), operation=index)
            need(row.get('disposition', 'planned') in ('planned', 'unplanned', 'rejected'), 'invalid_request', operation=index)
            for key in ('reason', 'resolution', 'resolution_target', 'evidence_message'):
                need(row.get(key) is None or type(row[key]) is str, operation=index)
            need(type(row.get('evidence_notes', [])) is list and all(type(v) is str for v in row.get('evidence_notes', [])),
                 operation=index)
            fields = {k: v for k, v in row.items() if k in FIELDS}
        elif kind == 'edit':
            need(set(row) == {'kind', 'target', 'changes'}, operation=index)
            fields = row['changes']
            need(type(fields) is dict and bool(fields), operation=index)
        elif kind == 'sequence':
            need(set(row) == {'kind', 'operation', 'id', 'fields'}, operation=index)
            need(type(row['operation']) is str and row['operation'] in ('add', 'edit', 'remove'), operation=index)
            fields = row['fields']
            need(type(fields) is dict and not set(fields) - {'title', 'description', 'items'}, operation=index)
            need(not fields if row['operation'] == 'remove' else bool(fields), operation=index)
            need(row['operation'] != 'add' or {'title', 'items'} <= fields.keys(), operation=index)
            continue
        elif kind == 'release':
            # 48.04: one release declaration, with change_release's fields.
            need(set(row) == {'kind', 'operation', 'id', 'fields'}, operation=index)
            need(type(row['operation']) is str and row['operation'] in ('add', 'edit'), operation=index)
            need(type(row['id']) is str, operation=index)
            fields = row['fields']
            need(type(fields) is dict and bool(fields) and not set(fields) - RELEASE_FIELDS, 'unsupported_field', operation=index)
            need(row['operation'] != 'add' or {'title', 'gate'} <= fields.keys(), operation=index)
            need(type(fields.get('convert_gate', False)) is bool, operation=index)
            for key in ('title', 'description', 'gate', 'version'):
                need(type(fields.get(key, '')) is str, operation=index)
            for key in ('commitments', 'requires', 'after', 'start_requires', 'start_after'):
                need(type(fields.get(key, [])) is list, operation=index)
            continue
        elif kind == 'rename':
            # 47.09: one rename, staged before every other operation, so later
            # operations address the new names. Its pairs count as mutations.
            need(index == 0, 'unsupported_combination', operation=index,
                 detail='a rename must be the first and only rename operation of a request')
            need(set(row) == {'kind', 'renames'} and type(row['renames']) is list and bool(row['renames']), operation=index)
            renamed = True
            mutations += len(row['renames']) - 1
            continue
        elif kind == 'reorder':
            # 47.06: declaration reorders lead the request (after any rename), so
            # later operations stage against the reordered generation.
            need(structural, 'unsupported_combination', operation=index,
                 detail='reorder operations come first, after a rename if any')
            need(not set(row) - {'kind', 'container', 'name', 'before', 'after', 'first', 'last', 'order', 'chain'} and
                 type(row.get('container')) is str, operation=index)
            renamed = True  # shares the rename's staging and its limits
            continue
        elif kind == 'delivery':
            need(not delivery, 'unsupported_combination', operation=index)
            delivery = True
            need(set(row) == {'kind', 'request'} and type(row['request']) is dict, operation=index)
            raw = row['request']
            need(not set(raw) - {'targets','source','destination','position','reason','actions','planning','delivery'}, operation=index)
            need({'targets','source','destination','position','delivery'} <= raw.keys(), operation=index)
            body = raw['delivery']
            need(type(body) is dict, operation=index)
            for key in ('milestones', 'gates'):
                need(type(body.get(key, {})) is dict, operation=index)
                mutations += len(body.get(key, {}))
            planning = raw.get('planning')
            if planning is not None:
                # 48.03: a companion commits (planned) or withdraws (unplanned,
                # rejected), as for `move --request-file` since 01.19.
                need(type(planning) is dict and type(planning.get('disposition')) is str and
                     planning['disposition'] in ('planned', 'unplanned', 'rejected'), 'unsupported_combination', operation=index)
                need(set(planning) == {'targets','disposition','reason'} and type(planning['targets']) is list, operation=index)
                mutations += len(planning['targets'])
            continue
        else:
            need(False, 'unsupported_operation', operation=index)
        need(not set(fields) - (FIELDS | LABEL_DELTAS if kind == 'edit' else FIELDS), 'unsupported_field', operation=index)
        if kind == 'edit' and LABEL_DELTAS & fields.keys():
            try:
                normalize_label_changes(fields)
            except TaskError as error:
                error.details.setdefault('operation', index)
                raise
        if 'priority' in fields:
            need(type(fields['priority']) is int and fields['priority'] >= 0, operation=index)
        if fields.get('model_override') is not None:
            pairs.append(fields['model_override'])
    need(not (renamed and delivery), 'unsupported_combination',
         detail='a delivery reorganization cannot share a request with a rename or reorder; publish that first')
    need(mutations <= MAX_OPERATIONS, 'limit_exceeded', limit='mutations')
    need('model_validation' not in request or pairs and type(request['model_validation']) is str and
         request['model_validation'] in ('auto','required','skip'), 'invalid_policy')
    return request

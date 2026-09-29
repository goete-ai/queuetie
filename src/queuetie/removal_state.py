"""Removal receipts bind retained history, not only the retiring task blocks.

Legacy three-field receipts remain readable with their original guarantees.
New receipts also seal the accepted post-removal state and unchanged managed
inputs. No duplicate definition or second planning-disposition authority is
stored. Digests detect changed generations; they are not authenticity signatures.
"""
from __future__ import annotations

from copy import deepcopy
import json
import re

from .completion_state import digest
from .errors import require

LEGACY_FIELDS = frozenset({'tasks', 'before_sha256', 'after_sha256'})
SEALED_FIELDS = LEGACY_FIELDS | {'schema', 'files', 'unchanged', 'state_sha256', 'intent_sha256'}


def _hash(value):
    return digest(json.dumps(value, sort_keys=True, ensure_ascii=False,
                             separators=(',', ':')).encode('utf-8'))


def state_digest(state):
    """Bind all retained state, excluding the receipt that contains the digest."""
    value = deepcopy(state)
    value['pending_removal'] = None
    return _hash(value)


def intent_digest(receipt):
    return _hash({key: value for key, value in receipt.items() if key != 'intent_sha256'})


def unchanged_inputs(config, files):
    """Use configured inputs only; never open a path supplied by a receipt."""
    return {path.relative_to(config.root).as_posix(): digest(files[path])
            for path in config.managed_paths() if path not in (config.tasks, config.state)}


def seal(state, config, files, *, tasks, before, after):
    receipt = dict(schema=2, tasks=list(tasks), before_sha256=before, after_sha256=after,
                   files=dict(config.names), unchanged=unchanged_inputs(config, files),
                   state_sha256=state_digest(state))
    receipt['intent_sha256'] = intent_digest(receipt)
    return receipt


def validate_receipt(receipt, removed):
    require(isinstance(receipt, dict) and set(receipt) in (LEGACY_FIELDS, SEALED_FIELDS),
            'invalid pending removal receipt')
    ids = receipt['tasks']
    require(isinstance(ids, list) and bool(ids) and
            all(isinstance(i, str) and i in removed for i in ids) and len(set(ids)) == len(ids),
            'invalid pending removal tasks')
    for field in ('before_sha256', 'after_sha256'):
        require(_digest_string(receipt[field]), 'invalid pending removal catalogue hash')
    if set(receipt) == LEGACY_FIELDS:
        return
    require(type(receipt['schema']) is int and receipt['schema'] == 2,
            'unsupported pending removal receipt schema')
    names = receipt['files']
    require(isinstance(names, dict) and set(names) == {'tasks', 'todo', 'done', 'state', 'policy'}
            and all(isinstance(value, str) and value and '\0' not in value for value in names.values()),
            'invalid pending removal path bindings')
    inputs = receipt['unchanged']
    require(isinstance(inputs, dict) and bool(inputs) and
            all(isinstance(name, str) and name and '\0' not in name and
                (value is None or _digest_string(value)) for name, value in inputs.items()),
            'invalid pending removal input identities')
    require(_digest_string(receipt['state_sha256']), 'invalid pending removal state identity')
    require(_digest_string(receipt['intent_sha256']) and receipt['intent_sha256'] == intent_digest(receipt),
            'pending removal intent digest mismatch; restore the accepted receipt', code='conflict')


def _digest_string(value):
    return isinstance(value, str) and re.fullmatch(r'[0-9a-f]{64}', value) is not None


def validate_recovery(state, config, files):
    """Check a sealed generation after exact archived-block reconstruction.

    Old receipts cannot retroactively prove missing input identities. They still
    pass the existing before/after reconstruction and structural state checks.
    """
    receipt = state['pending_removal']
    if set(receipt) == LEGACY_FIELDS:
        return
    require(config.names == receipt['files'],
            'configured paths changed after interrupted removal; restore the accepted bindings', code='conflict')
    actual = unchanged_inputs(config, files)
    require(actual == receipt['unchanged'],
            'managed inputs changed after interrupted removal; restore the accepted generation '
            '(no files overwritten)', code='conflict',
            details={'changed_inputs': sorted(name for name in actual.keys() | receipt['unchanged'].keys()
                                             if actual.get(name) != receipt['unchanged'].get(name)
                                             or (name in actual) != (name in receipt['unchanged']))})
    require(state_digest(state) == receipt['state_sha256'],
            'retained state or decision history changed after interrupted removal; '
            'restore the accepted generation (no files overwritten)', code='conflict')

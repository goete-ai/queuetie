"""Explicit alternate task tokens; never infer identities from titles or prose."""
from __future__ import annotations
import re
from .errors import require

TOKEN = r'[A-Za-z0-9][A-Za-z0-9._-]*'
NUMBERED = r'(?:G)?[0-9]{2}\.[0-9]+(?:\.[0-9]+)*'


def normalize_aliases(values, *, code='invalid_arguments'):
    require(isinstance(values, (list, tuple)), 'aliases must be an ordered list of tokens', code=code)
    require(all(isinstance(v, str) and re.fullmatch(TOKEN, v) and v != 'no_task' and
                not re.fullmatch(NUMBERED, v) and not re.fullmatch(r'G[0-9]{2}', v)
                for v in values),
            'aliases must be nonempty ASCII tokens, not canonical IDs, gate groups, or no_task', code=code)
    require(len(values) == len(set(values)), 'duplicate task alias', code=code)
    return list(values)


def alias_index(tasks):
    result = {}
    for task in tasks:
        for alias in task.metadata.get('aliases', ()):
            require(alias not in result or result[alias] == task.id,
                    f'duplicate alias {alias}: {result.get(alias)} and {task.id}')
            result[alias] = task.id
    return result

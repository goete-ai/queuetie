"""Small, scheduling-independent label sets; no registry or custom-field system."""
from __future__ import annotations
import unicodedata
from .errors import require

LABEL_DELTAS = frozenset({'add_labels', 'remove_labels'})
LABEL_FIELDS = LABEL_DELTAS | {'labels'}


def normalize_label_changes(changes):
    """Normalize one replacement or disjoint additive/removal intent."""
    changes = dict(changes)
    require(not ('labels' in changes and LABEL_DELTAS & changes.keys()),
            'choose label replacement or incremental changes, not both', code='invalid_arguments',
            details={'reason':'conflicting_labels'})
    for name in LABEL_FIELDS & changes.keys():
        changes[name] = normalize_labels(changes[name])
    require(not set(changes.get('add_labels', ())) & set(changes.get('remove_labels', ())),
            'the same normalized label cannot be added and removed', code='invalid_arguments',
            details={'reason':'conflicting_labels'})
    return changes


def label_edit(current, changes):
    """Resolve validated deltas against this target's publication generation.

    Return ordinary field replacements; delta intent is never stored as task
    metadata. The caller retains the original intent for review/retry identity.
    """
    if not LABEL_DELTAS & changes.keys():
        return changes
    labels = sorted((set(current) | set(changes.get('add_labels', ()))) -
                    set(changes.get('remove_labels', ())))
    fields = {k:v for k,v in changes.items() if k not in LABEL_DELTAS}
    # No-op intent must preserve even an explicitly stored empty optional list.
    # Complete replacement retains its existing canonicalization behavior.
    if labels != list(current):
        fields['labels'] = labels
    return fields


def normalize_labels(values, *, code='invalid_arguments') -> list[str]:
    """Return sorted unique NFC/casefolded tokens without mutating the input.

    Unicode letters/numbers may start a token; subsequent combining marks and
    '-', '_' and '.' are also accepted. Spaces and control/markup characters are
    not label syntax. Reads normalize in memory but never rewrite source bytes.
    """
    require(isinstance(values, (list, tuple)), 'labels must be a list of strings', code=code)
    result = set()
    for value in values:
        require(isinstance(value, str), 'labels must be a list of strings', code=code)
        value = unicodedata.normalize('NFC', unicodedata.normalize('NFC', value.strip()).casefold())
        require(bool(value) and unicodedata.category(value[0])[0] in 'LN' and
                all(unicodedata.category(c)[0] in 'LNM' or c in '-_.' for c in value),
                'label must start with a Unicode letter or number and contain only letters, '
                'numbers, combining marks, hyphens, underscores or dots', code=code)
        result.add(value)
    return sorted(result)

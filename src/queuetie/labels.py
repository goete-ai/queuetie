"""Small, scheduling-independent label sets; no registry or custom-field system."""
from __future__ import annotations
import unicodedata
from .errors import require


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

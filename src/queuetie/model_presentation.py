"""Display raw requests safely; never normalize, validate or resolve a provider.

JSON strings make significant whitespace/control characters visible. ASCII
escaping also prevents terminal controls and Unicode direction markers from
changing presentation. Markdown code uses entities for syntax characters rather
than trusting arbitrary specifications inside a backtick fence.
"""
from __future__ import annotations

import json
import unicodedata

COMPACT_SPEC_LIMIT = 80
_MARKDOWN_SYNTAX = frozenset('&<>"\'`\\*_{}[]()#!|~')


def model_text(value: dict | None, *, compact: bool = False) -> str:
    """Return a display-only string; compact output explicitly labels truncation."""
    if value is None:
        return 'none (executor chooses)'
    # Each scalar requires at least one encoded character. A prefix of the
    # display budget is sufficient to decide clipping, without first encoding
    # every byte of a maximum-size raw request for every compact unit summary.
    preview = value['spec'][:COMPACT_SPEC_LIMIT] if compact else value['spec']
    encoded = json.dumps(preview, ensure_ascii=True)
    if compact and len(encoded) > COMPACT_SPEC_LIMIT:
        # Stop at an entire escape/scalar so a clipped \u escape or dangling quote
        # cannot be mistaken for the exact specification. Bound preview work.
        pieces, size = [], 2
        for char in value['spec']:
            token = json.dumps(char, ensure_ascii=True)[1:-1]
            if size + len(token) > COMPACT_SPEC_LIMIT:
                break
            pieces.append(token)
            size += len(token)
        encoded = '"' + ''.join(pieces) + '" ... (truncated)'
    return value['provider'] + ' ' + encoded


def markdown_code(text: str) -> str:
    """Escape Markdown and HTML metacharacters inside an inline code element."""
    return '<code>' + ''.join(f'&#{ord(c)};' if c in _MARKDOWN_SYNTAX else c for c in text) + '</code>'


def model_indicator(value: dict | None, *, markdown: bool = False) -> str:
    """An optional compact suffix; no override leaves existing views unchanged."""
    if value is None:
        return ''
    text = model_text(value, compact=True)
    return ' [model: ' + (markdown_code(text) if markdown else text) + ']'


def model_request_line(value: dict | None) -> str:
    """Full reversible request text for a derived Markdown reading view."""
    if value is None:
        return 'Model request: none (executor chooses).'
    return 'Model request: ' + markdown_code(model_text(value)) + '. Requested settings, not execution evidence.'


def display_definition(text: str) -> str:
    """Escape model metadata in a human dump; keep exact definition text in JSON.

    A hand-authored valid JSON string may contain literal C1/bidi characters.
    The source serializer normally escapes them, but inspection must not depend
    on every input having been authored by queuetie. Fenced examples are prose.
    """
    from .catalogue import META, serialize_metadata, structure_text
    from .storage import decode_json
    for match in reversed(list(META.finditer(structure_text(text)))):
        metadata = decode_json(match[1], 'definition metadata')
        if 'model_override' in metadata:
            text = text[:match.start(1)] + serialize_metadata(metadata) + text[match.end(1):]
    return text


def display_diff(text: str) -> str:
    """Escape terminal controls/formats in a display diff, not its exact JSON data.

    Preserve physical line endings, indentation and ordinary Unicode prose.
    Handwritten JSON may include literal C1, bidi or Unicode separators; those
    must not acquire terminal effects just because they occur in a diff line.
    """
    return ''.join(json.dumps(c, ensure_ascii=True)[1:-1]
                   if c not in '\r\n\t' and unicodedata.category(c) in {'Cc', 'Cf', 'Zl', 'Zp'}
                   else c for c in text)


def unit_model_text(report: dict) -> str:
    """Explain request agreement without implying provider validation/readiness."""
    status = report['status']
    if status == 'uniform':
        return 'uniform; ' + model_text(report['model_override'], compact=True)
    return {
        'delegate': 'delegate; all members leave the choice to the executor',
        'mixed': 'mixed; explicit and absent requests, no aggregate choice',
        'conflict': 'conflict; distinct explicit requests, no aggregate choice',
    }[status]


def unit_model_indicator(report: dict, *, markdown: bool = False) -> str:
    """Keep all-delegating legacy summaries quiet; never hide disagreement."""
    if report['status'] == 'delegate':
        return ''
    text = unit_model_text(report)
    return ' [unit model: ' + (markdown_code(text) if markdown else text) + ']'


def diagnostic_text(text: str) -> str:
    """Escape dynamic error text without allowing new lines or terminal effects.

    Unlike a definition/diff, a diagnostic is one logical line. Ordinary Unicode
    remains readable; C0/C1, bidi/format, separators and surrogates are visible
    reversible escapes. This is presentation, not secret detection/redaction.
    """
    return ''.join(json.dumps(c, ensure_ascii=True)[1:-1]
                   if unicodedata.category(c) in {'Cc', 'Cf', 'Cs', 'Zl', 'Zp'} else c
                   for c in text)

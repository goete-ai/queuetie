"""Literal, nonexecuting reconstruction of Bash Readline's current arguments.

COMP_WORDS splits unquoted '=' and ':' and retains shell quote characters. Use
COMP_LINE through its byte cursor instead, without eval, expansion or a shell
parser invocation. Unsupported shell operators fail closed. This is an advisory
completion transport, not a general Bash interpreter.
"""
from __future__ import annotations


def readline_context(point: str, line: str, wordbreaks: str) -> tuple[str, list[str]]:
    """Return the already-present replacement prefix and dequoted literal words.

    The last word is always the current word, including an empty word after
    whitespace. Prefixes before Readline's replacement boundary (e.g. `file:` or
    `--provider=`) must be removed from suggestions to avoid duplicate insertion.
    Open quotes are normal while typing. No variable/command/glob expansion is
    performed, and quoted whitespace, separators and empty arguments stay exact.
    """
    if '\0' in line or '\0' in wordbreaks:
        raise ValueError('invalid completion framing')
    cursor = int(point)
    raw = line.encode('utf-8')
    if cursor < 0 or cursor > len(raw):
        raise ValueError('invalid completion cursor')
    text = raw[:cursor].decode('utf-8')
    words, current = [], []
    quote = None
    escaped = False
    started = False
    replacement = ''
    for char in text:
        if escaped:
            # In double quotes Bash preserves backslashes before other letters.
            if char != '\n':
                if quote == '"' and char not in '$`"\\':
                    current.append('\\')
                current.append(char)
            escaped = False
            continue
        if quote == "'":
            if char == "'":
                quote = None
            else:
                current.append(char)
            continue
        if char == '\\':
            escaped, started = True, True
            continue
        if quote == '"':
            if char == '"':
                quote = None
            else:
                current.append(char)
            continue
        if char in "'\"":
            # Readline inserts into the open quoted part rather than duplicating
            # an already typed literal prefix preceding that quote.
            replacement = ''.join(current)
            quote, started = char, True
        elif char in ' \t\n':
            if started:
                words.append(''.join(current))
            current, started, replacement = [], False, ''
        elif char in ';|&()<>' or char == '#' and not started:
            raise ValueError('unsupported shell context')
        else:
            current.append(char)
            started = True
            if char in wordbreaks:
                replacement = ''.join(current)
    words.append(''.join(current))
    return replacement, words

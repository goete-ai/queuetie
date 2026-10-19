"""Acquire UTF-8 text before taking a writer lock; revalidate file bindings later."""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import os
import stat
import sys
from .config import Config
from .errors import TaskError, require

CAPTURE_DESCRIPTION_MAX_BYTES = 1024 * 1024
CAPTURE_REASON_MAX_BYTES = 16 * 1024


def bounded_text(value, limit, kind):
    """Check already acquired authoring text using its UTF-8 byte length."""
    require(isinstance(value, str), f'{kind} must be UTF-8 text', code='invalid_arguments')
    try:
        size = len(value.encode('utf-8'))
    except UnicodeError as error:
        raise TaskError(f'{kind} must be UTF-8 text', code='invalid_arguments') from error
    require(size <= limit, f'{kind}: exceeds {limit} decoded UTF-8 bytes',
            code='invalid_arguments', details={'reason': 'input_too_large', 'max_utf8_bytes': limit})
    return value


def _separate(path: Path, config: Config, kind: str) -> None:
    managed = [*config.managed_paths(), config.root / '.task-state.lock']
    require(not any(path == item.resolve() or (path.exists() and item.exists() and path.samefile(item))
                    for item in managed), f'{kind} file must be separate from tracker output files')


def _bounded_read(stream, limit: int, kind: str):
    """One bounded capture through EOF; short reads are not necessarily EOF.

    Binary input consumes at most limit + 1 bytes. Text-only programmatic streams
    consume at most that many characters and receive the same UTF-8 byte check.
    Never seek, close stdin, or re-read it during validation/publication.
    """
    parts, remaining, value_type = [], limit + 1, None
    while remaining:
        part = stream.read(remaining)
        require(isinstance(part, (str, bytes)), f'{kind} input stream did not return text or bytes', code='io_error')
        if value_type is None:
            value_type = type(part)
        require(isinstance(part, value_type), f'{kind} input stream changed type', code='io_error')
        require(len(part) <= remaining, f'{kind} input stream exceeded the requested read size', code='io_error')
        if not part:
            break
        parts.append(part)
        remaining -= len(part)
    require(remaining > 0, f'{kind}: exceeds {limit} decoded UTF-8 bytes')
    return (b'' if issubclass(value_type, bytes) else '').join(parts)


def read_text_file(path, config: Config | None, kind: str, *, max_utf8_bytes=None) -> str:
    """The exact string '-' is stdin. Path objects always designate real files.

    Keeping raw CLI spelling distinguishes '-' from './-'. A captured input is
    used once; a changing external source is not re-read during publication.
    A read-only standalone consumer may pass config=None: it has no publication
    targets and must not load/discover a tracker just to read an input file.
    """
    stdin = isinstance(path, str) and path == '-'
    try:
        if stdin:
            stream = getattr(sys.stdin, 'buffer', sys.stdin)
            require(callable(getattr(stream, 'read', None)), f'{kind} stdin is unavailable', code='io_error')
            try:
                raw = stream.read() if max_utf8_bytes is None else _bounded_read(stream, max_utf8_bytes, kind)
            except TaskError:
                raise
            except (OSError, ValueError) as error:
                raise TaskError(f'{kind} stdin: {error}', code='io_error') from error
            value = raw.decode('utf-8') if isinstance(raw, bytes) else raw
        else:
            actual = Path(path).resolve()
            if config is not None:
                _separate(actual, config, kind)
            if max_utf8_bytes is None:
                raw = actual.read_bytes()
            else:
                # Nonblocking open plus fstat refuses FIFOs/devices even if the
                # path changes between discovery and opening. Stdin is the pipe API.
                fd = os.open(actual, os.O_RDONLY | os.O_NONBLOCK)
                try:
                    require(stat.S_ISREG(os.fstat(fd).st_mode), f'{kind} file must be regular')
                    with os.fdopen(fd, 'rb', closefd=False) as stream:
                        raw = _bounded_read(stream, max_utf8_bytes, kind)
                finally:
                    os.close(fd)
            value = raw.decode('utf-8')
        require(isinstance(value, str), f'{kind} input must be UTF-8 text')
        size = len(value.encode('utf-8'))  # Reject surrogate text from programmatic streams.
        if max_utf8_bytes is not None:
            require(size <= max_utf8_bytes, f'{kind}: exceeds {max_utf8_bytes} decoded UTF-8 bytes')
        return value
    except TaskError:
        raise
    except (OSError, ValueError) as error:
        source = 'stdin' if stdin else 'file'
        raise TaskError(f'{kind} {source}: {error}',
                        code='io_error' if isinstance(error, OSError) else 'invalid_data') from error


@dataclass(frozen=True)
class TextInput:
    config: Config
    path: str | Path
    kind: str
    text: str

    def validate(self, current: Config) -> None:
        require(current.root == self.config.root and current.raw == self.config.raw and
                current.names == self.config.names,
                'configuration changed while reading text; inspect the bindings and retry', code='conflict')
        if not (isinstance(self.path, str) and self.path == '-'):
            _separate(Path(self.path).resolve(), current, self.kind)


def acquire_text(root, path, kind: str, *, max_utf8_bytes=None) -> TextInput:
    """Never called inside the writer lock: pipes and files may be slow or fail."""
    require(max_utf8_bytes is None or type(max_utf8_bytes) is int and max_utf8_bytes > 0,
            'text input byte limit must be a positive integer', code='invalid_arguments')
    config = Config.load(root)
    text = (read_text_file(path, config, kind) if max_utf8_bytes is None else
            read_text_file(path, config, kind, max_utf8_bytes=max_utf8_bytes))
    return TextInput(config, path, kind, text)


def message_text(value: str, *, kind: str = 'completion') -> str:
    """Validate explicit journal-style text without executing or interpreting it."""
    import re
    from .catalogue import ID, structure_text
    require(isinstance(value, str) and bool(value.strip()),
            f'{kind} message must contain a nonempty Markdown body')
    try:
        value.encode('utf-8')
    except UnicodeError as error:
        raise TaskError(f'{kind} message must be UTF-8 text') from error
    visible = structure_text(value)
    require('\0' not in value and not re.search(r'<!--\s*/?task-(?:completion|acceptance)\b', visible),
            'message contains a reserved completion marker or NUL')
    require(not re.search(r'^<a id="todo-|^## (' + ID + r') — ', visible, re.M),
            'message contains reserved task-section structure; use a fenced code block for examples')
    return value.rstrip('\r\n') + '\n'

"""Acquire UTF-8 text before taking a writer lock; revalidate file bindings later."""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import sys
from .config import Config
from .errors import TaskError, require


def _separate(path: Path, config: Config, kind: str) -> None:
    managed = [*config.managed_paths(), config.root / '.task-state.lock']
    require(not any(path == item.resolve() or (path.exists() and item.exists() and path.samefile(item))
                    for item in managed), f'{kind} file must be separate from tracker output files')


def read_text_file(path, config: Config, kind: str) -> str:
    """The exact string '-' is stdin. Path objects always designate real files.

    Keeping raw CLI spelling distinguishes '-' from './-'. A captured input is
    used once; a changing external source is not re-read during publication.
    """
    stdin = isinstance(path, str) and path == '-'
    try:
        if stdin:
            stream = getattr(sys.stdin, 'buffer', sys.stdin)
            require(callable(getattr(stream, 'read', None)), f'{kind} stdin is unavailable', code='io_error')
            try:
                raw = stream.read()
            except (OSError, ValueError) as error:
                raise TaskError(f'{kind} stdin: {error}', code='io_error') from error
            value = raw.decode('utf-8') if isinstance(raw, bytes) else raw
        else:
            actual = Path(path).resolve()
            _separate(actual, config, kind)
            value = actual.read_bytes().decode('utf-8')
        require(isinstance(value, str), f'{kind} input must be UTF-8 text')
        value.encode('utf-8')  # Reject surrogate text from programmatic streams.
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


def acquire_text(root, path, kind: str) -> TextInput:
    """Never called inside the writer lock: pipes and files may be slow or fail."""
    config = Config.load(root)
    return TextInput(config, path, kind, read_text_file(path, config, kind))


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
    require('\0' not in value and not re.search(r'<!--\s*/?task-completion\b', visible),
            'message contains a reserved completion marker or NUL')
    require(not re.search(r'^<a id="todo-|^## (' + ID + r') — ', visible, re.M),
            'message contains reserved task-section structure; use a fenced code block for examples')
    return value.rstrip('\r\n') + '\n'

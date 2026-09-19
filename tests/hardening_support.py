"""Deterministic catalogue builders for scale and planner parity regressions."""
from datetime import date
import json
from pathlib import Path
from queuetie.config import Config, DEFAULT_FILES
from queuetie.tracker import Tracker, empty_state


def definition(ident, *, requires=(), after=(), priority=100, unit=None, done=False,
               title=None, description='Accepted criteria.', labels=None, newline='\n'):
    metadata = dict(requires=list(requires), after=list(after), priority=priority, unit=unit)
    if labels is not None:
        metadata['labels'] = labels
    return (f'<a id="todo-{ident.lower().replace(".", "-")}"></a>\n\n'
            f'- [{"x" if done else " "}] **{ident} — {title or "Task " + ident}**\n\n'
            '<!-- task: ' + json.dumps(metadata, ensure_ascii=False) + ' -->\n\n'
            + description + '\n\n').replace('\n', newline)


def sequence(ident, items):
    return f'## Sequence {ident} — Ordered work\n\n<!-- sequence: ' + json.dumps({'items': items}) + ' -->\n\n'


def staged(root, text, *, state=None, include_optional=False, optional_groups=(), today=None):
    """No Git/I/O discovery: one fixed, isolated in-memory project generation."""
    return Tracker(Path(root), config=Config(Path(root), dict(DEFAULT_FILES)),
                   catalogue_text='# Test catalogue\n\n' + text,
                   state=empty_state() if state is None else state,
                   policy=({'schema': 1, 'optional_groups': list(optional_groups)}, None),
                   include_optional=include_optional, _head=None, _today=today or date(2026, 9, 16))

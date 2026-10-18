"""24.02 test helpers for existing stored definitions, not transition commands."""
from __future__ import annotations
from contextlib import contextmanager, ExitStack
from copy import deepcopy
import builtins
import importlib
import importlib.metadata
import importlib.util
import json
from pathlib import Path
import stat
from unittest import mock

from queuetie.operations import initialize, add_task, change_state
from queuetie.storage import atomic_write
from queuetie.tracker import Tracker

PAIR = {'provider': 'unavailable-provider', 'spec': '  keep café\u0301 🧠\r\n\t${MODEL}\n<!-- task: -->  '}
PATHS = {'tasks': 'planning/All Tasks.md', 'todo': 'views/Open.md',
         'done': 'history/Done.md', 'state': '.queuetie/State.json',
         'policy': '.queuetie/Policy.json'}


def metadata(**values):
    return dict(requires=[], after=[], priority=100, unit=None, **values)


def safe_json(value):
    return json.dumps(value, ensure_ascii=True).replace('<', r'\u003c').replace('>', r'\u003e')


def catalogue(raw, *, newline='\n'):
    return (f'# Catalogue café 雪{newline}{newline}<a id="todo-01-01"></a>{newline}{newline}'
            f'- [ ] **01.01 — Preserve identity**{newline}{newline}'
            f'<!-- task: {raw} -->{newline}{newline}Keep prose.  {newline}{newline}')


def store(root, value, *, ident='01.01', raw=None):
    """Simulate an existing/manual source record without invoking a future transition."""
    tracker = Tracker(root)
    task = tracker.tasks[ident]
    entry = deepcopy(task.metadata)
    if value is None:
        entry.pop('disposition', None)
    else:
        entry['disposition'] = value
    text = tracker.catalogue_text
    atomic_write(tracker.config.tasks, text[:task.metadata_start] +
                 (safe_json(entry) if raw is None else raw) + text[task.metadata_end:])


def create(root, *, value='unplanned', custom=False, crlf=False):
    initialize(root, paths=PATHS if custom else None)
    add_task(root, '01.01', title='Retain café 雪', description='Keep raw prose.  \n\nSecond line.',
             aliases=['idea'], labels=['review', 'z'], model_override=deepcopy(PAIR))
    add_task(root, '01.02', title='Independent')
    store(root, value)
    tracker = Tracker(root)
    if crlf:
        atomic_write(tracker.config.tasks, tracker.catalogue_text.replace('\n', '\r\n'))
    tracker.config.tasks.chmod(0o640)
    tracker.config.done.chmod(0o600)
    change_state(root, 'sync')
    return Tracker(root)


def managed(root):
    from queuetie.config import Config
    config = Config.load(root)
    # Managed paths are under the canonical config root (macOS /private/var).
    return {str(p.relative_to(config.root)): (p.read_bytes(), p.stat().st_mtime_ns,
                                      stat.S_IMODE(p.stat().st_mode))
            for p in config.managed_paths() if p.exists()}


@contextmanager
def forbid_providers():
    """Positive controls prove discovery, imports and provider loading are forbidden."""
    def forbidden(name):
        return name.startswith(('queuetie.provider', 'queuetie.plugins'))
    original_import = builtins.__import__
    original_dynamic = importlib.import_module
    original_spec = importlib.util.spec_from_file_location
    def guarded_import(name, *args, **kwargs):
        if forbidden(name):
            raise AssertionError('provider import forbidden: ' + name)
        return original_import(name, *args, **kwargs)
    def guarded_dynamic(name, *args, **kwargs):
        if forbidden(name):
            raise AssertionError('provider import forbidden: ' + name)
        return original_dynamic(name, *args, **kwargs)
    def guarded_spec(name, location=None, *args, **kwargs):
        if forbidden(name) or location is not None and 'provider_plugins' in Path(location).parts:
            raise AssertionError('provider file loading forbidden')
        return original_spec(name, location, *args, **kwargs)
    with ExitStack() as stack:
        stack.enter_context(mock.patch('builtins.__import__', new=guarded_import))
        stack.enter_context(mock.patch('importlib.import_module', new=guarded_dynamic))
        stack.enter_context(mock.patch('importlib.util.spec_from_file_location', new=guarded_spec))
        stack.enter_context(mock.patch('importlib.metadata.entry_points',
                                     side_effect=AssertionError('provider discovery forbidden')))
        yield

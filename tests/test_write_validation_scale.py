"""Write validation and views at Plymux scale (43.03).

Plymux's catalogue (about 1,300 tasks, 105 milestone gates and gates requiring
dozens of milestone acceptances) made `sync` take over ten minutes: every
acceptance scope recomputed the project-wide typed bindings, and the acceptance
gate set ran one closure per gate. This fixture has the same shape; `sync` and an
ordinary edit must finish within a bound of seconds.
"""
import json
import time

from queuetie.acceptance import scope, scope_changes, shared
from queuetie.operations import change_state, edit_task, initialize
from queuetie.references import acceptance_gates, closure
from queuetie.tracker import Tracker
from test_product import ProductCase

GROUPS = 31
TASKS = 42
MILESTONES = 105
BOUND = 5  # seconds per command; 11.6 s (sync) and 13.0 s (edit) before 43.03


def metadata(**fields):
    return f'<!-- task: {json.dumps(dict(dict(requires=[], after=[], priority=100, unit=None), **fields))} -->'


def catalogue():
    out, ids = ['# Task catalogue', ''], []
    for group in range(1, GROUPS + 1):
        out += [f'## {group:02} — Tasks', '']
        for index in range(1, TASKS + 1):
            ident = f'{group:02}.{index:03}'
            ids.append(ident)
            # Each group starts after the previous group's gate, so closures span the project.
            requires = [f'G{group - 1:02}.1'] if index == 1 and group > 1 else []
            out += [f'<a id="todo-{group:02}-{index:03}"></a>', '', f'- [ ] **{ident} — Work item {ident}**', '',
                    metadata(requires=requires), '']
        out += [f'<a id="todo-g{group:02}-1"></a>', '', f'- [ ] **G{group:02}.1 — Accept group {group:02}**', '',
                metadata(), '']
    names = [f'm{index:03}' for index in range(MILESTONES)]
    out += ['## 60 — Gates', '']
    for index, name in enumerate(names):
        out += [f'<a id="todo-g60-{index + 1}"></a>', '', f'- [ ] **G60.{index + 1} — Accept {name}**', '', metadata(), '']
    # Final gates that require many milestone acceptances, as Plymux's release gates do.
    out += ['## 61 — Gates', '']
    for index in range(1, 4):
        typed = [f'milestone:{name}:acceptance' for name in names[(index - 1) * 30:(index - 1) * 30 + 40]]
        out += [f'<a id="todo-g61-{index}"></a>', '', f'- [ ] **G61.{index} — Accept outcome {index}**', '',
                metadata(requires=typed), '']
    for index, name in enumerate(names):
        out += [f'## Milestone {name} — Milestone {index}', '',
                f'<!-- milestone: {json.dumps(dict(items=ids[index::MILESTONES], gate=f"G60.{index + 1}"))} -->', '',
                f'Deliver milestone {index}.', '']
    return '\n'.join(out) + '\n'


class WriteValidationScaleTests(ProductCase):
    def setUp(self):
        super().setUp()
        (self.root / 'TASKS.md').write_text(catalogue())
        initialize(self.root)
        config = self.root / 'queuetie.toml'
        config.write_text(config.read_text() + '\n[views]\nroadmap = "Roadmap.md"\n')

    def timed(self, action):
        start = time.monotonic()
        action()
        return time.monotonic() - start

    def test_sync_and_an_ordinary_edit_finish_within_seconds(self):
        tracker = Tracker(self.root)
        self.assertEqual(len(tracker.tasks), GROUPS * (TASKS + 1) + MILESTONES + 3)
        self.assertGreaterEqual(len(tracker.acceptance_gates), MILESTONES + 3)
        first = self.timed(lambda: change_state(self.root, 'sync'))
        again = self.timed(lambda: change_state(self.root, 'sync'))
        edit = self.timed(lambda: edit_task(self.root, '01.001', changes=dict(title='Edited work item')))
        print(f'write-validation-scale: tasks={len(tracker.tasks)} acceptance_gates={len(tracker.acceptance_gates)} '
              f'sync={first:.1f}s resync={again:.1f}s edit={edit:.1f}s', flush=True)
        for name, seconds in (('sync', first), ('resync', again), ('edit', edit)):
            self.assertLess(seconds, BOUND, name)
        self.assertEqual(Tracker(self.root).tasks['01.001'].title, 'Edited work item')

    def test_shared_inputs_give_the_same_scopes_and_gate_set(self):
        tracker = Tracker(self.root)
        context = shared(tracker)
        rows = {i for i, t in tracker.tasks.items() if t.gate and t.metadata['requires']}
        # The previous formula: one closure per gate.
        expected = set(tracker.scoped_gates) | {i for i, t in tracker.tasks.items()
                                                if t.gate and set(closure(tracker, [i])).intersection(rows)}
        self.assertEqual(acceptance_gates(tracker), expected)
        for gate in ('G60.1', 'G61.1', 'G61.3'):
            self.assertEqual(scope(tracker, gate, **context), scope(tracker, gate))
        self.assertEqual(scope_changes(tracker, Tracker(self.root)), {})

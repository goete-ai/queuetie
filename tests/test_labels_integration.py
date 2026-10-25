"""Real CLI/launcher label workflows and source-preserving Plymux adoption."""
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

from disposition_storage_support import as_schema
from labels_scenario import run_scenario
from queuetie.operations import edit_task, initialize
from queuetie.tracker import Tracker

SOURCE = Path(__file__).resolve().parents[1]
from first_execution import setUpModule  # first executions get the scan allowance (44.09)


class LabelIntegrationTests(unittest.TestCase):
    def test_source_cli_label_workflow(self):
        with tempfile.TemporaryDirectory(prefix='queuetie label source ') as d:
            report = run_scenario([sys.executable, '-m', 'queuetie'], Path(d) / 'project',
                                  env=dict(os.environ, PYTHONPATH=str(SOURCE / 'src')))
            self.assertTrue(report['passed'])
            self.assertTrue(report['labels_never_changed_scheduling'])

    def test_fresh_bash_wrapper_label_workflow(self):
        sys.path.insert(0, str(SOURCE / 'scripts'))
        from release_support import copy_sources, clean_environment
        with tempfile.TemporaryDirectory(prefix='queuetie label wrapper ') as d:
            root = Path(d)
            source = root / 'source with spaces'
            copy_sources(SOURCE, source)
            report = run_scenario([source / 'queuetie'], root / 'new project',
                                  env=clean_environment(python=sys.executable))
            self.assertTrue(report['passed'])
            self.assertTrue((source / '.venv/.queuetie-bootstrap.json').is_file())

    def test_plymux_adoption_labels_only_the_explicit_tasks_and_keeps_all_other_bytes(self):
        with tempfile.TemporaryDirectory(prefix='queuetie labelled plymux ') as d:
            root = Path(d)
            for name in ('TASKS.md', 'TODO.md', 'DONE.md', 'task-state.json'):
                shutil.copy2(SOURCE / 'tests/fixtures/plymux' / name, root / name)
            initialize(root, optional_groups=['13'])
            before = Tracker(root)
            files = {n: (root / n).read_bytes() for n in ('TASKS.md', 'TODO.md', 'DONE.md', 'task-state.json')}
            changed = edit_task(root, '06.99', also=['06.100'], changes={'labels': ['review']})
            self.assertEqual(len(changed.tasks), 391)
            self.assertEqual([i['task'] for i in changed.inventory(labels=['review'])['items']], ['06.99', '06.100'])
            for ident, task in changed.tasks.items():
                self.assertEqual(task.done, before.tasks[ident].done)
                if ident not in {'06.99', '06.100'}:
                    self.assertEqual(task.body, before.tasks[ident].body)
            for name in ('TODO.md', 'DONE.md'):
                self.assertEqual((root / name).read_bytes(), files[name])
            # The first membership change starts scope history (38.02); every
            # earlier record is kept and the observation is the adopted catalogue.
            state = json.loads((root / 'task-state.json').read_bytes())
            self.assertEqual(as_schema(state, 2), json.loads(files['task-state.json']))
            history = state['scope_history']
            self.assertEqual(len(history['start']['membership']['project']), 391)
            self.assertEqual([(e['scope'], e['task'], e['change']) for e in history['events']],
                             [({'kind': 'label', 'name': 'review'}, t, 'added') for t in ('06.100', '06.99')])
            self.assertEqual(before.plan(), changed.plan())

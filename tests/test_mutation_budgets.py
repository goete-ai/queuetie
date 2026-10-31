"""Small native mutations stay within a budget relative to a capture (46.03, 46.05).

Budgets are ratios of CPU time, mutation / capture of the same generation in
the same process, so they hold on faster and slower machines and under load.
Medians on this fixture (docs/PERFORMANCE.md), before 46.03, after 46.03 and
after 46.05: note 5.4, 2.5 and 2.5 captures, edit 5.7, 3.2 and 3.2, planned add
9.6, 3.6 and 3.5, completion 11.7, 6.0 and 5.6, off-plan add 12.8, 8.6 and 6.0.
The test itself uses each mutation's best of five samples. Those medians are CPython 3.14. Relative costs differ by interpreter: on
CPython 3.11, the supported minimum, the same fixture measured note 2.5, edit
3.5, planned add 4.0, completion 6.4 and off-plan add 8.2. In a loaded platform
row with four module workers (07.01), edit reached 5.8 and off-plan add 9.5.
01.12 made a capture about 19% cheaper (faster strict JSON decoding) while the
mutations' CPU stayed the same, so every ratio rose. On CPython 3.11 at load
average 20–60, the best of five then measured note 2.8, edit 6.4, planned add
6.5, completion 9.1–9.6 and off-plan add 9.2. In the same conditions the
pre-01.12 core measured 2.5, 5.6, 5.5, 8.3 and 8.3 (07.01, 2026-10-30).
Each budget leaves headroom above the current cost on every supported runtime
and under that load. Note, planned add, completion and off-plan add stay below
their CPython 3.14 cost before 46.03 (5.4, 9.6, 11.7 and 12.8), so returning
that redundant work fails; edit's budget (8) only bounds gross regressions.
"""
import shutil
import tempfile
import time
import unittest
from pathlib import Path

from queuetie.api import Project
from mutation_scale_fixture import build

# Maximum CPU time of each mutation, in captures of the same generation.
BUDGETS = {'note': 3.5, 'edit': 8, 'add': 8, 'done': 11, 'offplan': 11}
FIXTURE = dict(groups=40, tasks=12, releases=8)  # about 530 tasks, 40 milestones, 8 releases
# Best of five: contention on a loaded host only adds cost, and inflated the
# median of three past every budget at load average 190 on 8 cores (07.01).
SAMPLES = 5


def cpu(call):
    start = time.process_time()
    call()
    return time.process_time() - start


class MutationBudgetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory(prefix='qt 46.03 budgets ')
        cls.base = Path(cls.folder.name) / 'fixture'
        build(cls.base, **FIXTURE)

    @classmethod
    def tearDownClass(cls):
        cls.folder.cleanup()

    def project(self, name):
        root = Path(self.folder.name) / name
        shutil.rmtree(root, ignore_errors=True)
        shutil.copytree(self.base, root)
        return Project(root.resolve())

    def ratio(self, operation):
        samples = []
        for run in range(SAMPLES):
            project = self.project(f'{operation}-{run}')
            capture = cpu(project.capture)
            samples.append(cpu(lambda: operation_call(project, operation)) / capture)
        return min(samples)

    def test_small_mutations_stay_within_their_budgets(self):
        for operation, budget in BUDGETS.items():
            with self.subTest(operation=operation):
                ratio = self.ratio(operation)
                self.assertLessEqual(ratio, budget, f'{operation} took {ratio:.1f} captures (budget {budget})')


def operation_call(project, operation):
    if operation == 'note':
        project.command('note_task', dict(ident='02.02', message='Budget note.'))
    elif operation == 'edit':
        project.command('edit_task', dict(ident='02.02', changes=dict(priority=7)))
    elif operation == 'add':
        project.command('add_task', dict(title='Budget addition', in_milestone='m2'))
    elif operation == 'done':
        project.command('done_task', dict(ident='02.04', message='Budget completion.'))
    elif operation == 'offplan':
        project.command('add_task', dict(title='Budget idea', disposition='unplanned', reason='Later.'))


if __name__ == '__main__':
    unittest.main()

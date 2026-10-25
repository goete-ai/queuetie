"""Small native mutations stay within a budget relative to a capture (46.03, 46.05).

Budgets are ratios of CPU time, mutation / capture of the same generation in
the same process, so they hold on faster and slower machines and under load.
Medians on this fixture (docs/PERFORMANCE.md), before 46.03, after 46.03 and
after 46.05: note 5.4, 2.5 and 2.5 captures, edit 5.7, 3.2 and 3.2, planned add
9.6, 3.6 and 3.5, completion 11.7, 6.0 and 5.6, off-plan add 12.8, 8.6 and 6.0.
Each budget leaves headroom above the current cost, which varies by up to
about 1.5 captures under host load, and below the cost before 46.03, so
returning redundant work fails. Off-plan add's budget also fails the code
before 46.05, which decoded, encoded and validated its receipt state twice.
"""
import shutil
import tempfile
import time
import unittest
from pathlib import Path

from queuetie.api import Project
from mutation_scale_fixture import build

# Maximum CPU time of each mutation, in captures of the same generation.
BUDGETS = {'note': 3.5, 'edit': 5.5, 'add': 6, 'done': 9, 'offplan': 7.5}
FIXTURE = dict(groups=40, tasks=12, releases=8)  # about 530 tasks, 40 milestones, 8 releases
MEDIAN_OF = 3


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
        for run in range(MEDIAN_OF):
            project = self.project(f'{operation}-{run}')
            capture = cpu(project.capture)
            samples.append(cpu(lambda: operation_call(project, operation)) / capture)
        return sorted(samples)[len(samples) // 2]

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

"""37.01 CLI parity, filtered reports, publication recovery and no-barrier differential."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import test_start_barriers as support
from disposition_storage_support import legacy_state, managed
from queuetie.api import ApiError, Project
from queuetie.errors import TaskError
from queuetie.milestone_ops import change_milestone
from queuetie.operations import add_task, change_state, edit_task, initialize
from queuetie.prerequisite_ops import change_prerequisites
from queuetie.references import inspect
from queuetie.shell_completion import suggest
from queuetie.storage import atomic_write
from queuetie.tracker import Tracker
from queuetie.validation import check_project
from test_product import ProductCase

SOURCE = Path(__file__).resolve().parents[1]
# Last commit before container start barriers; the differential baseline.
BASELINE = '671ed5676b042d7ceb29a615f7020a0093fc624f'
# Digest of the baseline's src/ contents (sorted relative paths and file SHA-256s).
# It verifies a supplied archive whatever Git version wrote its tar bytes.
BASELINE_SRC_DIGEST = 'ab3f579453848a79030425d80801090445949045d5e73e4fc63fa0ec24a86637'
# A source copy without Git history (such as a platform row, 07.01) can supply
# `git archive BASELINE src` as $QT_BASELINE_ARCHIVES/<BASELINE>-src.tar.
BASELINE_ARCHIVES = 'QT_BASELINE_ARCHIVES'


def _baseline_archive():
    archive = subprocess.run(['git', '-C', str(SOURCE), 'archive', BASELINE, 'src'], capture_output=True)
    if not archive.returncode:
        return archive.stdout, None
    supplied = os.environ.get(BASELINE_ARCHIVES)
    path = Path(supplied) / f'{BASELINE}-src.tar' if supplied else None
    if path is None or not path.is_file():
        return None, ('baseline commit unavailable (' + archive.stderr.decode(errors='replace').strip() +
                      f'); supply `git archive {BASELINE} src` as ${BASELINE_ARCHIVES}/{BASELINE}-src.tar')
    return path.read_bytes(), None


def _src_digest(root):
    digest = hashlib.sha256()
    for path in sorted(p for p in root.rglob('*') if p.is_file()):
        digest.update(str(path.relative_to(root)).encode() + b'\0' + hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


class StartBarrierCliTests(ProductCase):
    world = support.StartBarrierTests.world
    barrier = support.StartBarrierTests.barrier

    def data(self, *args, expected=0):
        result = self.cli(*args, '--json', expected=expected)
        return json.loads(result.stdout)['data'] if expected == 0 else json.loads(result.stderr)['error']

    def test_native_cli_preview_apply_inspect_and_container_fields_match_callables(self):
        self.world()
        saved = managed(self.root)
        raw = support.request(dict(dependent='milestone:r2:start', requires=[support.R1]))
        _, called = change_prerequisites(self.root, raw, dry_run=True)
        operands = ('prerequisites', 'milestone:r2:start', '--requires', support.R1)
        preview = self.data(*operands, '--dry-run')
        self.assertEqual(called, preview)
        self.assertEqual(saved, managed(self.root))
        self.data(*operands, '--expected-revision', preview['revision'])
        self.assertEqual(self.data('prerequisites', 'milestone:r2:start'), inspect(Tracker(self.root), 'milestone:r2:start'))
        dependencies = self.data('status', '02.01', '--dependencies')
        self.assertEqual(dependencies['start_barriers'][0]['provenance'], 'start barrier of milestone r2')
        self.assertIn('start barrier of milestone r2', {k for row in dependencies['prerequisites'] for k in row['kinds']})
        plan = self.data('plan', '--next', '50')
        row = next(r for r in plan['forecast'] if r['unit'] == '02.01')
        self.assertIn('start barrier of milestone r2', row['blockers'][0]['kinds'])
        self.assertIn('G41.1 (start barrier of milestone r2)', self.cli('plan', '--next', '50').stdout)
        self.assertNotIn(self.data('next')['task'], {'02.01', 'G42.1', 'G44.1'})
        # Container add/edit fields for every kind.
        self.data('edit', 's', '--sequence', '--start-after', '05.01')
        self.data('add', 'w', '--sequence', '--title', 'With barrier', '--items', '06.01', '--start-requires', 'task:05.02:completion')
        self.data('edit', 'v2', '--release', '--start-requires', '05.02')
        preview = self.data('edit', 'r1', '--milestone', '--start-after', '05.02', '--dry-run')
        self.data('edit', 'r1', '--milestone', '--start-after', '05.02', '--expected-revision', preview['revision'])
        tracker = Tracker(self.root)
        self.assertEqual([tracker.sequences['s'].start_barrier, tracker.sequences['w'].start_barrier,
                          tracker.releases['v2'].start_barrier, tracker.milestones['r1'].start_barrier],
                         [{'after': ['05.01']}, {'requires': ['task:05.02:completion']}, {'requires': ['05.02']}, {'after': ['05.02']}])
        self.data('edit', 'r1', '--milestone', '--start-after')
        self.assertEqual(Tracker(self.root).milestones['r1'].start_barrier, {})
        self.cli('check', '--generated', '--strict-evidence')

    def test_invalid_cli_requests_refuse_without_writes_and_completion_offers_start(self):
        self.world()
        saved = managed(self.root)
        for args in (('edit', '01.01', '--start-requires', '05.01'), ('add', '09.01', '--title', 'x', '--start-after'),
                     ('edit', 's', '--sequence', '--start-requires', 'sequence:s:start'),
                     ('edit', '01.01', '--requires', 'milestone:r2:start'),
                     ('prerequisites', 'milestone:r2:start', '--requires', 'milestone:r2:acceptance'),
                     ('prerequisites', '01.01', '--requires', 'release:v2:start')):
            with self.subTest(args=args):
                self.cli(*args, '--json', expected=2)
                self.assertEqual(saved, managed(self.root))
        root = ['--root', str(self.root)]
        self.assertIn('milestone:r2:start', suggest([*root, 'prerequisites', 'milestone:']))
        self.assertNotIn('milestone:r2:start', suggest([*root, 'edit', '01.01', '--requires', 'milestone:']))

    def test_filtered_delivery_reports_explain_barriers_outside_the_filter(self):
        self.world()
        edit_task(self.root, '02.01', changes={'labels': ['ui']})
        self.cli('edit', 'r2', '--milestone', '--items', '02.01', '02.02')
        self.barrier('milestone:r2:start', ['task:05.01:completion'])
        report = self.data('status', '--milestone', 'r2', '--label', 'ui', '--blocker-detail', 'frontier')
        rows = [r for r in report['blockers'] if r['task'] == '05.01']
        direct = {r['member']: r for r in rows if len(r['path']) == 1}
        self.assertEqual(set(direct), {'02.01', '02.02'})
        self.assertTrue(all(r['outside_scope'] and r['outside_filter'] for r in rows))
        self.assertIn('start barrier of milestone r2', direct['02.02']['path'][0]['kinds'])
        release = self.data('status', '--release', 'v2', '--label', 'ui')
        self.assertTrue(any(r['task'] == '05.01' for r in release['blockers']))
        delivery = self.data('status', '--delivery')
        self.assertTrue(delivery)

    def test_next_and_python_facade_explain_barrier_provenance(self):
        initialize(self.root)
        add_task(self.root, '02.01', title='Barrier member', priority=1)
        add_task(self.root, '05.01', title='External prerequisite', priority=50)
        add_task(self.root, 'G42.1', title='Member acceptance')
        change_milestone(self.root, 'add', 'r2', title='Two', items=['02.01'], gate='G42.1', convert_gate=True,
                         start_requires=['task:05.01:completion'])
        error = self.data('next', expected=2)
        self.assertEqual((error['code'], error['details']['task']), ('unmet_prerequisites', '02.01'))
        self.assertEqual(error['details']['blockers'], [dict(task='05.01', kinds=['requires', 'start barrier of milestone r2'])])
        project = Project(self.root)
        with self.assertRaises(ApiError) as raised:
            project.capture().next_task()
        self.assertEqual(raised.exception.details['blockers'][0]['kinds'], ['requires', 'start barrier of milestone r2'])
        snapshot = project.capture()
        self.assertEqual(snapshot.status('02.01', dependencies=True).data['start_barriers'][0]['provenance'],
                         'start barrier of milestone r2')
        row = next(r for r in snapshot.plan().data['forecast'] if r['unit'] == '02.01')
        self.assertIn('start barrier of milestone r2', row['blockers'][0]['kinds'])
        # Removing the barrier makes the member the next selection.
        change_prerequisites(self.root, support.request(dict(dependent='milestone:r2:start', requires=[])))
        self.assertEqual(self.data('next')['task'], '02.01')

    def test_interrupted_publication_keeps_authoritative_barrier_and_sync_repairs(self):
        self.world()
        def write(path, text):
            if path.name == 'TODO.md':
                raise OSError('interrupted derived view')
            atomic_write(path, text)
        raw = support.request(dict(dependent='sequence:u:start', requires=['task:05.01:completion']),
                              dict(dependent='milestone:r2:start', after=['05.02']))
        with mock.patch('queuetie.operations.atomic_write', side_effect=write), self.assertRaises(OSError) as error:
            change_prerequisites(self.root, raw)
        self.assertEqual(error.exception.details['publication'], 'may-have-started')
        tracker = Tracker(self.root)
        self.assertEqual(tracker.sequences['u'].start_barrier, {'requires': ['task:05.01:completion']})
        self.assertEqual(tracker.milestones['r2'].start_barrier, {'after': ['05.02']})
        with self.assertRaises(TaskError):
            check_project(tracker, generated=True)
        self.assertFalse(change_prerequisites(self.root, raw)[1]['changed'])
        change_state(self.root, 'sync')
        check_project(Tracker(self.root), generated=True, strict_evidence=True)
        self.assertIn('05.01 (start barrier of sequence u)', self.cli('plan', '--next', '50').stdout)


def _cli(source, root, *args):
    result = subprocess.run([sys.executable, '-B', '-m', 'queuetie', '--root', str(root), *args],
                            env=dict(os.environ, PYTHONPATH=str(source)), text=True, capture_output=True, timeout=60)
    return result.returncode, result.stdout, result.stderr


class NoBarrierDifferentialTests(unittest.TestCase):
    """Projects without barriers produce byte-identical results to the pre-feature commit."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix='qt barrier differential ')
        self.addCleanup(folder.cleanup)
        self.tmp = Path(folder.name)
        baseline = self.tmp / 'baseline'
        baseline.mkdir()
        data, missing = _baseline_archive()
        if missing:
            self.skipTest(missing)
        subprocess.run(['tar', '-x', '-C', str(baseline)], input=data, check=True)
        # A supplied archive must be exactly the baseline commit's sources.
        self.assertEqual(_src_digest(baseline / 'src'), BASELINE_SRC_DIGEST)
        self.old, self.new = baseline / 'src', SOURCE / 'src'

    def test_all_planned_differential_against_pre_barrier_commit(self):
        project = self.tmp / 'project'
        project.mkdir()
        steps = [('init',)]
        for ident in ('01.01', '01.02', '02.01', '02.02', '03.01', '03.02', '04.01', 'G41.1', 'G42.1', 'G43.1', 'G44.1'):
            steps.append(('add', ident, '--title', 'Planned ' + ident))
        steps += [('edit', '02.02', '--requires', 'task:01.02:completion'),
                  ('add', 'r1', '--milestone', '--title', 'One', '--items', '01.01', '01.02', '--gate', 'G41.1', '--convert-gate'),
                  ('add', 'r2', '--milestone', '--title', 'Two', '--items', '02.01', '02.02', '--gate', 'G42.1', '--convert-gate',
                   '--requires', 'milestone:r1:acceptance'),
                  ('add', 's', '--sequence', '--title', 'Ordered', '--items', '03.01', '03.02', 'G43.1'),
                  ('add', 'v1', '--release', '--title', 'Version', '--gate', 'G44.1', '--convert-gate')]
        for step in steps:
            code, out, err = _cli(self.new, project, *step)
            self.assertEqual(code, 0, out + err)
        views = [('plan', '--json'), ('plan',), ('next', '--json'), ('next', '--id'), ('status', '--all', '--json'),
                 ('status', '--delivery', '--json'), ('status', '--milestone', 'r2', '--json'),
                 ('status', '--release', 'v1', '--json'), ('status', '--sequence', 's', '--json'),
                 ('status', '02.02', '--dependencies', '--json'), ('status', '03.02', '--context', '--json'),
                 ('prerequisites', 'milestone:r2:acceptance', '--json'),
                 ('add', '02.03', '--title', 'Later', '--in-milestone', 'r2', '--dry-run', '--json'),
                 ('edit', 's', '--sequence', '--items', '03.02', '03.01', 'G43.1', '--dry-run', '--json'),
                 ('check', '--generated', '--strict-evidence', '--json')]
        # The pre-barrier commit predates scope history (38.02) and reads only
        # the older state the same steps produced then.
        legacy_state(project)
        before = {p.name: p.read_bytes() for p in project.iterdir() if p.is_file()}
        # 39.01 deliberately changed delivery-report blockers: the default is now
        # the nearest-blocker frontier, and reports name their blocker_detail. The
        # old complete content is --blocker-paths; compare that, without the two
        # added self-describing fields. Every other view stays byte-identical
        # (previews with 46.01's --detail).
        reports = {('status', '--delivery', '--json'), ('status', '--milestone', 'r2', '--json'),
                   ('status', '--release', 'v1', '--json')}

        def without_detail(value):
            if isinstance(value, dict):
                return {k: without_detail(v) for k, v in value.items()
                        if k not in ('blocker_detail', 'blocker_notice', 'blocker_counts')}
            return [without_detail(v) for v in value] if isinstance(value, list) else value
        for view in views:
            with self.subTest(view=view):
                if view in reports:
                    # The delivery members page now defaults to 50 rows; an explicit
                    # limit compares the same page in both versions.
                    page = ('--limit', '1000') if '--delivery' in view else ()
                    old = _cli(self.old, project, *view, *page)
                    new = _cli(self.new, project, *view, *page, '--blocker-paths')
                    self.assertEqual((old[0], old[2]), (new[0], new[2]))
                    self.assertEqual(json.loads(old[1]), without_detail(json.loads(new[1])))
                elif '--dry-run' in view:
                    # 46.01 made previews compact by default; --detail is the earlier report.
                    # 45.03 added the generation_revision its --expected-revision applies.
                    old, new = _cli(self.old, project, *view), _cli(self.new, project, *view, '--detail')
                    self.assertEqual((old[0], old[2]), (new[0], new[2]))
                    added = json.loads(new[1])
                    self.assertRegex(added['data'].pop('generation_revision'), '^[0-9a-f]{64}$')
                    self.assertEqual(json.loads(old[1]), added)
                else:
                    self.assertEqual(_cli(self.old, project, *view), _cli(self.new, project, *view))
        self.assertEqual(before, {p.name: p.read_bytes() for p in project.iterdir() if p.is_file()})

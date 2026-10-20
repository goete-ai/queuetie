"""39.01: label and delivery reports stay bounded on large catalogues.

Blockers default to a "summary" (counts plus the distinct blockers outside the
filter or scope); each member's nearest blockers ("frontier") and complete
transitive paths ("paths") are opt-in. Label groups and the delivery members
page list at most 50 rows while their counts stay complete.
"""
import json
from pathlib import Path
import subprocess
import sys
import time

from queuetie.api import ApiError, Project
from queuetie.delivery_reports import frontier_paths
from queuetie.errors import TaskError
from queuetie.milestone_ops import change_milestone
from queuetie.operations import add_task, done_task, initialize
from queuetie.releases import prerequisite_paths
from queuetie.tracker import Tracker
from queuetie.views import validate_settings
from test_product import ProductCase

SOURCE = Path(__file__).resolve().parents[1] / 'src'


def catalogue(root, sequences, length, labels=40):
    """Write long labelled sequences in the native format and adopt them with init."""
    root.mkdir(parents=True, exist_ok=True)
    out = ['# Task catalogue', '']
    for s in range(sequences):
        group = f'{s + 10:02d}'
        ids = [f'{group}.{i + 1:03d}' for i in range(length)]
        out += [f'## {group} — Tasks', '']
        for i, ident in enumerate(ids):
            meta = dict(requires=[], after=[], priority=100, unit=None, labels=[f'area-{i % labels:02d}', f'seq-{s}'])
            out += [f'<a id="todo-{group}-{i + 1:03d}"></a>', '', f'- [ ] **{ident} — Task {ident}**', '',
                    f'<!-- task: {json.dumps(meta)} -->', '']
        out += [f'## Sequence chain-{s} — Chain {s}', '', f'<!-- sequence: {json.dumps(dict(items=ids))} -->', '']
    (root / 'TASKS.md').write_text('\n'.join(out), encoding='utf-8')
    initialize(root)


def cli(root, *words):
    result = subprocess.run([sys.executable, '-B', '-m', 'queuetie', '--root', str(root), *words],
                            env={'PYTHONPATH': str(SOURCE), 'PATH': '/usr/bin:/bin'}, text=True,
                            capture_output=True, timeout=300)
    return result.returncode, result.stdout, result.stderr


class ReportScaleTests(ProductCase):
    def test_plymux_shaped_label_query_is_bounded_and_fast(self):
        catalogue(self.root, 6, 215)  # 1,290 live tasks in long sequences, 46 labels
        query = ('status', '--labels', '--label-scope', 'live', '--disposition', 'planned',
                 '--state', 'pending', '--limit', '5', '--json')
        started = time.monotonic()
        code, out, err = cli(self.root, *query)
        elapsed = time.monotonic() - started
        self.assertEqual(code, 0, err)
        data = json.loads(out)['data']
        # Before 39.01 this query returned hundreds of megabytes (cubic growth).
        self.assertLess(len(out), 200_000)
        self.assertLess(elapsed, 30)  # generous CI bound; under a second locally
        self.assertEqual((data['displayed'], data['matched'], data['blocker_detail']), (5, 46, 'summary'))
        self.assertEqual(data['matched_task_counts']['total'], 1290)
        self.assertEqual(data['blocker_counts'], dict(members_blocked=6 * 214, blocking_tasks=6 * 214,
                                                      outside_filter=0, outside_scope=0))
        self.assertEqual(data['blockers'], [])  # nothing blocks from outside the filter
        code, out, err = cli(self.root, *query, '--blocker-detail', 'frontier')
        self.assertEqual(code, 0, err)
        frontier = json.loads(out)['data']
        self.assertLess(len(out), 1_000_000)
        # One nearest blocker per non-first sequence member: linear, not quadratic.
        self.assertEqual(len(frontier['blockers']), 6 * 214)
        self.assertTrue(all(len(b['path']) == 1 for b in frontier['blockers']))
        self.assertEqual(frontier['blocker_counts'], data['blocker_counts'])

    def test_delivery_report_is_bounded_and_complete_paths_remain_available(self):
        catalogue(self.root, 2, 60)
        code, out, err = cli(self.root, 'status', '--delivery', '--json')
        self.assertEqual(code, 0, err)
        default = json.loads(out)['data']
        self.assertEqual((default['blocker_detail'], default['blockers']), ('summary', []))
        self.assertEqual(default['pagination']['displayed'], 50)  # members page default
        self.assertEqual(default['pagination']['matched'], 120)
        code, out, err = cli(self.root, 'status', '--delivery', '--limit', '10', '--json', '--blocker-detail', 'frontier')
        self.assertEqual(code, 0, err)
        data = json.loads(out)['data']
        self.assertEqual((data['blocker_detail'], len(data['blockers'])), ('frontier', 2 * 59))
        code, full, err = cli(self.root, 'status', '--delivery', '--limit', '10', '--json', '--blocker-paths')
        self.assertEqual(code, 0, err)
        complete = json.loads(full)['data']
        self.assertEqual((complete['blocker_detail'], complete['blocker_notice']), ('paths', None))
        self.assertEqual(len(complete['blockers']), 2 * 59 * 60 // 2)  # every transitive pair
        self.assertEqual(data['counts'], complete['counts'])
        self.assertEqual(data['pagination'], complete['pagination'])


class FrontierSemanticsTests(ProductCase):
    def world(self):
        initialize(self.root)
        for ident, fields in (('09.01', dict(labels=['ext'])), ('01.01', {}), ('01.02', dict(requires=['01.01'])),
                              ('01.03', dict(requires=['01.02'])), ('01.04', dict(requires=['01.03', '09.01'])),
                              ('02.01', {}), ('02.02', dict(requires=['02.01'])), ('02.03', {}),
                              ('G05.1', {})):
            add_task(self.root, ident, title='Work ' + ident, labels=fields.pop('labels', ['work']), **fields)
        done_task(self.root, '02.01', message='Completed.')
        done_task(self.root, '02.02', message='Completed.')
        # Completed prerequisites are searched through but never reported.
        add_task(self.root, '02.04', title='Work 02.04', labels=['work'], requires=['02.02', '02.03'])
        change_milestone(self.root, 'add', 'alpha', title='Alpha', items=['01.04', '02.04'], gate='G05.1', convert_gate=True)
        return Tracker(self.root)

    def test_frontier_is_nearest_unfinished_and_covers_every_complete_path(self):
        tracker = self.world()
        self.assertEqual(set(frontier_paths(tracker, '01.04')), {'01.03', '09.01'})
        self.assertEqual(set(frontier_paths(tracker, '02.04')), {'02.03'})  # completed 02.02/02.01 omitted
        self.assertEqual([e['prerequisite'] for e in frontier_paths(tracker, '02.04')['02.03']], ['02.03'])
        self.assertEqual(set(frontier_paths(tracker, 'G05.1')), {'01.04', '02.04'})
        for root in ('01.04', '02.04', 'G05.1'):
            complete = {t for t in prerequisite_paths(tracker, root) if t != root and t not in tracker.done}
            frontier = set(frontier_paths(tracker, root))
            self.assertLessEqual(frontier, complete)
            behind = {t for f in frontier for t in prerequisite_paths(tracker, f)}
            self.assertEqual(complete, frontier | (behind & complete))  # nothing hidden

    def test_reports_mark_outside_filter_blockers_at_every_level(self):
        tracker = self.world()
        summary = tracker.milestone_status('alpha')
        self.assertEqual(summary['blocker_detail'], 'summary')
        # Members are 01.04 and 02.04 (plus the gate), so their nearest blockers
        # 01.03, 02.03 and external 09.01 are all outside the scope.
        self.assertEqual([(b['task'], b['blocked_members'], b['outside_scope']) for b in summary['blockers']],
                         [('01.03', 1, True), ('02.03', 1, True), ('09.01', 1, True)])
        self.assertEqual(summary['blocker_counts'], dict(members_blocked=3, blocking_tasks=5, outside_filter=3, outside_scope=3))
        self.assertTrue(all('path' not in b and 'member' not in b for b in summary['blockers']))
        labels = tracker.label_status(labels=['work'])
        self.assertEqual([(b['task'], b['outside_filter']) for b in labels['blockers']], [('09.01', True)])
        for detail in ('frontier', 'paths'):
            with self.subTest(detail=detail):
                labels = tracker.label_status(labels=['work'], blocker_detail=detail)
                external = [b for b in labels['blockers'] if b['task'] == '09.01']
                self.assertTrue(external and all(b['outside_filter'] for b in external))
                milestone = tracker.milestone_status('alpha', blocker_detail=detail)
                self.assertEqual(milestone['blocker_detail'], detail)
                self.assertTrue(any(b['task'] == '09.01' and b['outside_scope'] for b in milestone['blockers']))
        frontier = tracker.milestone_status('alpha', blocker_detail='frontier')['blockers']
        paths = tracker.milestone_status('alpha', blocker_detail='paths')['blockers']
        self.assertLess(len(frontier), len(paths))
        self.assertLessEqual({(b['member'], b['task']) for b in frontier}, {(b['member'], b['task']) for b in paths})

    def test_member_limit_bounds_items_and_keeps_totals(self):
        catalogue(self.root, 1, 12, labels=1)
        tracker = Tracker(self.root)
        report = tracker.label_status(labels=['area-00'], member_limit=5)
        group = next(g for g in report['groups'] if g['label'] == 'area-00')
        self.assertEqual((len(group['items']), group['items_total'], group['items_truncated']), (5, 12, True))
        self.assertEqual(group['counts']['total'], 12)
        full = next(g for g in tracker.label_status(labels=['area-00'], member_limit=None)['groups']
                    if g['label'] == 'area-00')
        self.assertEqual((len(full['items']), full['items_truncated']), (12, False))
        self.assertEqual(full['items'][:5], group['items'])
        self.assertEqual(tracker.label_status()['member_limit'], 50)

    def test_invalid_options_are_refused_everywhere(self):
        tracker = self.world()
        for call in (lambda: tracker.label_status(blocker_detail='all'), lambda: tracker.label_status(member_limit=0),
                     lambda: tracker.label_status(member_limit=True), lambda: tracker.delivery_status(blocker_detail='x'),
                     lambda: tracker.milestone_status(blocker_detail='x'), lambda: tracker.release_status(blocker_detail='x')):
            with self.assertRaises(TaskError) as caught:
                call()
            self.assertEqual(caught.exception.code, 'invalid_arguments')
        snapshot = Project(self.root).capture()
        self.assertEqual(snapshot.label_status(blocker_detail='paths').data['blocker_detail'], 'paths')
        with self.assertRaises(ApiError):
            snapshot.label_status(blocker_detail='bogus')
        for words in (('--member-limit', '3'), ('--all-members',), ('--blocker-paths',), ('--blocker-detail', 'frontier'),
                      ('--labels', '--member-limit', '0'), ('--labels', '--member-limit', '2', '--all-members'),
                      ('--labels', '--blocker-detail', 'paths', '--blocker-paths'), ('--labels', '--blocker-detail', 'all')):
            with self.subTest(words=words):
                code, _, err = cli(self.root, 'status', *words)
                self.assertEqual(code, 2, err)
        code, out, err = cli(self.root, 'status', '--labels', '--member-limit', '1')
        self.assertEqual(code, 0, err)
        self.assertIn('more members; use --member-limit N or --all-members.', out)
        self.assertIn('Blockers: 5 blocked members wait on 7 nearest blocking tasks; 0 outside the filter, 0 outside the scope.', out)
        self.assertIn('Use --blocker-detail frontier for each member\'s nearest blockers, or --blocker-paths', out)

    def test_view_configuration_accepts_only_valid_report_options(self):
        for detail in ('summary', 'frontier', 'paths'):
            valid = dict(labels='views/Labels.md', labels_filters=dict(member_limit=10, blocker_detail=detail))
            self.assertEqual(validate_settings(valid), valid)
        for bad in (dict(member_limit=0), dict(member_limit='5'), dict(blocker_detail='all')):
            with self.subTest(bad=bad), self.assertRaises(TaskError):
                validate_settings(dict(labels='views/Labels.md', labels_filters=bad))

#!/usr/bin/env python3
"""Focused task-workflow regressions over temporary catalogues and state files.

Run with: python3 scripts/test.py
These exercise scheduling, persistence and CLI outcomes; they do not assert the
wording, completion status or layout of the project's planning documents.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

from queuetie.errors import TaskError
from queuetie.tracker import Tracker, empty_state
from queuetie.storage import atomic_write
from queuetie.operations import done_task, change_state
from queuetie.catalogue import read_tasks

CLI = ['-m', 'queuetie']


def task(ident, *, requires=(), after=(), priority=100, unit=None, done=False):
    return {'id': ident, 'requires': list(requires), 'after': list(after),
            'priority': priority, 'unit': unit, 'done': done}


class CatalogueCase(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='plymux-tracker-test-')
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.git('init', '-q', '-b', 'test-main')
        self.commit('Initial fixture commit')

    def git(self, *args):
        # Fixtures must not inherit a caller's index, worktree, identity, hooks,
        # signing policy or global configuration when creating local commits.
        environment = {key: value for key, value in os.environ.items() if not key.startswith('GIT_')}
        environment.update(GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull)
        result = subprocess.run(
            ['git', '-c', 'user.name=Tracker Test', '-c', 'user.email=tracker-test@example.invalid',
             '-c', 'commit.gpgsign=false', '-c', 'core.hooksPath=/dev/null', *args],
            cwd=self.root, env=environment, text=True, capture_output=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout.strip()

    def commit(self, message='Unrelated fixture change', *, amend=False):
        arguments = ['commit', '-q', '--allow-empty', '-m', message]
        if amend:
            arguments.append('--amend')
        self.git(*arguments)
        return self.git('rev-parse', 'HEAD')

    def catalogue(self, *rows, initialize=True):
        self.rows = [dict(row) for row in rows]
        self.write_catalogue()
        if initialize:
            tasks = read_tasks(self.root / 'TASKS.md')
            self.write_state(empty_state())
            # State mutations validate the journal even before the first completion.
            (self.root / 'DONE.md').write_text('# Completed work\n', encoding='utf-8')
        return self.root

    def write_catalogue(self):
        lines = ['# Temporary workflow fixture', '']
        for row in self.rows:
            ident = row['id']
            metadata = {key: row[key] for key in ('requires', 'after', 'priority', 'unit')}
            lines += [f'<a id="todo-{ident.lower().replace(".", "-")}"></a>', '',
                      f'- [{"x" if row["done"] else " "}] **{ident} — Deliver capability {ident}**', '',
                      '<!-- task: ' + json.dumps(metadata) + ' -->', '',
                      '  1. Implement the accepted capability through its ordinary interface.', '',
                      '  2. Record focused behavior evidence before checking this task.', '']
        (self.root / 'TASKS.md').write_text('\n'.join(lines))

    def complete(self, *ids):
        for row in self.rows:
            if row['id'] in ids:
                row['done'] = True
        self.write_catalogue()

    def reopen(self, ident):
        next(row for row in self.rows if row['id'] == ident)['done'] = False
        self.write_catalogue()

    def optional_policy(self, *groups):
        (self.root / 'task-policy.json').write_text(
            json.dumps({'schema': 1, 'optional_groups': list(groups)}) + '\n')

    def write_state(self, state):
        (self.root / 'task-state.json').write_text(json.dumps(state) + '\n')

    def state(self):
        return json.loads((self.root / 'task-state.json').read_text())

    def tracker(self, **kwargs):
        return Tracker(self.root, **kwargs)

    def cli(self, *args):
        return subprocess.run([sys.executable, *CLI, '--root', str(self.root), *args],
                              text=True, capture_output=True, timeout=10)

    def assert_cli_ok(self, *args):
        result = self.cli(*args)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result

    def snapshot(self):
        return {p.name: (p.read_bytes(), p.stat().st_mtime_ns) for p in self.root.iterdir() if p.is_file()}


class DependencyTests(CatalogueCase):
    def test_strict_metadata_and_state_reject_invalid_inputs(self):
        self.catalogue(task('06.01'))
        original = (self.root / 'TASKS.md').read_text()
        valid = json.dumps({'requires': [], 'after': [], 'priority': 100, 'unit': None})
        malformed = [
            ('<!-- task: ' + valid + ' -->', '', 'exactly one'),
            (valid, '{"requires": [], "after": [], "priority": 1}', 'fields'),
            (valid, '{"requires": [], "after": [], "priority": true, "unit": null}', 'priority'),
            (valid, '{"requires": [], "after": [], "priority": -1, "unit": null}', 'priority'),
            (valid, '{"requires": "06.01", "after": [], "priority": 1, "unit": null}', 'list'),
            (valid, '{"requires": ["06.02", "06.02"], "after": [], "priority": 1, "unit": null}', 'duplicate'),
            (valid, '{"requires": [], "after": [], "priority": 1, "unit": "bad unit"}', 'unit'),
            (valid, '{"requires": [], "requires": [], "after": [], "priority": 1, "unit": null}', 'duplicate'),
            (valid, '{broken json}', 'malformed'),
        ]
        for old, new, message in malformed:
            with self.subTest(message=message, replacement=new):
                (self.root / 'TASKS.md').write_text(original.replace(old, new))
                with self.assertRaisesRegex(TaskError, message):
                    self.tracker()
        (self.root / 'TASKS.md').write_text(original)
        state = self.state()
        state['schema'] = 1
        self.write_state(state)
        with self.assertRaisesRegex(TaskError, 'schema'):
            self.tracker()
        state['schema'] = 2
        state['current'] = {'task': [], 'reason': '', 'at_commit': self.git('rev-parse', 'HEAD')}
        self.write_state(state)
        result = self.cli('plan')
        self.assertEqual(result.returncode, 2)
        self.assertIn('selection references missing task', result.stderr)
        self.assertNotIn('Traceback', result.stderr)

    def test_unknown_dependency_group_and_self_edges_fail_visibly(self):
        for dependency, message in [('06.99', 'unknown dependency 06.99'),
                                    ('G09', 'unknown gate group G09'),
                                    ('06.01', 'self dependency')]:
            with self.subTest(dependency=dependency):
                self.catalogue(task('06.01', requires=[dependency]))
                result = self.cli('check')
                self.assertEqual(result.returncode, 2)
                self.assertIn(message, result.stderr)

    def test_malformed_commit_state_fails_without_mutation(self):
        self.catalogue(task('06.01'))
        change_state(self.root, 'defer', ident='06.01', reason='Waiting for independent work', interval=5)
        original = self.state()
        for field, value in [('at_commit', 'HEAD'), ('at_commit', ['bad']),
                             ('for_commits', True), ('for_commits', 0),
                             ('history', [{'reason': 'Missing the original commit'}])]:
            with self.subTest(field=field, value=value):
                state = json.loads(json.dumps(original))
                state['deferrals']['06.01'][field] = value
                self.write_state(state)
                before = self.snapshot()
                result = self.cli('plan', '--json')
                self.assertEqual(result.returncode, 2)
                self.assertNotIn('Traceback', result.stderr)
                self.assertEqual(self.snapshot(), before)

    def test_cycle_reports_actual_edges_and_kind(self):
        self.catalogue(task('06.01', requires=['06.02']),
                       task('06.02', after=['06.03']),
                       task('06.03', requires=['06.01']))
        result = self.cli('check')
        self.assertEqual(result.returncode, 2)
        for detail in ['dependency cycle', '06.01', '06.02', '06.03', 'after', 'requires']:
            self.assertIn(detail, result.stderr)

    def test_priority_document_order_and_dependency_forecast(self):
        self.catalogue(task('06.01', requires=['06.03'], priority=0),
                       task('06.02', priority=20), task('06.03', priority=10),
                       task('06.04', priority=20), task('06.05', after=['06.04'], priority=0))
        plan = self.tracker().plan()
        self.assertEqual([r['tasks'] for r in plan['forecast']],
                         [['06.03'], ['06.01'], ['06.02'], ['06.04'], ['06.05']])
        self.assertEqual([r['ready_now'] for r in plan['forecast']], [True, False, True, True, False])
        self.assertEqual(self.assert_cli_ok('plan', '--id').stdout.strip(), '06.03')
        why = self.tracker().status('06.05')
        self.assertEqual(why['blockers'], [{'task': '06.04', 'kinds': ['after']}])

    def test_joint_unit_merges_external_dependencies_and_internal_requires(self):
        self.catalogue(task('06.01', requires=['06.02', '06.03'], unit='draft-input'),
                       task('06.02', requires=['06.01', '06.04'], unit='draft-input'),
                       task('06.03'), task('06.04'))
        tracker = self.tracker()
        self.assertEqual([x['task'] for x in tracker.status('06.01')['blockers']], ['06.03', '06.04'])
        plan = tracker.plan()
        self.assertEqual([r['tasks'] for r in plan['forecast']],
                         [['06.03'], ['06.04'], ['06.01', '06.02']])
        self.complete('06.03', '06.04')
        change_state(self.root, 'select', ident='06.02')
        self.assertEqual(self.tracker().active()['task'], '06.02')

    def test_joint_unit_cannot_hide_order_or_cross_group_conflicts(self):
        fixtures = [
            ([task('06.01', after=['06.02'], unit='pair'), task('06.02', unit='pair')], 'durable ordering'),
            ([task('06.01', unit='pair'), task('07.01', unit='pair')], 'one group'),
            ([task('06.01', unit='pair'), task('G06.1', unit='pair')], 'gate cannot'),
        ]
        for rows, message in fixtures:
            with self.subTest(message=message):
                self.catalogue(*rows)
                with self.assertRaisesRegex(TaskError, message):
                    self.tracker()

    def test_gates_include_added_children_and_final_gate_waits(self):
        self.catalogue(task('06.01', done=True), task('G06.1'), task('G06.2'),
                       task('07.01', requires=['G06']))
        self.rows.insert(1, task('06.01.1'))
        self.write_catalogue()
        tracker = self.tracker()
        self.assertIn({'task': '06.01.1', 'kinds': ['group implementation']},
                      tracker.status('G06.1')['blockers'])
        self.assertIn({'task': 'G06.1', 'kinds': ['final group gate']},
                      tracker.status('G06.2')['blockers'])
        self.assertEqual([r['tasks'] for r in tracker.plan()['forecast']],
                         [['06.01.1'], ['G06.1'], ['G06.2'], ['07.01']])
        self.assertEqual({x['task'] for x in tracker.status('07.01')['dependencies']}, {'G06.1', 'G06.2'})

    def test_completed_gate_rejects_explicit_unmet_prerequisite(self):
        self.catalogue(task('05.01', done=True),
                       task('G05.1', requires=['06.01'], done=True), task('06.01'))
        result = self.cli('check')
        self.assertEqual(result.returncode, 2)
        self.assertIn('G05.1: completed gate has unfinished members', result.stderr)
        self.assertIn('06.01', result.stderr)
        self.reopen('G05.1')
        self.assert_cli_ok('check')
        self.assertEqual(self.tracker().status('G05.1')['blockers'],
                         [{'task': '06.01', 'kinds': ['requires']}])

    def test_optional_work_is_explicit_and_never_blocks_required_work(self):
        self.optional_policy("13")
        self.catalogue(task('06.01', done=True), task('13.01'))
        self.assertEqual(self.assert_cli_ok('plan', '--id').stdout.strip(), 'no_task')
        self.assertEqual(self.assert_cli_ok('plan', '--id', '--include-optional').stdout.strip(), '13.01')
        self.assertEqual(self.cli('select', '13.01').returncode, 2)
        self.assert_cli_ok('select', '13.01', '--include-optional')
        for kind in ['requires', 'after']:
            with self.subTest(kind=kind):
                self.catalogue(task('06.01', **{kind: ['13.01']}), task('13.01'))
                with self.assertRaisesRegex(TaskError, 'required work cannot depend on optional'):
                    self.tracker(include_optional=True)


class WorkflowTests(CatalogueCase):
    def test_default_forecast_indefinite_wait_and_explicit_five_commits(self):
        self.catalogue(*(task(f'06.{i:02}') for i in range(1, 13)))
        result = self.assert_cli_ok('plan', '--json')
        self.assertEqual(len(json.loads(result.stdout)['data']['forecast']), 10)
        self.assert_cli_ok('defer', '06.01', '--reason', 'Waiting for related work to settle')
        default = self.state()['deferrals']['06.01']
        self.assertEqual(default['mode'], 'indefinite')
        self.assertNotIn('for_commits', default)
        self.assert_cli_ok('undefer', '06.01')
        self.assert_cli_ok('defer', '06.01', '--reason', 'Wait for five actual commits',
                           '--for-commits', '5')
        record = self.state()['deferrals']['06.01']
        self.assertEqual(record['mode'], 'commits')
        self.assertEqual(record['for_commits'], 5)
        self.assertEqual(record['at_commit'], self.git('rev-parse', 'HEAD'))

    def test_commits_expire_without_sync_and_reads_preserve_record(self):
        self.catalogue(task('06.01'), task('06.02'))
        change_state(self.root, 'defer', ident='06.01', reason='Finish the provider branch', interval=5)
        record = self.state()['deferrals']['06.01'].copy()
        for number in range(4):
            self.commit(f'Unrelated change {number}')
        deferral = self.tracker().deferral('06.01')
        self.assertEqual(deferral['remaining_commits'], 1)
        self.assertEqual(deferral['elapsed_commits'], 4)
        self.commit('Another unrelated change')
        before = self.snapshot()
        tracker = self.tracker()
        self.assertEqual(tracker.deferral('06.01')['state'], 'reconsider now')
        self.assertEqual(tracker.deferral('06.01')['remaining_commits'], 0)
        self.assertEqual(tracker.plan()['forecast'][0]['tasks'], ['06.01'])
        self.assertEqual(self.assert_cli_ok('plan', '--id').stdout.strip(), '06.01')
        self.assertEqual(self.state()['deferrals']['06.01'], record)
        self.assertEqual(self.snapshot(), before)

    def test_completions_and_sync_do_not_age_deferrals_without_commits(self):
        self.catalogue(task('06.01'), *(task(f'05.{i:02}') for i in range(1, 5)), task('G05.1'))
        change_state(self.root, 'defer', ident='06.01', reason='Finish the provider branch', interval=5)
        head = self.git('rev-parse', 'HEAD')
        for ident in ['05.01', '05.02', '05.03', '05.04', 'G05.1']:
            self.complete(ident)
            change_state(self.root, 'sync')
        self.reopen('05.01')
        self.reopen('G05.1')
        change_state(self.root, 'sync')
        self.complete('05.01', 'G05.1')
        change_state(self.root, 'sync')
        self.assertEqual(self.git('rev-parse', 'HEAD'), head)
        self.assertEqual(self.tracker().deferral('06.01')['remaining_commits'], 5)
        self.assertNotIn('completed_ids', self.state())
        self.assertIn('06.01', self.state()['deferrals'])

    def test_one_plan_uses_its_captured_commit_identity(self):
        self.catalogue(task('06.01'), task('06.02'))
        change_state(self.root, 'defer', ident='06.01', reason='Wait for the next integration', interval=1)
        tracker = self.tracker()
        original_head = tracker.head
        self.commit('Commit while an earlier view exists')
        self.assertEqual(tracker.plan()['head'], original_head)
        self.assertEqual(tracker.deferral('06.01')['remaining_commits'], 1)
        refreshed = self.tracker()
        self.assertNotEqual(refreshed.head, original_head)
        self.assertEqual(refreshed.deferral('06.01')['remaining_commits'], 0)

    def test_expired_deferral_renews_only_explicitly_with_history(self):
        self.catalogue(task('06.01'), task('05.01'))
        first_head = self.git('rev-parse', 'HEAD')
        change_state(self.root, 'defer', ident='06.01', reason='First rationale', interval=1)
        later_head = self.commit('Finish other work')
        before = self.state()['deferrals']['06.01'].copy()
        self.assertEqual(self.tracker().deferral('06.01')['state'], 'reconsider now')
        self.assertEqual(self.state()['deferrals']['06.01'], before)
        change_state(self.root, 'defer', ident='06.01', reason='Updated reason after review', interval=3)
        record = self.state()['deferrals']['06.01']
        self.assertEqual(record['at_commit'], later_head)
        self.assertEqual(record['history'], [{'mode': 'commits', 'reason': 'First rationale', 'at_commit': first_head, 'for_commits': 1}])
        self.assertEqual(self.tracker().deferral('06.01')['remaining_commits'], 3)

    def test_longer_interval_cli_and_explicit_undefer(self):
        self.catalogue(task('06.01'), task('06.02'))
        self.assert_cli_ok('defer', '06.01', '--reason', 'Waiting for a longer integration branch',
                           '--for-commits', '12')
        for number in range(5):
            self.commit(f'Other work {number}')
        self.assertEqual(self.tracker().deferral('06.01')['remaining_commits'], 7)
        self.assertEqual(self.state()['deferrals']['06.01']['for_commits'], 12)
        self.assert_cli_ok('undefer', '06.01')
        self.assertIsNone(self.tracker().deferral('06.01'))
        self.assertEqual(self.assert_cli_ok('plan', '--id').stdout.strip(), '06.01')
        for value in ['0', '-1']:
            result = self.cli('defer', '06.01', '--reason', 'Invalid duration', '--for-commits', value)
            self.assertNotEqual(result.returncode, 0)
            self.assertIsNone(self.tracker().deferral('06.01'))

    def test_explicit_undefer_can_clean_completed_and_disabled_optional_records(self):
        self.optional_policy("13")
        self.catalogue(task('06.01'), task('13.01'))
        change_state(self.root, 'defer', ident='06.01', reason='Reconsider after other work', interval=5)
        change_state(self.root, 'defer', ident='13.01', reason='Optional follow-up later', include_optional=True, interval=5)
        self.complete('06.01')
        change_state(self.root, 'sync')
        self.assertEqual(set(self.state()['deferrals']), {'06.01', '13.01'})
        self.assert_cli_ok('undefer', '06.01')
        self.assert_cli_ok('undefer', '13.01')
        self.assertEqual(self.state()['deferrals'], {})

    def test_forecast_never_assumes_task_completions_are_commits(self):
        self.catalogue(task('06.01', priority=0), task('05.01'), task('G05.1'))
        change_state(self.root, 'defer', ident='06.01', reason='Let the provider gate finish', interval=2)
        before = self.snapshot()
        plan = self.tracker().plan()
        self.assertEqual([r['tasks'] for r in plan['forecast']], [['05.01'], ['G05.1'], ['06.01']])
        fallback = plan['forecast'][-1]
        self.assertEqual(fallback['deferrals'][0]['state'], 'deferred')
        self.assertEqual(fallback['deferrals'][0]['remaining_commits'], 2)
        self.assertTrue(fallback['fallback'])
        self.assertFalse(fallback['ready_now'])
        self.assertEqual(plan['deferred'][0]['remaining_commits'], 2)
        self.assertEqual(self.snapshot(), before)

    def test_short_forecast_fills_with_soonest_expiry_without_bypassing_dependencies(self):
        self.catalogue(task('06.01', priority=0, requires=['06.04']), task('06.02', priority=1),
                       task('06.03', priority=2), task('06.04', priority=3),
                       task('06.05', requires=['06.01']))
        change_state(self.root, 'defer', ident='06.01', reason='Reconsider earliest', interval=2)
        change_state(self.root, 'defer', ident='06.02', reason='Reconsider later', interval=8)
        change_state(self.root, 'defer', ident='06.04', reason='Dependency needs more time', interval=5)
        plan = self.tracker().plan(4)
        self.assertEqual([r['tasks'] for r in plan['forecast']],
                         [['06.03'], ['06.01'], ['06.04'], ['06.02']])
        self.assertFalse(plan['forecast'][0]['fallback'])
        for row in plan['forecast'][1:]:
            self.assertTrue(row['fallback'])
            self.assertFalse(row['ready_now'])
        self.assertEqual(plan['forecast'][1]['blockers'], [{'task': '06.04', 'kinds': ['requires']}])
        self.assertEqual(plan['forecast'][2]['blockers'], [])
        self.assertNotIn(['06.05'], [r['tasks'] for r in self.tracker().plan(10)['forecast']])
        with self.assertRaisesRegex(TaskError, 'unmet prerequisites'):
            change_state(self.root, 'select', ident='06.01', reason='Visibility does not bypass dependency')
        with self.assertRaisesRegex(TaskError, 'deferral'):
            change_state(self.root, 'select', ident='06.04', reason='Visibility does not clear deferral')

    def test_full_non_deferred_forecast_does_not_include_deferred_filler(self):
        self.catalogue(task('06.01'), task('06.02'), task('06.03'), task('06.04'))
        change_state(self.root, 'defer', ident='06.01', reason='Other work is more important', interval=1)
        plan = self.tracker().plan(2)
        self.assertEqual([r['tasks'] for r in plan['forecast']], [['06.02'], ['06.03']])
        self.assertFalse(any(row['fallback'] for row in plan['forecast']))
        self.assertIn('06.01', [row['task'] for row in plan['deferred']])

    def test_joint_unit_filler_uses_latest_member_expiry(self):
        self.catalogue(task('06.01', unit='joint'), task('06.02', unit='joint'),
                       task('06.03'), task('06.04'))
        change_state(self.root, 'defer', ident='06.01', reason='First member needs time', interval=1)
        change_state(self.root, 'defer', ident='06.02', reason='Second member needs longer', interval=8)
        change_state(self.root, 'defer', ident='06.03', reason='Independent work can resurface sooner', interval=5)
        plan = self.tracker().plan()
        self.assertEqual([r['tasks'] for r in plan['forecast']], [['06.04'], ['06.03'], ['06.01', '06.02']])
        self.assertTrue(plan['forecast'][-1]['fallback'])

    def test_first_parent_merge_counts_once_and_amended_anchor_resurfaces(self):
        self.catalogue(task('06.01'), task('06.02'))
        change_state(self.root, 'defer', ident='06.01', reason='Wait for more integrated work', interval=4)
        self.git('checkout', '-q', '-b', 'side')
        for number in range(3):
            self.commit(f'Side branch change {number}')
        self.git('checkout', '-q', 'test-main')
        self.git('merge', '-q', '--no-ff', 'side', '-m', 'Integrate side branch')
        deferral = self.tracker().deferral('06.01')
        self.assertEqual(deferral['elapsed_commits'], 1)
        self.assertEqual(deferral['remaining_commits'], 3)
        change_state(self.root, 'defer', ident='06.01', reason='Reconsidered after merge', interval=4)
        record = self.state()['deferrals']['06.01'].copy()
        amended = self.commit('Rewrite merge message', amend=True)
        self.assertNotEqual(amended, record['at_commit'])
        before = self.snapshot()
        deferral = self.tracker().deferral('06.01')
        self.assertEqual(deferral['state'], 'reconsider now')
        self.assertEqual(deferral['remaining_commits'], 0)
        self.assertTrue(deferral['history_note'])
        self.assertEqual(self.state()['deferrals']['06.01'], record)
        self.assertEqual(self.snapshot(), before)

    def test_plan_next_ready_why_and_check_are_read_only(self):
        self.catalogue(task('06.01'), task('06.02'))
        change_state(self.root, 'defer', ident='06.01', reason='Related change pending', interval=5)
        before = self.snapshot()
        for args in [('plan', '--json'), ('plan', '--id'), ('plan', '--ready'), ('status', '06.01'), ('check',)]:
            with self.subTest(args=args):
                self.assert_cli_ok(*args)
                self.assertEqual(self.snapshot(), before)

    def test_all_ready_deferred_is_reconsideration_not_completion(self):
        self.catalogue(task('06.01'), task('06.02', requires=['06.01']))
        change_state(self.root, 'defer', ident='06.01', reason='Need to reassess priority', interval=5)
        result = self.cli('plan', '--id')
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout.strip(), '06.01')
        self.assertNotIn('no_task', result.stdout)
        self.assertTrue(result.stderr.strip())
        machine_result = self.cli('plan', '--id', '--json')
        self.assertEqual(machine_result.returncode, 0)
        machine_plan = json.loads(machine_result.stdout)['data']
        self.assertEqual([row['tasks'] for row in machine_plan['forecast']], [['06.01']])
        self.assertTrue(machine_plan['forecast'][0]['fallback'])
        self.assertEqual(machine_plan['pending_tasks'], 2)
        plan = json.loads(self.assert_cli_ok('plan', '--json').stdout)['data']
        self.assertEqual([row['tasks'] for row in plan['forecast']], [['06.01']])
        self.assertTrue(plan['forecast'][0]['fallback'])
        self.assertFalse(plan['forecast'][0]['ready_now'])
        self.assertEqual(plan['pending_tasks'], 2)
        with self.assertRaisesRegex(TaskError, 'deferral'):
            change_state(self.root, 'select', ident='06.01')
        change_state(self.root, 'undefer', ident='06.01')
        self.assertEqual(self.assert_cli_ok('plan', '--id').stdout.strip(), '06.01')

    def test_selection_override_reason_dependencies_and_retry_history(self):
        self.catalogue(task('06.01'), task('06.02'), task('06.03', after=['06.01']))
        with self.assertRaisesRegex(TaskError, 'requires a brief reason'):
            change_state(self.root, 'select', ident='06.02')
        with self.assertRaisesRegex(TaskError, 'unmet prerequisites'):
            change_state(self.root, 'select', ident='06.03', reason='Preference cannot override a dependency')
        change_state(self.root, 'select', ident='06.02', reason='Shares the active implementation interface')
        self.assertEqual(self.tracker().plan()['current']['task'], '06.02')
        self.assertEqual(self.state()['current']['at_commit'], self.git('rev-parse', 'HEAD'))
        self.assertEqual(self.tracker().plan()['forecast'][0]['tasks'], ['06.02'])
        change_state(self.root, 'select', ident='06.02', reason='Shares the active implementation interface')
        self.assertEqual(len(self.state()['selections']), 1)
        self.complete('06.02')
        change_state(self.root, 'sync')
        self.assertIsNone(self.state()['current'])
        self.assertEqual(self.assert_cli_ok('plan', '--id').stdout.strip(), '06.01')

    def test_active_checkpoint_is_not_adopted_or_modified(self):
        self.catalogue(task('06.01', priority=0), task('06.02', priority=100))
        checkpoint = self.root / '.codette_checkpoint.json'
        checkpoint.write_text(json.dumps({'phase': 'keep_going', 'current_task_id': '06.02'}))
        before = checkpoint.read_bytes()
        plan = self.tracker().plan()
        self.assertIsNone(plan['current'])
        self.assertEqual(plan['forecast'][0]['tasks'], ['06.01'])
        change_state(self.root, 'select', ident='06.01')
        self.assertEqual(self.tracker().active()['task'], '06.01')
        change_state(self.root, 'defer', ident='06.02', reason='Independent work', interval=5)
        change_state(self.root, 'select', clear=True)
        change_state(self.root, 'sync')
        self.assertEqual(checkpoint.read_bytes(), before)

    def test_unknown_foreign_checkpoint_is_ignored_without_silent_reselection(self):
        self.catalogue(task('06.01'))
        (self.root / '.codette_checkpoint.json').write_text(
            json.dumps({'phase': 'initial', 'current_task_id': '06.99'}))
        before = self.snapshot()
        result = self.assert_cli_ok('plan', '--json')
        self.assertIsNone(json.loads(result.stdout)['data']['current'])
        self.assertEqual(self.snapshot(), before)

    def test_foreign_checkpoint_contents_cannot_opt_in_to_task_ownership(self):
        self.catalogue(task('06.01'))
        path = self.root / '.codette_checkpoint.json'
        cases = [[], None, {}, {'phase': 'not-a-runner-phase', 'current_task_id': '06.01'},
                 {'phase': None, 'current_task_id': '06.01'}, {'phase': 'initial'},
                 {'phase': 'keep_going', 'current_task_id': ''},
                 {'phase': 'is_done', 'current_task_id': 1},
                 {'phase': 'derive_task_id', 'current_task_id': None}]
        for value in cases:
            with self.subTest(checkpoint=value):
                path.write_text(json.dumps(value))
                before = self.snapshot()
                result = self.assert_cli_ok('plan', '--json')
                self.assertIsNone(json.loads(result.stdout)['data']['current'])
                self.assertEqual(self.snapshot(), before)

    def test_compare_detects_title_only_changes_and_preserves_inputs(self):
        self.catalogue(task('06.01'))
        incoming = self.root / 'incoming.md'
        incoming.write_text((self.root / 'TASKS.md').read_text())
        unchanged = self.assert_cli_ok('compare', str(incoming))
        self.assertEqual(json.loads(unchanged.stdout)['definition_changes'], [])
        incoming.write_text(incoming.read_text().replace('Deliver capability 06.01', 'Deliver revised capability'))
        before = self.snapshot()
        changed = self.cli('compare', str(incoming))
        self.assertEqual(changed.returncode, 1)
        result = json.loads(changed.stdout)
        self.assertEqual(result['definition_changes'], ['06.01'])
        self.assertEqual(result['state_changes'], [])
        self.assertEqual(self.snapshot(), before)

    def test_generated_view_removes_completed_entries_keeps_canonical_definition(self):
        self.optional_policy("13")
        self.catalogue(task('06.01'), task('06.02'), task('13.01'))
        change_state(self.root, 'sync')
        self.complete('06.01')
        change_state(self.root, 'sync')
        view = (self.root / 'TODO.md').read_text()
        self.assertNotIn('TASKS.md#todo-06-01', view)
        self.assertIn('TASKS.md#todo-06-02', view)
        self.assertIn('TASKS.md#todo-13-01', view)
        self.assertIn('- [x] **06.01', (self.root / 'TASKS.md').read_text())
        self.assert_cli_ok('check', '--generated')
        self.complete('06.02')
        self.assertEqual(self.cli('check', '--generated').returncode, 2)
        self.assert_cli_ok('sync')
        self.assert_cli_ok('check', '--generated')


class PersistenceTests(CatalogueCase):
    def test_failed_atomic_publication_preserves_previous_file_and_cleans_temp(self):
        path = self.root / 'state.json'
        atomic_write(path, '{"generation": 1}\n')
        with mock.patch('queuetie.storage.os.replace', side_effect=OSError('injected publication failure')):
            with self.assertRaisesRegex(OSError, 'injected'):
                atomic_write(path, '{"generation": 2}\n')
        self.assertEqual(json.loads(path.read_text()), {'generation': 1})
        self.assertEqual({entry.name for entry in self.root.iterdir()}, {'.git', path.name})

    def test_invalid_first_init_does_not_publish_state_or_generated_view(self):
        for rows in [[task('06.01', requires=['06.99'])],
                     [task('06.01', requires=['06.02']), task('06.02', requires=['06.01'])]]:
            with self.subTest(rows=rows):
                self.catalogue(*rows, initialize=False)
                result = self.cli('init')
                self.assertEqual(result.returncode, 2)
                self.assertFalse((self.root / 'task-state.json').exists())
                self.assertFalse((self.root / 'TODO.md').exists())
        self.catalogue(task('06.01'), initialize=False)
        (self.root / '.codette_checkpoint.json').write_text('[]')
        self.assert_cli_ok('init')
        self.assertEqual((self.root / '.codette_checkpoint.json').read_text(), '[]')
        self.assertTrue((self.root / 'task-state.json').exists())
        self.assertTrue((self.root / 'TODO.md').exists())

    def test_init_initializes_once_and_concurrent_deferrals_do_not_lose_updates(self):
        self.catalogue(*(task(f'06.{i:02}') for i in range(1, 9)), initialize=False)
        self.assert_cli_ok('init')
        observed_schema = self.state()['schema']
        self.assertEqual(observed_schema, 2)
        processes = [subprocess.Popen(
            [sys.executable, *CLI, '--root', str(self.root), 'defer', f'06.{i:02}',
             '--reason', f'Review independent prerequisite {i}'],
            text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE) for i in range(1, 9)]
        def stop_children():
            for process in processes:
                if process.poll() is None:
                    process.kill()
                process.communicate(timeout=2)
        self.addCleanup(stop_children)
        # A hang guard, not a throughput assertion: concurrent builds on this
        # shared host can delay Python startup and filesystem synchronization.
        deadline = time.monotonic() + 30
        while any(process.poll() is None for process in processes):
            if time.monotonic() >= deadline:
                waiting = []
                for process in processes:
                    if process.poll() is None:
                        proc = Path('/proc') / str(process.pid)
                        try:
                            wait = (proc / 'wchan').read_text().strip()
                        except OSError:
                            wait = 'unavailable'
                        waiting.append(f'{process.pid}:{wait}')
                self.fail('concurrent state updates timed out; unfinished PID:wait-channel ' + ', '.join(waiting))
            # A reader must always see complete JSON, even while writers publish.
            state = json.loads((self.root / 'task-state.json').read_text())
            # The first explicit wait upgrades schema 2 to tagged-wait schema 6.
            # Every concurrent observation must be valid and never downgrade.
            self.assertIn(state['schema'], (2, 6))
            self.assertGreaterEqual(state['schema'], observed_schema)
            observed_schema = state['schema']
            self.tracker(state=state)
            time.sleep(0.005)
        for process in processes:
            stdout, stderr = process.communicate(timeout=1)
            self.assertEqual(process.returncode, 0, stderr or stdout)
        self.assertEqual(self.state()['schema'], 6)
        self.assertEqual(set(self.state()['deferrals']), {f'06.{i:02}' for i in range(1, 9)})
        self.assertNotIn('completed_ids', self.state())
        self.assert_cli_ok('check', '--generated')
        self.assertEqual((self.root / 'TODO.md').read_text(), self.tracker().markdown())


class TaskContextTests(CatalogueCase):
    def test_show_includes_blocked_joint_definitions_links_and_group_context_without_writes(self):
        self.catalogue(task('06.01', requires=['06.02', '05.01'], unit='editor'),
                       task('06.02', requires=['06.01'], unit='editor'), task('05.01'))
        path = self.root / 'TASKS.md'
        contents = path.read_text().replace(
            '# Temporary workflow fixture',
            '# Temporary workflow fixture\n\n## 06 — Editable clients\n\n'
            'Prerequisites: consume [the provider contract](doc/provider.md).')
        contents = contents.replace(
            '  1. Implement the accepted capability through its ordinary interface.',
            '  1. Follow [the editing contract](doc/editing.md#dispatch) and '
            '[the provider contract](doc/provider.md).', 1)
        path.write_text(contents)
        change_state(self.root, 'defer', ident='06.02', reason='Finish the provider first', interval=5)
        before = self.snapshot()
        shown = self.tracker().status('06.01', context=True)
        self.assertEqual(shown['task'], '06.01')
        self.assertEqual(shown['head'], self.git('rev-parse', 'HEAD'))
        self.assertEqual(shown['unit'], 'unit:editor')
        self.assertEqual([member['task'] for member in shown['members']], ['06.01', '06.02'])
        for member in shown['members']:
            self.assertEqual(member['definition'], self.tracker().tasks[member['task']].body)
        self.assertEqual(shown['blockers'], [{'task': '05.01', 'kinds': ['requires']}])
        self.assertEqual(shown['deferrals'][0]['reason'], 'Finish the provider first')
        self.assertIn('Prerequisites:', json.dumps(shown['group_context']))
        self.assertIn({'label': 'the editing contract', 'target': 'doc/editing.md#dispatch'}, shown['documents'])
        self.assertIn({'label': 'the provider contract', 'target': 'doc/provider.md'}, shown['documents'])
        machine = json.loads(self.assert_cli_ok('status', '--context', '06.01', '--json').stdout)['data']
        self.assertEqual(machine, shown)
        human = self.assert_cli_ok('status', '--context', '06.01').stdout
        for detail in ['06.01', '06.02', '05.01', 'doc/editing.md#dispatch', 'Prerequisites:']:
            self.assertIn(detail, human)
        self.assertEqual(self.snapshot(), before)

    def test_show_disabled_optional_and_completed_tasks_and_unknown_id_are_read_only(self):
        self.optional_policy("13")
        self.catalogue(task('06.01', done=True), task('13.01'))
        before = self.snapshot()
        optional = json.loads(self.assert_cli_ok('status', '--context', '13.01', '--json').stdout)['data']
        self.assertFalse(optional['members'][0]['enabled'])
        completed = json.loads(self.assert_cli_ok('status', '--context', '06.01', '--json').stdout)['data']
        self.assertTrue(completed['members'][0]['complete'])
        result = self.cli('status', '--context', '06.99')
        self.assertEqual(result.returncode, 2)
        self.assertIn('unknown task', result.stderr)
        self.assertEqual(self.snapshot(), before)


class CompletionTests(CatalogueCase):
    def evidence(self, body='- Verified the accepted behavior with a focused reproducer.\n', name='evidence.md'):
        path = self.root / name
        path.write_text(body, encoding='utf-8')
        return path

    def workflow_bytes(self):
        return {name: (self.root / name).read_bytes() if (self.root / name).exists() else None
                for name in ['TASKS.md', 'DONE.md', 'task-state.json', 'TODO.md', '.codette_checkpoint.json']}

    def test_complete_preserves_catalogue_bytes_records_evidence_and_refreshes_view(self):
        self.catalogue(task('06.01'), task('06.02'))
        evidence = self.evidence('- `focused-check` passed; output was café.\n')
        change_state(self.root, 'defer', ident='06.02', reason='Independent work needs review', interval=5)
        change_state(self.root, 'select', ident='06.01')
        catalogue = self.root / 'TASKS.md'
        catalogue.write_bytes(catalogue.read_bytes().replace(b'\n', b'\r\n'))
        before = catalogue.read_bytes()
        record = self.state()['deferrals'].copy()
        updated = done_task(self.root, '06.01', message_file=evidence)
        self.assertIsInstance(updated, Tracker)
        self.assertEqual((self.root / 'TASKS.md').read_bytes(),
                         before.replace(b'- [ ] **06.01', b'- [x] **06.01', 1))
        self.assertTrue(updated.tasks['06.01'].done)
        self.assertFalse(updated.tasks['06.02'].done)
        done = (self.root / 'DONE.md').read_text()
        self.assertIn(evidence.read_text().strip(), done)
        self.assertIn('TASKS.md#todo-06-01', done)
        self.assertIsNone(self.state()['current'])
        self.assertEqual(self.state()['deferrals'], record)
        self.assertEqual((self.root / 'TODO.md').read_text(), updated.markdown())
        self.assert_cli_ok('check', '--generated')
        self.assertNotIn('TASKS.md#todo-06-01', (self.root / 'TODO.md').read_text())

    def test_complete_rejects_missing_empty_and_invalid_utf8_evidence_without_mutations(self):
        self.catalogue(task('06.01'))
        missing = self.root / 'missing.md'
        empty = self.evidence(' \n\t\n', 'empty.md')
        invalid = self.root / 'invalid.md'
        invalid.write_bytes(b'\xff\xfe')
        directory = self.root / 'directory'
        directory.mkdir()
        for evidence in [missing, empty, invalid, directory]:
            with self.subTest(evidence=evidence.name):
                before = self.workflow_bytes()
                result = self.cli('done', '06.01', '--message-file', str(evidence))
                self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                self.assertNotIn('Traceback', result.stderr)
                self.assertEqual(self.workflow_bytes(), before)

    def test_complete_rejects_unknown_disabled_optional_and_unmet_dependencies(self):
        self.optional_policy("13")
        for kind in ['requires', 'after']:
            with self.subTest(kind=kind):
                self.catalogue(task('06.01', **{kind: ['06.02']}), task('06.02'), task('13.01'))
                evidence = self.evidence()
                for ident, message in [('06.01', 'unmet prerequisites'),
                                       ('13.01', 'optional'), ('06.99', 'unknown task')]:
                    before = self.workflow_bytes()
                    result = self.cli('done', ident, '--message-file', str(evidence))
                    self.assertEqual(result.returncode, 2)
                    self.assertIn(message, result.stderr)
                    self.assertEqual(self.workflow_bytes(), before)
        self.assert_cli_ok('done', '13.01', '--message-file', str(evidence), '--include-optional')
        self.assertTrue(self.tracker().tasks['13.01'].done)

    def test_complete_joint_members_ignores_internal_edges_but_guards_external_and_gate_edges(self):
        self.catalogue(task('06.01', requires=['06.02', '05.01'], unit='pair'),
                       task('06.02', requires=['06.01'], unit='pair'),
                       task('05.01'), task('G06.1'), task('G06.2'))
        evidence = self.evidence()
        for ident in ['06.01', '06.02', 'G06.1', 'G06.2']:
            before = self.workflow_bytes()
            with self.assertRaisesRegex(TaskError, 'unmet prerequisites'):
                done_task(self.root, ident, message_file=evidence)
            self.assertEqual(self.workflow_bytes(), before)
        done_task(self.root, '05.01', message_file=evidence)
        done_task(self.root, '06.01', message_file=evidence)
        self.assertTrue(self.tracker().tasks['06.01'].done)
        self.assertFalse(self.tracker().tasks['06.02'].done)
        with self.assertRaisesRegex(TaskError, 'unmet prerequisites'):
            done_task(self.root, 'G06.1', message_file=evidence)
        done_task(self.root, '06.02', message_file=evidence)
        with self.assertRaisesRegex(TaskError, 'unmet prerequisites'):
            done_task(self.root, 'G06.2', message_file=evidence)
        done_task(self.root, 'G06.1', message_file=evidence)
        done_task(self.root, 'G06.2', message_file=evidence)
        self.assert_cli_ok('check', '--generated')

    def test_complete_preserves_existing_evidence_retries_once_and_appends_reopened_evidence(self):
        self.catalogue(task('06.01'))
        existing = ('# Completed work\n\n<a id="todo-06-01"></a>\n'
                    '## 06.01 — Deliver capability 06.01\n\n'
                    'Canonical task: [06.01](TASKS.md#todo-06-01).\n\n'
                    'Earlier implementation evidence is retained verbatim.\n')
        (self.root / 'DONE.md').write_text(existing)
        first = self.evidence('- First repaired behavior passed its reproducer.\n')
        done_task(self.root, '06.01', message_file=first)
        once = (self.root / 'DONE.md').read_text()
        self.assertTrue(once.startswith(existing))
        self.assertEqual(once.count(first.read_text().strip()), 1)
        self.assertEqual(once.count('<a id="todo-06-01"></a>'), 1)
        self.assertEqual(once.count('## 06.01 —'), 1)
        done_task(self.root, '06.01', message_file=first)
        self.assertEqual((self.root / 'DONE.md').read_text(), once)
        other = self.evidence('- Additional repair passed after task reopening.\n', 'other.md')
        before = self.workflow_bytes()
        with self.assertRaises(TaskError):
            done_task(self.root, '06.01', message_file=other)
        self.assertEqual(self.workflow_bytes(), before)
        self.reopen('06.01')
        done_task(self.root, '06.01', message_file=other)
        done = (self.root / 'DONE.md').read_text()
        self.assertTrue(done.startswith(once))
        self.assertEqual(done.count(first.read_text().strip()), 1)
        self.assertEqual(done.count(other.read_text().strip()), 1)
        self.assertEqual(done.count('<a id="todo-06-01"></a>'), 1)
        self.assertEqual(done.count('## 06.01 —'), 1)
        done_task(self.root, '06.01', message_file=other)
        self.assertEqual((self.root / 'DONE.md').read_text(), done)

    def test_complete_appends_inside_existing_section_without_changing_other_evidence(self):
        self.catalogue(task('06.01'), task('06.02', done=True))
        earlier = ('# Completed work\n\n<a id="todo-06-01"></a>\n'
                   '## 06.01 — Deliver capability 06.01\n\n'
                   'Original accepted evidence.\n\n### Focused cases\n\n'
                   'These existing cases must remain unchanged.\n\n')
        later = ('<a id="todo-06-02"></a>\n'
                 '## 06.02 — Deliver capability 06.02\n\n'
                 'Other task evidence must remain exactly where it was.\n')
        (self.root / 'DONE.md').write_text(earlier + later)
        evidence = self.evidence('- Newly repaired first-task behavior.\n')
        done_task(self.root, '06.01', message_file=evidence)
        done = (self.root / 'DONE.md').read_text()
        self.assertTrue(done.startswith(earlier))
        self.assertTrue(done.endswith(later))
        self.assertLess(done.index(evidence.read_text().strip()), done.index('<a id="todo-06-02"></a>'))
        done_task(self.root, '06.01', message_file=evidence)
        self.assertEqual((self.root / 'DONE.md').read_text(), done)

    def test_completion_retry_rejects_changed_record_without_falsely_certifying_evidence(self):
        self.catalogue(task('06.01'))
        evidence = self.evidence('- Original check actually passed.\n')
        done_task(self.root, '06.01', message_file=evidence)
        path = self.root / 'DONE.md'
        path.write_text(path.read_text().replace('Original check actually passed.',
                                                'A different check was not run.'))
        before = self.workflow_bytes()
        with self.assertRaisesRegex(TaskError, 'altered'):
            done_task(self.root, '06.01', message_file=evidence)
        self.assertEqual(self.workflow_bytes(), before)

    def test_complete_keeps_completed_task_deferral_and_other_selection(self):
        self.catalogue(task('06.01'), task('06.02'))
        change_state(self.root, 'defer', ident='06.01', reason='Retain this historical rationale', interval=5)
        for number in range(5):
            self.commit(f'Allow deferred work to resurface {number}')
        change_state(self.root, 'select', ident='06.02', reason='Independent work is also in progress')
        state = self.state()
        done_task(self.root, '06.01', message_file=self.evidence())
        self.assertEqual(self.state()['current'], state['current'])
        self.assertEqual(self.state()['deferrals'], state['deferrals'])
        self.assertEqual(self.state()['selections'], state['selections'])

    def test_complete_ignores_foreign_checkpoint_even_for_its_own_joint_members(self):
        self.catalogue(task('06.01', unit='pair'), task('06.02', unit='pair'), task('06.03'))
        checkpoint = self.root / '.codette_checkpoint.json'
        checkpoint.write_text(json.dumps({'phase': 'move_to_done', 'current_task_id': '06.01'}))
        evidence = self.evidence()
        before = checkpoint.read_bytes()
        for ident in ['06.03', '06.02', '06.01']:
            with self.subTest(ident=ident):
                done_task(self.root, ident, message_file=evidence)
                self.assertEqual(checkpoint.read_bytes(), before)
        self.assertTrue(all(t.done for t in self.tracker().tasks.values()))

    def test_interrupted_completion_is_evidence_first_and_same_file_retry_converges(self):
        # Completion now publishes intent before journal/catalogue, then commits
        # the state and finally TODO. Exercise BOTH state writes independently.
        boundaries = [('intent', 'task-state.json', 1), ('journal', 'DONE.md', 1),
                      ('catalogue', 'TASKS.md', 1), ('commit-state', 'task-state.json', 2),
                      ('view', 'TODO.md', 1)]
        for boundary, target, occurrence in boundaries:
            with self.subTest(boundary=boundary):
                self.catalogue(task('06.01'), task('06.02'))
                (self.root / 'TODO.md').unlink(missing_ok=True)
                change_state(self.root, 'select', ident='06.01')
                evidence = self.evidence(f'- Verified interruption recovery at {boundary}.\n')
                before = self.workflow_bytes()
                writes = []

                def publish(path, text):
                    writes.append(path.name)
                    if path.name == target and writes.count(target) == occurrence:
                        raise OSError(f'injected {boundary} publication failure')
                    atomic_write(path, text)

                with mock.patch('queuetie.operations.atomic_write', side_effect=publish):
                    with self.assertRaisesRegex((OSError, TaskError), f'injected {boundary}'):
                        done_task(self.root, '06.01', message_file=evidence)
                self.assertEqual(writes.count(target), occurrence)
                if boundary == 'intent':
                    self.assertEqual(self.workflow_bytes(), before)
                else:
                    pending = self.state()['pending_completion']
                    self.assertEqual(pending is not None, boundary != 'view')
                    if pending is not None:
                        self.assertEqual(pending['task'], '06.01')
                        self.assertEqual(pending['payload'], evidence.read_text())
                if boundary in ('intent', 'journal', 'catalogue'):
                    self.assertEqual((self.root / 'TASKS.md').read_bytes(), before['TASKS.md'])
                else:
                    self.assertTrue(read_tasks(self.root / 'TASKS.md')['06.01'].done)
                if boundary in ('intent', 'journal'):
                    self.assertEqual((self.root / 'DONE.md').read_bytes(), before['DONE.md'])
                else:
                    self.assertEqual((self.root / 'DONE.md').read_text().count(evidence.read_text().strip()), 1)
                done_task(self.root, '06.01', message_file=evidence)
                self.assertTrue(self.tracker().tasks['06.01'].done)
                self.assertIsNone(self.state()['current'])
                self.assertIsNone(self.state()['pending_completion'])
                self.assertEqual(len(self.state()['completions']['06.01']), 1)
                self.assertEqual((self.root / 'DONE.md').read_text().count(evidence.read_text().strip()), 1)
                self.assert_cli_ok('check', '--generated')

    def test_concurrent_independent_completions_preserve_each_evidence_and_checkbox(self):
        self.catalogue(*(task(f'06.{number:02}') for number in range(1, 5)))
        paths = [self.evidence(f'- Distinct focused evidence for 06.{number:02}.\n', f'evidence-{number}.md')
                 for number in range(1, 5)]
        processes = [subprocess.Popen(
            [sys.executable, *CLI, '--root', str(self.root), 'done', f'06.{number:02}',
             '--message-file', str(evidence)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            for number, evidence in enumerate(paths, 1)]
        def stop_children():
            for process in processes:
                if process.poll() is None:
                    process.kill()
                process.communicate(timeout=2)
        self.addCleanup(stop_children)
        for process in processes:
            stdout, stderr = process.communicate(timeout=30)
            self.assertEqual(process.returncode, 0, stderr or stdout)
        tracker = self.tracker()
        self.assertTrue(all(task.done for task in tracker.tasks.values()))
        done = (self.root / 'DONE.md').read_text()
        for number, evidence in enumerate(paths, 1):
            self.assertEqual(done.count(evidence.read_text().strip()), 1)
            self.assertEqual(done.count(f'<a id="todo-06-{number:02}"></a>'), 1)
        self.assert_cli_ok('check', '--generated')


if __name__ == '__main__':
    unittest.main()

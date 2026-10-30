"""Cheap revision probes and bounded, causal change reports (45.01)."""
from datetime import date, datetime, timedelta, timezone
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock

from queuetie.api import ApiError, ChangeReport, Project
from queuetie.storage import atomic_write

SOURCE = Path(__file__).resolve().parents[1]
ENV = dict(os.environ, PYTHONPATH=str(SOURCE / 'src'), PYTHONDONTWRITEBYTECODE='1')


def files(root):
    return {str(p.relative_to(root)): (p.read_bytes(), p.stat().st_mtime_ns)
            for p in root.rglob('*') if p.is_file()}


def without_cursor(data):
    return {key: value for key, value in data.items() if key != 'cursor'}


class ChangeReportTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix='qt 45.01 ')
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve() / 'project'
        self.project = Project(self.root)
        self.project.command('initialize')
        self.project.command('add_task', dict(ident='01.01', title='First'))
        self.project.command('add_task', dict(ident='01.02', title='Second', requires=['01.01']))

    def cli(self, *args, code=0):
        result = subprocess.run([sys.executable, '-m', 'queuetie', '--root', str(self.root), *args, '--json'],
                                capture_output=True, text=True, env=ENV, timeout=60)
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return json.loads(result.stdout if code == 0 else result.stderr)

    def command(self, name, **arguments):
        return self.project.command(name, arguments)

    def rows(self, report):
        return {row['task']: row for row in report.data['tasks']}

    def test_unchanged_probe_refresh_and_report_do_not_rebuild_the_catalogue(self):
        snapshot = self.project.capture()
        cursor = self.project.probe().data['cursor']
        before = files(self.root)
        with mock.patch('queuetie.tracker.Tracker.__init__', side_effect=AssertionError('tracker rebuilt')), \
             mock.patch('queuetie.tracker.read_tasks', side_effect=AssertionError('catalogue parsed')), \
             mock.patch('queuetie.state_storage.decode_state', side_effect=AssertionError('unchanged state decoded')):
            probe = self.project.probe()
            self.assertEqual(probe.revision, snapshot.revision)
            self.assertIs(self.project.refresh(snapshot), snapshot)
            report = self.project.changes(snapshot)
            self.assertIsInstance(report, ChangeReport)
            self.assertIs(report.snapshot, snapshot)
            self.assertEqual((report.changed, report.precision, report.data['queries']), (False, 'unchanged', []))
            self.assertEqual(self.project.changes(cursor).precision, 'unchanged')
        self.assertEqual(files(self.root), before)
        cli = self.cli('revision', '--since', cursor)['data']
        self.assertEqual(cli['revision'], snapshot.revision)
        self.assertEqual(cli['changes']['precision'], 'unchanged')
        self.assertEqual(files(self.root), before)

    def test_reused_probe_reads_exact_bytes_and_refuses_missing_or_corrupt_state(self):
        original = self.project.probe()
        state = self.root / 'task-state.json'
        raw, stamp = state.read_bytes(), state.stat()
        # Same size and restored mtime must not hide changed bytes or an error.
        broken = raw.replace(b'{', b'[', 1)
        self.assertEqual(len(raw), len(broken))
        state.write_bytes(broken)
        os.utime(state, ns=(stamp.st_atime_ns, stamp.st_mtime_ns))
        with self.assertRaises(ApiError):
            self.project.probe()
        replacement = self.root / 'replacement'
        replacement.write_bytes(raw)
        os.utime(replacement, ns=(stamp.st_atime_ns, stamp.st_mtime_ns))
        replacement.replace(state)
        self.assertEqual(self.project.probe().data, original.data)
        state.rename(replacement)
        with self.assertRaises(ApiError):
            self.project.probe()
        replacement.rename(state)
        self.assertEqual(self.project.probe().data, original.data)
        self.command('note_task', ident='01.01', message='A real publication after restoration.')
        self.assertNotEqual(self.project.probe().revision, original.revision)
        self.assertEqual(self.project.probe().data, self.cli('revision')['data'])

    def test_reused_probes_follow_configured_paths_without_writing(self):
        # 01.12: probe reuse keys on the configured files' exact bytes, wherever they live.
        root = self.root.parent / 'configured'
        project = Project(root)
        project.command('initialize', dict(paths=dict(tasks='plan/Work.md', state='state/current.json',
                                                      done='history/Done.md', todo='views/Todo.md')))
        project.command('add_task', dict(ident='01.01', title='Configured'))
        original = project.probe()
        before = files(root)
        self.assertEqual(project.probe().data, original.data)
        self.assertEqual(files(root), before)
        catalogue = root / 'plan/Work.md'
        raw, stamp = catalogue.read_bytes(), catalogue.stat()
        changed = raw.replace(b'Configured', b'Configurex', 1)
        self.assertEqual(len(raw), len(changed))
        replacement = root / 'plan/replacement'
        replacement.write_bytes(changed)
        os.utime(replacement, ns=(stamp.st_atime_ns, stamp.st_mtime_ns))
        replacement.replace(catalogue)
        self.assertNotEqual(project.probe().revision, original.revision)
        replacement.write_bytes(raw)
        os.utime(replacement, ns=(stamp.st_atime_ns, stamp.st_mtime_ns))
        replacement.replace(catalogue)
        self.assertEqual(project.probe().data, original.data)
        state = root / 'state/current.json'
        state.rename(root / 'state/moved.json')
        with self.assertRaises(ApiError):
            project.probe()
        (root / 'state/moved.json').rename(state)
        self.assertEqual(project.probe().data, original.data)
        self.assertEqual({k: v for k, v in files(root).items()}, before)

    def test_changed_catalogue_uses_one_capture_and_detaches_unchanged_state(self):
        from queuetie.snapshots import capture_project
        held = self.project.capture()
        old_status = held.status('01.01', context=True).data
        self.project.probe()
        self.command('edit_task', ident='01.01', changes={'title': 'A different title'})
        with mock.patch('queuetie.snapshots.capture_project', wraps=capture_project) as capture, \
             mock.patch('queuetie.tracker.decode_state', side_effect=AssertionError('identical state decoded')):
            report = self.project.changes(held)
        self.assertEqual(1, capture.call_count)
        fresh = self.project.capture()
        self.assertEqual(fresh.revision, report.revision)
        self.assertEqual(fresh.status('01.01', context=True).data, report.snapshot.status('01.01', context=True).data)
        self.assertEqual(old_status, held.status('01.01', context=True).data)
        # The supported snapshots stay independent, including subsequent reads.
        self.command('note_task', ident='01.01', message='Later publication')
        self.assertEqual(old_status, held.status('01.01', context=True).data)
        self.assertNotEqual(self.project.capture().revision, report.snapshot.revision)

    def test_changed_state_is_decoded_once_and_validated_again(self):
        from queuetie.state_storage import decode_state
        from queuetie.snapshots import capture_project
        for operation in ('changes', 'refresh'):
            with self.subTest(operation=operation):
                held = self.project.capture()
                original = held.status('01.01', history=True).data
                self.project.probe()
                self.command('note_task', ident='01.01', message='Changed bytes '+operation)
                with mock.patch('queuetie.state_storage.decode_state', wraps=decode_state) as decode, \
                     mock.patch('queuetie.tracker.decode_state', side_effect=AssertionError('second decode')), \
                     mock.patch('queuetie.snapshots.capture_project', wraps=capture_project) as capture:
                    result = getattr(self.project, operation)(held)
                self.assertEqual(1, decode.call_count)
                self.assertEqual(1, capture.call_count)
                fresh = result.snapshot if operation == 'changes' else result
                self.assertEqual(self.project.capture().status('01.01', history=True).data,
                                 fresh.status('01.01', history=True).data)
                self.assertEqual(original, held.status('01.01', history=True).data)
                self.assertIsNone(self.project._last_probe._captured)
                self.assertIsNone(self.project._last_probe._decoded)

    def test_reused_decoded_state_still_checks_semantics_and_recovery(self):
        held = self.project.capture()
        self.project.probe()
        path = self.root / 'task-state.json'
        original = json.loads(path.read_text())
        for field, value in (('notes', 'invalid'), ('pending_claim', {'invalid': True})):
            with self.subTest(field=field):
                path.write_text(json.dumps({**original, field:value}))
                for operation in ('changes', 'refresh'):
                    with self.assertRaises(ApiError):
                        getattr(self.project, operation)(held)
        path.write_text(json.dumps(original))
        self.assertEqual(held.status('01.01').data, self.project.capture().status('01.01').data)

    def test_watch_changed_state_decodes_once_and_keeps_only_thin_probe_hints(self):
        from types import SimpleNamespace
        from queuetie import change_cli, changes
        from queuetie.state_storage import decode_state
        held = self.project.capture()
        probe = changes.probe
        lines, calls, polling = [], [], [False]
        class StopWatch(Exception):
            pass
        def observed(root, **options):
            previous = options.get('previous')
            if previous is not None:
                self.assertIsNone(previous._captured)
                self.assertIsNone(previous._decoded)
            if len(calls) == 2:
                raise StopWatch
            calls.append(previous)
            return probe(root, **options)
        def emit(payload, json_output):
            lines.append(payload)
            if payload.get('data', {}).get('event') == 'start':
                self.command('note_task', ident='01.01', message='Watch-owned changed state')
                polling[0] = True
        def tracker_decode(raw, name):
            self.assertFalse(polling[0], 'watch decoded captured state a second time')
            return decode_state(raw, name)
        args = SimpleNamespace(limit=100, include_optional=False, json=True, interval=.001,
                               timeout=None, max_reports=None)
        # The initial held Tracker and the native note operation necessarily
        # decode state. Count only the polling probe's boundary below.
        with mock.patch.object(change_cli, '_line', side_effect=emit), \
             mock.patch.object(change_cli, 'consumer_gone_check', return_value=None), \
             mock.patch('queuetie.changes.probe', side_effect=observed), \
             mock.patch('queuetie.state_storage.decode_state', wraps=decode_state) as decode, \
             mock.patch('queuetie.tracker.decode_state', side_effect=tracker_decode):
            with self.assertRaises(StopWatch):
                change_cli.watch(self.root, args)
        self.assertEqual(2, len(calls))
        self.assertEqual(1, decode.call_count)
        updates = [r['data'] for r in lines if r.get('data', {}).get('event') == 'change']
        self.assertEqual(1, len(updates))
        self.assertEqual(without_cursor(self.project.changes(held).data), updates[0]['report'])

    def test_refresh_reuses_its_exact_probe_capture(self):
        from queuetie.snapshots import capture_project
        held = self.project.capture()
        self.command('edit_task', ident='01.01', changes={'title': 'Refresh me'})
        with mock.patch('queuetie.snapshots.capture_project', wraps=capture_project) as capture:
            fresh = self.project.refresh(held)
        self.assertEqual(1, capture.call_count)
        self.assertEqual('Refresh me', fresh.status('01.01').data['title'])
        self.assertEqual('First', held.status('01.01').data['title'])

    def test_api_change_report_serializes_each_captured_generation_once(self):
        from queuetie import changes
        held = self.project.capture()
        self.command('edit_task', ident='01.01', changes={'title': 'Changed title'})
        with mock.patch.object(changes, 'tracker_probe', wraps=changes.tracker_probe) as probe:
            report = self.project.changes(held)
        self.assertEqual(2, probe.call_count, 'the report and cursor must share the new generation probe')
        self.assertEqual('First', held.status('01.01').data['title'])
        self.assertEqual('Changed title', report.snapshot.status('01.01').data['title'])
        self.assertEqual(report.cursor, self.cli('revision')['data']['cursor'])

    def test_watch_keeps_the_prior_probe_and_serializes_each_new_generation_once(self):
        from types import SimpleNamespace
        from queuetie import change_cli, changes
        lines = []
        def emit(payload, json_output):
            lines.append(payload['data'])
            if len(lines) < 3:
                self.command('edit_task', ident='01.01', changes={'title': f'Watch title {len(lines)}'})
        args = SimpleNamespace(limit=100, include_optional=False, json=True, interval=.001,
                               timeout=None, max_reports=2)
        with mock.patch.object(change_cli, '_line', side_effect=emit), \
             mock.patch.object(change_cli, 'consumer_gone_check', return_value=None), \
             mock.patch.object(changes, 'tracker_probe', wraps=changes.tracker_probe) as probe:
            change_cli.watch(self.root, args)
        self.assertEqual(3, probe.call_count, 'one initial and one per changed generation')
        self.assertEqual(['start', 'change', 'change'], [line['event'] for line in lines])
        for old, new in zip(lines, lines[1:]):
            self.assertEqual(old['revision'], new['report']['from_revision'])
            self.assertEqual(new['revision'], new['report']['to_revision'])
            self.assertEqual('precise', new['report']['precision'])
        self.assertEqual({'old': 'First', 'new': 'Watch title 1'}, lines[1]['report']['tasks'][0]['values']['title'])
        self.assertEqual({'old': 'Watch title 1', 'new': 'Watch title 2'}, lines[2]['report']['tasks'][0]['values']['title'])
        self.assertEqual(self.cli('revision')['data']['cursor'], lines[-1]['cursor'])

    def test_writer_after_probe_cannot_relabel_a_report_with_another_capture(self):
        from queuetie.snapshots import capture_project
        held = self.project.capture()
        self.project.probe()
        self.command('edit_task', ident='01.01', changes={'title': 'Captured middle'})
        middle = self.project.capture()
        publish = [True]
        def race(root):
            captured = capture_project(root)
            if publish[0]:
                publish[0] = False
                self.command('edit_task', ident='01.01', changes={'title': 'Newest'})
            return captured
        with mock.patch('queuetie.snapshots.capture_project', side_effect=race):
            report = self.project.changes(held)
        self.assertEqual(middle.revision, report.revision)
        self.assertEqual('Captured middle', report.snapshot.status('01.01').data['title'])
        newer = self.project.changes(report.snapshot)
        self.assertEqual(report.revision, newer.data['from_revision'])
        self.assertEqual('Newest', newer.snapshot.status('01.01').data['title'])

    def test_same_state_bytes_do_not_skip_new_catalogue_validation(self):
        held = self.project.capture()
        self.project.probe()
        path = self.root / 'TASKS.md'
        path.write_text(path.read_text().replace('First', 'First\n\n- [ ] **01.01 — Duplicate**', 1))
        with self.assertRaises(ApiError):
            self.project.changes(held)
        self.assertEqual('First', held.status('01.01').data['title'])

    def test_out_of_order_probe_completion_cannot_reuse_a_stale_revision(self):
        from queuetie.snapshots import capture_project
        original = self.project.probe()
        captured, resume = threading.Event(), threading.Event()
        first = None

        def capture(root):
            result = capture_project(root)
            if threading.current_thread() is first:
                captured.set()
                self.assertTrue(resume.wait(10))
            return result

        def early_probe():
            nonlocal first
            first = threading.current_thread()
            return self.project.probe()

        with ThreadPoolExecutor(max_workers=1) as pool, \
             mock.patch('queuetie.snapshots.capture_project', side_effect=capture):
            future = pool.submit(early_probe)
            try:
                self.assertTrue(captured.wait(10))
                self.command('note_task', ident='01.01', message='While an earlier read is finishing.')
                current = self.project.probe()
                self.assertNotEqual(current.revision, original.revision)
            finally:
                resume.set()
            self.assertEqual(future.result(10).revision, original.revision)
        self.assertEqual(self.project.probe().data, current.data)
        self.assertEqual(current.data, self.cli('revision')['data'])

    def test_native_writes_report_fields_consequences_and_recorded_events(self):
        config = self.root / 'queuetie.toml'
        config.write_text(config.read_text() + '\n[planning]\nfallback = "other"\n\n'
                          '[[planning.categories]]\nname = "other"\nweight = 1\n')
        self.command('add_task', ident='G01.1', title='Accept group')
        snapshot = self.project.capture()
        self.command('select', ident='01.01')
        self.command('note_task', ident='01.02', message='Observed progress.')
        self.command('done_task', ident='01.01', message='Verified.')
        report = self.project.changes(snapshot)
        self.assertEqual(report.precision, 'precise')
        self.assertFalse(report.data['recapture'])
        self.assertEqual(report.revision, report.snapshot.revision)
        self.assertNotEqual(report.revision, snapshot.revision)
        for scope in ('catalogue', 'journal', 'notes', 'selection', 'completions', 'scheduling'):
            self.assertIn(scope, report.data['scopes'])
        rows = self.rows(report)
        self.assertLessEqual({'complete', 'status', 'history', 'journal'}, set(rows['01.01']['fields']))
        self.assertEqual(rows['01.01']['values']['status'], {'old': 'ready', 'new': 'done'})
        self.assertEqual(rows['01.01']['source'], {'old': rows['01.01']['source']['old'],
                                                    'new': rows['01.01']['source']['new']})
        # A derived consequence of completing 01.01, and a note's history.
        self.assertEqual(rows['01.02']['values']['status'], {'old': 'blocked', 'new': 'ready'})
        self.assertIn('history', rows['01.02']['fields'])
        operations = [(e['ledger'], e['operation'], e['tasks']) for e in report.data['events']]
        for event in (('selections', 'select', ['01.01']), ('notes', 'note', ['01.02']),
                      ('completions', 'done', ['01.01'])):
            self.assertIn(event, operations)
        # The selection was cleared by completion: net change, not intermediate states.
        self.assertNotIn('active', rows['01.01']['fields'])
        # Accepting the gate changes its own journal section and acceptance-bearing scopes.
        gate = report.snapshot
        self.command('done_task', ident='01.02', message='Second verified.')
        self.command('done_task', ident='G01.1', message='Accepted.')
        accepted = self.project.changes(gate)
        self.assertIn('journal', self.rows(accepted)['G01.1']['fields'])
        self.assertIn('milestone_status', accepted.data['queries'])

    def test_notes_selection_and_deferrals_alone_are_never_lost(self):
        self.command('add_task', ident='01.03', title='Third')
        for name, arguments, scope, field in (
                ('note_task', dict(ident='01.01', message='Only a note.'), 'notes', 'history'),
                ('select', dict(ident='01.01'), 'selection', 'active'),
                ('defer', dict(ident='01.03', reason='Later.', indefinite=True), 'deferrals', 'deferrals')):
            with self.subTest(name=name):
                snapshot = self.project.capture()
                self.project.command(name, arguments)
                report = self.project.changes(snapshot)
                self.assertTrue(report.changed)
                self.assertIn(scope, report.data['scopes'])
                self.assertIn(field, self.rows(report)[arguments['ident']]['fields'])
                self.assertIn('status', report.data['queries'])
        cursor = self.project.probe().data['cursor']
        self.command('note_task', ident='01.02', message='Another note.')
        scoped = self.project.changes(cursor)
        self.assertEqual((scoped.precision, scoped.data['scopes'], scoped.data['queries']),
                         ('scoped', ['notes'], ['check', 'status']))
        self.assertTrue(scoped.data['recapture'])

    def test_the_first_membership_change_reports_its_scope_history(self):
        empty = Project(self.root.parent / 'empty')
        empty.command('initialize')
        snapshot = empty.capture()
        empty.command('add_task', dict(ident='01.01', title='First', labels=['api']))
        report = empty.changes(snapshot)
        self.assertEqual(report.precision, 'precise')
        self.assertIn('format', report.data['scopes'])
        self.assertEqual([(e['ledger'], e['operation'], e['tasks']) for e in report.data['events']],
                         [('scope_history', 'add', ['01.01'])] * 2)
        self.assertEqual([(t['task'], t['change']) for t in report.data['tasks']], [('01.01', 'added')])

    def test_external_edits_are_precise_but_unattributed(self):
        snapshot = self.project.capture()
        catalogue = self.root / 'TASKS.md'
        catalogue.write_text(catalogue.read_text().replace('**01.01 — First**', '**01.01 — Edited by hand**'))
        report = self.project.changes(snapshot)
        self.assertEqual(report.precision, 'precise')
        self.assertEqual(report.data['scopes'], ['catalogue'])
        row, = report.data['tasks']
        self.assertEqual((row['task'], row['fields']), ('01.01', ['title']))
        self.assertEqual(row['values']['title'], {'old': 'First', 'new': 'Edited by hand'})
        self.assertEqual(report.data['events'], [])

    def test_git_day_and_lease_changes_invalidate_their_scopes(self):
        snapshot = self.project.capture()
        self.project.probe()
        git = dict(ENV, GIT_AUTHOR_NAME='T', GIT_AUTHOR_EMAIL='t@example.com',
                   GIT_COMMITTER_NAME='T', GIT_COMMITTER_EMAIL='t@example.com')
        for args in (('init', '-q'), ('add', '-A'), ('commit', '-qm', 'start')):
            subprocess.run(['git', *args], cwd=self.root, env=git, check=True, capture_output=True)
        report = self.project.changes(snapshot)
        self.assertEqual((report.precision, report.data['scopes']), ('precise', ['head']))
        self.assertEqual(report.data['tasks'], [])

        tomorrow = datetime.now(timezone.utc).date() + timedelta(days=1)
        self.command('defer', ident='01.01', reason='Wait a day.', until=tomorrow.isoformat())
        waiting = self.project.capture()
        self.project.probe()
        with mock.patch('queuetie.clock.today_utc', return_value=tomorrow):
            self.assertNotEqual(self.project.probe().revision, waiting.revision)
            report = self.project.changes(waiting)
        self.assertEqual(report.data['scopes'], ['day'])
        self.assertEqual(self.rows(report)['01.01']['values']['status'], {'old': 'deferred', 'new': 'ready'})

        self.command('add_task', ident='01.03', title='Third')
        self.command('claim_task', ident='01.03', claimant='agent', lease='1h', request_id='claim.one')
        claimed = self.project.capture()
        self.project.probe()
        later = datetime.now(timezone.utc).replace(microsecond=0) + timedelta(hours=2)
        with mock.patch('queuetie.clock.now_utc', return_value=later):
            report = self.project.changes(claimed)
        self.assertEqual(report.data['scopes'], ['claims'])
        self.assertIn('claim', self.rows(report)['01.03']['fields'])

    def test_root_optional_policy_and_configuration_changes(self):
        snapshot = self.project.capture()
        for project, reason in ((Project(self.root.parent / 'other'), 'root_mismatch'),
                                (Project(self.root, include_optional=True), 'policy_mismatch')):
            with self.subTest(reason=reason), self.assertRaises(ApiError) as caught:
                project.changes(snapshot)
            self.assertEqual(caught.exception.reason, reason)
        (self.root / 'task-policy.json').write_text('{"schema": 1, "optional_groups": ["02"]}\n')
        report = self.project.changes(snapshot)
        self.assertEqual((report.precision, report.data['recapture']), ('reset', True))
        self.assertEqual(report.data['scopes'], ['policy'])
        self.assertEqual(len(report.data['queries']), 19)
        self.assertEqual(report.data['tasks'], [])
        config = self.root / 'queuetie.toml'
        config.write_text(config.read_text() + '\n[planning]\norder = "release"\n')
        self.assertEqual(self.project.changes(report.snapshot).data['scopes'], ['config'])
        with self.assertRaises(ApiError) as caught:
            self.project.changes('qc1.not-a-cursor')
        self.assertEqual((caught.exception.code, caught.exception.reason), ('invalid_arguments', 'invalid_cursor'))
        self.assertEqual(self.cli('revision', '--since', 'qc1.x', code=2)['error']['details']['reason'], 'invalid_cursor')

    def test_interrupted_publication_is_an_error_until_recovered(self):
        snapshot = self.project.capture()
        self.project.probe()
        watch = subprocess.Popen([sys.executable, '-m', 'queuetie', '--root', str(self.root), 'watch', '--json',
                                  '--interval', '0.05', '--max-reports', '1', '--timeout', '30'],
                                 stdout=subprocess.PIPE, text=True, env=ENV)
        self.addCleanup(watch.stdout.close)
        self.addCleanup(watch.kill)
        self.assertEqual(json.loads(watch.stdout.readline())['data']['revision'], snapshot.revision)
        from queuetie.operations import done_task

        def writer(path, text):
            if path.name == 'TASKS.md':
                raise OSError('injected interruption')
            atomic_write(path, text)
        with mock.patch('queuetie.operations.atomic_write', side_effect=writer), self.assertRaises(OSError):
            done_task(self.root, '01.01', message='Interrupted.')
        for call in (self.project.probe, lambda: self.project.changes(snapshot), lambda: self.project.refresh(snapshot)):
            with self.assertRaises(ApiError) as caught:
                call()
            self.assertEqual(caught.exception.code, 'recovery_pending')
        self.assertEqual(self.cli('revision', code=2)['error']['code'], 'recovery_pending')
        error = json.loads(watch.stdout.readline())
        self.assertEqual((error['ok'], error['error']['code']), (False, 'recovery_pending'))
        self.cli('sync')
        change = json.loads(watch.stdout.readline())['data']
        self.assertEqual(watch.wait(30), 0)
        expected = self.project.changes(snapshot)
        self.assertEqual(change['report'], without_cursor(expected.data))
        self.assertIn(('completions', 'done', ['01.01']),
                      [(e['ledger'], e['operation'], e['tasks']) for e in change['report']['events']])

    def test_bounded_reports_coalesce_rows_and_omit_large_values(self):
        for ident in ('01.03', '01.04'):
            self.command('add_task', ident=ident, title='Task ' + ident)
        snapshot = self.project.capture()
        for ident in ('01.01', '01.03', '01.04'):
            self.command('edit_task', ident=ident, changes=dict(priority=7))
        self.command('edit_task', ident='01.02', changes=dict(description='x' * 5000))
        report = self.project.changes(snapshot, limit=2)
        self.assertEqual((report.precision, report.data['recapture']), ('coalesced', True))
        self.assertEqual((report.data['task_count'], len(report.data['tasks'])), (4, 2))
        self.assertEqual(report.data['unknown'], [{'scope': 'tasks', 'reason': '2 more tasks beyond the limit of 2'}])
        full = self.rows(self.project.changes(snapshot))
        self.assertEqual(full['01.02']['omitted_values'], ['description'])
        self.assertNotIn('description', full['01.02']['values'])
        for limit in (0, 10001, True, '5'):
            with self.subTest(limit=limit), self.assertRaises(ApiError):
                self.project.changes(snapshot, limit=limit)

    def test_cli_revision_and_watch_match_the_python_reports(self):
        start = self.project.probe()
        self.assertEqual(self.cli('revision')['data'], start.data)
        watch = subprocess.Popen([sys.executable, '-m', 'queuetie', '--root', str(self.root), 'watch', '--json',
                                  '--interval', '0.05', '--max-reports', '1', '--timeout', '30'],
                                 stdout=subprocess.PIPE, text=True, env=ENV)
        self.addCleanup(watch.stdout.close)
        self.addCleanup(watch.kill)
        first = json.loads(watch.stdout.readline())
        self.assertEqual((first['command'], first['data']['event']), ('watch', 'start'))
        snapshot = self.project.capture()
        self.assertEqual(first['data']['revision'], snapshot.revision)
        self.cli('edit', '01.01', '--title', 'Renamed', '--priority', '5')
        change = json.loads(watch.stdout.readline())['data']
        self.assertEqual(watch.wait(30), 0)
        expected = self.project.changes(snapshot)
        self.assertEqual(change['report'], without_cursor(expected.data))
        self.assertEqual(change['cursor'], expected.cursor)
        scoped = self.cli('revision', '--since', start.data['cursor'])['data']
        self.assertEqual(scoped['changes'], without_cursor(self.project.changes(start.data['cursor']).data))
        idle = subprocess.run([sys.executable, '-m', 'queuetie', '--root', str(self.root), 'watch', '--json',
                               '--timeout', '0.2', '--interval', '0.05'], capture_output=True, text=True, env=ENV, timeout=60)
        self.assertEqual(idle.returncode, 0, idle.stderr)
        self.assertEqual(len(idle.stdout.splitlines()), 1)

    def test_concurrent_writer_events_are_all_reported(self):
        count = 12
        script = ('import sys\nfrom queuetie.notes import note_task\n'
                  f'for n in range({count}):\n    note_task(sys.argv[1], "01.01", message=f"note {{n}}")\n')
        snapshot = self.project.capture()
        writer = subprocess.Popen([sys.executable, '-c', script, str(self.root)], env=ENV)
        self.addCleanup(writer.kill)
        seen, reports, deadline = [], 0, time.monotonic() + 60
        while time.monotonic() < deadline:
            finished = writer.poll() is not None
            report = self.project.changes(snapshot)
            self.assertEqual(report.data['from_revision'], snapshot.revision)
            if report.changed:
                reports += 1
                self.assertEqual(report.precision, 'precise')
                seen.extend(e['operation_id'] for e in report.data['events'] if e['ledger'] == 'notes')
            snapshot = report.snapshot
            if finished:
                break
            time.sleep(0.01)
        self.assertEqual(writer.wait(30), 0)
        recorded = [n['operation_id'] for n in snapshot._tracker.state['notes']]
        self.assertEqual(len(recorded), count)
        self.assertEqual(seen, recorded)
        self.assertGreaterEqual(reports, 1)


if __name__ == '__main__':
    unittest.main()

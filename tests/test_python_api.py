"""Supported facade boundaries, coherent queries and actual native writers."""
from dataclasses import FrozenInstanceError
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest import mock

from queuetie.api import API_VERSION, ApiError, OperationResult, Project, QueryResult, Snapshot
from queuetie.tracker import Tracker
from queuetie.operations import edit_task

SOURCE = Path(__file__).resolve().parents[1]


def files(root):
    return {str(p.relative_to(root)): (p.read_bytes(), p.stat().st_mtime_ns, p.stat().st_mode & 0o777)
            for p in root.rglob('*') if p.is_file()}


class PythonApiTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory(prefix='qt 28.02 API ')
        self.addCleanup(self.folder.cleanup)
        self.root = Path(self.folder.name).resolve() / 'project café'
        self.project = Project(self.root)
        self.project.command('initialize')
        for ident in ('01.01', '01.02'):
            self.project.command('add_task', dict(ident=ident, title='Task ' + ident))

    def cli(self, *args):
        env = dict(os.environ, PYTHONPATH=str(SOURCE / 'src'), PYTHONDONTWRITEBYTECODE='1')
        r = subprocess.run([sys.executable, '-m', 'queuetie', '--root', str(self.root), *args, '--json'],
                           capture_output=True, text=True, env=env, timeout=30)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return json.loads(r.stdout)['data']

    def test_explicit_roots_no_implicit_initialization_or_process_side_effects(self):
        before, cwd, env = files(self.root), Path.cwd(), dict(os.environ)
        missing = self.root.parent / 'missing'
        project = Project(missing)
        self.assertFalse(missing.exists())
        with self.assertRaises(ApiError): project.capture()
        self.assertFalse(missing.exists())
        for root in ('relative', '', None, object()):
            with self.subTest(root=root), self.assertRaises(ApiError): Project(root)
        with self.assertRaises(ApiError): Project(self.root, include_optional=1)
        self.assertEqual(API_VERSION, 1)
        self.assertEqual(files(self.root), before)
        self.assertEqual(Path.cwd(), cwd)
        self.assertEqual(dict(os.environ), env)

    def test_frozen_typed_results_and_recursive_detachment(self):
        snapshot = self.project.capture()
        result = snapshot.status('01.01', context=True)
        self.assertIsInstance(snapshot, Snapshot)
        self.assertIsInstance(result, QueryResult)
        self.assertEqual(result.api_version, 1)
        with self.assertRaises(FrozenInstanceError): result.root = 'changed'
        with self.assertRaises(FrozenInstanceError): snapshot.revision = 'changed'
        result.data['members'][0]['metadata']['requires'].append('02.01')
        result.to_dict()['data'].clear()
        self.assertEqual(snapshot.status('01.01').data['metadata']['requires'], [])
        self.assertEqual(result.data['members'][0]['metadata']['requires'], [])
        changed = self.project.command('edit_task', dict(ident='01.01', changes=dict(labels=['api'])))
        self.assertIsInstance(changed, OperationResult)
        self.assertTrue(changed.changed)
        changed.data['metadata']['labels'].clear()
        self.assertEqual(self.project.capture().status('01.01').data['metadata']['labels'], ['api'])

    def test_queries_match_native_cli_and_stay_on_captured_generation(self):
        snapshot = self.project.capture()
        before = files(self.root)
        self.assertEqual(snapshot.status('01.01').data, self.cli('status', '01.01'))
        self.assertEqual(snapshot.inventory(states=('pending',)).data, self.cli('status', '--state', 'pending'))
        self.assertEqual(snapshot.plan(2).data, self.cli('plan', '--next', '2'))
        self.assertEqual(snapshot.ready_units().data, self.cli('plan', '--ready'))
        self.assertEqual(snapshot.next_task().data, self.cli('next'))
        self.assertEqual(snapshot.tree().data, self.cli('status', '--tree'))
        self.assertEqual(snapshot.review().data, self.cli('status', '--review'))
        self.assertEqual(snapshot.rejected().data, self.cli('status', '--rejected'))
        self.assertEqual(snapshot.sequence_status().data, self.cli('status', '--sequence'))
        self.assertEqual(snapshot.milestone_status().data, self.cli('status', '--milestone'))
        self.assertEqual(snapshot.release_status().data, self.cli('status', '--release'))
        self.assertEqual(snapshot.delivery_status().data, self.cli('status', '--delivery'))
        self.assertEqual(snapshot.prerequisite('task:01.01:completion').data, self.cli('prerequisites', 'task:01.01:completion'))
        self.assertEqual(snapshot.check(generated=True, strict_evidence=True).data,
                         self.cli('check', '--generated', '--strict-evidence'))
        self.assertEqual(files(self.root), before)
        self.cli('edit', '01.01', '--title', 'Concurrent title')
        self.assertEqual(snapshot.status('01.01').data['title'], 'Task 01.01')
        refreshed = self.project.refresh(snapshot)
        self.assertNotEqual(refreshed.revision, snapshot.revision)
        self.assertEqual(refreshed.status('01.01').data['title'], 'Concurrent title')

    def test_history_checks_and_compare_use_captured_bytes_after_disk_changes(self):
        self.project.command('done_task', dict(ident='01.01', message='Original evidence'))
        old = self.project.capture()
        self.project.command('edit_task', dict(ident='01.02', changes=dict(title='Later title')))
        new = self.project.capture()
        expected = new.compare(old).data
        self.assertEqual(expected['definition_changes'], ['01.02'])
        # There is no live read fallback when a snapshot is queried later.
        with mock.patch.object(Path, 'read_bytes', side_effect=AssertionError('live snapshot read')):
            self.assertEqual(new.compare(old).data, expected)
            self.assertTrue(old.check(generated=True, strict_evidence=True).data['result'] == 'ok')
            self.assertEqual(old.status('01.01', history=True).data['history'][0]['message'], 'Original evidence\n')

    def test_contract_root_policy_and_changed_generation_cases(self):
        corpus = json.loads((SOURCE / 'tests/fixtures/python_api/cases.json').read_text())
        expected = {r['id']: r['expected'] for r in corpus['cases']}
        snapshot = self.project.capture()
        for ident, project in (
            ('different_root', Project(self.root.parent / 'another')),
            ('different_optional_policy', Project(self.root, include_optional=True))):
            with self.subTest(ident=ident), self.assertRaises(ApiError) as caught:
                project.refresh(snapshot)
            self.assertEqual(caught.exception.reason, expected[ident]['error'])
            self.assertEqual(caught.exception.code, expected[ident]['code'])
        self.cli('edit', '01.02', '--title', 'New generation')
        before = files(self.root)
        with self.assertRaises(ApiError) as caught:
            self.project.command('edit_task', dict(ident='01.01', changes=dict(priority=1)), expected_revision=snapshot.revision)
        self.assertEqual(caught.exception.reason, expected['changed_generation']['error'])
        self.assertEqual(caught.exception.publication, 'not-started')
        self.assertEqual(files(self.root), before)

    def test_preview_noop_and_individual_command_argument_boundaries(self):
        before = files(self.root)
        preview = self.project.command('edit_task', dict(ident='01.01', changes=dict(priority=7)), dry_run=True)
        self.assertTrue(preview.changed)
        self.assertEqual(preview.publication, 'not-started')
        self.assertFalse(preview.data['event_identity_reserved'])
        self.assertEqual(files(self.root), before)
        self.project.command('edit_task', dict(ident='01.01', changes=dict(priority=7)), expected_revision=preview.revision)
        before = files(self.root)
        again = self.project.command('edit_task', dict(ident='01.01', changes=dict(priority=7)))
        self.assertFalse(again.changed)
        self.assertEqual(files(self.root), before)
        for name, args in (('unknown', {}), ('edit_task', {'ident': '01.01', '_model_validator': 'x'}),
                           ('done_task', {'ident': '01.01', 'message_file': '-'}), ('edit_task', {'changes': 1}),
                           ('add_task', {'unknown': 'x'})):
            with self.subTest(name=name, args=args), self.assertRaises(ApiError) as caught:
                self.project.command(name, args)
            self.assertEqual(caught.exception.code, 'invalid_arguments')
        for name in ('initialize', 'sync'):  # select/defer/undefer preview since 45.02
            with self.subTest(name=name), self.assertRaises(ApiError) as caught:
                self.project.command(name, {}, dry_run=True)
            self.assertEqual(caught.exception.code, 'invalid_arguments')
        with self.assertRaises(ApiError): self.project.capture().inventory(unknown_filter=True)

    def test_public_error_details_are_detached_and_native_categories_remain(self):
        with self.assertRaises(ApiError) as caught:
            self.project.capture().status('missing')
        error = caught.exception
        self.assertEqual(error.code, 'unknown_identity')
        self.assertEqual(error.publication, 'not-started')
        error.details.clear()
        self.assertEqual(error.to_dict()['details']['publication'], 'not-started')
        with self.assertRaises(ApiError) as caught:
            self.project.command('done_task', dict(ident='01.01', no_message=True, message='ambiguous'))
        self.assertEqual(caught.exception.publication, 'not-started')

    def test_ordinary_tracking_and_skip_are_provider_free_including_noop_pair(self):
        real_import = __import__
        def guarded(name, globals=None, locals=None, fromlist=(), level=0):
            package = (globals or {}).get('__package__', '')
            resolved = package.rsplit('.', level - 1)[0] + '.' + name if level else name
            if resolved.startswith(('queuetie.provider_discovery', 'queuetie.provider_resolution', 'queuetie.provider_worker')):
                raise AssertionError('ordinary API loaded provider execution')
            return real_import(name, globals, locals, fromlist, level)
        with mock.patch('builtins.__import__', side_effect=guarded):
            # Positive controls must catch both absolute and native relative imports.
            with self.assertRaisesRegex(AssertionError, 'provider execution'):
                __import__('queuetie.provider_discovery')
            with self.assertRaisesRegex(AssertionError, 'provider execution'):
                __import__('provider_resolution', {'__package__': 'queuetie'}, None, ('ProviderResolver',), 1)
            self.project.capture().plan()
            self.project.command('edit_task', dict(ident='01.01', changes=dict(title='Offline')))
            args = dict(ident='01.01', changes=dict(model_override=dict(provider='future_provider', spec='raw 雪')),
                        model_validation='skip')
            first = self.project.command('edit_task', args)
            before = files(self.root)
            again = self.project.command('edit_task', args)
            self.assertFalse(again.changed)
            self.assertEqual(files(self.root), before)
            self.assertEqual(first.data['model_validation']['policy'], 'skip')
            self.assertEqual(again.data['model_validation']['results'][0]['model_resolution']['status'], 'unchecked')
        with self.assertRaises(ApiError):
            self.project.command('edit_task', dict(ident='01.01', changes=dict(model_override=None), model_validation='skip'))

    def test_waiting_native_writer_rechecks_review_and_preserves_concurrent_edit(self):
        import queuetie.operations as operations
        old_lock = operations.state_lock
        entered, resume = threading.Event(), threading.Event()
        errors = []
        revision = self.project.capture().revision
        def delayed(root):
            entered.set()
            if not resume.wait(20): raise AssertionError('writer barrier timed out')
            return old_lock(root)
        def worker():
            try:
                self.project.command('edit_task', dict(ident='01.01', changes=dict(priority=1)), expected_revision=revision)
            except BaseException as error:
                errors.append(error)
        with mock.patch.object(operations, 'state_lock', side_effect=delayed):
            thread = threading.Thread(target=worker)
            thread.start()
            try:
                self.assertTrue(entered.wait(10))
                self.cli('edit', '01.02', '--title', 'Cooperating writer')
            finally:
                resume.set()
                thread.join(20)
        self.assertFalse(thread.is_alive())
        self.assertEqual(len(errors), 1)
        self.assertIsInstance(errors[0], ApiError)
        self.assertEqual(errors[0].reason, 'stale_revision')
        self.assertEqual(errors[0].publication, 'not-started')
        self.assertEqual(self.project.capture().status('01.01').data['priority'], 100)
        self.assertEqual(self.project.capture().status('01.02').data['title'], 'Cooperating writer')

    def test_unlocked_model_validation_and_guarded_authority_freshness(self):
        from queuetie.model_validation import ModelAuthoringValidation
        revision = self.project.capture().revision
        def validate(_self, proposal):
            # This real native write would deadlock if provider work held the
            # tracker writer lock. It also changes our reviewed generation.
            edit_task(self.root, '01.02', changes=dict(title='Independent during validation'))
        args = dict(ident='01.01', changes=dict(model_override=dict(provider='example', spec='opaque')),
                    model_validation='required')
        with mock.patch.object(ModelAuthoringValidation, '__call__', validate):
            with self.assertRaises(ApiError) as caught:
                self.project.command('edit_task', args, expected_revision=revision)
        self.assertEqual(caught.exception.reason, 'stale_revision')
        self.assertIsNone(self.project.capture().status('01.01').data['model_override'])
        self.assertEqual(self.project.capture().status('01.02').data['title'], 'Independent during validation')

    def test_native_completion_recovery_and_sync_keep_one_cycle(self):
        import queuetie.operations as operations
        original = operations.atomic_write
        def interrupted(path, text):
            original(path, text)
            if path.name == 'DONE.md': raise OSError('API completion after journal')
        with mock.patch.object(operations, 'atomic_write', side_effect=interrupted):
            with self.assertRaises(ApiError) as caught:
                self.project.command('done_task', dict(ident='01.01', message='Actual evidence'))
        self.assertEqual(caught.exception.publication, 'intent-recorded')
        self.assertEqual(caught.exception.recovery, 'sync')
        with self.assertRaises(ApiError) as pending: self.project.capture()
        self.assertEqual(pending.exception.code, 'recovery_pending')
        self.project.command('sync')
        old = files(self.root)
        retried = self.project.command('done_task', dict(ident='01.01', message='Actual evidence'))
        self.assertTrue(retried.already_applied)
        self.assertEqual(files(self.root), old)
        history = self.project.capture().status('01.01', history=True).data['history']
        self.assertEqual(len(history), 1)
        self.assertTrue(history[0]['cycle'])
        self.project.capture().check(generated=True, strict_evidence=True)

    def test_all_individual_adapters_use_native_lifecycle_and_keyed_history(self):
        p = self.project
        note = dict(ident='01.01', message='A retained observation', request_id='api:note')
        p.command('note_task', note)
        self.assertTrue(p.command('note_task', note).already_applied)
        p.command('select', dict(ident='01.01'))
        p.command('select', dict(clear=True))
        p.command('defer', dict(ident='01.01', reason='Wait explicitly', indefinite=True))
        self.assertTrue(p.capture().status('01.01').data['deferred'])
        p.command('undefer', dict(ident='01.01'))
        p.command('change_sequence', dict(operation='add', ident='build', title='Build', items=['01.01', '01.02']))
        request = dict(targets=['01.02'], source={'01.02': dict(sequence='build', position=1)},
                       destination=None, position=None, reason='Detach for review', request_id='api:move')
        moved = p.command('move_tasks', dict(request=request))
        self.assertTrue(moved.changed)
        self.assertTrue(p.command('move_tasks', dict(request=request)).already_applied)
        p.command('change_prerequisites', dict(request=dict(edits=[
            dict(dependent='task:01.02:completion', requires=['task:01.01:completion'])])))
        p.command('disposition_tasks', dict(targets=['01.02'], disposition='unplanned', reason='Review scope', request_id='api:withdraw'))
        self.assertEqual(p.capture().status('01.02').data['disposition'], 'unplanned')
        p.command('disposition_tasks', dict(targets=['01.02'], disposition='planned', reason='Commit fresh', group_only=True))
        p.command('remove_tasks', dict(identifiers=['01.02']))
        self.assertEqual(p.capture().status('01.02').data['state'], 'removed')
        p.command('restore_task', dict(ident='01.02', reason='Restore the retained identity'))
        p.command('done_task', dict(ident='01.01', message='Implementation evidence'))
        p.command('reopen_task', dict(ident='01.01', reason='Recheck explicitly'))
        p.capture().check(generated=True, strict_evidence=True)

    def test_real_auto_and_required_policy_for_an_unavailable_provider(self):
        args = dict(ident='01.01', changes=dict(model_override=dict(provider='api_unavailable_fixture', spec='opaque')),
                    model_validation='required')
        home = self.root.parent / 'home'
        home.mkdir(mode=0o700)
        environment = dict(HOME=str(home), XDG_CONFIG_HOME=str(home / 'config'), XDG_STATE_HOME=str(home / 'state'))
        config = self.root / 'queuetie.toml'
        config.write_text(config.read_text() + '\n[providers.discovery]\ninclude_user = false\ninclude_entry_points = false\n')
        self.project.command('sync')
        with mock.patch.dict(os.environ, environment):
            before = files(self.root)
            with self.assertRaises(ApiError) as rejected:
                self.project.command('edit_task', args)
            self.assertEqual(rejected.exception.code, 'model_validation_failed')
            self.assertEqual(rejected.exception.publication, 'not-started')
            self.assertEqual(files(self.root), before)
            args['model_validation'] = 'auto'
            accepted = self.project.command('edit_task', args)
            report = accepted.data['model_validation']
            self.assertTrue(report['accepted'])
            self.assertEqual(report['results'][0]['model_resolution']['status'], 'unvalidated')

    def test_custom_paths_crlf_and_unsupported_values_preserve_native_admission(self):
        project = Project(self.root.parent / 'custom')
        project.command('initialize', dict(paths=dict(tasks='data/catalogue.md', state='data/state.json',
                                                     todo='reading.md', done='evidence.md')))
        project.command('add_task', dict(ident='03.01', title='Unicode 雪'))
        path = Path(project.root) / 'data/catalogue.md'
        path.write_bytes(path.read_bytes().replace(b'\n', b'\r\n') + b'\r\n')
        project.command('sync')
        project.command('edit_task', dict(ident='03.01', changes=dict(priority=4)))
        self.assertNotIn(b'\n', path.read_bytes().replace(b'\r\n', b''))
        project.capture().check(generated=True, strict_evidence=True)
        class Callback(dict):
            def items(self): raise AssertionError('custom conversion executed')
        with self.assertRaises(ApiError): project.command('add_task', Callback())
        cyclic = []
        cyclic.append(cyclic)
        with self.assertRaises(ApiError): project.command('add_task', dict(title=cyclic))


if __name__ == '__main__':
    unittest.main()

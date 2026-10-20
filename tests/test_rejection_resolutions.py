"""36.01: typed closures reuse rejection without inventing successful work."""
from copy import deepcopy
from contextlib import contextmanager
import json
from pathlib import Path
import tempfile
from unittest import mock

from queuetie.api import Project, ApiError
from queuetie.commitments import disposition_tasks
from queuetie.disposition_operations import DispositionRevision, transition_tasks
from queuetie.disposition_state import intent_digest
from queuetie.errors import TaskError
from queuetie.notes import note_task
from queuetie.operations import add_task, edit_task, initialize
from queuetie.resolutions import KINDS, LINK_KINDS
from queuetie.state_storage import decode_state
from queuetie.storage import atomic_write
from queuetie.tracker import Tracker
from queuetie.validation import check_project
from disposition_storage_support import forbid_providers, managed
from unplanned_commitment_support import CommitmentCase, invoke


class ResolutionTests(CommitmentCase):
    def setUp(self):
        super().setUp()
        add_task(self.root, '02.01.1', title='Replacement', aliases=['replacement'])

    def words(self, kind):
        return (['--resolution', kind] + (['--resolution-target', 'replacement'] if kind in LINK_KINDS else []) +
                (['--evidence-message', 'Measured attempt failed'] if kind == 'failed-attempt' else []))

    def options(self, kind):
        return dict(resolution=kind, **({'resolution_target': 'replacement'} if kind in LINK_KINDS else {}),
                    **({'evidence_message': 'Measured attempt failed'} if kind == 'failed-attempt' else {}))

    def assert_resolution(self, tracker, ident, kind):
        detail = tracker.status(ident)
        detail['planning_history'] = tracker.status(ident, history=True)['planning_history']
        value = detail['planning_decision']['resolution']
        self.assertEqual(value['kind'], kind)
        if kind in LINK_KINDS:
            self.assertEqual(value['target'], '02.01.1')
        self.assertEqual(detail['planning_history'][-1]['resolutions'][ident], value)
        row, = tracker.rejected(resolution=kind)['items']
        self.assertEqual(row['rejection']['resolution'], value)
        self.assertEqual(row['decision_history'][-1]['resolution'], value)
        self.assertFalse(detail['complete']); self.assertFalse(tracker.status(ident)['selectable'])
        self.assertEqual(detail['delivery_membership'], dict(group_gates=[], sequence=None))
        self.assertNotIn(ident, [i for unit in tracker.plan()['forecast'] for i in unit['tasks']])
        return value

    def test_each_kind_round_trips_cli_api_creation_history_and_register(self):
        # Each path uses a fresh project; assertions inspect real published state.
        for kind in KINDS:
            for creation in (False, True):
                for api in (False, True):
                    with self.subTest(kind=kind, creation=creation, api=api), tempfile.TemporaryDirectory() as d:
                        root = Path(d); initialize(root)
                        add_task(root, '02.01.1', title='Replacement', aliases=['replacement'])
                        ident = '01.01.1'
                        if not creation:
                            add_task(root, ident, title='Candidate')
                        before = Tracker(root).file_bytes('done')
                        with forbid_providers():
                            if api:
                                project = Project(root)
                                result = (project.command('add_task', dict(ident=ident, title='Candidate', disposition='rejected', reason='No delivery', **self.options(kind)))
                                          if creation else project.command('disposition_tasks', dict(targets=[ident], disposition='rejected', reason='No delivery', **self.options(kind))))
                                self.assertFalse(result.to_dict()['data'].get('completion_evidence', False))
                            else:
                                words = (['add', ident, '--title', 'Candidate', '--disposition', 'rejected'] if creation else
                                         ['disposition', ident, '--to', 'rejected'])
                                code, out, err = invoke(root, *words, '--reason', 'No delivery', *self.words(kind))
                                self.assertEqual((code, err), (0, ''), out + err)
                            tracker = Tracker(root)
                            self.assert_resolution(tracker, ident, kind)
                            self.assertEqual(tracker.file_bytes('done'), before)
                            self.assertEqual(check_project(tracker, generated=True, strict_evidence=True)['warnings'], [])

    def test_evidence_is_retained_exactly_without_a_completion_and_try_again_is_reconsideration(self):
        _, note = note_task(self.root, 'idea', message='Actual experiment failed.')
        note_id = note['note']['operation_id']
        before = Tracker(self.root)
        with forbid_providers():
            self.change('idea', '--to', 'rejected', '--reason', 'Attempt failed', '--resolution', 'failed-attempt',
                        '--evidence-note', note_id, '--evidence-message', '  Error café\r\nTrace \x1b[31m  ')
        value = self.assert_resolution(Tracker(self.root), '01.01', 'failed-attempt')
        self.assertEqual(value['evidence'], dict(notes=[note_id], message='Error café\r\nTrace \x1b[31m'))
        self.assertEqual(Tracker(self.root).state['notes'], before.state['notes'])
        self.assertEqual(Tracker(self.root).file_bytes('done'), before.file_bytes('done'))
        code, out, err = invoke(self.root, 'status', 'idea', '--history', human=True)
        self.assertEqual((code, err), (0, '')); self.assertIn('failed-attempt', out); self.assertNotIn('\x1b', out)
        self.change('idea', '--to', 'unplanned', '--reason', 'Try another approach')
        detail = Tracker(self.root).status('idea', history=True)
        self.assertNotIn('resolution', detail['planning_decision'])
        self.assertEqual(detail['planning_history'][0]['resolutions']['01.01'], value)
        self.assertFalse(detail['complete'])

    def test_resolution_and_reason_amendments_are_explicit_and_keyed_retries_are_read_only(self):
        self.change('idea', '--to', 'rejected', '--reason', 'Decline', '--resolution', 'wont-fix')
        words = ['idea', '--to', 'rejected', '--reason', 'Decline', '--resolution', 'infeasible']
        self.refused(*words, code='conflict')
        words += ['--amend-resolution', '--request-id', 'amend']
        before = managed(self.root)
        preview = self.change(*words, '--dry-run')
        self.assertEqual(managed(self.root), before)
        result = self.change(*words, '--expected-revision', preview['revision'])
        self.assertEqual(result['event']['kind'], 'resolution_amendment')
        before = managed(self.root)
        repeat = self.change(*words, '--expected-revision', preview['revision'])
        self.assertTrue(repeat['already_applied']); self.assertEqual(repeat['operation_id'], result['operation_id'])
        self.assertEqual(managed(self.root), before)
        self.refused(*words, '--evidence-message', 'Wrong kind', code='invalid_arguments')
        self.refused('idea', '--to', 'rejected', '--reason', 'Different', '--resolution', 'failed-attempt', '--amend-resolution', code='conflict')
        self.change('idea', '--to', 'rejected', '--reason', 'Different', '--resolution', 'failed-attempt',
                    '--amend-resolution', '--amend-reason')
        self.refused(*words, code='conflict')
        self.change('idea', '--to', 'rejected', '--reason', 'Clarified', '--amend-reason')
        detail = Tracker(self.root).status('idea', history=True)
        self.assertEqual(detail['planning_decision']['resolution'], {'kind': 'failed-attempt'})
        self.assertEqual([e['resolutions']['01.01']['kind'] for e in detail['planning_history']],
                         ['wont-fix', 'infeasible', 'failed-attempt', 'failed-attempt'])

    def test_batch_amendment_tracks_resolution_only_changes_and_preserves_other_participants(self):
        add_task(self.root, '01.02', title='Other')
        self.change('idea', '--to', 'rejected', '--reason', 'Same', '--resolution', 'wont-fix')
        original = Tracker(self.root).status('idea')['planning_decision']
        self.change('01.02', '--also', 'idea', '--to', 'rejected', '--reason', 'Other reason', '--resolution', 'infeasible')
        self.assertEqual(Tracker(self.root).status('idea')['planning_decision'], original)
        self.change('idea', '--also', '01.02', '--to', 'rejected', '--reason', 'Same', '--amend-reason',
                    '--resolution', 'infeasible', '--amend-resolution')
        self.assertEqual(Tracker(self.root).status('idea')['planning_decision']['resolution']['kind'], 'infeasible')
        self.assertEqual(Tracker(self.root).status('01.02')['planning_decision']['reason'], 'Same')
        self.strict()

    def test_invalid_links_and_evidence_refuse_without_writes_or_id_allocation(self):
        add_task(self.root, 'G02.1', title='Gate')
        add_task(self.root, '03.01', title='Retired', aliases=['retired'])
        self.call('remove', '03.01')
        for kind in LINK_KINDS:
            for target in ('idea', 'missing', 'retired', 'G02.1'):
                self.refused('idea', '--to', 'rejected', '--reason', 'No', '--resolution', kind, '--resolution-target', target)
                before = managed(self.root)
                code, out, err = invoke(self.root, 'add', '01.01.1', '--title', 'Invalid', '--disposition', 'rejected',
                                        '--reason', 'No', '--resolution', kind, '--resolution-target', '01.01.1' if target == 'idea' else target)
                self.assertEqual((code, out), (2, ''), err); self.assertEqual(managed(self.root), before)
        for options in (['--resolution', 'duplicate-of'], ['--resolution', 'wont-fix', '--resolution-target', 'replacement'],
                        ['--resolution-target', 'replacement'], ['--evidence-message', 'Missing kind'],
                        ['--resolution', 'failed-attempt', '--evidence-note', '0' * 32],
                        ['--resolution', 'failed-attempt', '--evidence-message', ' '],
                        ['--resolution', 'failed-attempt', '--evidence-message', 'x' * 16385]):
            self.refused('idea', '--to', 'rejected', '--reason', 'No', *options)
        for destination in ('planned', 'unplanned'):
            self.refused('idea', '--to', destination, '--reason', 'No', '--resolution', 'infeasible')
        self.refused('G02.1', '--to', 'rejected', '--reason', 'No', '--resolution', 'wont-fix')

    def test_alias_title_edits_keep_canonical_links_and_replacement_warnings_are_snapshot_reads(self):
        self.change('idea', '--to', 'rejected', '--reason', 'Use replacement', *self.words('superseded-by'))
        snapshot = Project(self.root).capture()
        edit_task(self.root, 'replacement', changes={'title': 'Renamed replacement', 'aliases': ['renamed']})
        self.assert_resolution(Tracker(self.root), '01.01', 'superseded-by')
        self.change('renamed', '--to', 'rejected', '--reason', 'Also declined')
        decision = Tracker(self.root).status('idea')['planning_decision']
        self.assertEqual(decision['resolution_target']['warning'], 'replacement is rejected')
        self.call('remove', 'renamed')
        before = managed(self.root)
        with forbid_providers():
            row, = self.call('status', '--rejected', '--resolution', 'superseded-by')['items']
            self.assertEqual(row['rejection']['resolution_target']['warning'], 'replacement is retired')
            code, out, err = invoke(self.root, 'status', 'idea', human=True)
            self.assertEqual((code, err), (0, '')); self.assertIn('02.01.1: replacement is retired', out)
        self.assertEqual(managed(self.root), before)
        self.assertNotIn('warning', snapshot.status('idea').to_dict()['data']['planning_decision']['resolution_target'])
        self.change('idea', '--to', 'rejected', '--reason', 'Clarify after retirement', '--amend-reason')
        self.call('restore', '02.01.1')
        self.call('remove', 'idea'); self.call('restore', 'idea')
        self.assertEqual(Tracker(self.root).status('idea')['planning_decision']['resolution']['target'], '02.01.1')
        self.strict()

    def test_register_filters_before_paging_and_legacy_rejections_render_unchanged(self):
        self.change('idea', '--to', 'rejected', '--reason', 'Legacy')
        legacy = self.call('status', 'idea')
        self.assertNotIn('resolution', legacy['planning_decision'])
        code, out, _ = invoke(self.root, 'status', 'idea', human=True)
        self.assertEqual(code, 0); self.assertNotIn('Resolution:', out)
        for n, kind in enumerate(('infeasible', 'wont-fix', 'infeasible'), 2):
            add_task(self.root, f'01.0{n}', title=f'Closed {n}', disposition='rejected', reason='No', resolution=kind, labels=['closed'])
        before = managed(self.root)
        report = self.call('status', '--rejected', '--resolution', 'infeasible', '--label', 'closed', '--limit', '1', '--offset', '1')
        self.assertEqual((report['matched'], report['displayed'], report['rejected_count']), (2, 1, 4))
        self.assertEqual([r['task'] for r in report['items']], ['01.04'])
        self.assertEqual(report['matched_disposition_counts'], dict(planned=0, unplanned=0, rejected=2))
        code, out, err = invoke(self.root, 'status', '--rejected', '--resolution', 'wont-fix', '--id', human=True)
        self.assertEqual((code, out, err), (0, '01.03\n', ''))
        self.assertEqual(Project(self.root).capture().rejected(resolution='infeasible').to_dict()['data']['matched'], 2)
        self.call('status', '--resolution', 'wont-fix', expected=2)
        with self.assertRaises(TaskError): Tracker(self.root).rejected(resolution='unknown')
        self.assertEqual(managed(self.root), before)

    def test_review_tokens_bind_resolution_targets_for_cli_and_revision_objects(self):
        options = dict(reason='No', resolution='duplicate-of', resolution_target='replacement')
        revision = DispositionRevision.capture(Tracker(self.root), ['idea'], 'rejected', **options)
        preview = self.change('idea', '--to', 'rejected', '--reason', 'No', *self.words('duplicate-of'), '--dry-run')
        self.change('replacement', '--to', 'rejected', '--reason', 'Replacement declined')
        self.refused('idea', '--to', 'rejected', '--reason', 'No', *self.words('duplicate-of'),
                     '--expected-revision', preview['revision'], code='conflict')
        with self.assertRaises(TaskError) as error:
            transition_tasks(self.root, ['idea'], 'rejected', expected_revision=revision, **options)
        self.assertEqual(error.exception.details['reason'], 'stale_revision')

    def test_rejected_creation_preview_revision_and_automatic_keyed_retry(self):
        words = ['add', '--group', '04', '--title', 'Declined', '--disposition', 'rejected', '--reason', 'No',
                 '--resolution', 'duplicate-of', '--resolution-target', 'replacement', '--request-id', 'create.36']
        before = managed(self.root)
        preview = self.call(*words, '--dry-run')
        self.assertEqual(managed(self.root), before)
        self.assertEqual(preview['planning']['resolution'], dict(kind='duplicate-of', target='02.01.1'))
        result = self.call(*words, '--expected-revision', preview['revision'])
        self.assertEqual(result['task'], preview['candidate_id'])
        before = managed(self.root)
        repeated = self.call(*words, '--expected-revision', preview['revision'])
        self.assertEqual(repeated['planning_decision']['operation_id'], result['planning_decision']['operation_id'])
        self.assertEqual(managed(self.root), before)
        self.call(*words, '--description', 'Different', expected=2)
        self.assertEqual(managed(self.root), before)
        self.change(result['task'], '--to', 'unplanned', '--reason', 'Reconsider')
        before = managed(self.root); self.call(*words, expected=2); self.assertEqual(managed(self.root), before)

    def test_creation_stale_revision_or_conflicting_retry_key_publishes_nothing(self):
        words = ['add', '03.01', '--title', 'Closed', '--disposition', 'rejected', '--reason', 'No', '--resolution', 'wont-fix']
        preview = self.call(*words, '--dry-run')
        edit_task(self.root, 'idea', changes={'title': 'Concurrent work'})
        before = managed(self.root)
        error = self.call(*words, '--expected-revision', preview['revision'], expected=2)
        self.assertEqual(error['details']['reason'], 'stale_revision'); self.assertEqual(managed(self.root), before)
        note_task(self.root, 'idea', message='Observation', request_id='reserved')
        before = managed(self.root); self.call(*words, '--request-id', 'reserved', expected=2)
        self.assertEqual(managed(self.root), before)

    def test_supported_api_refuses_invalid_resolutions_links_and_evidence_without_writes(self):
        project = Project(self.root)
        for options in (dict(resolution='unknown'), dict(resolution={}), dict(resolution='duplicate-of'),
                        dict(resolution='superseded-by', resolution_target='idea'),
                        dict(resolution='duplicate-of', resolution_target='unknown'),
                        dict(resolution='wont-fix', evidence_message='Not an attempt'),
                        dict(resolution='failed-attempt', evidence_notes=['0' * 32]),
                        dict(resolution='failed-attempt', evidence_notes='not a list'),
                        dict(resolution='infeasible', amend_resolution=1)):
            for creation in (False, True):
                if creation and 'amend_resolution' in options: continue
                with self.subTest(options=options, creation=creation):
                    before = managed(self.root)
                    with self.assertRaises(ApiError):
                        if creation:
                            project.command('add_task', dict(ident='03.01', title='Invalid', disposition='rejected', reason='No',
                                **({**options, 'resolution_target': '03.01'} if options.get('resolution_target') == 'idea' else options)))
                        else:
                            project.command('disposition_tasks', dict(targets=['idea'], disposition='rejected', reason='No', **options))
                    self.assertEqual(managed(self.root), before)

    def test_creation_keyed_retry_with_authored_model_preserves_validation_and_allocation(self):
        validator = mock.Mock()
        # Auto policy for an opaque request may be accepted without a provider;
        # the important boundary is that a published retry does not re-author it.
        options = dict(title='Closed model proposal', disposition='rejected', reason='No', resolution='infeasible',
                       request_id='model.creation', model_override={'provider': 'missing', 'spec': 'opaque'})
        first = add_task(self.root, '03.01', **options)
        before = managed(self.root)
        repeated = add_task(self.root, '03.01', _model_validator=validator, **options)
        self.assertEqual(repeated.added_task, first.added_task)
        validator.assert_not_called(); self.assertEqual(managed(self.root), before)

    def test_target_retired_between_capture_and_writer_lock_is_refused_without_losing_other_writer(self):
        from queuetie.disposition_operations import state_lock
        captured = []
        @contextmanager
        def competing_writer(root):
            self.call('remove', 'replacement')
            captured.append(managed(self.root))
            with state_lock(root):
                yield
        with mock.patch('queuetie.disposition_operations.state_lock', competing_writer):
            error = self.change('idea', '--to', 'rejected', '--reason', 'Use replacement',
                                *self.words('superseded-by'), expected=2)
        self.assertEqual(error['code'], 'conflict')
        self.assertEqual(managed(self.root), captured[0])
        self.assertEqual(Tracker(self.root).tasks['01.01'].disposition, 'planned')

    def test_amending_link_or_evidence_without_changing_kind_requires_explicit_consent(self):
        self.change('idea', '--to', 'rejected', '--reason', 'No', *self.words('duplicate-of'))
        add_task(self.root, '03.01', title='Another replacement')
        words = ['idea', '--to', 'rejected', '--reason', 'No', '--resolution', 'duplicate-of', '--resolution-target', '03.01']
        self.refused(*words, code='conflict')
        self.change(*words, '--amend-resolution')
        self.assertEqual(Tracker(self.root).status('idea')['planning_decision']['resolution']['target'], '03.01')
        self.change('idea', '--to', 'rejected', '--reason', 'No', '--resolution', 'failed-attempt',
                    '--evidence-message', 'First evidence', '--amend-resolution')
        words = ['idea', '--to', 'rejected', '--reason', 'No', '--resolution', 'failed-attempt', '--evidence-message', 'Second evidence']
        self.refused(*words, code='conflict')
        self.change(*words, '--amend-resolution')
        detail = Tracker(self.root).status('idea', history=True)
        self.assertEqual(detail['planning_decision']['resolution']['evidence']['message'], 'Second evidence')
        self.assertEqual(detail['planning_history'][-2]['resolutions']['01.01']['evidence']['message'], 'First evidence')
        self.strict()


class ResolutionRecoveryTests(CommitmentCase):
    def interrupt(self, words, step, after):
        paths = []
        def write(path, content):
            paths.append(path)
            if len(paths) == step and not after: raise OSError('resolution publication boundary')
            atomic_write(path, content)
            if len(paths) == step and after: raise OSError('resolution publication boundary')
        with mock.patch('queuetie.operations.atomic_write', side_effect=write):
            code, out, err = invoke(self.root, *words)
        self.assertEqual((code, out), (2, ''), err)
        self.assertIn('resolution publication boundary', err)
        return paths

    def test_every_creation_transition_and_amendment_boundary_recovers_exactly_once(self):
        for mode, steps in (('creation', 5), ('transition', 5), ('amendment', 3)):
            for step in range(1, steps + 1):
                for after in (False, True):
                    with self.subTest(mode=mode, step=step, after=after), tempfile.TemporaryDirectory() as d:
                        self.root = Path(d); initialize(self.root)
                        config = self.root / 'queuetie.toml'
                        config.write_bytes(config.read_bytes() + b'\n[views]\npending = "Roadmap.md"\n')
                        add_task(self.root, '01.01', title='Candidate')
                        add_task(self.root, '02.01', title='Replacement', aliases=['replacement'])
                        if mode == 'amendment':
                            disposition_tasks(self.root, ['01.01'], 'rejected', reason='No', resolution='wont-fix')
                        words = (['add', '01.02', '--title', 'Closed', '--disposition', 'rejected'] if mode == 'creation' else
                                 ['disposition', '01.01', '--to', 'rejected'])
                        words += ['--reason', 'No', '--resolution', 'superseded-by', '--resolution-target', 'replacement', '--request-id', 'decision']
                        if mode == 'amendment': words += ['--amend-resolution']
                        before = Tracker(self.root); events = len(before.state.get('planning_events', []))
                        self.assertNotIn(before.config.done, self.interrupt(words, step, after))
                        state = decode_state(before.config.state.read_bytes(), 'state')
                        receipt = state.get('pending_planning')
                        event = deepcopy(receipt['event'] if receipt else state.get('planning_events', [])[-1] if state.get('planning_events') else None)
                        if step == 1 and not after and mode == 'amendment': event = None
                        # Exact keyed retry and sync exercise both recovery entrypoints.
                        if after: self.call('sync')
                        self.call(*words); self.call('sync')
                        final = Tracker(self.root)
                        actual = final.state['planning_events'][-1]
                        if event is not None: self.assertEqual(actual, event)
                        self.assertEqual(len(final.state['planning_events']), events + 1)
                        self.assertEqual(actual['resolutions'][actual['targets'][0]], dict(kind='superseded-by', target='02.01'))
                        self.assertEqual(final.file_bytes('done'), before.file_bytes('done'))
                        captured = managed(self.root); self.call(*words); self.assertEqual(managed(self.root), captured)
                        self.strict()

    def test_recomputed_pending_receipt_cannot_change_resolution_semantics(self):
        for creation in (False, True):
            with self.subTest(creation=creation), tempfile.TemporaryDirectory() as d:
                self.root = Path(d); initialize(self.root); add_task(self.root, '01.01', title='Candidate')
                words = (['add', '01.02', '--title', 'Closed', '--disposition', 'rejected'] if creation else
                         ['disposition', '01.01', '--to', 'rejected'])
                words += ['--reason', 'No', '--resolution', 'wont-fix', '--request-id', 'closure']
                self.interrupt(words, 2, False)
                state_path = Tracker(self.root, _allow_pending_planning=True).config.state
                state = decode_state(state_path.read_bytes(), 'state'); receipt = state['pending_planning']
                receipt['event']['resolutions'][receipt['event']['targets'][0]]['kind'] = 'infeasible'
                receipt['intent_sha256'] = intent_digest(receipt)
                atomic_write(state_path, json.dumps(state) + '\n')
                before = managed(self.root); self.call('sync', expected=2); self.assertEqual(managed(self.root), before)

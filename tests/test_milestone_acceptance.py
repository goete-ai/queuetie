"""Scoped acceptance uses the completion journal, its receipts and corrections."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
from unittest import mock

from queuetie.acceptance import fingerprint, proposal, scope
from queuetie.errors import TaskError
from queuetie.journal import read_journal
from queuetie.lifecycle import reopen_task
from queuetie.milestone_ops import change_milestone
from queuetie.operations import add_task, change_state, done_task, edit_task, initialize
from queuetie.sequence_ops import change_sequence
from queuetie.storage import atomic_write
from queuetie.tracker import Tracker
from queuetie.validation import check_project
from disposition_storage_support import as_schema, managed
from test_product import ProductCase


class MilestoneAcceptanceTests(ProductCase):
    def setup_scope(self, *, root=None, verification=()):
        root = root or self.root
        initialize(root)
        for ident in ('01.01', '02.01', *verification, 'G42.1'):
            add_task(root, ident, title=ident)
        change_milestone(root, 'add', 'feature', title='Feature', description='Reviewed contract.',
                         items=['02.01', '01.01'], gate='G42.1', convert_gate=True, requires=verification)
        for ident in ('01.01', '02.01', *verification):
            done_task(root, ident, message='Implementation verified: ' + ident)

    def accept(self, **kwargs):
        return done_task(self.root, 'G42.1', message='Checks passed; no platform claim.', **kwargs)

    def accepted(self):
        return Tracker(self.root).milestone_status('feature')['acceptance']

    def test_readiness_is_not_acceptance_and_snapshot_binds_exact_evidence(self):
        self.setup_scope(verification=('03.01', '03.02'))
        prior = managed(self.root)
        state = Tracker(self.root).milestone_status('feature')
        self.assertTrue(state['implementation_complete'])
        self.assertTrue(state['gate']['prerequisite_ready'])
        self.assertFalse(state['acceptance']['accepted'])
        self.assertEqual(state['acceptance']['state'], 'pending')
        preview = self.accept(dry_run=True).preview['completion']['acceptance']
        self.assertEqual(prior, managed(self.root))
        self.assertNotIn('event', preview)
        self.accept(expected_acceptance=preview['revision'])
        accepted = self.accepted()
        self.assertTrue(accepted['accepted'])
        self.assertEqual(accepted['revision'], preview['revision'])
        snapshot = accepted['snapshot']
        self.assertEqual(snapshot['scope']['members'], ['01.01', '02.01'])
        self.assertEqual(set(snapshot['evidence']), {'01.01', '02.01', '03.01', '03.02'})
        self.assertTrue(all(r['kind'] == 'cycle' for r in snapshot['evidence'].values()))
        record = read_journal(self.root/'DONE.md').by_task['G42.1'][-1]
        self.assertEqual(record.acceptance_digest, fingerprint(snapshot))
        self.assertEqual(record.payload, 'Checks passed; no platform claim.\n')
        self.assertEqual(Tracker(self.root).state['completions']['G42.1'][-1]['acceptance_digest'], fingerprint(snapshot))
        self.assertEqual(Tracker(self.root).status('G42.1', history=True)['history'][-1]['acceptance'], snapshot)
        snapshot['scope']['members'].clear()
        self.assertEqual(self.accepted()['snapshot']['scope']['members'], ['01.01', '02.01'])
        self.assertEqual(check_project(Tracker(self.root), generated=True, strict_evidence=True)['result'], 'ok')

    def test_zero_verification_sequence_selector_and_exact_retry(self):
        self.setup_scope()
        change_sequence(self.root, 'add', 'checks', title='Checks', items=['G42.1'])
        for options in ({'no_message': True}, {'message': '  '}, {'message': '*No completion message supplied (--no-message).*'}):
            before = managed(self.root)
            with self.assertRaises(TaskError):
                done_task(self.root, 'checks', sequence=True, **options)
            self.assertEqual(before, managed(self.root))
        preview = done_task(self.root, 'checks', sequence=True, message='Accepted.', dry_run=True).preview
        revision = preview['completion']['acceptance']['revision']
        done_task(self.root, 'checks', sequence=True, message='Accepted.', expected_acceptance=revision)
        before = managed(self.root)
        done_task(self.root, 'G42.1', message='Accepted.', expected_acceptance=revision)
        done_task(self.root, 'checks', sequence=True, message='Accepted.', expected_acceptance=revision)
        self.assertEqual(before, managed(self.root))
        self.assertEqual(len(read_journal(self.root/'DONE.md').by_task['G42.1']), 1)

    def test_scope_revision_ignores_labels_titles_and_member_order(self):
        self.setup_scope()
        preview = self.accept(dry_run=True).preview['completion']['acceptance']
        edit_task(self.root, '01.01', changes={'labels': ['review'], 'title': 'Changed classification'})
        change_milestone(self.root, 'edit', 'feature', title='Another title', items=['01.01', '02.01'])
        self.accept(expected_acceptance=preview['revision'])
        frozen = self.accepted()['snapshot']
        journal = (self.root/'DONE.md').read_bytes()
        edit_task(self.root, 'G42.1', changes={'labels': ['passed'], 'title': 'Display title'})
        change_milestone(self.root, 'edit', 'feature', title='Display scope')
        add_task(self.root, '01.02', title='Future work')
        self.assertEqual(self.accepted()['snapshot'], frozen)
        self.assertTrue(self.accepted()['accepted'])
        self.assertEqual((self.root/'DONE.md').read_bytes(), journal)

    def test_stale_scope_and_changed_completion_cycle_refuse_before_publication(self):
        self.setup_scope()
        revision = self.accept(dry_run=True).preview['completion']['acceptance']['revision']
        change_milestone(self.root, 'edit', 'feature', description='New acceptance contract.')
        before = managed(self.root)
        with self.assertRaisesRegex(TaskError, 'scope or evidence changed'):
            self.accept(expected_acceptance=revision)
        self.assertEqual(before, managed(self.root))
        revision = self.accept(dry_run=True).preview['completion']['acceptance']['revision']
        reopen_task(self.root, '01.01', reason='Repeat verification')
        done_task(self.root, '01.01', message='Implementation verified: 01.01')
        before = managed(self.root)
        with self.assertRaisesRegex(TaskError, 'scope or evidence changed'):
            self.accept(expected_acceptance=revision)
        self.assertEqual(before, managed(self.root))

    def test_shared_prerequisite_acceptance_and_reopening_retain_old_claims(self):
        self.setup_scope()
        add_task(self.root, 'G43.1', title='Other acceptance')
        change_milestone(self.root, 'add', 'other', title='Other', items=['01.01'], gate='G43.1', convert_gate=True)
        done_task(self.root, 'G43.1', message='Other accepted.')
        change_milestone(self.root, 'edit', 'feature', requires=['G43.1'])
        self.accept()
        old = self.accepted()['snapshot']
        self.assertIsNotNone(old['evidence']['G43.1']['acceptance_digest'])
        with self.assertRaisesRegex(TaskError, 'exact affected-item'):
            reopen_task(self.root, 'G43.1', reason='Correct verification')
        reopened, _ = reopen_task(self.root, 'G43.1', also=['G42.1'], reason='Correct verification')
        self.assertFalse(reopened.tasks['G42.1'].done)
        self.assertEqual(self.accepted()['state'], 'pending')
        done_task(self.root, 'G43.1', message='Other reaccepted.')
        self.accept()
        new = self.accepted()['snapshot']
        self.assertNotEqual(old['event']['cycle'], new['event']['cycle'])
        self.assertNotEqual(old['evidence']['G43.1']['cycle'], new['evidence']['G43.1']['cycle'])
        self.assertEqual(read_journal(self.root/'DONE.md').by_task['G42.1'][0].acceptance, old)
        self.assertEqual(check_project(Tracker(self.root), generated=True, strict_evidence=True)['result'], 'ok')

    def test_completed_members_associate_without_reopening_or_backdating(self):
        self.setup_scope()
        prior = read_journal(self.root/'DONE.md')
        self.accept()
        add_task(self.root, 'G43.1', title='New review')
        change_milestone(self.root, 'add', 'review', title='Review', gate='G43.1', convert_gate=True, items=['01.01', '02.01'])
        state = Tracker(self.root).milestone_status('review')
        self.assertTrue(state['implementation_complete'])
        self.assertEqual(state['acceptance']['state'], 'pending')
        done_task(self.root, 'G43.1', message='Review accepted today.')
        for ident in ('01.01', '02.01'):
            self.assertEqual(read_journal(self.root/'DONE.md').by_task[ident], prior.by_task[ident])

    def test_contract_and_joint_unit_changes_require_explicit_reconciliation(self):
        self.setup_scope()
        add_task(self.root, 'G43.1', title='Consumer', requires=['G42.1'])
        self.accept(); done_task(self.root, 'G43.1', message='Consumer accepted.')
        add_task(self.root, '01.02', title='Partner')
        done_task(self.root, '01.02', message='Partner verified.')
        before = managed(self.root)
        for call in (lambda: change_milestone(self.root, 'edit', 'feature', description='Changed.'),
                     lambda: edit_task(self.root, 'G42.1', changes={'description': 'Changed gate contract.'}),
                     lambda: change_milestone(self.root, 'edit', 'feature', items=['01.01','01.02','02.01'])):
            with self.assertRaises(TaskError): call()
            self.assertEqual(before, managed(self.root))
        reopen_task(self.root, 'G42.1', also=['G43.1'], reason='Review expanded scope')
        change_milestone(self.root, 'edit', 'feature', items=['01.01','01.02','02.01'])
        edit_task(self.root, '01.01', also=['01.02'], changes={'unit': 'joint'})
        self.accept()
        self.assertEqual(self.accepted()['snapshot']['scope']['units']['01.01'], ['01.01','01.02'])
        self.assertFalse(Tracker(self.root).tasks['G43.1'].done)

    def test_manual_stale_scope_diagnosed_and_exact_retry_cannot_rebind(self):
        self.setup_scope(); self.accept()
        path = self.root/'TASKS.md'
        atomic_write(path, path.read_text().replace('Reviewed contract.', 'Unreviewed contract.'))
        before = managed(self.root)
        self.assertEqual(self.accepted()['state'], 'stale')
        with self.assertRaisesRegex(TaskError, 'accepted scope'):
            check_project(Tracker(self.root))
        with self.assertRaisesRegex(TaskError, 'accepted scope'): self.accept()
        self.assertEqual(before, managed(self.root))
        reopen_task(self.root, 'G42.1', reason='Review manually changed contract')
        self.accept()
        self.assertEqual(len(read_journal(self.root/'DONE.md').by_task['G42.1']), 2)

    def test_snapshot_and_ledger_tampering_and_orphan_metadata_are_rejected(self):
        self.setup_scope(); self.accept()
        path = self.root/'DONE.md'; valid = path.read_text()
        for text in (valid.replace('Reviewed contract.', 'Forged contract.'),
                     valid + '\n<!-- task-acceptance: broken -->\n',
                     '\n'.join(line for line in valid.split('\n') if not line.startswith('<!-- task-acceptance:'))):
            atomic_write(path, text)
            with self.assertRaises(TaskError): check_project(Tracker(self.root))
        atomic_write(path, valid)
        self.assertTrue(self.accepted()['accepted'])

    def test_receipt_semantic_reconstruction_rejects_forged_snapshot(self):
        self.setup_scope()
        def writer(path, text):
            if path.name == 'DONE.md': raise OSError('interrupted evidence')
            atomic_write(path, text)
        with mock.patch('queuetie.operations.atomic_write', side_effect=writer):
            with self.assertRaises(OSError): self.accept()
        path = self.root/'task-state.json'; original = json.loads(path.read_text())
        receipt = original['pending_completion']
        self.assertEqual(receipt['schema'], 2)
        changed = deepcopy(original)
        accepted = changed['pending_completion']['acceptance']
        accepted['evidence']['01.01'].update(kind='unknown', cycle=None, digest=None, recorded_at=None, head=None)
        accepted['revision'] = fingerprint({k: accepted[k] for k in ('scope_revision','evidence','gate_history')})
        changed['pending_completion']['event']['acceptance_digest'] = fingerprint(accepted)
        atomic_write(path, json.dumps(changed))
        before = managed(self.root)
        with self.assertRaisesRegex(TaskError, 'captured acceptance'): change_state(self.root, 'sync')
        self.assertEqual(before, managed(self.root))
        atomic_write(path, json.dumps(original)); change_state(self.root, 'sync')
        self.assertTrue(self.accepted()['accepted'])

    def test_native_completion_publication_boundaries_recover_one_snapshot(self):
        for step, after, recovery in ((1,False,'retry'), (1,True,'sync'), (2,False,'retry'),
                                     (2,True,'sync'), (3,False,'retry'), (3,True,'sync'),
                                     (4,False,'sync'), (4,True,'retry'), (5,False,'sync'), (5,True,'retry')):
            with self.subTest(step=step, after=after, recovery=recovery), tempfile.TemporaryDirectory() as directory:
                root = Path(directory); self.setup_scope(root=root)
                revision = done_task(root,'G42.1',message='Accepted.',dry_run=True).preview['completion']['acceptance']['revision']
                counter = 0
                def writer(path, text):
                    nonlocal counter
                    counter += 1
                    if counter == step and not after: raise OSError('boundary')
                    atomic_write(path, text)
                    if counter == step and after: raise OSError('boundary')
                with mock.patch('queuetie.operations.atomic_write', side_effect=writer):
                    with self.assertRaises(OSError): done_task(root,'G42.1',message='Accepted.',expected_acceptance=revision)
                if recovery == 'sync': change_state(root,'sync')
                else: done_task(root,'G42.1',message='Accepted.',expected_acceptance=revision)
                rows = read_journal(root/'DONE.md').by_task['G42.1']
                self.assertEqual(len(rows), 1)
                self.assertEqual(rows[0].acceptance['revision'], revision)
                self.assertEqual(check_project(Tracker(root), generated=True, strict_evidence=True)['result'], 'ok')

    def test_legacy_and_unknown_member_provenance_is_not_invented(self):
        from test_journal import record
        initialize(self.root)
        for ident in ('01.01', '02.01', 'G42.1'): add_task(self.root, ident, title=ident)
        tasks = self.root/'TASKS.md'
        atomic_write(tasks, tasks.read_text().replace('- [ ] **01.01', '- [x] **01.01').replace('- [ ] **02.01', '- [x] **02.01'))
        atomic_write(self.root/'DONE.md', '# Historical work\n\n' + record('01.01'))
        change_milestone(self.root, 'add', 'feature', title='Feature', gate='G42.1', convert_gate=True, items=['01.01','02.01'])
        before = managed(self.root)
        self.assertEqual(self.accepted()['state'], 'pending')
        self.assertEqual(before, managed(self.root))
        self.accept()
        refs = self.accepted()['snapshot']['evidence']
        self.assertEqual(refs['01.01']['kind'], 'legacy')
        self.assertIsNone(refs['01.01']['cycle'])
        self.assertEqual(refs['02.01']['kind'], 'unknown')
        self.assertIsNone(refs['02.01']['digest'])
        self.assertTrue(all(ref['recorded_at'] is None and ref['head'] is None for ref in refs.values()))
        with self.assertRaisesRegex(TaskError, 'no managed evidence'):
            check_project(Tracker(self.root), strict_evidence=True)
        # Reproduce a pre-31.03 scoped completion: an ordinary legacy record
        # and checkbox, with no invented acceptance snapshot or ledger cycle.
        journal = read_journal(self.root/'DONE.md')
        retained = journal.text[:journal.sections['G42.1'].start] + record('G42.1', payload='Legacy acceptance.\n')
        atomic_write(self.root/'DONE.md', retained)
        # Such a record also predates scope history (38.02), which would place the cycle.
        state = as_schema(Tracker(self.root).state, 10)
        state['completions'].pop('G42.1')
        atomic_write(self.root/'task-state.json', json.dumps(state))
        before = managed(self.root)
        self.assertEqual(self.accepted()['state'], 'unknown')
        self.assertIn('unknown-scoped-acceptance', [w['code'] for w in check_project(Tracker(self.root))['warnings']])
        self.assertEqual(before, managed(self.root))

    def test_retirement_and_withdrawal_keep_frozen_member_evidence_resolvable(self):
        from queuetie.disposition_operations import transition_tasks
        from queuetie.removal import remove_tasks
        for withdraw in (False, True):
            with self.subTest(withdraw=withdraw), tempfile.TemporaryDirectory() as folder:
                root = Path(folder); self.setup_scope(root=root)
                done_task(root, 'G42.1', message='Original acceptance.')
                frozen = read_journal(root/'DONE.md').by_task['G42.1'][0].acceptance
                before = managed(root)
                with self.assertRaises(TaskError): remove_tasks(root, ['01.01'], allow_done=True)
                self.assertEqual(before, managed(root))
                reopen_task(root, 'G42.1', reason='Retire obsolete member from current scope')
                # Separate native corrections preserve the obligation until its
                # explicit edge edit. Atomic membership/withdrawal is 31.06.
                change_milestone(root, 'edit', 'feature', items=['02.01'], requires=['01.01'])
                edit_task(root, 'G42.1', changes={'requires': []})
                if withdraw:
                    transition_tasks(root, ['01.01'], 'unplanned', reason='Withdraw obsolete commitment', actions={'reopen':['01.01']})
                remove_tasks(root, ['01.01'], allow_done=not withdraw)
                done_task(root, 'G42.1', message='Reduced current scope accepted.')
                rows = read_journal(root/'DONE.md').by_task['G42.1']
                self.assertEqual(rows[0].acceptance, frozen)
                self.assertNotIn('01.01', rows[1].acceptance['evidence'])
                self.assertEqual(Tracker(root).status('01.01', history=True)['status'], 'removed')
                self.assertEqual(check_project(Tracker(root), generated=True, strict_evidence=True)['result'], 'ok')

    def test_reopening_requirement_renews_member_and_gate_cycles(self):
        self.setup_scope(); self.accept()
        old = self.accepted()['snapshot']
        impact = Tracker(self.root).reopen_impact('01.01')
        self.assertEqual(impact['required_also'], ['G42.1'])
        reopen_task(self.root, '01.01', reason='Repair member', also=['G42.1'])
        self.assertFalse(Tracker(self.root).milestone_status('feature')['implementation_complete'])
        done_task(self.root, '01.01', message='Repair verified.')
        with self.assertRaisesRegex(TaskError, 'scope or evidence changed'):
            self.accept(expected_acceptance=old['revision'])
        self.accept()
        new = self.accepted()['snapshot']
        self.assertEqual(old['scope_revision'], new['scope_revision'])
        self.assertNotEqual(old['evidence']['01.01']['cycle'], new['evidence']['01.01']['cycle'])

    def test_editor_revision_binds_entity_contract_and_transitive_evidence(self):
        from queuetie.authoring import EditorRevision, _signature
        self.setup_scope()
        tracker = Tracker(self.root)
        revision = EditorRevision(tracker.root, 'done', 'G42.1', False, tracker.config.raw,
                                  tracker.policy_bytes, _signature(tracker, 'G42.1', False))
        change_milestone(self.root, 'edit', 'feature', description='Edited outside gate task.')
        before = managed(self.root)
        with self.assertRaisesRegex(TaskError, 'target changed'):
            self.accept(expected_revision=revision)
        self.assertEqual(before, managed(self.root))

    def test_sequence_order_is_captured_and_changes_need_reopening(self):
        self.setup_scope()
        change_sequence(self.root, 'add', 'ordered', title='Real order', items=['01.01','02.01','G42.1'])
        self.accept()
        accepted = self.accepted()['snapshot']
        self.assertEqual(accepted['scope']['sequences']['ordered'], ['01.01','02.01','G42.1'])
        before = managed(self.root)
        with self.assertRaises(TaskError):
            change_sequence(self.root, 'edit', 'ordered', items=['02.01','01.01','G42.1'])
        self.assertEqual(before, managed(self.root))
        reopen_task(self.root, 'G42.1', reason='Review new actual sequence order')
        change_sequence(self.root, 'edit', 'ordered', items=['02.01','01.01','G42.1'])
        self.accept()
        self.assertNotEqual(accepted['scope_revision'], self.accepted()['snapshot']['scope_revision'])

    def test_interrupted_scope_or_evidence_edits_cannot_retarget_receipt(self):
        self.setup_scope()
        def writer(path, text):
            if path.name == 'TASKS.md': raise OSError('after evidence')
            atomic_write(path, text)
        revision = self.accept(dry_run=True).preview['completion']['acceptance']['revision']
        with mock.patch('queuetie.operations.atomic_write', side_effect=writer):
            with self.assertRaises(OSError): self.accept(expected_acceptance=revision)
        before = managed(self.root)
        with self.assertRaises(TaskError): self.accept(expected_acceptance='0'*64)
        with self.assertRaises(TaskError): change_milestone(self.root,'edit','feature',description='Concurrent writer')
        self.assertEqual(before, managed(self.root))
        tasks = self.root/'TASKS.md'; text = tasks.read_text()
        atomic_write(tasks, text.replace('Reviewed contract.', 'Changed after intent.'))
        before = managed(self.root)
        with self.assertRaises(TaskError): change_state(self.root, 'sync')
        self.assertEqual(before, managed(self.root))
        atomic_write(tasks, text)
        self.accept(expected_acceptance=revision)
        self.assertTrue(self.accepted()['accepted'])

    def test_sequence_transfer_reconciles_semantic_scope_even_with_completed_prerequisites(self):
        from queuetie.sequence_transfer_operations import transfer_tasks
        self.setup_scope()
        change_sequence(self.root, 'add', 'ordered', title='Order', items=['01.01','02.01'])
        self.accept(); old = self.accepted()['snapshot']
        request = dict(targets=['02.01'], source={'02.01': {'sequence':'ordered','position':1}},
                       destination='ordered', position=0, reason='Review changed ordering')
        _, preview = transfer_tasks(self.root, request, dry_run=True)
        self.assertEqual(preview['required_actions']['reopen'], ['G42.1'])
        self.assertFalse(preview['can_apply'])
        self.assertEqual(preview['impact_roots']['G42.1'][0]['kind'], 'acceptance_scope_changed')
        before = managed(self.root)
        with self.assertRaises(TaskError): transfer_tasks(self.root, request)
        self.assertEqual(before, managed(self.root))
        request['actions'] = preview['required_actions']
        def writer(path, text):
            if path.name == 'TASKS.md': raise OSError('transfer interruption')
            atomic_write(path, text)
        with mock.patch('queuetie.operations.atomic_write', side_effect=writer):
            with self.assertRaises(OSError): transfer_tasks(self.root, request)
        change_state(self.root, 'sync')
        self.assertEqual(self.accepted()['state'], 'pending')
        self.accept()
        self.assertNotEqual(self.accepted()['scope_revision'], old['scope_revision'])
        self.assertEqual(read_journal(self.root/'DONE.md').by_task['G42.1'][0].acceptance, old)
        self.assertEqual(check_project(Tracker(self.root), generated=True, strict_evidence=True)['result'], 'ok')

    def test_scope_changes_expose_completed_consumers_through_pending_intermediates(self):
        self.setup_scope(); self.accept()
        add_task(self.root, '04.01', title='Intermediate', requires=['G42.1'])
        add_task(self.root, '04.02', title='Consumer', requires=['04.01'])
        done_task(self.root, '04.01', message='Intermediate verified.')
        done_task(self.root, '04.02', message='Consumer verified.')
        reopen_task(self.root, 'G42.1', also=['04.01','04.02'], reason='Correct acceptance')
        # A retained ordinary claim beyond pending work is a supported legacy
        # graph shape; it cannot hide from old/new scoped correction impact.
        path = self.root/'TASKS.md'
        atomic_write(path, path.read_text().replace('- [ ] **04.02', '- [x] **04.02'))
        before = managed(self.root)
        with self.assertRaises(TaskError) as caught:
            change_milestone(self.root, 'edit', 'feature', description='Changed contract.')
        self.assertIn('04.02', caught.exception.details['tasks'])
        self.assertEqual(before, managed(self.root))

    def test_custom_paths_crlf_and_no_git_snapshot_provenance(self):
        from disposition_storage_support import PATHS
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            initialize(root, paths=PATHS)
            add_task(root, '01.01', title='Café')
            add_task(root, 'G42.1', title='Review')
            change_milestone(root, 'add', 'feature', title='Feature', gate='G42.1', convert_gate=True, items=['01.01'])
            tracker = Tracker(root)
            atomic_write(tracker.config.tasks, tracker.catalogue_text.replace('\n','\r\n'))
            done_task(root, '01.01', message='Member verified café.\r\n')
            done_task(root, 'G42.1', message='Acceptance café.\r\n')
            tracker = Tracker(root)
            record = read_journal(tracker.config.done).by_task['G42.1'][0]
            self.assertEqual(record.provenance, 'no-git')
            self.assertIsNone(record.acceptance['event']['head'])
            self.assertEqual(record.acceptance['scope']['members'], ['01.01'])
            before = managed(root)
            tracker.milestone_status('feature'); tracker.status('G42.1', history=True)
            check_project(tracker, generated=True, strict_evidence=True)
            self.assertEqual(before, managed(root))

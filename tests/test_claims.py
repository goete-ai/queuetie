"""36.02: independent cooperative claims, clocks, history and native interfaces."""
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
from unittest import mock

from queuetie.api import ApiError, Project
from queuetie.claim_operations import claim_task, release_claim, renew_claim, takeover_claim
from queuetie.claim_state import parse_time
from queuetie.commitments import disposition_tasks
from queuetie.errors import TaskError
from queuetie.lifecycle import reopen_task, restore_task
from queuetie.notes import note_task
from queuetie.operations import add_task, change_state, done_task, edit_task, initialize
from queuetie.removal import remove_tasks
from queuetie.sequence_ops import change_sequence
from queuetie.tracker import Tracker
from disposition_storage_support import forbid_providers, managed
from unplanned_commitment_support import CommitmentCase, invoke

NOW = datetime(2026, 10, 20, 3, 0, 0, tzinfo=timezone.utc)


@contextmanager
def at(now):
    with mock.patch('queuetie.clock.now_utc', return_value=now):
        yield


class ClaimTests(CommitmentCase):
    def setUp(self):
        super().setUp()
        self.time = at(NOW); self.time.__enter__(); self.addCleanup(self.time.__exit__, None,None,None)
        initialize(self.root,optional_groups=['90'])
        add_task(self.root, '02.01', title='Independent', aliases=['independent'])

    def claim(self, **options):
        return claim_task(self.root, 'idea', claimant='agent.a', **options)

    def refused_call(self, function, *args, expected_reason=None, **options):
        before=managed(self.root)
        with self.assertRaises(TaskError) as error: function(*args,**options)
        self.assertEqual(managed(self.root),before)
        if expected_reason: self.assertEqual(error.exception.details.get('reason'),expected_reason)
        return error.exception

    def test_claim_preview_is_read_only_and_claim_does_not_select_hold_plan_or_complete(self):
        before=managed(self.root); original=Tracker(self.root)
        with forbid_providers(), mock.patch('queuetie.claim_operations.uuid.uuid4', side_effect=AssertionError('preview identity')):
            _,preview=self.claim(dry_run=True,request_id='first')
        self.assertFalse(preview['event_identity_reserved']);self.assertEqual(managed(self.root),before)
        self.assertEqual(parse_time(preview['after']['expires_at']),NOW+timedelta(hours=1))
        tracker,result=self.claim(request_id='first',expected_revision=preview['revision'])
        lease=result['claim'];self.assertEqual(lease['claimant'],'agent.a')
        self.assertEqual(parse_time(lease['expires_at']),NOW+timedelta(hours=1))
        self.assertEqual(tracker.state['current'],original.state['current'])
        self.assertEqual(tracker.state['deferrals'],original.state['deferrals'])
        self.assertEqual(tracker.file_bytes('tasks'),original.file_bytes('tasks'))
        self.assertEqual(tracker.file_bytes('done'),original.file_bytes('done'))
        self.assertFalse(result['completion_evidence']);self.strict()

    def test_commands_cli_and_supported_python_api_preserve_detached_results(self):
        project=Project(self.root)
        preview=project.command('claim_task',dict(ident='idea',claimant='alpha',lease='5m',request_id='cli.api'),dry_run=True)
        result=project.command('claim_task',dict(ident='idea',claimant='alpha',lease='5m',request_id='cli.api'),expected_revision=preview.revision)
        captured=project.capture();data=result.data;data['claim']['claimant']='mutated'
        self.assertEqual(captured.status('idea').data['claim']['claimant'],'alpha')
        result=self.call('renew','idea','--claimant','alpha','--lease','5m','--request-id','renew')
        self.assertEqual(parse_time(result['claim']['expires_at']),NOW+timedelta(minutes=10))
        project.command('takeover_claim',dict(ident='idea',claimant='beta',force=True,reason='Reviewed handoff',request_id='take'))
        project.command('release_claim',dict(ident='idea',claimant='beta',request_id='release'))
        self.assertEqual(Tracker(self.root).state['claims'],{})
        self.assertEqual(captured.status('idea').data['claim']['claimant'],'alpha')
        self.assertEqual([e['operation'] for e in self.call('status','idea','--history')['claim_history']],['claim','renew','takeover','release'])
        with self.assertRaises(ApiError):project.command('renew_claim',dict(ident='idea',claimant='x',unexpected=1))

    def test_compound_transfer_and_bulk_rejection_end_claim_in_native_history(self):
        from queuetie.sequence_transfer_operations import transfer_tasks
        from sequence_transfer_support import fresh
        for bulk in (False, True):
            with self.subTest(bulk=bulk):
                ident = '02.01' if bulk else '01.01'
                claim_task(self.root, ident, claimant='agent.a')
                before = Tracker(self.root)
                request = fresh(before, [ident], None, None, key=None)
                request['planning'] = dict(targets=[ident], disposition='rejected', reason='Reviewed rejection')
                if bulk:
                    project = Project(self.root)
                    request.pop('request_id')
                    add_task(self.root, 'G50.1', title='Independent gate')
                    request['delivery'] = dict(gates={'G50.1': dict(requires=[])})
                    raw = dict(schema_version=1, request_id='bulk-reject', operations=[dict(kind='delivery', request=request)])
                    preview = project.preview(raw)
                    project.apply(raw, expected_revision=preview.revision)
                else:
                    _, preview = transfer_tasks(self.root, request, dry_run=True)
                    claim_task(self.root, ident, claimant='agent.b', force=True, reason='Changed handoff', operation='takeover')
                    self.refused_call(transfer_tasks, self.root, dict(request, expected_revision=preview['revision']))
                    transfer_tasks(self.root, request)
                tracker = Tracker(self.root)
                self.assertNotIn('claim', tracker.status(ident))
                event = tracker.status(ident, history=True)['claim_history'][-1]
                self.assertEqual(event['operation'], 'end')
                self.assertEqual(event['cause'], dict(operation='withdraw', operation_id=tracker.state['planning_events'][-1]['operation_id']))
                self.assertEqual(tracker.file_bytes('done'), before.file_bytes('done'))
                self.strict()

    def test_expiry_before_at_and_after_deadline_is_read_only_and_takeover_retains_expiry(self):
        self.claim(lease='10s',request_id='acquire')
        original=managed(self.root)
        for seconds,expected in ((9,False),(10,True),(11,True)):
            with self.subTest(seconds=seconds),at(NOW+timedelta(seconds=seconds)):
                tracker=Tracker(self.root);claim=tracker.status('idea')['claim']
                self.assertEqual(claim['reclaimable'],expected)
                history=tracker.status('idea',history=True)['claim_history']
                self.assertEqual([e['operation'] for e in history],['claim','expire'] if expected else ['claim'])
                self.assertEqual(managed(self.root),original)
        with at(NOW+timedelta(seconds=9)):
            self.refused_call(takeover_claim,self.root,'idea',claimant='beta',expected_reason='claim_conflict')
        with at(NOW+timedelta(seconds=10)):
            self.refused_call(renew_claim,self.root,'idea',claimant='agent.a',expected_reason='claim_expired')
            _,taken=takeover_claim(self.root,'idea',claimant='beta',lease='15s',request_id='take')
            self.assertEqual(parse_time(taken['claim']['expires_at']),NOW+timedelta(seconds=25))
            history=Tracker(self.root).status('idea',history=True)['claim_history']
            self.assertEqual([e['operation'] for e in history],['claim','expire','takeover'])
            self.assertEqual(parse_time(history[1]['recorded_at']),NOW+timedelta(seconds=10))
            self.assertNotIn('source',history[1]);self.strict()

    def test_same_claimant_is_required_for_renew_release_and_live_takeover_is_explicit(self):
        self.claim()
        for function in (renew_claim,release_claim):
            self.refused_call(function,self.root,'idea',claimant='different',expected_reason='claimant_mismatch')
        self.refused_call(takeover_claim,self.root,'idea',claimant='beta',expected_reason='claim_conflict')
        self.refused_call(takeover_claim,self.root,'idea',claimant='beta',force=True)
        _,result=takeover_claim(self.root,'idea',claimant='beta',force=True,reason='Approved local handoff')
        self.assertEqual(result['event']['reason'],'Approved local handoff')
        self.assertNotEqual(result['event']['before']['claim_id'],result['claim']['claim_id'])

    def test_keyed_retry_is_read_only_for_every_command_and_refuses_stale_or_cross_operation_keys(self):
        for operation,options in (('claim',{}),('renew',{'lease':'1m'}),('takeover',{'claimant':'beta','force':True,'reason':'Handoff'}),('release',{'claimant':'beta'})):
            args=dict(claimant='agent.a',request_id=operation,operation=operation);args.update(options)
            _,first=claim_task(self.root,'idea',**args)
            before=managed(self.root);_,repeat=claim_task(self.root,'01.01',**args)
            self.assertTrue(repeat['already_applied']);self.assertEqual(first['event'],repeat['event'])
            self.assertEqual(managed(self.root),before)
        self.refused_call(claim_task,self.root,'idea',claimant='agent.a',request_id='claim',expected_reason='stale_retry')
        self.refused_call(note_task,self.root,'idea',message='Unrelated observation',request_id='release',expected_reason='request_id_conflict')
        self.refused_call(disposition_tasks,self.root,['idea'],'rejected',reason='No',request_id='release')
        note_task(self.root,'idea',message='Observation',request_id='note')
        self.refused_call(claim_task,self.root,'idea',claimant='agent.a',request_id='note',expected_reason='request_id_conflict')

    def test_claimant_filtered_next_skips_others_with_explanations_but_default_stays_strict(self):
        change_state(self.root,'select',ident='idea');self.claim()
        tracker=Tracker(self.root)
        self.assertEqual(tracker.next_task()['task'],'01.01')
        result=tracker.next_task(claimant='beta')
        self.assertEqual(result['task'],'02.01');self.assertEqual(result['claim_skips'][0]['reason'],'claimed-by-other')
        self.assertEqual(tracker.state['current']['task'],'01.01')
        claim_task(self.root,'02.01',claimant='gamma')
        code,out,err=invoke(self.root,'next','--claimant','beta')
        self.assertEqual((code,err),(3,''),out+err)
        result=json.loads(out)['data'];self.assertEqual(result['selection_status'],'all-claimed')
        self.assertEqual(len(result['claim_skips']),2)

    def test_claims_are_visible_in_next_plan_ready_status_summary_and_history(self):
        self.claim()
        for result in (self.call('next'),self.call('status','idea'),self.call('plan')['forecast'][0],self.call('plan','--ready')[0]):
            self.assertEqual(result['claim']['claimant'],'agent.a')
        self.assertEqual(self.call('status')['claims'][0]['claimant'],'agent.a')
        for words in (('status','idea'),('status','idea','--context'),('status','idea','--history'),('plan',),('next',)):
            code,out,err=invoke(self.root,*words,human=True)
            self.assertEqual((code,err),(0,''),out+err);self.assertIn('Claim:',out)

    def test_joint_units_are_indivisible_and_completed_members_are_never_reacquired(self):
        edit_task(self.root,'idea',changes={'unit':'pair'})
        add_task(self.root,'01.02',title='Joint peer',unit='pair')
        _,result=self.claim();self.assertEqual(result['tasks'],['01.01','01.02'])
        self.refused_call(claim_task,self.root,'01.02',claimant='beta',expected_reason='claim_conflict')
        self.refused_call(add_task,self.root,'01.03',title='Unapproved new member',unit='pair')
        self.refused_call(edit_task,self.root,'01.02',changes={'unit':None})
        done_task(self.root,'idea',message='Actual first part passed')
        self.assertFalse(Tracker(self.root).state['claims'])
        _,result=claim_task(self.root,'01.02',claimant='beta')
        self.assertEqual(result['tasks'],['01.02']);self.strict()

    def test_lifecycle_keeps_claim_history_and_records_completion_rejection_and_retirement_endings(self):
        self.claim();renew_claim(self.root,'idea',claimant='agent.a',lease='1m')
        done_task(self.root,'idea',message='Actual implementation checked')
        original_done=Tracker(self.root).file_bytes('done')
        reopen_task(self.root,'idea',reason='Continue investigation')
        self.claim();disposition_tasks(self.root,['idea'],'rejected',reason='Approach declined')
        disposition_tasks(self.root,['idea'],'planned',reason='Fresh attempt',group_only=True)
        self.claim();remove_tasks(self.root,['idea']);restore_task(self.root,'01.01')
        tracker=self.strict();events=tracker.status('idea',history=True)['claim_history']
        self.assertEqual([e['cause']['operation'] for e in events if e['operation']=='end'],['done','withdraw','remove'])
        self.assertEqual(tracker.file_bytes('done'),original_done);self.assertFalse(tracker.state['claims'])

    def test_ineligible_inputs_and_invalid_claimant_duration_or_revision_refuse_without_writes(self):
        add_task(self.root,'03.01',title='Blocked',requires=['01.01'])
        add_task(self.root,'04.01',title='Review',disposition='unplanned')
        add_task(self.root,'05.01',title='Declined',disposition='rejected',reason='No')
        add_task(self.root,'G01.1',title='Gate')
        add_task(self.root,'90.01',title='Optional')
        for ident in ('03.01','04.01','05.01','G01.1','90.01'):
            self.refused_call(claim_task,self.root,ident,claimant='agent.a')
        change_state(self.root,'defer',ident='independent',reason='Waiting')
        self.refused_call(claim_task,self.root,'independent',claimant='agent.a')
        for claimant in ('','with space','ü','x\0','x'*129):self.refused_call(claim_task,self.root,'idea',claimant=claimant)
        for lease in ('0s','-1h','31d','1.5h','1','1y',True):self.refused_call(self.claim,lease=lease)
        self.refused_call(self.claim,expected_revision='bad')

    def test_gate_can_be_claimed_when_its_selection_prerequisites_are_satisfied(self):
        add_task(self.root,'G01.1',title='Gate')
        done_task(self.root,'idea',message='Implemented')
        _,result=claim_task(self.root,'G01.1',claimant='reviewer')
        self.assertEqual(result['tasks'],['G01.1']);self.strict()

    def test_expiry_invalidates_native_and_supported_api_review_tokens(self):
        self.claim(lease='10s')
        _,preview=takeover_claim(self.root,'idea',claimant='beta',force=True,reason='Reviewed',dry_run=True)
        project=Project(self.root);captured=project.capture()
        with at(NOW+timedelta(seconds=10)):
            self.refused_call(takeover_claim,self.root,'idea',claimant='beta',force=True,reason='Reviewed',expected_revision=preview['revision'])
            with self.assertRaises(ApiError) as error:
                project.command('takeover_claim',dict(ident='idea',claimant='beta'),expected_revision=captured.revision)
            self.assertEqual(error.exception.reason,'stale_revision')

    def test_unrelated_writer_invalidates_claim_proposal_before_lock_without_overwriting_it(self):
        from queuetie.claim_operations import state_lock
        saved=[]
        @contextmanager
        def competitor(root):
            note_task(root,'independent',message='Preserve concurrent observation')
            saved.append(managed(root))
            with state_lock(root):yield
        with mock.patch('queuetie.claim_operations.state_lock',competitor):
            with self.assertRaises(TaskError) as error:self.claim()
        self.assertEqual(error.exception.details['reason'],'stale_revision');self.assertEqual(managed(self.root),saved[0])

    def test_rejection_review_token_binds_the_claim_that_it_would_terminate(self):
        self.claim()
        _,preview=disposition_tasks(self.root,['idea'],'rejected',reason='No',dry_run=True)
        takeover_claim(self.root,'idea',claimant='beta',force=True,reason='Explicit handoff')
        self.refused_call(disposition_tasks,self.root,['idea'],'rejected',reason='No',expected_revision=preview['revision'],expected_reason='stale_revision')

    def test_lease_expiry_is_recorded_when_completion_ends_an_expired_claim(self):
        self.claim(lease='10s')
        with at(NOW+timedelta(seconds=10)):
            done_task(self.root,'idea',message='Actual completion after deadline')
            events=Tracker(self.root).status('idea',history=True)['claim_history']
        self.assertEqual([e['operation'] for e in events],['claim','expire','end'])
        self.strict()

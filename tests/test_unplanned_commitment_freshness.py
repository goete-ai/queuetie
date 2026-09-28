"""26.02: reviewed CLI requests, exact retries, and real pre-lock races."""
from contextlib import contextmanager
import json
import multiprocessing
from unittest import mock

from queuetie.operations import add_task, change_state, edit_task
from queuetie.notes import note_task
from queuetie.sequence_ops import change_sequence
from queuetie.storage import state_lock
from queuetie.tracker import Tracker
from disposition_storage_support import managed, forbid_providers
from unplanned_commitment_support import CommitmentCase, invoke


def _racing_command(root, connection, words):
    """Pause after the CLI captured its proposal but before it locks for writing."""
    try:
        @contextmanager
        def paused(path):
            connection.send(('captured',))
            assert connection.poll(60), 'parent did not release the captured request'
            assert connection.recv() == 'release'
            with state_lock(path):
                yield
        with forbid_providers(), mock.patch('queuetie.disposition_operations.state_lock',side_effect=paused):
            result=invoke(root,'disposition',*words)
        connection.send(('result',result))
    except BaseException as error:
        connection.send(('error',type(error).__name__,str(error)))
    finally:
        connection.close()


class UnplannedCommitmentFreshnessTests(CommitmentCase):
    def request(self):
        return ['idea','--to','unplanned','--reason','Reviewed withdrawal','--request-id','withdraw.reviewed']

    def test_changed_target_and_changed_request_refuse_a_reviewed_token_without_writes(self):
        args=self.request()
        preview=self.change(*args,'--dry-run')
        edit_task(self.root,'idea',changes={'description':'A changed affected acceptance criterion'})
        error=self.refused(*args,'--expected-revision',preview['revision'])
        self.assertEqual(error['details']['reason'],'stale_revision')
        fresh=self.change(*args,'--dry-run')
        changed=args.copy(); changed[changed.index('Reviewed withdrawal')]='Different intent'
        error=self.refused(*changed,'--expected-revision',fresh['revision'])
        self.assertEqual(error['details']['reason'],'stale_revision')

    def test_destination_anchor_change_refuses_old_fresh_placement_review(self):
        add_task(self.root,'02.01',title='Anchor')
        add_task(self.root,'03.01',title='Independent step')
        self.change('idea','--to','unplanned','--reason','Review')
        change_sequence(self.root,'add','delivery',title='Delivery',items=['02.01'])
        args=['idea','--to','planned','--reason','Commit','--in-sequence','delivery','--before-item','02.01']
        preview=self.change(*args,'--dry-run')
        change_sequence(self.root,'edit','delivery',items=['03.01','02.01'])
        error=self.refused(*args,'--expected-revision',preview['revision'])
        self.assertEqual(error['details']['reason'],'stale_revision')
        self.assertEqual(Tracker(self.root).sequences['delivery'].items,('03.01','02.01'))

    def test_independent_prose_and_notes_survive_review_application(self):
        add_task(self.root,'09.01',title='Independent')
        args=self.request()
        preview=self.change(*args,'--dry-run')
        edit_task(self.root,'09.01',changes={'description':'Independent accepted edit'})
        note_task(self.root,'09.01',message='Independent observation')
        original=Tracker(self.root)
        self.change(*args,'--expected-revision',preview['revision'])
        final=self.strict()
        self.assertEqual(final.tasks['09.01'].body,original.tasks['09.01'].body)
        self.assertEqual(final.state['notes'],original.state['notes'])

    def test_missing_consent_preview_cannot_authorize_different_approved_actions(self):
        change_state(self.root,'select',ident='idea')
        args=self.request()
        preview=self.change(*args,'--dry-run')
        self.assertFalse(preview['can_apply'])
        error=self.refused(*args,'--clear-selection','idea','--expected-revision',preview['revision'])
        self.assertEqual(error['details']['reason'],'stale_revision')
        fresh=self.change(*args,'--clear-selection','idea','--dry-run')
        self.change(*args,'--clear-selection','idea','--expected-revision',fresh['revision'])
        self.assertIsNone(self.strict().state['current'])

    def test_later_decision_or_completion_cycle_invalidates_an_earlier_key(self):
        args=self.request()
        self.change(*args)
        self.change('idea','--to','planned','--reason','Fresh commitment','--group-only')
        self.change('idea','--to','unplanned','--reason','Later withdrawal')
        self.refused(*args,code='conflict')
        planned=['idea','--to','planned','--reason','Another commitment','--group-only','--request-id','planned.key']
        self.change(*planned)
        self.call('done','idea','-m','Actual implementation evidence')
        self.call('reopen','idea','--reason','New execution cycle')
        self.refused(*planned,code='conflict')
        self.strict()

    def test_reason_key_conflicts_and_changed_placement_do_not_publish(self):
        note_task(self.root,'idea',message='This key belongs to a note',request_id='note.key')
        self.refused('idea','--to','unplanned','--reason','Review','--request-id','note.key',code='conflict')
        self.change(*self.request())
        change_sequence(self.root,'add','delivery',title='Delivery',items=[])
        args=['idea','--to','planned','--reason','Fresh commitment','--group-only','--request-id','planned.key']
        self.change(*args)
        self.refused('idea','--to','planned','--reason','Fresh commitment','--in-sequence','delivery','--at-start',
                     '--request-id','planned.key',code='conflict')
        self.strict()

    def race(self,mutate):
        context=multiprocessing.get_context('spawn')
        parent,child=context.Pipe()
        process=context.Process(target=_racing_command,args=(self.root,child,self.request()))
        try:
            process.start();child.close()
            self.assertTrue(parent.poll(60),'writer did not capture')
            self.assertEqual(parent.recv(),('captured',))
            mutate()
            captured=managed(self.root)
            parent.send('release')
            self.assertTrue(parent.poll(60),'writer did not finish')
            result=parent.recv()
        finally:
            if process.pid is not None:
                process.join(10)
                if process.is_alive(): process.kill();process.join(10)
            parent.close();child.close()
        self.assertEqual(process.exitcode,0)
        self.assertEqual(result[0],'result',result)
        return result[1],captured

    def test_real_prelock_writer_preserves_independent_edits_and_notes(self):
        add_task(self.root,'09.01',title='Independent')
        def mutate():
            edit_task(self.root,'09.01',changes={'title':'Accepted independent title'})
            note_task(self.root,'09.01',message='Accepted independent observation')
        (code,out,err),_=self.race(mutate)
        self.assertEqual((code,err),(0,''),out+err)
        tracker=self.strict()
        self.assertEqual(tracker.tasks['09.01'].title,'Accepted independent title')
        self.assertEqual(tracker.state['notes'][-1]['task'],'09.01')
        self.assertEqual(tracker.tasks['01.01'].disposition,'unplanned')

    def test_real_prelock_writer_refuses_affected_edit_without_clobbering_it(self):
        (code,out,err),captured=self.race(lambda: edit_task(self.root,'idea',changes={'title':'Affected edit wins'}))
        self.assertEqual((code,out),(2,''),out+err)
        self.assertEqual(json.loads(err)['error']['details']['reason'],'stale_revision')
        self.assertEqual(managed(self.root),captured)
        self.assertEqual(Tracker(self.root).tasks['01.01'].disposition,'planned')

    def test_two_competing_identical_cli_requests_record_exactly_one_decision(self):
        context=multiprocessing.get_context('spawn')
        pairs=[context.Pipe(),context.Pipe()]
        processes=[context.Process(target=_racing_command,args=(self.root,pair[1],self.request())) for pair in pairs]
        results=[]
        try:
            for process,(_,child) in zip(processes,pairs): process.start();child.close()
            for parent,_ in pairs:
                self.assertTrue(parent.poll(60))
                self.assertEqual(parent.recv(),('captured',))
            for parent,_ in pairs: parent.send('release')
            for parent,_ in pairs:
                self.assertTrue(parent.poll(60))
                value=parent.recv();self.assertEqual(value[0],'result',value)
                code,out,err=value[1]
                self.assertEqual((code,err),(0,''),out+err)
                results.append(json.loads(out)['data'])
        finally:
            for process in processes:
                if process.pid is not None:
                    process.join(10)
                    if process.is_alive(): process.kill();process.join(10)
            for pair in pairs:
                for connection in pair: connection.close()
        self.assertTrue(all(p.exitcode==0 for p in processes))
        self.assertEqual({r['operation_id'] for r in results},{results[0]['operation_id']})
        self.assertEqual(sorted(r['already_applied'] for r in results),[False,True])
        self.assertEqual(len(self.strict().state['planning_events']),1)

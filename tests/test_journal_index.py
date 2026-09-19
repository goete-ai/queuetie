"""Indexed evidence is generation-local, byte-exact and bounded by actual history size."""
from dataclasses import replace
from unittest import mock
from queuetie.errors import TaskError
from queuetie.journal import parse_journal
from queuetie.lifecycle import reopen_task
from queuetie.lifecycle_state import counts, evidence_cutoff, evidence_cutoffs
from queuetie.operations import done_task, change_state
from queuetie.notes import note_task
from queuetie.removal import remove_tasks
from queuetie.lifecycle import restore_task
from queuetie.task_history import task_history
from queuetie.tracker import Tracker
from queuetie.validation import check_project, validate_journal
from journal_scale_fixture import write_history
from test_product import ProductCase
from test_journal import record


class VisitedTuple(tuple):
    visits = 0
    def __iter__(self):
        for record in super().__iter__():
            self.visits += 1
            yield record


class JournalIndexTests(ProductCase):
    def test_indexes_reference_exact_ordered_immutable_records(self):
        write_history(self.root, count=3, cycles=3)
        j = parse_journal((self.root/'DONE.md').read_text())
        self.assertEqual(len(j.by_task), 3)
        self.assertEqual(len(j.by_cycle), 9)
        for ident in j.by_task:
            self.assertEqual(j.by_task[ident], tuple(r for r in j.records if r.task == ident))
        for rec in j.records:
            self.assertIs(j.by_cycle[rec.cycle], rec)
        with self.assertRaises(TypeError):
            j.by_task['01.01'] = ()
        with self.assertRaises(TypeError):
            j.by_cycle['caller-added'] = None

    def test_legacy_records_keep_payload_spans_and_unknown_cycle(self):
        text = record(payload='Original café\r\n', newline='\r\n')
        j = parse_journal(text)
        self.assertEqual(j.by_cycle, {})
        self.assertEqual(j.by_task['01.01'], j.records)
        self.assertEqual(j.text[j.records[0].payload_start:j.records[0].payload_end], 'Original café\r\n')
        self.assertEqual(counts(j, ['01.01', '99.99']), {'01.01': 1, '99.99': 0})

    def test_indexes_are_not_reused_across_parse_generations(self):
        first = parse_journal(record())
        second = parse_journal(record() + record('01.02'))
        self.assertNotIn('01.02', first.by_task)
        self.assertIn('01.02', second.by_task)
        self.assertIsNot(first.records[0], second.records[0])

    def test_full_check_traverses_records_once_not_once_per_task_or_event(self):
        write_history(self.root, count=120, cycles=3)
        t = Tracker(self.root)
        j = parse_journal(t.file_bytes('done').decode())
        visits = VisitedTuple(j.records)
        j = replace(j, records=visits)
        visits.visits = 0
        with mock.patch('queuetie.validation.decode_journal', return_value=j):
            result = check_project(t, strict_evidence=True)
        self.assertEqual(result['warnings'], [])
        self.assertEqual(visits.visits, len(j.records))
        self.assertEqual(counts(j, list(t.tasks)), {i: 3 for i in t.tasks})
        self.assertEqual(visits.visits, len(j.records))

    def test_all_cutoffs_match_per_task_oracle_and_absent_history(self):
        write_history(self.root, count=25, cycles=4)
        t = Tracker(self.root)
        result = evidence_cutoffs(t.state)
        self.assertEqual(result, {i: evidence_cutoff(t.state, i) for i in t.tasks})
        self.assertEqual(evidence_cutoffs({}), {})

    def test_reopened_rechecked_task_cannot_reuse_old_evidence(self):
        self.setup_tasks()
        done_task(self.root, '01.01', message='Old completion')
        reopen_task(self.root, '01.01', reason='Needs real verification')
        path = self.root/'TASKS.md'
        path.write_bytes(path.read_bytes().replace(b'- [ ] **01.01', b'- [x] **01.01'))
        change_state(self.root, 'sync')
        t = Tracker(self.root)
        self.assertEqual(check_project(t)['warnings'][0]['task'], '01.01')
        with self.assertRaisesRegex(TaskError, 'no managed evidence'):
            check_project(t, strict_evidence=True)

    def test_cycle_order_corruption_is_still_rejected(self):
        write_history(self.root, count=2, cycles=3)
        t = Tracker(self.root)
        t.state['completions']['01.01'].reverse()
        with self.assertRaisesRegex(TaskError, 'cycle order'):
            validate_journal(t, t.file_bytes('done'))

    def test_notes_lifecycle_and_archive_histories_remain_detached(self):
        self.setup_tasks()
        note_task(self.root, '01.01', message='Observation')
        done_task(self.root, '01.01', message='Checked')
        reopen_task(self.root, '01.01', reason='Second review')
        done_task(self.root, '01.01', message='Checked')
        remove_tasks(self.root, ['01.01'], allow_done=True)
        restore_task(self.root, '01.01')
        t = Tracker(self.root)
        first = task_history(t, '01.01')
        self.assertEqual([e['operation'] for e in first['history']], ['note', 'done', 'reopen', 'done', 'remove', 'restore'])
        first['history'][0]['message'] = 'caller changed report'
        self.assertEqual(task_history(t, '01.01')['history'][0]['message'], 'Observation\n')
        check_project(t, strict_evidence=True)

    def test_missing_record_and_payload_damage_still_fail_before_counts(self):
        write_history(self.root, count=3, cycles=2)
        t = Tracker(self.root)
        raw = t.file_bytes('done')
        with self.assertRaisesRegex(TaskError, 'altered'):
            validate_journal(t, raw.replace(b'Synthetic evidence', b'Different evidence', 1))
        j = parse_journal(raw.decode())
        r = j.records[0]
        stripped = (j.text[:r.start] + j.text[r.end:]).encode()
        with self.assertRaisesRegex(TaskError, 'cycle ledger'):
            validate_journal(t, stripped)

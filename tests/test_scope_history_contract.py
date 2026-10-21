"""38.01: the scope-history contract's premises, checked against today's storage.

docs/SCOPE-HISTORY.md is a design contract; 38.02-38.04 implement it. These
tests check what the design relies on: that scope changes leave no record in the
existing ledgers (so their history must be recorded when it happens, which 38.02
now does additively), and that the records the reports will reuse already carry
ordered timestamps. test_scope_history.py tests the recording itself.
"""
from datetime import datetime
import json

from queuetie.commitments import disposition_tasks
from queuetie.lifecycle import reopen_task, restore_task
from queuetie.milestone_ops import change_milestone
from queuetie.moves import move_tasks
from queuetie.operations import add_task, done_task, edit_task, initialize
from queuetie.release_ops import change_release
from queuetie.removal import remove_tasks
from queuetie.sequence_ops import change_sequence
from queuetie.tracker import Tracker
from test_product import ProductCase


def stamp(record):
    return datetime.fromisoformat(record['recorded_at'])


class ScopeHistoryContractPremises(ProductCase):
    def state(self):
        return (self.root / 'task-state.json').read_bytes()

    def ledgers(self):
        """The stored state without 38.02's additive history (and its schema number)."""
        state = json.loads(self.state())
        state.pop('scope_history', None)
        state.pop('schema')
        # Schema 9+ sequence edits advance ABA invalidation counters; they are
        # not dated records of what changed.
        state.pop('sequence_epochs', None)
        return state

    def test_scope_membership_changes_leave_no_record_in_existing_ledgers(self):
        # Before 38.02 these changes left task-state.json byte-identical. Scope
        # history now records them; every existing record stays unchanged.
        initialize(self.root)
        add_task(self.root, 'G42.1', title='Gate')
        add_task(self.root, 'G50.1', title='Release gate')
        for label, action in (
                ('create a planned task', lambda: add_task(self.root, '01.01', title='A', labels=['ui'])),
                ('create another', lambda: add_task(self.root, '01.02', title='B')),
                ('edit labels', lambda: edit_task(self.root, '01.02', changes={'labels': ['ui']})),
                ('add a sequence', lambda: change_sequence(self.root, 'add', 'flow', title='Flow', items=['01.01', '01.02'])),
                ('reorder it', lambda: change_sequence(self.root, 'edit', 'flow', items=['01.02', '01.01'])),
                ('add a milestone', lambda: change_milestone(self.root, 'add', 'm', title='M', items=['01.01'],
                                                             gate='G42.1', convert_gate=True)),
                ('edit its members', lambda: change_milestone(self.root, 'edit', 'm', items=['01.01', '01.02'])),
                ('declare a release', lambda: change_release(self.root, 'add', 'v1', title='V1', gate='G50.1',
                                                             convert_gate=True, commitments=[{'milestone': 'm'}],
                                                             requires=['G42.1']))):
            with self.subTest(change=label):
                before = self.ledgers()
                action()
                self.assertEqual(self.ledgers(), before, label + ' left a record outside scope history')

    def test_reused_records_carry_ordered_timestamps(self):
        initialize(self.root)
        for ident in ('01.01', '01.02', '02.01'):
            add_task(self.root, ident, title='Work ' + ident)
        change_sequence(self.root, 'add', 'a', title='A', items=['02.01'])
        change_sequence(self.root, 'add', 'b', title='B', items=[])
        # Example 4: completed, reopened and completed again, plus a withdrawal.
        done_task(self.root, '01.01', message='First cycle.')
        reopen_task(self.root, '01.01', reason='Regression found')
        done_task(self.root, '01.01', message='Second cycle.')
        disposition_tasks(self.root, ['01.02'], 'unplanned', reason='Not now')
        move_tasks(self.root, dict(targets=['02.01'], source={'02.01': {'sequence': 'a', 'position': 0}}, destination='b', position=0,
                                   reason='Regroup'))
        remove_tasks(self.root, ['01.02'])
        restore_task(self.root, '01.02')
        state = Tracker(self.root).state
        cycles = state['completions']['01.01']
        self.assertEqual(len(cycles), 2)  # repeated cycles are retained, not merged
        self.assertLessEqual(stamp(cycles[0]), stamp(cycles[1]))
        operations = [e['operation'] for e in state['lifecycle']]
        self.assertEqual(operations, ['reopen', 'remove', 'restore'])
        self.assertTrue(all('recorded_at' in e for e in state['lifecycle']))
        withdrawal, = [e for e in state['planning_events'] if '01.02' in e['targets']]
        self.assertEqual(withdrawal['changes']['01.02'], dict(before='planned', after='unplanned', changed=True))
        self.assertIn('recorded_at', withdrawal)
        transfer, = state['sequence_transfers']
        self.assertIn('recorded_at', transfer)
        times = [stamp(e) for e in (cycles[0], state['lifecycle'][0], cycles[1], withdrawal, transfer,
                                    state['lifecycle'][1], state['lifecycle'][2])]
        self.assertEqual(times, sorted(times))  # recorded in order ...
        # ... but only to the second, so records written in one second tie. The
        # contract therefore places them by history position, not by timestamp.
        self.assertTrue(all(r['recorded_at'].endswith('+00:00') and '.' not in r['recorded_at']
                            for r in (cycles[0], withdrawal, transfer, *state['lifecycle'])))

    def test_schema_eleven_adds_only_scope_history(self):
        initialize(self.root)
        add_task(self.root, '01.01', title='A')
        done_task(self.root, '01.01', message='Done.')
        reopen_task(self.root, '01.01', reason='Again')
        state = json.loads(self.state())
        self.assertEqual(state['schema'], 11)  # 38.02
        self.assertIn('scope_history', state)
        self.assertNotIn('baselines', state)  # 38.03

    def test_completions_before_observation_remain_dated_facts(self):
        """Example 2: an adopted project's earlier completions keep their own records."""
        initialize(self.root)
        add_task(self.root, '01.01', title='Shipped before observation', labels=['ui'])
        done_task(self.root, '01.01', message='Delivered.')
        record, = Tracker(self.root).state['completions']['01.01']
        self.assertIn('recorded_at', record)
        self.assertIn('cycle', record)
        # Nothing records which labels 01.01 had then; only its current labels exist.
        self.assertEqual(Tracker(self.root).tasks['01.01'].labels, ['ui'])

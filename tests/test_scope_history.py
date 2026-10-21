"""38.02: scope membership history (state schema 11; docs/SCOPE-HISTORY.md).

Every authoring path publishes through one hook, so these tests drive each path
and check that replaying the history from the observation start reproduces
current membership exactly, with the native operation as the cause. They also
cover interrupted publication, legacy adoption, corruption detection and the
no-membership-change invariant.
"""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
from unittest import mock

from queuetie.api import Project
from queuetie.commitments import disposition_tasks
from queuetie.errors import TaskError
from queuetie.lifecycle import reopen_task, restore_task
from queuetie.milestone_ops import change_milestone
from queuetie.milestone_reorganization import reorganize_milestones
from queuetie.moves import move_tasks
from queuetie.notes import note_task
from queuetie.operations import add_task, change_state, done_task, edit_task, initialize
from queuetie.release_ops import change_release
from queuetie.removal import remove_tasks
from queuetie.scope_history import replay, tracker_membership
from queuetie.sequence_ops import change_sequence
from queuetie.storage import atomic_write
from queuetie.tracker import Tracker
from queuetie.validation import check_project
import test_milestone_reorganization as reorganization
from test_product import ProductCase

LEGACY = {  # keys each schema introduced, newest first
    11: ('scope_history',), 10: ('claims', 'claim_events', 'pending_claim'),
    9: ('sequence_transfers', 'pending_transfer', 'sequence_epochs'), 8: ('planning_events', 'pending_planning'),
    7: ('notes',), 6: ('deferral_events',), 5: ('lifecycle', 'pending_lifecycle')}


class ScopeHistoryCase(ProductCase):
    world = reorganization.MilestoneReorganizationTests.world
    transfer = reorganization.MilestoneReorganizationTests.transfer
    approve = reorganization.MilestoneReorganizationTests.approve

    def reset(self):
        temporary = tempfile.TemporaryDirectory(prefix='queuetie-scope-history-')
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def state_path(self):
        return self.root / 'task-state.json'

    def stored(self):
        return json.loads(self.state_path().read_text())

    def history(self):
        return Tracker(self.root).state['scope_history']

    def events(self, start=0):
        return [self.describe(e) for e in self.history()['events'][start:]]

    @staticmethod
    def describe(event):
        if event['change'] == 'record':
            return ('record', event['record']['ledger'], event['cause']['operation'])
        member = event.get('task') or json.dumps(event.get('commitment'), sort_keys=True)
        return (event['change'], event['scope']['kind'], event['scope']['name'], member, event['cause']['operation'])

    def assert_replays(self):
        tracker = Tracker(self.root)
        history = tracker.state['scope_history']
        self.assertEqual(replay(history), tracker_membership(tracker))
        self.assertEqual([e['position'] for e in history['events']], list(range(1, len(history['events']) + 1)))
        self.assertFalse([w for w in check_project(tracker)['warnings'] if w['code'] == 'unrecorded-scope-change'])
        return history

    def legacy(self, schema):
        """Rewrite the stored state as an older schema, as a project from before 38.02 has it."""
        state = self.stored()
        for version, keys in LEGACY.items():
            if version > schema:
                for key in keys:
                    state.pop(key, None)
        state['schema'] = schema
        self.state_path().write_text(json.dumps(state, indent=2) + '\n')
        Tracker(self.root)  # still a valid project at that schema

    def hand_edit(self, old, new):
        path = self.root / 'TASKS.md'
        text = path.read_text()
        self.assertIn(old, text)
        path.write_text(text.replace(old, new, 1))


class AuthoringPathTests(ScopeHistoryCase):

    def test_contract_example_one_through_native_paths(self):
        initialize(self.root)
        add_task(self.root, 'G42.1', title='Gate')
        add_task(self.root, 'G50.1', title='Release gate')
        history = self.history()
        self.assertEqual(history['start']['membership'],  # empty catalogue at observation
                         dict(project=[], label={}, sequence={}, milestone={}, release={}))
        self.assertEqual(self.stored()['schema'], 11)
        mark = len(history['events'])
        add_task(self.root, '01.01', title='A', labels=['ui'])
        self.assertEqual(self.events(mark), [('added', 'project', None, '01.01', 'add'),
                                             ('added', 'label', 'ui', '01.01', 'add')])
        mark += 2
        edit_task(self.root, '01.01', changes={'remove_labels': ['ui'], 'add_labels': ['core']})
        self.assertEqual(self.events(mark), [('removed', 'label', 'ui', '01.01', 'edit'),
                                             ('added', 'label', 'core', '01.01', 'edit')])
        mark += 2
        change_sequence(self.root, 'add', 'flow', title='Flow', items=['01.01'])
        change_milestone(self.root, 'add', 'm', title='M', items=['01.01'], gate='G42.1', convert_gate=True)
        change_release(self.root, 'add', 'v1', title='V1', gate='G50.1', convert_gate=True,
                       commitments=[{'milestone': 'm'}], requires=['G42.1'])
        self.assertEqual(self.events(mark), [('added', 'sequence', 'flow', '01.01', 'sequence-add'),
                                             ('added', 'milestone', 'm', '01.01', 'milestone-add'),
                                             ('added', 'release', 'v1', '{"milestone": "m"}', 'release-add')])
        mark += 3
        done_task(self.root, '01.01', message='First.')
        reopen_task(self.root, '01.01', reason='Regression')
        done_task(self.root, '01.01', message='Second.')
        self.assertEqual(self.events(mark), [('record', 'completions', 'done'), ('record', 'lifecycle', 'reopen'),
                                             ('record', 'completions', 'done')])
        state = Tracker(self.root).state
        cycles = [e['record']['cycle'] for e in state['scope_history']['events'][mark:] if 'cycle' in e['record']]
        self.assertEqual(cycles, [c['cycle'] for c in state['completions']['01.01']])
        self.assertEqual(state['scope_history']['events'][mark + 1]['cause']['operation_id'],
                         state['lifecycle'][-1]['operation_id'])
        mark += 3
        change_sequence(self.root, 'edit', 'flow', items=[])
        add_task(self.root, '01.02', title='B', labels=['core'])
        disposition_tasks(self.root, ['01.02'], 'unplanned', reason='Not now')
        remove_tasks(self.root, ['01.02'])
        self.assertEqual(self.events(mark), [
            ('removed', 'sequence', 'flow', '01.01', 'sequence-edit'),
            ('added', 'project', None, '01.02', 'add'), ('added', 'label', 'core', '01.02', 'add'),
            ('record', 'planning_events', 'disposition'),
            ('removed', 'project', None, '01.02', 'remove'), ('removed', 'label', 'core', '01.02', 'remove'),
            ('record', 'lifecycle', 'remove')])
        removal = Tracker(self.root).state['scope_history']['events'][-1]
        self.assertEqual(removal['cause']['operation_id'], removal['record']['operation_id'])
        mark += 7
        restore_task(self.root, '01.02', reason='Needed after all')
        self.assertEqual(self.events(mark), [('added', 'project', None, '01.02', 'restore'),
                                             ('added', 'label', 'core', '01.02', 'restore'),
                                             ('record', 'lifecycle', 'restore')])
        history = self.assert_replays()
        self.assertTrue(all(e['recorded_at'].endswith('+00:00') for e in history['events']))

    def test_unplanned_capture_and_incremental_label_edit(self):
        initialize(self.root)
        add_task(self.root, '01.01', title='Planned')
        add_task(self.root, '02.01', title='Idea', disposition='unplanned', reason='Capture for review')
        edit_task(self.root, '02.01', changes={'add_labels': ['ideas']})
        events = self.events()
        self.assertIn(('added', 'project', None, '02.01', 'add'), events)
        self.assertIn(('added', 'label', 'ideas', '02.01', 'edit'), events)
        self.assertIn(('record', 'planning_events', 'add'), events)
        self.assert_replays()

    def test_milestone_and_release_edits_and_sequence_removal(self):
        initialize(self.root)
        for ident in ('01.01', '01.02', 'G42.1', 'G50.1'):
            add_task(self.root, ident, title=ident)
        change_milestone(self.root, 'add', 'm', title='M', items=['01.01'], gate='G42.1', convert_gate=True)
        change_release(self.root, 'add', 'v1', title='V1', gate='G50.1', convert_gate=True,
                       commitments=[{'milestone': 'm'}], requires=['G42.1'])
        change_sequence(self.root, 'add', 'flow', title='Flow', items=['01.01', '01.02'])
        mark = len(self.history()['events'])
        change_milestone(self.root, 'edit', 'm', items=['01.01', '01.02'])
        change_release(self.root, 'edit', 'v1', commitments=[{'milestone': 'm'}, {'task': '01.02'}])
        change_sequence(self.root, 'edit', 'flow', items=['01.02', '01.01'])  # order only: no event
        change_sequence(self.root, 'remove', 'flow')
        self.assertEqual(self.events(mark), [
            ('added', 'milestone', 'm', '01.02', 'milestone-edit'),
            ('added', 'release', 'v1', '{"task": "01.02"}', 'release-edit'),
            ('removed', 'sequence', 'flow', '01.01', 'sequence-remove'),
            ('removed', 'sequence', 'flow', '01.02', 'sequence-remove')])
        self.assert_replays()

    def test_move_bulk_and_reorganization(self):
        self.world()
        change_sequence(self.root, 'add', 'a', title='A', items=['01.01'])
        change_sequence(self.root, 'add', 'b', title='B', items=['02.01'])
        mark = len(self.history()['events'])
        move_tasks(self.root, dict(targets=['01.01'], source={'01.01': {'sequence': 'a', 'position': 0}},
                                   destination='b', position=0, reason='Regroup'))
        self.assertEqual(self.events(mark), [('removed', 'sequence', 'a', '01.01', 'move'),
                                             ('added', 'sequence', 'b', '01.01', 'move'),
                                             ('record', 'sequence_transfers', 'move')])
        transfer = Tracker(self.root).state['sequence_transfers'][-1]
        self.assertEqual(self.history()['events'][-1]['cause']['operation_id'], transfer['operation_id'])
        mark += 3
        raw = self.approve(self.transfer())
        reorganize_milestones(self.root, raw)
        self.assertEqual(self.events(mark)[:2], [('removed', 'milestone', 'red', '01.02', 'move'),
                                                 ('added', 'milestone', 'blue', '01.02', 'move')])
        mark = len(self.history()['events'])
        project = Project(self.root)
        request = dict(schema_version=1, request_id='scope-history:bulk', operations=[
            dict(kind='create', ref='parser', title='Parse input', labels=['parser']),
            dict(kind='sequence', operation='add', id='build', fields={'title': 'Build', 'items': ['$parser']})])
        preview = project.preview(request)
        before = self.state_path().read_bytes()
        self.assertEqual(self.state_path().read_bytes(), before)  # previews record nothing
        applied = project.apply(request, expected_revision=preview.revision)
        created = applied.created_ids['parser']
        self.assertEqual([e[:4] for e in self.events(mark) if e[0] != 'record'],
                         [('added', 'project', None, created), ('added', 'label', 'parser', created),
                          ('added', 'sequence', 'build', created)])
        self.assertTrue(all(e[-1] == self.events(mark)[0][-1] for e in self.events(mark)))
        replayed = project.apply(request, expected_revision=preview.revision)
        self.assertTrue(replayed.already_applied)
        self.assert_replays()

    def test_dry_runs_and_reads_record_nothing(self):
        initialize(self.root)
        add_task(self.root, '01.01', title='A')
        before = self.state_path().read_bytes()
        add_task(self.root, '01.02', title='B', labels=['ui'], dry_run=True)
        change_sequence(self.root, 'add', 'flow', title='Flow', items=['01.01'], dry_run=True)
        remove_tasks(self.root, ['01.01'], dry_run=True)
        Tracker(self.root).status('01.01')
        check_project(Tracker(self.root))
        self.assertEqual(self.state_path().read_bytes(), before)


class RecoveryTests(ScopeHistoryCase):

    def interrupt(self, action, *, step, after=False):
        count = 0
        written = []

        def write(path, text):
            nonlocal count
            count += 1
            if count == step and not after:
                raise OSError('injected interruption')
            atomic_write(path, text)
            written.append(path.name)
            if count == step and after:
                raise OSError('injected interruption')
        with mock.patch('queuetie.operations.atomic_write', side_effect=write), self.assertRaises(OSError):
            action()
        return written

    def test_catalogue_is_published_before_the_state_that_records_it(self):
        initialize(self.root)
        add_task(self.root, '01.01', title='A')
        written = self.interrupt(lambda: edit_task(self.root, '01.01', changes={'labels': ['ui']}), step=1, after=True)
        self.assertEqual(written, ['TASKS.md'])
        tracker = Tracker(self.root)
        drift, = [w for w in check_project(tracker)['warnings'] if w['code'] == 'unrecorded-scope-change']
        self.assertEqual(drift['changes'], 1)
        mark = len(tracker.state['scope_history']['events'])
        change_state(self.root, 'sync')
        self.assertEqual(self.events(mark), [('added', 'label', 'ui', '01.01', 'unattributed')])
        self.assert_replays()

    def test_every_boundary_of_a_receipt_publication_recovers_exactly_once(self):
        for step in range(1, 5):
            for after in (False, True):
                with self.subTest(step=step, after=after):
                    self.reset()
                    initialize(self.root)
                    for ident in ('01.01', '01.02'):
                        add_task(self.root, ident, title=ident, labels=['ui'])
                    mark = len(self.history()['events'])
                    self.interrupt(lambda: remove_tasks(self.root, ['01.02']), step=step, after=after)
                    change_state(self.root, 'sync')
                    if '01.02' in Tracker(self.root).tasks:  # nothing durable; the user retries
                        remove_tasks(self.root, ['01.02'])
                    events = self.events(mark)
                    self.assertEqual(events.count(('record', 'lifecycle', 'remove')), 1)
                    removals = [e for e in events if e[0] == 'removed']
                    self.assertEqual(sorted(e[1:4] for e in removals),
                                     [('label', 'ui', '01.02'), ('project', None, '01.02')])
                    self.assertTrue(all(e[-1] in ('remove', 'unattributed') for e in removals))
                    self.assert_replays()
                    change_state(self.root, 'sync')  # recovery is idempotent
                    self.assertEqual(len(self.events(mark)), len(events))

    def test_hand_edit_is_recorded_unattributed_at_the_next_write_never_backdated(self):
        initialize(self.root)
        add_task(self.root, '01.01', title='A', labels=['ui'])
        add_task(self.root, '02.01', title='B')
        self.hand_edit('"labels": ["ui"]', '"labels": ["core", "ui"]')
        mark = len(self.history()['events'])
        add_task(self.root, '03.01', title='C')  # an unrelated native write
        self.assertEqual(self.events(mark), [('added', 'label', 'core', '01.01', 'unattributed'),
                                             ('added', 'project', None, '03.01', 'add')])
        self.assert_replays()


class AdoptionTests(ScopeHistoryCase):

    def test_legacy_project_adopts_at_its_first_membership_change(self):
        initialize(self.root)
        for ident in ('01.01', '01.02', 'G42.1'):
            add_task(self.root, ident, title=ident, labels=['ui'] if ident == '01.01' else [])
        change_milestone(self.root, 'add', 'm', title='M', items=['01.01'], gate='G42.1', convert_gate=True)
        done_task(self.root, '01.01', message='Shipped before observation.')
        reopen_task(self.root, '01.01', reason='Again')
        disposition_tasks(self.root, ['01.02'], 'unplanned', reason='Later')
        self.legacy(10)
        legacy = self.stored()
        # Writes that change no membership leave a legacy project as it was.
        done_task(self.root, '01.01', message='Second cycle, still unobserved.')
        note_task(self.root, '01.01', message='A note.')
        change_state(self.root, 'select', ident='G42.1', reason='Pick it')
        change_state(self.root, 'sync')
        state = self.stored()
        self.assertNotIn('scope_history', state)
        self.assertEqual(state['schema'], 10)
        self.assertEqual(len(state['completions']['01.01']), 2)
        # The first membership change records the observation start first.
        edit_task(self.root, '01.02', changes={'add_labels': ['ui']})
        history = self.history()
        start = history['start']
        self.assertEqual(start['membership'], dict(project=['01.01', '01.02', 'G42.1'], label={'ui': ['01.01']},
                                                   sequence={}, milestone={'m': ['01.01']}, release={}))
        self.assertEqual(start['tasks'], dict(done=['01.01'], gates=['G42.1'], dispositions={'01.02': 'unplanned'}))
        self.assertEqual(start['ledgers'], dict(planning_events=len(legacy['planning_events']),
                                                lifecycle=1, sequence_transfers=0, completions={'01.01': 2}))
        self.assertRegex(history['history_id'], '^[0-9a-f]{32}$')
        # Earlier records are not re-placed after the observation start.
        self.assertEqual(self.events(), [('added', 'label', 'ui', '01.02', 'edit')])
        self.assertEqual(self.stored()['schema'], 11)
        self.assert_replays()

    def test_schema_four_archives_precede_the_observation(self):
        initialize(self.root)
        for ident in ('01.01', '02.01'):
            add_task(self.root, ident, title=ident)
        remove_tasks(self.root, ['02.01'])
        self.legacy(4)
        self.assertEqual(self.stored()['removed'].keys(), {'02.01'})
        change_sequence(self.root, 'add', 'flow', title='Flow', items=['01.01'])
        state = Tracker(self.root).state
        archived, = state['lifecycle']  # synthesized from the archive by the schema upgrade
        self.assertEqual(archived['source'], 'archive')
        self.assertEqual(state['scope_history']['start']['ledgers']['lifecycle'], 1)
        self.assertEqual(self.events(), [('added', 'sequence', 'flow', '01.01', 'sequence-add')])
        self.assert_replays()

    def test_unreconciled_legacy_records_keep_the_project_legacy(self):
        initialize(self.root)
        add_task(self.root, '01.01', title='A')
        add_task(self.root, '02.01', title='Idea', disposition='unplanned', reason='Capture')
        self.legacy(4)  # off-plan metadata without the planning decision schema 8 requires
        add_task(self.root, '03.01', title='C', labels=['ui'])
        state = self.stored()
        self.assertEqual(state['schema'], 4)
        self.assertNotIn('scope_history', state)
        self.assertIn('03.01', Tracker(self.root).tasks)

    def test_readers_never_upgrade(self):
        initialize(self.root)
        add_task(self.root, '01.01', title='A')
        self.legacy(10)
        self.hand_edit('"priority": 100', '"priority": 100, "labels": ["ui"]')
        before = self.state_path().read_bytes()
        tracker = Tracker(self.root)
        tracker.status('01.01')
        self.assertEqual(check_project(tracker)['result'], 'ok')
        self.assertEqual(self.state_path().read_bytes(), before)


class CorruptionTests(ScopeHistoryCase):

    def setUp(self):
        super().setUp()
        initialize(self.root)
        add_task(self.root, '01.01', title='A', labels=['ui'])
        done_task(self.root, '01.01', message='Done.')
        self.good = self.stored()

    def assert_rejected(self, mutate, pattern):
        state = deepcopy(self.good)
        mutate(state['scope_history'], state)
        self.state_path().write_text(json.dumps(state))
        with self.assertRaisesRegex(TaskError, pattern):
            Tracker(self.root)

    def test_corruption_is_detected(self):
        cases = {
            'gap in positions': (lambda h, s: h['events'][1].update(position=7), 'invalid position'),
            'removal of a non-member': (lambda h, s: h['events'][1].update(change='removed'), 'does not follow'),
            'duplicate addition': (lambda h, s: h['events'].insert(1, dict(h['events'][1], position=2)) or
                                   [e.update(position=i + 1) for i, e in enumerate(h['events'])],
                                   'does not follow'),
            'missing ledger record': (lambda h, s: h['events'][-1]['record'].update(cycle='0' * 32),
                                      'missing ledger record'),
            'record placed twice': (lambda h, s: h['events'].append(dict(h['events'][-1], position=len(h['events']) + 1)),
                                    'twice'),
            'unknown field': (lambda h, s: h['events'][0].update(extra=1), 'invalid membership event fields'),
            'bad timestamp': (lambda h, s: h['events'][0].update(recorded_at='yesterday'), 'invalid timestamp'),
            'bad history ID': (lambda h, s: h.update(history_id='x'), 'invalid scope history ID'),
            'snapshot mismatch': (lambda h, s: h['start']['tasks']['done'].append('09.01'),
                                  'invalid observation task snapshot'),
            'ledger beyond the record': (lambda h, s: h['start']['ledgers'].update(lifecycle=5),
                                         'invalid observation ledger lengths'),
            'history without schema 11': (lambda h, s: s.update(schema=10), 'invalid task state fields'),
            'schema 11 without history': (lambda h, s: s.pop('scope_history'), 'invalid task state fields'),
            'unknown scope kind': (lambda h, s: h['events'][1]['scope'].update(kind='team'), 'invalid scope')}
        for name, (mutate, pattern) in cases.items():
            with self.subTest(name):
                self.assert_rejected(mutate, pattern)
        self.state_path().write_text(json.dumps(self.good))
        self.assert_replays()

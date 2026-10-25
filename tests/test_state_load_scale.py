"""Task state is decoded and validated once per command on a long history (43.04).

Plymux retains megabytes of reorganization and bulk history; every native
command decoded that state several times and validated each retained transfer
event again for every tracker it derived. This fixture retains several large
bulk proposals on the 43.03 Plymux-shaped catalogue. `sync` and an ordinary edit
must decode the published state a bounded number of times, validate each settled
transfer event once, and finish within a bound of seconds.
"""
import time
from unittest import mock

from queuetie import sequence_transfer_state, state_storage
from queuetie.api import Project
from queuetie.errors import TaskError
from queuetie.operations import change_state, edit_task, initialize
from queuetie.tracker import Tracker
from test_bulk_preview import edit, request
from test_product import ProductCase
import test_write_validation_scale as scale

EVENTS = 4
EDITS = 500
PROSE = ('Deliver the outcome through ordinary bindable facilities; retain source targets, history visits and '
         'focus; verify the installed path and record evidence for every affected surface. ') * 9
BOUND = 10  # seconds per command; measured about 1 s (HEAD 70194b6: about 2.3 s with 8 events)
# Each captured generation is decoded once: the published state, then the proposed final state.


class StateLoadScaleTests(ProductCase):
    def setUp(self):
        super().setUp()
        (self.root / 'TASKS.md').write_text(scale.catalogue())
        initialize(self.root)
        config = self.root / 'queuetie.toml'
        config.write_text(config.read_text() + '\n[views]\nroadmap = "Roadmap.md"\n')
        change_state(self.root, 'sync')
        project = Project(self.root)
        ids = sorted(i for i in Tracker(self.root).tasks if not i.startswith('G'))
        # Written as before 43.08, which retained each bulk request in full: a
        # megabytes-long history that the first measured command decodes,
        # validates and then settles (see FORMAT.md, settled bulk attachments).
        from queuetie import bulk_state
        with mock.patch.object(bulk_state, 'settle'):
            for index in range(EVENTS):
                targets = ids[(index * EDITS) % 1000:(index * EDITS) % 1000 + EDITS]
                raw = request(*(edit(i, description=f'{index}. {PROSE}{i}') for i in targets), key=f'history:{index}')
                project.apply(raw, expected_revision=project.preview(raw).revision)

    def measured(self, action):
        # Measure each command cold: an earlier load in this process would let it
        # reuse byte-identical validated events (46.03), as a fresh process cannot.
        sequence_transfer_state._LAST_SETTLED = None
        decodes, validations = [], []
        decode, validate = state_storage.decode_json, sequence_transfer_state.validate_event
        with mock.patch.object(state_storage, 'decode_json', side_effect=lambda raw, name: decodes.append(name) or decode(raw, name)), \
             mock.patch.object(sequence_transfer_state, 'validate_event',
                               side_effect=lambda event, known: validations.append(event['operation_id']) or validate(event, known)):
            start = time.monotonic()
            action()
            return time.monotonic() - start, decodes, validations

    def test_sync_and_an_ordinary_edit_decode_and_validate_once(self):
        tracker = Tracker(self.root)
        events = [e['operation_id'] for e in tracker.state['sequence_transfers']]
        self.assertEqual(len(events), EVENTS)
        size = tracker.config.state.stat().st_size
        self.assertGreater(size, 3_000_000)
        rows = {}
        for name, action in (('sync', lambda: change_state(self.root, 'sync')),
                             ('edit', lambda: edit_task(self.root, '01.001', changes=dict(title='Edited work item')))):
            seconds, decodes, validations = self.measured(action)
            rows[name] = (seconds, len(decodes), len(validations))
            with self.subTest(command=name):
                # Sync publishes its state as an object, encoded once and never decoded
                # (46.05); an edit writes no state, so the view check reads it once.
                self.assertEqual(decodes.count('proposed state'), 1 if name == 'edit' else 0, decodes)
                self.assertEqual(len(decodes), 1 + decodes.count('proposed state'), decodes)
                # Each settled event is validated by the one tracker load; derived trackers reuse it.
                self.assertEqual(sorted(validations), sorted(events))
                self.assertLess(seconds, BOUND)
        settled = tracker.config.state.stat().st_size
        self.assertLess(settled * 20, size)  # the bulk requests are no longer retained (43.08)
        print(f'state-load-scale: state={size}B settled={settled}B events={EVENTS} ' + ' '.join(
            f'{name}={seconds:.1f}s/decodes={decodes}/validations={validations}'
            for name, (seconds, decodes, validations) in rows.items()), flush=True)
        self.assertEqual(Tracker(self.root).tasks['01.001'].title, 'Edited work item')
        # Validation strength is unchanged: corrupt retained history is still refused.
        path = tracker.config.state
        state = state_storage.decode_state(path.read_bytes(), 'state')
        state['sequence_transfers'][1]['bulk']['version'] = 3
        path.write_text(state_storage.dumps_state(state))
        for action in (lambda: change_state(self.root, 'sync'),
                       lambda: edit_task(self.root, '01.002', changes=dict(title='Edited work item'))):
            with self.assertRaises(TaskError):
                action()


class SettledValidationTests(ProductCase):
    """Derived trackers reuse only what their source validated, byte for byte."""
    world = __import__('test_milestone_reorganization').MilestoneReorganizationTests.world
    transfer = __import__('test_milestone_reorganization').MilestoneReorganizationTests.transfer
    approve = __import__('test_milestone_reorganization').MilestoneReorganizationTests.approve

    def setUp(self):
        super().setUp()
        from queuetie.milestone_reorganization import reorganize_milestones
        self.world()
        reorganize_milestones(self.root, self.approve(self.transfer()))
        self.source = Tracker(self.root)

    def derive(self, state, **options):
        source = self.source
        return Tracker(source.root, config=source.config, policy=(source.optional_policy, source.policy_bytes),
                       state=state, catalogue_text=source.catalogue_text, _settled=source, **options)

    def validations(self, state):
        calls = []
        validate = sequence_transfer_state.validate_event
        with mock.patch.object(sequence_transfer_state, 'validate_event',
                               side_effect=lambda event, known: calls.append(event['operation_id']) or validate(event, known)):
            self.derive(state)
        return calls

    def test_identical_settled_events_are_not_validated_again(self):
        from copy import deepcopy
        self.assertEqual(len(self.source.state['sequence_transfers']), 1)
        self.assertEqual(self.validations(deepcopy(self.source.state)), [])

    def test_events_changed_after_validation_are_validated_again(self):
        from copy import deepcopy
        # Changed in place on the source after it was validated: its snapshot still differs.
        self.source.state['sequence_transfers'][0]['composition']['version'] = 9
        with self.assertRaises(TaskError):
            self.derive(deepcopy(self.source.state))

    def test_equal_events_spelled_differently_are_validated_again(self):
        from copy import deepcopy
        state = deepcopy(self.source.state)
        event = state['sequence_transfers'][0]
        state['sequence_transfers'][0] = dict(reversed(list(event.items())))  # equal, other key order
        self.assertEqual(state['sequence_transfers'][0], self.source.state['sequence_transfers'][0])
        self.assertEqual(len(self.validations(state)), 1)

    def test_fewer_known_identities_validate_every_event_again(self):
        from copy import deepcopy
        source = self.source
        self.source = Tracker(source.root, config=source.config, policy=(source.optional_policy, source.policy_bytes),
                              state=deepcopy(source.state), catalogue_text=source.catalogue_text)
        self.source._validated_transfers = (self.source._validated_transfers[0], self.source._validated_transfers[1] | {'99.99'})
        self.assertEqual(len(self.validations(deepcopy(source.state))), 1)

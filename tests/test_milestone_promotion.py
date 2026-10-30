"""Fresh commitments, their placement and required ownership publish in one native transaction (01.19)."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
from unittest import mock

from queuetie.api import Project
from queuetie.errors import TaskError
from queuetie.milestone_ops import change_milestone
from queuetie.milestone_reorganization import reorganize_milestones, summary_lines
from queuetie.operations import add_task, change_state, done_task, edit_task, initialize
from queuetie.sequence_ops import change_sequence
from queuetie.storage import atomic_write
from queuetie.tracker import Tracker
from queuetie.validation import check_project
from disposition_storage_support import managed
from test_product import ProductCase


class MilestonePromotionTests(ProductCase):
    def world(self, disposition='unplanned'):
        initialize(self.root)
        for ident in ('01.01', 'G42.1', 'G43.1'):
            add_task(self.root, ident, title=ident)
        change_milestone(self.root, 'add', 'current', title='Current',
                         items=['01.01'], gate='G42.1', convert_gate=True,
                         ownership='required')
        add_task(self.root, '02.01', title='Original idea', description='Retain this scope.',
                 disposition=disposition, reason='Prior decision', aliases=['idea'])
        change_state(self.root, 'select', ident='01.01')
        return Tracker(self.root)

    def request(self):
        return dict(targets=['02.01'], source={'02.01': None}, destination=None,
                    position=None, reason='Schedule a bounded independently accepted outcome.',
                    request_id='delivery:promote-idea',
                    planning=dict(targets=['02.01'], disposition='planned',
                                  reason='The user now schedules this useful subset.'),
                    delivery=dict(milestones={'next': dict(title='Next', items=['02.01'], gate='G43.1')},
                                  convert_gates=['G43.1']))

    def approved(self, raw):
        raw = deepcopy(raw)
        _, preview = reorganize_milestones(self.root, raw, dry_run=True)
        raw['actions'] = preview['required_actions']
        _, preview = reorganize_milestones(self.root, raw, dry_run=True)
        self.assertTrue(preview['can_apply'])
        return raw, preview

    def test_promotion_retains_identity_history_and_active_work_with_exact_retry(self):
        for disposition in ('unplanned', 'rejected'):
            with self.subTest(disposition=disposition), tempfile.TemporaryDirectory() as folder:
                original = self.root; self.root = Path(folder)
                try:
                    before = self.world(disposition); frozen = managed(self.root)
                    raw, preview = self.approved(self.request())
                    self.assertEqual(frozen, managed(self.root))
                    self.assertEqual(preview['required_actions']['clear_selection'], [])
                    after, report = reorganize_milestones(self.root, raw, expected_revision=preview['revision'])
                    self.assertEqual(after.tasks['02.01'].disposition, 'planned')
                    self.assertEqual(after.milestone_membership['02.01'], ['next'])
                    self.assertEqual(after.state['current'], before.state['current'])
                    self.assertEqual(after.config.raw, before.config.raw)
                    self.assertEqual(after.tasks['02.01'].description, before.tasks['02.01'].description)
                    self.assertEqual(after.tasks['02.01'].title, before.tasks['02.01'].title)
                    self.assertEqual(after.aliases, before.aliases)
                    self.assertEqual(after.state['planning_events'][:-1], before.state['planning_events'])
                    child = report['event']['composition']['planning_event']
                    self.assertEqual(after.state['planning_events'][-1], child)
                    self.assertEqual(child['placement'], {'02.01': 'group-only'})
                    self.assertFalse(report['event']['completion_evidence'])
                    self.assertFalse(after.tasks['G43.1'].done)
                    check_project(after, generated=True, strict_evidence=True)
                    saved = managed(self.root)
                    _, retry = reorganize_milestones(self.root, raw)
                    self.assertTrue(retry['already_applied'])
                    self.assertEqual(saved, managed(self.root))
                finally:
                    self.root = original

    def test_ownership_explicit_intent_and_whole_final_graph_still_required(self):
        self.world(); raw = self.request(); frozen = managed(self.root)
        cases = []
        missing_owner = deepcopy(raw); missing_owner['delivery']['milestones']['next']['items'] = []
        cases.append(missing_owner)
        implicit = deepcopy(raw); implicit.pop('planning'); cases.append(implicit)
        no_placement = deepcopy(raw); no_placement['targets'] = []; no_placement['source'] = {}
        cases.append(no_placement)
        unrelated = deepcopy(raw); unrelated['planning']['disposition'] = 'rejected'; cases.append(unrelated)
        for request in cases:
            with self.subTest(request=request):
                with self.assertRaises(TaskError):
                    reorganize_milestones(self.root, request, dry_run=True)
                self.assertEqual(frozen, managed(self.root))
        # The combined proposal still rejects an ordinary dependency cycle.
        raw, preview = self.approved(raw)
        raw['delivery']['gates'] = {'G43.1': {'requires': ['G43.1']}}
        with self.assertRaises(TaskError):
            reorganize_milestones(self.root, raw, dry_run=True)
        self.assertEqual(frozen, managed(self.root))

    def test_stale_preview_and_changed_retry_cannot_replace_a_concurrent_edit(self):
        self.world(); raw, preview = self.approved(self.request())
        edit_task(self.root, '02.01', changes={'description': 'Concurrent clarified scope.'})
        frozen = managed(self.root)
        with self.assertRaises(TaskError):
            reorganize_milestones(self.root, raw, expected_revision=preview['revision'])
        self.assertEqual(frozen, managed(self.root))
        raw, preview = self.approved(raw)
        after, _ = reorganize_milestones(self.root, raw, expected_revision=preview['revision'])
        self.assertEqual(after.tasks['02.01'].description, 'Concurrent clarified scope.')
        saved = managed(self.root); changed = deepcopy(raw)
        changed['planning']['reason'] = 'Different request under the same key.'
        with self.assertRaises(TaskError):
            reorganize_milestones(self.root, changed)
        self.assertEqual(saved, managed(self.root))

    def test_supported_python_command_and_cli_use_the_same_atomic_request(self):
        self.world(); raw, _ = self.approved(self.request())
        project = Project(self.root)
        preview = project.command('move_tasks', {'request': raw}, dry_run=True)
        path = self.root / 'promotion.json'; path.write_text(json.dumps(raw))
        cli = json.loads(self.cli('move', '--request-file', str(path), '--dry-run', '--json').stdout)['data']
        self.assertEqual(cli, preview.data)
        project.command('move_tasks', {'request': raw}, expected_revision=preview.revision)
        self.cli('check', '--generated', '--strict-evidence')

    def test_interrupted_promotion_recovers_once_with_original_history(self):
        for step in (2, 3, 4):
            with self.subTest(step=step), tempfile.TemporaryDirectory() as folder:
                original = self.root; self.root = Path(folder)
                try:
                    before = self.world(); raw, _ = self.approved(self.request()); count = 0
                    def write(path, text):
                        nonlocal count
                        count += 1
                        if count == step: raise OSError('publication interrupted')
                        atomic_write(path, text)
                    with mock.patch('queuetie.operations.atomic_write', side_effect=write):
                        with self.assertRaises(OSError): reorganize_milestones(self.root, raw)
                    change_state(self.root, 'sync')
                    after = Tracker(self.root)
                    self.assertEqual(after.tasks['02.01'].disposition, 'planned')
                    self.assertEqual(after.milestone_membership['02.01'], ['next'])
                    self.assertEqual(after.state['current'], before.state['current'])
                    self.assertEqual(after.state['planning_events'][:-1], before.state['planning_events'])
                    self.assertEqual(len(after.state['sequence_transfers']), 1)
                    saved = managed(self.root)
                    _, retry = reorganize_milestones(self.root, raw)
                    self.assertTrue(retry['already_applied'])
                    self.assertEqual(saved, managed(self.root))
                    check_project(after, generated=True, strict_evidence=True)
                finally:
                    self.root = original


class SequencedPromotionTests(ProductCase):
    """01.19: promotion, sequence placement and milestone ownership in one publication."""
    def world(self, disposition='unplanned'):
        initialize(self.root)
        for ident in ('01.01', '01.02', 'G42.1'):
            add_task(self.root, ident, title=ident)
        change_sequence(self.root, 'add', 'release', title='Release', items=['01.01'])
        change_milestone(self.root, 'add', 'current', title='Current', items=['01.01', '01.02'], gate='G42.1',
                         convert_gate=True, ownership='required')
        add_task(self.root, '02.01', title='Idea', disposition=disposition, reason='Earlier decision.')
        return Tracker(self.root)

    def request(self, disposition='planned'):
        return dict(targets=['02.01'], source={'02.01': None}, destination='release', position=1,
                    reason='Place the reviewed idea.', request_id='delivery:place-idea',
                    planning=dict(targets=['02.01'], disposition=disposition, reason='The user approved it.'),
                    delivery=dict(milestones={'current': dict(items=['01.01', '01.02', '02.01'])}))

    def approved(self, raw):
        raw = deepcopy(raw)
        _, preview = reorganize_milestones(self.root, raw, dry_run=True)
        raw['actions'] = preview['required_actions']
        _, preview = reorganize_milestones(self.root, raw, dry_run=True)
        self.assertTrue(preview['can_apply'])
        return raw, preview

    def test_promotion_places_sequence_and_owner_with_explicit_preview_and_history(self):
        for source in ('unplanned', 'rejected'):
            with self.subTest(source=source), tempfile.TemporaryDirectory() as folder:
                original = self.root; self.root = Path(folder)
                try:
                    before = self.world(source); frozen = managed(self.root)
                    raw, preview = self.approved(self.request())
                    self.assertEqual(frozen, managed(self.root))
                    summary = preview['summary']
                    self.assertEqual(summary['planning_changes'], [dict(task='02.01', before=source, after='planned')])
                    self.assertEqual(summary['sequence_changes'], [dict(task='02.01', before=None, after='release')])
                    self.assertEqual(summary['ownership_changes'], [dict(task='02.01', before=[], after=['current'])])
                    lines = summary_lines(summary)
                    self.assertIn(f'  02.01: {source} -> planned', lines)
                    self.assertIn('  02.01: unsequenced -> release', lines)
                    after, report = reorganize_milestones(self.root, raw, expected_revision=preview['revision'])
                    self.assertEqual(after.tasks['02.01'].disposition, 'planned')
                    self.assertEqual(list(after.sequences['release'].items), ['01.01', '02.01'])
                    self.assertEqual(after.milestone_membership['02.01'], ['current'])
                    # The earlier decision, including a rejection, stays in history.
                    self.assertEqual(after.state['planning_events'][:-1], before.state['planning_events'])
                    rows = Project(self.root).capture().status('02.01', history=True).data['planning_history']
                    self.assertEqual([r['change']['after'] for r in rows], [source, 'planned'])
                    self.assertNotIn('publication', rows[0])
                    self.assertEqual(rows[1]['publication'], dict(
                        operation='sequence_transfer', operation_id=report['event']['operation_id'],
                        request_id='delivery:place-idea',
                        sequence=dict(before=None, after=dict(sequence='release', position=1)),
                        milestones=dict(before=[], after=['current'])))
                    text = self.cli('status', '02.01', '--history').stdout
                    self.assertIn('Published with: sequence transfer ' + report['event']['operation_id'], text)
                    self.assertIn('sequence: unsequenced -> release position 1; milestones: none -> current', text)
                    check_project(after, generated=True, strict_evidence=True)
                    saved = managed(self.root)
                    _, retry = reorganize_milestones(self.root, raw)
                    self.assertTrue(retry['already_applied'])
                    self.assertEqual(saved, managed(self.root))
                finally:
                    self.root = original

    def test_off_plan_reconsideration_is_refused(self):
        self.world('unplanned'); frozen = managed(self.root)
        with self.assertRaisesRegex(TaskError, 'off-plan reconsideration remains separate'):
            reorganize_milestones(self.root, self.request('rejected'), dry_run=True)
        self.assertEqual(frozen, managed(self.root))

    def test_interrupted_sequenced_promotion_recovers_once(self):
        self.world(); raw, _ = self.approved(self.request()); count = 0
        def write(path, text):
            nonlocal count
            count += 1
            if count == 2: raise OSError('publication interrupted')
            atomic_write(path, text)
        with mock.patch('queuetie.operations.atomic_write', side_effect=write):
            with self.assertRaises(OSError): reorganize_milestones(self.root, raw)
        change_state(self.root, 'sync')
        after = Tracker(self.root)
        self.assertEqual(list(after.sequences['release'].items), ['01.01', '02.01'])
        self.assertEqual(after.milestone_membership['02.01'], ['current'])
        self.assertEqual(len(after.state['sequence_transfers']), 1)
        saved = managed(self.root)
        _, retry = reorganize_milestones(self.root, raw)
        self.assertTrue(retry['already_applied'])
        self.assertEqual(saved, managed(self.root))
        check_project(after, generated=True, strict_evidence=True)

    def test_invalid_combined_requests_publish_nothing(self):
        self.world(); raw, preview = self.approved(self.request()); frozen = managed(self.root)
        cases = dict(missing_acknowledgement=dict(raw, actions={}), unknown_sequence=dict(raw, destination='nope'),
                     invalid_position=dict(raw, position=9))
        unowned = deepcopy(raw); unowned['delivery']['milestones']['current']['items'] = ['01.01', '01.02']
        cycle = deepcopy(raw); cycle['delivery']['gates'] = {'G42.1': {'requires': ['G42.1']}}
        cases.update(missing_owner=unowned, cycle=cycle)
        for name, request in cases.items():
            with self.subTest(name), self.assertRaises(TaskError):
                reorganize_milestones(self.root, request)
            self.assertEqual(frozen, managed(self.root))
        # A stale reviewed revision refuses the otherwise valid request.
        edit_task(self.root, '01.02', changes={'description': 'Concurrent edit.'})
        frozen = managed(self.root)
        with self.assertRaises(TaskError):
            reorganize_milestones(self.root, raw, expected_revision=preview['revision'])
        self.assertEqual(frozen, managed(self.root))

    def test_completed_acceptance_requires_explicit_reopen(self):
        self.world()
        for ident in ('01.01', '01.02', 'G42.1'):
            done_task(self.root, ident, message='Completed ' + ident + '.')
        raw = deepcopy(self.request())
        _, preview = reorganize_milestones(self.root, deepcopy(raw), dry_run=True)
        self.assertEqual(preview['required_actions']['reopen'], ['G42.1'])
        raw['actions'] = dict(preview['required_actions'], reopen=[])
        frozen = managed(self.root)
        with self.assertRaises(TaskError) as caught:
            reorganize_milestones(self.root, raw)
        self.assertEqual(caught.exception.details['reason'], 'reconciliation_required')
        self.assertEqual(frozen, managed(self.root))
        raw['actions'] = preview['required_actions']
        after, _ = reorganize_milestones(self.root, raw)
        self.assertFalse(after.tasks['G42.1'].done)
        self.assertEqual(after.tasks['02.01'].disposition, 'planned')
        check_project(after, generated=True, strict_evidence=True)

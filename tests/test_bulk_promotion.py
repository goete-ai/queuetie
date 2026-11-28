"""48.03: a bulk `delivery` companion promotes work while placing and owning it.

Milestone `current` (gate G42.1, required ownership) owns 01.01 and 01.02, which
sequence `work` orders. 03.01 and 03.02 are unplanned and 03.03 is rejected.
"""
from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from queuetie.api import ApiError, Project
from queuetie.operations import change_state
from queuetie.storage import atomic_write
from queuetie.tracker import Tracker
from test_bulk_preview import files

ROOT = Path(__file__).resolve().parents[1]


def join(destination='work', position=1, targets=('03.01', '03.02'), owners=('03.01', '03.02'), edits=True,
         disposition='planned', key='join:current'):
    operations = [dict(kind='edit', target=i, changes=dict(parent='01.01', priority=5 + n))
                  for n, i in enumerate(targets)] if edits else []
    operations.append(dict(kind='delivery', request=dict(
        targets=list(targets), source={i: None for i in targets}, destination=destination,
        position=position if destination else None, reason='Join the current release.',
        planning=dict(targets=list(targets), disposition=disposition, reason='Committed to the current release.'),
        delivery=dict(milestones=dict(current=dict(items=['01.01', '01.02', *owners]))))))
    return dict(schema_version=1, request_id=key, operations=operations)


class BulkPromotionTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='qt bulk promotion ')
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve() / 'tasks'
        self.project = p = Project(self.root)
        p.command('initialize')
        for ident in ('01.01', '01.02', 'G42.1'):
            p.command('add_task', dict(ident=ident, title='Work ' + ident))
        p.command('change_milestone', dict(operation='add', ident='current', title='Current', items=['01.01', '01.02'],
                                           gate='G42.1', convert_gate=True, ownership='required'))
        p.command('change_sequence', dict(operation='add', ident='work', title='Work', items=['01.01', '01.02']))
        for ident in ('03.01', '03.02'):
            p.command('add_task', dict(ident=ident, title='Idea ' + ident, disposition='unplanned', reason='Retained.'))
        p.command('add_task', dict(ident='03.03', title='Declined idea', disposition='rejected', reason='Out of scope.'))

    def approved(self, raw):
        raw = deepcopy(raw)
        preview = self.project.preview(raw)
        raw['operations'][-1]['request']['actions'] = {k: v for k, v in preview.required_actions.items() if v}
        return raw

    def check(self):
        self.assertEqual(self.project.capture().check(generated=True, strict_evidence=True).data['result'], 'ok')

    def test_reported_join_case_is_one_request(self):
        raw = join()
        preview = self.project.preview(raw)
        self.assertFalse(preview.can_apply)
        self.assertEqual(preview.data['missing_actions']['acknowledge_gates'], ['G42.1'])
        self.assertEqual({i: row['after'] for i, row in preview.data['planning_changes'].items()},
                         {'03.01': 'planned', '03.02': 'planned'})
        raw = self.approved(raw)
        result = self.project.apply(raw, expected_revision=self.project.preview(raw).revision)
        self.assertTrue(result.changed)
        tracker = Tracker(self.root)
        self.assertEqual(list(tracker.sequences['work'].items), ['01.01', '03.01', '03.02', '01.02'])
        self.assertEqual(sorted(tracker.milestones['current'].items), ['01.01', '01.02', '03.01', '03.02'])
        self.assertEqual([(tracker.tasks[i].disposition, tracker.tasks[i].parent, tracker.tasks[i].metadata['priority'])
                          for i in ('03.01', '03.02')], [('planned', '01.01', 5), ('planned', '01.01', 6)])
        self.assertEqual(tracker.config.delivery['ownership'], 'required')  # never switched
        decision = tracker.status('03.01')['planning_decision']
        self.assertEqual((decision['change']['before'], decision['change']['after'], decision['reason']),
                         ('unplanned', 'planned', 'Committed to the current release.'))
        self.check()
        settled = files(self.root)
        retry = self.project.apply(raw, expected_revision=self.project.capture().revision)
        self.assertTrue(retry.already_applied)
        self.assertEqual(settled, files(self.root))

    def test_cli_applies_the_join_with_a_generation_token(self):
        raw = self.approved(join())
        path = self.root.parent / 'join.json'
        path.write_text(json.dumps(raw))
        env = dict(os.environ, PYTHONPATH=str(ROOT / 'src'))
        def cli(*args):
            result = subprocess.run([sys.executable, '-B', '-m', 'queuetie', '--root', str(self.root), '--json', *args],
                                    env=env, capture_output=True, text=True, timeout=120)
            self.assertEqual(result.returncode, 0, result.stderr)
            return json.loads(result.stdout)['data']
        result = cli('apply', '--request-file', str(path), '--expected-revision', cli('revision')['revision'])
        self.assertTrue(result['changed'])
        self.assertEqual(Tracker(self.root).tasks['03.02'].disposition, 'planned')

    def test_group_only_promotion_and_rejected_reconsideration(self):
        raw = self.approved(join(destination=None, targets=('03.01', '03.03'), owners=('03.01', '03.03'),
                                 key='join:group-only'))
        self.project.apply(raw, expected_revision=self.project.preview(raw).revision)
        tracker = Tracker(self.root)
        self.assertEqual(list(tracker.sequences['work'].items), ['01.01', '01.02'])
        self.assertNotIn('03.03', tracker.sequence_membership)
        self.assertEqual([tracker.tasks[i].disposition for i in ('03.01', '03.03')], ['planned', 'planned'])
        # Reconsidering a rejection keeps the earlier rejection in history.
        history = [event.get('changes', {}).get('03.03', {}).get('after') for event in tracker.state['planning_events']]
        self.assertEqual([h for h in history if h], ['rejected', 'planned'])
        self.check()

    def test_invalid_promotions_publish_nothing(self):
        before = files(self.root)
        unplaced = join()
        unplaced['operations'][-1]['request'].update(targets=['03.01'], source={'03.01': None})
        unsequenced = join(edits=False)
        unsequenced['operations'][-1]['request']['planning'] = None
        cases = {
            'invalid_placement': unplaced,                                      # 03.02 joins without a placement
            'incompatible_actions': join(destination=None, disposition='rejected', edits=False, key='join:reject'),
            'planning_required': unsequenced,                                  # off-plan work into a sequence
        }
        for reason, raw in cases.items():
            with self.subTest(reason=reason), self.assertRaises(ApiError) as caught:
                self.project.preview(raw)
            self.assertEqual(caught.exception.details['reason'], reason)
        # Required ownership: a promoted task needs an owner in the same proposal.
        unowned = join(owners=('03.01',))
        with self.assertRaises(ApiError):
            preview = self.project.preview(unowned)
            self.assertFalse(preview.can_apply)
            self.project.apply(unowned, expected_revision=preview.revision)
        self.assertEqual(before, files(self.root))

    def test_interrupted_promotion_recovers_once(self):
        raw = self.approved(join())
        revision = self.project.preview(raw).revision
        calls = []
        def write(target, text):
            calls.append(target)
            atomic_write(target, text)
            if len(calls) == 2:
                raise OSError('injected after replace')
        with mock.patch('queuetie.operations.atomic_write', side_effect=write), self.assertRaises(ApiError):
            self.project.apply(raw, expected_revision=revision)
        self.assertIsNotNone(Tracker(self.root, _allow_pending_transfer=True).state['pending_transfer'])
        change_state(self.root, 'sync')
        tracker = Tracker(self.root)
        self.assertIsNone(tracker.state['pending_transfer'])
        self.assertEqual(tracker.tasks['03.01'].disposition, 'planned')
        self.assertEqual(sorted(tracker.milestones['current'].items), ['01.01', '01.02', '03.01', '03.02'])
        self.check()
        retry = self.project.apply(raw, expected_revision=revision)
        self.assertTrue(retry.already_applied)


if __name__ == '__main__':
    unittest.main()

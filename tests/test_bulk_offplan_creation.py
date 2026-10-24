"""Planned, unplanned and rejected creation in one bulk proposal (46.02)."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from queuetie.api import ApiError, Project
from queuetie.sequence_transfer_state import hash_data
from queuetie.storage import atomic_write
from queuetie.text_input import CAPTURE_DESCRIPTION_MAX_BYTES

ROWS = [
    dict(kind='create', ref='work', title='Planned work', description='Do it.'),
    dict(kind='create', ref='idea', title='An idea', description='Maybe later.', labels=['ideas'],
         requires=['01.01'], disposition='unplanned', reason='Not committed yet.'),
    dict(kind='create', ref='plain', title='Bare capture', disposition='unplanned'),
    dict(kind='create', ref='dup', title='Duplicate', disposition='rejected', reason='Covered elsewhere.',
         resolution='duplicate-of', resolution_target='01.01'),
    dict(kind='create', ref='nope', title='Tried and failed', disposition='rejected', reason='Did not work.',
         resolution='failed-attempt', evidence_message='The prototype could not meet the latency budget.'),
]
# Event fields that name this publication rather than the decision itself.
IDENTITY = ('operation_id', 'recorded_at', 'head')
SOURCE_IDENTITY = ('before_tasks', 'after_tasks', 'revision')


def request(*rows, key='offplan:test'):
    return dict(schema_version=1, request_id=key, operations=deepcopy(list(rows)))


def files(root):
    return {str(p.relative_to(root)): (p.read_bytes(), p.stat().st_mtime_ns) for p in root.rglob('*') if p.is_file()}


def comparable(status):
    """A status row without its project path, metadata text order and publication identity."""
    status = deepcopy(status)
    for row in (status, *status.get('members', [])):
        row.pop('catalogue', None)
        row.pop('definition', None)  # bulk and add order metadata keys differently (parsed metadata compares)
        if row.get('planning_decision'):
            for key in IDENTITY:
                row['planning_decision'].pop(key, None)
    return status


def decision(event):
    event = deepcopy(event)
    for key in IDENTITY:
        event.pop(key)
    for key in SOURCE_IDENTITY:
        event['source_context'].pop(key)
    return event


class BulkOffPlanCreationTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix='qt 46.02 ')
        self.addCleanup(folder.cleanup)
        self.base = Path(folder.name).resolve()
        self.project, self.root = self.make('bulk')

    def make(self, name):
        project = Project(self.base / name)
        project.command('initialize')
        project.command('add_task', dict(ident='01.01', title='Existing'))
        return project, self.base / name

    def state(self, root=None):
        return json.loads(((root or self.root) / 'task-state.json').read_text())

    def test_one_publication_matches_single_creations(self):
        before = self.state()
        preview = self.project.preview(request(*ROWS))
        self.assertTrue(preview.can_apply)
        self.assertEqual(preview.created_ids, dict(work='01.02', idea='01.03', plain='01.04', dup='01.05', nope='01.06'))
        self.assertEqual(preview.data['creations']['01.05'],
                         dict(disposition='rejected', reason='Covered elsewhere.',
                              resolution=dict(kind='duplicate-of', target='01.01')))
        self.assertNotIn('01.02', preview.data['creations'])
        self.assertEqual(preview.data['fields']['01.03']['disposition']['after'], 'unplanned')
        result = self.project.apply(request(*ROWS), expected_revision=preview.revision)
        self.assertEqual((result.changed, result.publication), (True, 'complete'))
        after = self.state()
        self.assertEqual(len(after['sequence_transfers']) - len(before['sequence_transfers']), 1)
        transfer = after['sequence_transfers'][-1]
        created = after['planning_events'][len(before['planning_events']):]
        self.assertEqual([e['targets'] for e in created], [['01.03'], ['01.04'], ['01.05'], ['01.06']])
        for event in created:
            self.assertEqual(event['operation_id'],
                             hash_data(['bulk-creation', transfer['operation_id'], event['targets'][0]])[:32])
            self.assertEqual((event['recorded_at'], event['head']), (transfer['recorded_at'], transfer['head']))
        # The same decisions through native single-item add.
        single, root = self.make('single')
        for row in ROWS:
            arguments = {k: v for k, v in row.items() if k not in ('kind', 'ref')}
            single.command('add_task', arguments)
        expected = self.state(root)['planning_events'][len(before['planning_events']):]
        self.assertEqual([decision(e) for e in created], [decision(e) for e in expected])
        bulk, native = self.project.capture(), single.capture()
        for ident in ('01.02', '01.03', '01.04', '01.05', '01.06'):
            with self.subTest(ident=ident):
                self.assertEqual(comparable(bulk.status(ident, context=True).data),
                                 comparable(native.status(ident, context=True).data))
        self.assertEqual(bulk.plan().data['forecast'], native.plan().data['forecast'])
        self.assertEqual(bulk.check(generated=True, strict_evidence=True).data['result'], 'ok')
        retried = self.project.apply(request(*ROWS), expected_revision=preview.revision)
        self.assertTrue(retried.already_applied)
        self.assertEqual(self.state(), after)

    def test_invalid_off_plan_fields_are_refused_before_publication(self):
        self.project.command('add_task', dict(ident='G01.1', title='Gate'))
        cases = {
            'rejected without reason': dict(kind='create', ref='a', title='A', disposition='rejected'),
            'reason on planned work': dict(kind='create', ref='a', title='A', reason='Why?'),
            'resolution on unplanned work': dict(kind='create', ref='a', title='A', disposition='unplanned',
                                                 resolution='wont-fix'),
            'off-plan gate': dict(kind='create', ref='a', id='G01.2', title='Gate', disposition='unplanned'),
            'off-plan milestone placement': None,
            'unknown disposition': dict(kind='create', ref='a', title='A', disposition='later'),
            'oversized off-plan description': dict(kind='create', ref='a', title='A', disposition='unplanned',
                                                   description='x' * (CAPTURE_DESCRIPTION_MAX_BYTES + 1)),
            'link resolution without target': dict(kind='create', ref='a', title='A', disposition='rejected',
                                                   reason='Dup.', resolution='duplicate-of'),
        }
        self.project.command('change_milestone', dict(operation='add', ident='m', title='M', items=['01.01'],
                                                      gate='G01.1', convert_gate=True))
        cases['off-plan milestone placement'] = dict(kind='create', ref='a', title='A', disposition='unplanned',
                                                     in_milestone='m')
        before = files(self.root)
        for name, row in cases.items():
            with self.subTest(name=name), self.assertRaises(ApiError) as caught:
                self.project.preview(request(row))
            self.assertIn(caught.exception.code, ('invalid_arguments', 'conflict'))
        # Off-plan work cannot join a delivery sequence or a planned joint unit in the same proposal.
        for name, rows in {
                'sequence membership': [dict(kind='create', ref='a', title='A', disposition='unplanned'),
                                        dict(kind='sequence', operation='add', id='s', fields=dict(title='S', items=['$a']))],
                'mixed joint unit': [dict(kind='create', ref='a', title='A', unit='pair'),
                                     dict(kind='create', ref='b', title='B', unit='pair', disposition='unplanned')]}.items():
            with self.subTest(name=name), self.assertRaises(ApiError):
                self.project.preview(request(*rows))
        self.assertEqual(files(self.root), before)

    def test_links_between_created_items(self):
        rows = [dict(kind='create', ref='keep', title='Keep this one'),
                dict(kind='create', ref='copy', title='Copy', disposition='rejected', reason='Same as the new one.',
                     resolution='duplicate-of', resolution_target='$keep')]
        preview = self.project.preview(request(*rows))
        self.project.apply(request(*rows), expected_revision=preview.revision)
        status = self.project.capture().status(preview.created_ids['copy'], history=True).data
        self.assertEqual(status['planning_decision']['resolution'], dict(kind='duplicate-of', target=preview.created_ids['keep']))

    def test_interrupted_publication_never_exposes_off_plan_items_as_planned(self):
        preview = self.project.preview(request(*ROWS))
        written = []

        def interrupted(path, text):
            if path.name == 'TASKS.md' and written:
                raise OSError('interrupted after the receipt')
            written.append(path.name)
            atomic_write(path, text)
        with mock.patch('queuetie.operations.atomic_write', side_effect=interrupted), self.assertRaises(ApiError):
            self.project.apply(request(*ROWS), expected_revision=preview.revision)
        catalogue = (self.root / 'TASKS.md').read_text()
        for ident in ('01.03', '01.04', '01.05', '01.06'):
            self.assertNotIn(f'**{ident} —', catalogue)    # not yet published, never as planned work
        with self.assertRaises(ApiError) as caught:
            self.project.capture()
        self.assertEqual(caught.exception.code, 'recovery_pending')
        self.project.command('sync')
        tracker = self.project.capture()._tracker
        self.assertEqual({i: tracker.tasks[i].disposition for i in ('01.02', '01.03', '01.04', '01.05', '01.06')},
                         {'01.02': 'planned', '01.03': 'unplanned', '01.04': 'unplanned',
                          '01.05': 'rejected', '01.06': 'rejected'})
        transfer = tracker.state['sequence_transfers'][-1]
        events = [e for e in tracker.state['planning_events'] if e['kind'] == 'creation']
        self.assertEqual([e['operation_id'] for e in events],
                         [hash_data(['bulk-creation', transfer['operation_id'], i])[:32]
                          for i in ('01.03', '01.04', '01.05', '01.06')])
        self.assertTrue(self.project.apply(request(*ROWS), expected_revision=preview.revision).already_applied)


if __name__ == '__main__':
    unittest.main()

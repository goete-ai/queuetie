"""48.04: one bulk proposal admits an unplanned group as a new release.

Release r1 commits milestone m1 (01.01, 01.02; gate G41.1) under required
ownership. Group 05 is retained unplanned work. One request creates the
milestone and release gates, adds sequence r2-work, promotes the members into
it in order under new milestone m2, sets their parents and declares release r2.
"""
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from queuetie.api import ApiError, Project
from queuetie.operations import change_state
from queuetie.storage import atomic_write
from queuetie.tracker import Tracker
from test_bulk_preview import files

MEMBERS = ['05.01', '05.02', '05.03']
DELIVERY = dict(milestones=dict(m2=dict(title='Group 05', items=MEMBERS, gate='$mgate')), convert_gates=['$mgate'])
RELEASE = dict(title='Release 2', description='Group 05 work.', commitments=[{'milestone': 'm2'}], gate='$rgate',
               convert_gate=True, requires=['milestone:m2:acceptance'], start_requires=['release:r1:acceptance'])


def world(root):
    project = Project(root)
    project.command('initialize')
    for ident in ('01.01', '01.02', 'G41.1', 'G51.1'):
        project.command('add_task', dict(ident=ident, title='Work ' + ident))
    project.command('change_milestone', dict(operation='add', ident='m1', title='M1', items=['01.01', '01.02'],
                                             gate='G41.1', convert_gate=True, ownership='required'))
    project.command('change_release', dict(operation='add', ident='r1', title='R1', gate='G51.1', convert_gate=True,
                                           commitments=[{'milestone': 'm1'}], requires=['milestone:m1:acceptance']))
    for ident in MEMBERS:
        project.command('add_task', dict(ident=ident, title='Retained ' + ident, disposition='unplanned', reason='Retained.'))
    return project


def admission(**changes):
    request = dict(schema_version=1, request_id='admit:r2', operations=[
        dict(kind='create', ref='mgate', id='G45.1', title='Accept group 05'),
        dict(kind='create', ref='rgate', id='G55.1', title='Accept release r2'),
        *[dict(kind='edit', target=i, changes=dict(parent='01.01')) for i in MEMBERS],
        dict(kind='sequence', operation='add', id='r2-work', fields=dict(title='Release 2 work', items=['$mgate'])),
        dict(kind='delivery', request=dict(targets=MEMBERS, source={i: None for i in MEMBERS}, destination='r2-work',
             position=0, reason='Admit group 05 as release r2.',
             planning=dict(targets=MEMBERS, disposition='planned', reason='Admitted for release r2.'),
             delivery=deepcopy(DELIVERY))),
        dict(kind='release', operation='add', id='r2', fields=dict(RELEASE, **changes))])
    return request


def shape(tracker):
    """What the catalogue means, independent of whitespace and block placement."""
    return dict(
        tasks={i: (t.title, t.description, t.disposition, t.parent, t.metadata['requires'], t.metadata['after'], t.done)
               for i, t in tracker.tasks.items()},
        milestones={n: (m.title, m.description, sorted(m.items), m.gate) for n, m in tracker.milestones.items()},
        releases={n: (r.title, r.description, list(r.commitments), r.gate, r.start_barrier) for n, r in tracker.releases.items()},
        sequences={n: (s.title, list(s.items)) for n, s in tracker.sequences.items()},
        ownership=tracker.config.delivery['ownership'])


class BulkReleaseTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='qt bulk release ')
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name).resolve()
        self.root = self.base / 'tasks'
        self.project = world(self.root)

    def approved(self, raw):
        raw = deepcopy(raw)
        preview = self.project.preview(raw)
        raw['operations'][-2]['request']['actions'] = {k: v for k, v in preview.required_actions.items() if v}
        return raw

    def apply(self, raw):
        return self.project.apply(raw, expected_revision=self.project.preview(raw).revision)

    def test_admission_is_one_preview_and_one_apply(self):
        preview = self.project.preview(admission())
        self.assertFalse(preview.can_apply)  # every required action is reported at once
        self.assertEqual(preview.data['missing_actions']['acknowledge_gates'], ['G45.1', 'G55.1'])
        raw = self.approved(admission())
        result = self.apply(raw)
        self.assertEqual(result.created_ids, {'mgate': 'G45.1', 'rgate': 'G55.1'})
        tracker = Tracker(self.root)
        self.assertEqual(list(tracker.releases), ['r1', 'r2'])
        release = tracker.releases['r2']
        self.assertEqual((release.gate, list(release.commitments), release.start_barrier),
                         ('G55.1', [{'milestone': 'm2'}], {'requires': ['release:r1:acceptance']}))
        self.assertEqual(tracker.tasks['G55.1'].metadata['requires'], ['milestone:m2:acceptance'])
        self.assertEqual((sorted(tracker.milestones['m2'].items), tracker.milestones['m2'].gate), (MEMBERS, 'G45.1'))
        self.assertEqual(list(tracker.sequences['r2-work'].items), [*MEMBERS, 'G45.1'])
        self.assertEqual([(tracker.tasks[i].disposition, tracker.tasks[i].parent) for i in MEMBERS],
                         [('planned', '01.01')] * 3)
        self.assertEqual(tracker.config.delivery['ownership'], 'required')
        # The settled receipt counts the new operation kind.
        self.assertEqual(tracker.state['sequence_transfers'][-1]['bulk']['summary']['counts']['release'], 1)
        self.assertEqual(self.project.capture().check(generated=True, strict_evidence=True).data['result'], 'ok')
        settled = files(self.root)
        self.assertTrue(self.project.apply(raw, expected_revision=self.project.capture().revision).already_applied)
        self.assertEqual(settled, files(self.root))

    def test_admission_matches_the_separate_native_commands(self):
        self.apply(self.approved(admission()))
        twin = world(self.base / 'twin')
        for ident, title in (('G45.1', 'Accept group 05'), ('G55.1', 'Accept release r2')):
            twin.command('add_task', dict(ident=ident, title=title))
        for ident in MEMBERS:
            twin.command('edit_task', dict(ident=ident, changes=dict(parent='01.01')))
        twin.command('change_sequence', dict(operation='add', ident='r2-work', title='Release 2 work', items=['G45.1']))
        move = dict(targets=MEMBERS, source={i: None for i in MEMBERS}, destination='r2-work', position=0,
                    reason='Admit group 05 as release r2.',
                    planning=dict(targets=MEMBERS, disposition='planned', reason='Admitted for release r2.'),
                    delivery=dict(milestones=dict(m2=dict(title='Group 05', items=MEMBERS, gate='G45.1')),
                                  convert_gates=['G45.1']))
        review = twin.command('move_tasks', dict(request=move), dry_run=True).data
        move['actions'] = {k: v for k, v in review['required_actions'].items() if v}
        twin.command('move_tasks', dict(request=move))
        twin.command('change_release', dict(operation='add', ident='r2', **dict(RELEASE, gate='G55.1')))
        self.assertEqual(shape(Tracker(self.root)), shape(Tracker(self.base / 'twin')))

    def test_release_edits_and_refusals(self):
        edited = dict(schema_version=1, request_id='edit:r1', operations=[
            dict(kind='release', operation='edit', id='r1', fields=dict(title='Release one', description='First release.'))])
        self.apply(edited)
        r1 = Tracker(self.root).releases['r1']
        self.assertEqual((r1.title, r1.description, list(r1.commitments)), ('Release one', 'First release.', [{'milestone': 'm1'}]))
        before = files(self.root)
        cases = {
            'gate_conversion_required': admission(convert_gate=False),
            'duplicate_field': dict(edited, request_id='edit:twice', operations=[*edited['operations']] * 2),
        }
        for reason, raw in cases.items():
            with self.subTest(reason=reason), self.assertRaises(ApiError) as caught:
                self.project.preview(raw)
            self.assertEqual(caught.exception.reason, reason)
        for fields, operation, code in ((dict(title='Again', gate='G51.1', convert_gate=True), 'add', 'conflict'),
                                        (dict(title='Nope'), 'edit', 'unknown_identity')):
            name = 'r1' if operation == 'add' else 'r9'
            with self.subTest(operation=operation), self.assertRaises(ApiError) as caught:
                self.project.preview(dict(schema_version=1, request_id='bad:' + name, operations=[
                    dict(kind='release', operation=operation, id=name, fields=fields)]))
            self.assertEqual(caught.exception.code, code)
        with self.assertRaises(ApiError) as caught:
            self.project.preview(dict(edited, request_id='bad:field', operations=[
                dict(kind='release', operation='edit', id='r1', fields=dict(ownership='off'))]))
        self.assertEqual(caught.exception.reason, 'unsupported_field')
        # An ordinary sequence operation cannot also place the delivery's targets.
        overlapping = admission()
        overlapping['operations'][5]['fields']['items'] = [*MEMBERS, '$mgate']
        overlapping['operations'][6]['request'].update(destination=None, position=None)
        with self.assertRaises(ApiError) as caught:
            self.project.preview(overlapping)
        self.assertEqual(caught.exception.reason, 'unsupported_combination')
        # A stale review publishes nothing.
        raw = self.approved(admission())
        revision = self.project.preview(raw).revision
        self.project.command('edit_task', dict(ident='01.02', changes=dict(priority=7)))
        before = files(self.root)
        with self.assertRaises(ApiError) as caught:
            self.project.apply(raw, expected_revision=revision)
        self.assertEqual(caught.exception.reason, 'stale_revision')
        self.assertEqual(before, files(self.root))

    def test_interrupted_admission_recovers_once(self):
        raw = self.approved(admission())
        revision = self.project.preview(raw).revision
        calls = []
        def write(target, text):
            calls.append(target)
            atomic_write(target, text)
            if len(calls) == 2:
                raise OSError('injected after replace')
        with mock.patch('queuetie.operations.atomic_write', side_effect=write), self.assertRaises(ApiError):
            self.project.apply(raw, expected_revision=revision)
        change_state(self.root, 'sync')
        tracker = Tracker(self.root)
        self.assertIsNone(tracker.state['pending_transfer'])
        self.assertEqual((list(tracker.releases), list(tracker.sequences['r2-work'].items)), (['r1', 'r2'], [*MEMBERS, 'G45.1']))
        self.assertEqual(self.project.capture().check(generated=True, strict_evidence=True).data['result'], 'ok')
        self.assertTrue(self.project.apply(raw, expected_revision=revision).already_applied)


if __name__ == '__main__':
    unittest.main()

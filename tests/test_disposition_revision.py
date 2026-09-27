"""24.02: semantic deltas and publication freshness include disposition."""
from __future__ import annotations
from copy import deepcopy
from pathlib import Path
from unittest import mock

from queuetie.authoring import EditorRevision, _signature
from queuetie.comparison import compare_catalogues
from queuetie.errors import TaskError
from queuetie.model_publication import ModelPublicationRevision
from queuetie.operations import edit_task, _updated
from queuetie.preview import describe
from queuetie.storage import atomic_write
from queuetie.tracker import Tracker
from disposition_storage_support import PAIR, create, store, managed, safe_json, forbid_providers
from test_product import ProductCase


class DispositionRevisionTests(ProductCase):
    def incoming(self,tracker,value):
        task=tracker.tasks['01.01']
        entry=deepcopy(task.metadata)
        if value is None: entry.pop('disposition',None)
        else: entry['disposition']=value
        return tracker.catalogue_text[:task.metadata_start]+safe_json(entry)+tracker.catalogue_text[task.metadata_end:]

    def compare(self,left,value):
        path=self.root/'incoming.md'
        atomic_write(path,self.incoming(left,value))
        with forbid_providers(): return compare_catalogues(left,path)

    def test_absent_and_explicit_planned_have_no_semantic_difference(self):
        left=create(self.root,value=None)
        self.assertFalse(any(self.compare(left,'planned').values()))
        store(self.root,'planned')
        self.assertFalse(any(self.compare(Tracker(self.root),None).values()))

    def test_each_distinct_pair_is_metadata_only_not_prose_or_completion(self):
        create(self.root)
        for old in ('planned','unplanned','rejected'):
            store(self.root,old)
            for new in ('planned','unplanned','rejected'):
                result=self.compare(Tracker(self.root),new)
                expected=[] if old==new else [{'task':'01.01','fields':{'disposition':{'local':old,'incoming':new}}}]
                self.assertEqual(result['metadata_changes'],expected)
                for key in ('only_local', 'only_incoming', 'state_changes', 'definition_changes',
                            'task_order_changes', 'sequence_changes'):
                    self.assertEqual(result[key], [], key)
                self.assertEqual(result['disposition_changes'], [] if old == new else [
                    {'task': '01.01', 'local_disposition': old, 'incoming_disposition': new,
                     'local_complete': False, 'incoming_complete': False}])
                self.assertEqual([row['task'] for row in result['item_changes']], [] if old == new else ['01.01'])
                if old != new:
                    row, = result['item_changes']
                    self.assertEqual((row['local']['disposition'], row['incoming']['disposition']), (old, new))
                    self.assertFalse(row['decision_history_compared'])
                left_counts = {'planned': 1, 'unplanned': 0, 'rejected': 0}
                right_counts = dict(left_counts)
                left_counts[old] += 1
                right_counts[new] += 1
                self.assertEqual(result['disposition_count_changes'], [] if old == new else [
                    {'local': left_counts, 'incoming': right_counts}])

    def test_missing_to_offplan_uses_planned_not_null_or_empty_list(self):
        result=self.compare(create(self.root,value=None),'rejected')
        self.assertEqual(result['metadata_changes'][0]['fields']['disposition'],
                         {'local':'planned','incoming':'rejected'})

    def test_preview_canonicalization_does_not_invent_a_disposition_change(self):
        create(self.root,value='planned')
        before=managed(self.root)
        with forbid_providers():
            report=edit_task(self.root,'idea',changes={'priority':7},dry_run=True).preview
        self.assertEqual(report['fields']['01.01'],{'priority':{'before':100,'after':7}})
        self.assertIn('-<!-- task:',report['catalogue_diff'])
        self.assertNotIn('disposition',report['fields']['01.01'])
        self.assertEqual(managed(self.root),before)

    def test_shared_proposal_reports_disposition_as_separate_metadata_delta(self):
        before=create(self.root,value=None)
        after=_updated(before,catalogue=self.incoming(before,'unplanned'))
        report=describe(before,after,[],operation='storage-witness',tasks=['01.01'])
        self.assertEqual(report['fields'],{'01.01':{'disposition':{'before':'planned','after':'unplanned'}}})
        self.assertEqual(report['dependencies'],{'added':[],'removed':[]})
        # 24.04 excludes off-plan work while retaining the separate metadata delta.
        self.assertEqual(report['eligibility_changes'],
                         [{'task':'01.01','before':'ready','after':'unplanned'}])

    def test_model_revision_tracks_disposition_even_when_pair_is_unchanged(self):
        before=create(self.root,value='unplanned')
        revision=ModelPublicationRevision.capture(before,operation='edit',targets=['idea'],fields=['model_override'])
        store(self.root,'rejected')
        with self.assertRaises(TaskError) as caught:
            revision.validate(Tracker(self.root),operation='edit',targets=['idea'])
        self.assertEqual(caught.exception.code,'conflict')

    def test_model_revision_accepts_absent_and_explicit_planned_equivalence(self):
        before=create(self.root,value=None)
        revision=ModelPublicationRevision.capture(before,operation='edit',targets=['idea'],fields=['model_override','disposition'])
        store(self.root,'planned')
        revision.validate(Tracker(self.root),operation='edit',targets=['idea'])

    def test_rejected_model_publication_preserves_independent_new_disposition(self):
        create(self.root,value='unplanned')
        captured=[]
        def hook(proposal):
            store(self.root,'rejected')
            captured.append(managed(self.root))
        with self.assertRaises(TaskError) as caught:
            edit_task(self.root,'idea',changes={'model_override':{**PAIR,'spec':'new'}},_model_validator=hook)
        self.assertEqual(caught.exception.code,'conflict')
        self.assertEqual(managed(self.root),captured[0])
        self.assertEqual(Tracker(self.root).tasks['01.01'].model_override,PAIR)
        self.assertEqual(Tracker(self.root).tasks['01.01'].disposition,'rejected')

    def test_independent_task_change_still_rebases_without_rejecting_model_edit(self):
        create(self.root,value='unplanned')
        def hook(proposal): store(self.root,'rejected',ident='01.02')
        result=edit_task(self.root,'idea',changes={'model_override':{**PAIR,'spec':'new'}},_model_validator=hook)
        self.assertEqual(result.tasks['01.02'].disposition,'rejected')
        self.assertEqual(result.tasks['01.01'].disposition,'unplanned')
        self.assertEqual(result.tasks['01.01'].model_override['spec'],'new')

    def test_editor_revision_rejects_disposition_change_and_preserves_external_edit(self):
        before=create(self.root)
        revision=EditorRevision(before.root,'edit','idea',False,before.config.raw,before.policy_bytes,
                                _signature(before,'idea',False))
        store(self.root,'rejected')
        files=managed(self.root)
        with self.assertRaises(TaskError) as caught:
            edit_task(self.root,'idea',changes={'description':'stale draft'},expected_revision=revision)
        self.assertEqual(caught.exception.code,'conflict')
        self.assertEqual(managed(self.root),files)

    def test_editor_byte_binding_remains_stricter_than_semantic_comparison(self):
        before=create(self.root,value=None)
        revision=EditorRevision(before.root,'edit','idea',False,before.config.raw,before.policy_bytes,
                                _signature(before,'idea',False))
        store(self.root,'planned')
        with self.assertRaises(TaskError):
            revision.validate(Tracker(self.root),operation='edit',ident='idea')

    def test_invalid_incoming_disposition_is_rejected_without_loading_or_writing(self):
        tracker=create(self.root)
        path=self.root/'incoming.md'
        text=self.incoming(tracker,'rejected').replace('"rejected"','null')
        atomic_write(path,text)
        files=managed(self.root)
        with forbid_providers(), self.assertRaises(TaskError):
            compare_catalogues(tracker,path)
        self.assertEqual(managed(self.root),files)

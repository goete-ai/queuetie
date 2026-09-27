"""Filter-first inspection and lossless reuse of parsed description boundaries."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock
import queuetie.catalogue as catalogue
import queuetie.inventory as inventory_module
from queuetie.errors import TaskError
from queuetie.operations import initialize, add_task, edit_task, done_task, change_state
from queuetie.removal import remove_tasks
from queuetie.tracker import Tracker
from hardening_support import definition, staged
from inspection_inventory_reference import reference_inventory


class InventoryFrontierTests(unittest.TestCase):
    def setUp(self):
        temporary=tempfile.TemporaryDirectory(prefix='queuetie inventory frontier ')
        self.addCleanup(temporary.cleanup)
        self.root=Path(temporary.name)

    def test_small_page_hydrates_only_displayed_records(self):
        tracker=staged(self.root,''.join(definition(f'01.{i}',title=f'Item {i}') for i in range(1,601)))
        with mock.patch.object(inventory_module,'item_record',wraps=inventory_module.item_record) as hydrate:
            report=tracker.inventory(search='Item 600',limit=1)
        self.assertEqual((report['total'],report['matched'],report['displayed']),(600,1,1))
        self.assertEqual(hydrate.call_count,1)
        with mock.patch.object(inventory_module,'item_record',wraps=inventory_module.item_record) as hydrate:
            report=tracker.inventory(offset=13,limit=7)
        self.assertEqual(hydrate.call_count,7)
        self.assertEqual(report['next_offset'],20)

    def test_empty_results_and_out_of_range_pages_do_not_hydrate(self):
        tracker=staged(self.root,definition('01.1')+definition('01.2'))
        with mock.patch.object(inventory_module,'item_record',side_effect=AssertionError('unused hydration')):
            report=tracker.inventory(search='missing')
            self.assertEqual(report['matched'],0)
            report=tracker.inventory(offset=100)
            self.assertEqual((report['matched'],report['displayed'],report['next_offset']),(2,0,None))

    def test_query_of_one_singleton_does_not_evaluate_unrelated_waits(self):
        tracker=staged(self.root,definition('01.1',title='Chosen')+definition('01.2',title='Elsewhere'))
        original=tracker.deferral
        def relevant_only(ident):
            self.assertEqual(ident,'01.1')
            return original(ident)
        with mock.patch.object(tracker,'deferral',side_effect=relevant_only):
            self.assertEqual(tracker.inventory(search='Chosen')['displayed'],1)

    def test_live_archive_filters_and_sort_pages_match_eager_reference(self):
        initialize(self.root,optional_groups=['90'])
        for ident,title,priority,labels in [('01.02','Café',2,['Bug']),('01.2','cafe\u0301',2,['bug','ui']),
            ('01.10','Other',0,[]),('02.1','東京',5,['docs']),('90.1','Optional',3,['docs'])]:
            add_task(self.root,ident,title=title,priority=priority,labels=labels,description='Needle in archived description café.')
        done_task(self.root,'01.10',message='Implemented.')
        remove_tasks(self.root,['01.10','01.2'],allow_done=True)
        change_state(self.root,'defer',ident='02.1',reason='External review')
        tracker=Tracker(self.root)
        before=deepcopy((tracker.state,tracker.edges))
        for sort in ('catalogue','id','title','priority'):
            for filters in ({},{'states':['removed']},{'states':['pending','done']},{'groups':['90','01']},
                            {'search':'CAFE\u0301'},{'labels':['BUG']},{'min_priority':2,'max_priority':5},
                            {'search':'needle','states':['removed'],'labels':['bug']}):
                for offset,limit in ((0,None),(0,1),(1,2),(20,5)):
                    args=dict(sort=sort,offset=offset,limit=limit,**filters)
                    with self.subTest(args=args):
                        self.assertEqual(tracker.inventory(**args),reference_inventory(tracker,**args))
        self.assertEqual(before,(tracker.state,tracker.edges))

    def test_group_validation_is_independent_of_filters_and_pagination(self):
        tracker=staged(self.root,definition('01.1'))
        with self.assertRaises(TaskError) as error:
            tracker.inventory(groups=['99'],search='missing',offset=99)
        self.assertEqual(error.exception.code,'unknown_identity')
        self.assertEqual(tracker.inventory(groups=['01'],search='missing')['total'],1)

    def test_description_access_does_not_reparse_fences_or_metadata(self):
        body='Café criteria.\n\n```markdown\n<!-- task: {} -->\n## 09 — Example\n```'
        tracker=staged(self.root,definition('01.1',description=body))
        with mock.patch.object(catalogue,'structure_text',side_effect=AssertionError('description was reparsed')):
            for _ in range(5):
                self.assertEqual(tracker.tasks['01.1'].description,body)
                self.assertEqual(tracker.status('01.1')['description'],body)

    def test_description_offsets_preserve_crlf_whitespace_and_pretty_metadata(self):
        description='First café.\r\n\r\n```text\r\n<!-- task: {} -->\r\n```\r\nLast line.'
        text=definition('01.1',description=description.replace('\r\n','\n'),newline='\r\n')
        text=text.replace('"unit": null}', '"unit": null}\r\n   ')
        tracker=staged(self.root,text)
        self.assertEqual(tracker.tasks['01.1'].description,description)
        self.assertEqual(tracker.catalogue_text,'# Test catalogue\n\n'+text)

    def test_offset_rebuild_after_simultaneous_title_metadata_description_changes(self):
        initialize(self.root)
        add_task(self.root,'01.1',title='Short',description='Original')
        edit_task(self.root,'01.1',changes={'title':'Much longer title café','labels':['regression'],
                                           'description':'Replacement\n\n```text\n<!-- task: {} -->\n```'})
        task=Tracker(self.root).tasks['01.1']
        self.assertTrue(task.description.startswith('Replacement\n'))
        self.assertEqual(task.description,Tracker(self.root).inventory()['items'][0]['description'])
        edit_task(self.root,'01.1',changes={'description':''})
        self.assertEqual(Tracker(self.root).tasks['01.1'].description,'')

    def test_metadata_free_parser_retains_its_empty_description_contract(self):
        text=definition('01.1')
        start=text.index('<!-- task:');end=text.index('-->',start)+3
        task=catalogue.read_tasks(self.root/'incoming.md',metadata=False,text=text[:start]+text[end:])['01.1']
        self.assertEqual(task.description,'')

    def test_invalid_hidden_records_still_fail_snapshot_validation(self):
        text=definition('01.1')+definition('01.2',labels=['bad label'])
        with self.assertRaisesRegex(TaskError,'label must start'):
            staged(self.root,text).inventory(search='01.1',limit=1)

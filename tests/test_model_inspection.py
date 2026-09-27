"""13.05: detached raw reports, plugin-free filters and exact model deltas."""
from __future__ import annotations
from contextlib import redirect_stdout, redirect_stderr
from copy import deepcopy
import html
import io
import json
from pathlib import Path
import re
from unittest import mock

from queuetie.catalogue import serialize_metadata
from queuetie.cli import main
from queuetie.comparison import compare_catalogues
from queuetie.errors import TaskError
from queuetie.lifecycle import reopen_task, restore_task
from queuetie.model_presentation import (COMPACT_SPEC_LIMIT, display_definition,
    markdown_code, model_indicator, model_request_line, model_text)
from queuetie.operations import add_task, change_state, done_task, edit_task, initialize
from queuetie.removal import remove_tasks
from queuetie.sequence_ops import change_sequence
from queuetie.shell_completion import suggest
from queuetie.storage import atomic_write
from queuetie.tracker import Tracker
from queuetie.validation import check_project
from test_model_lifecycle import ModelLifecycleCase

PAIR = {'provider': 'example', 'spec': '  inspect-only café\u0301 🧠\r\n\t${MODEL}\n<!-- task: --> `**[x](y)` <script>&\x1b[31m\x85\u202e  '}


def mutate_pairs(value):
    """Deliberately poison every returned nested pair, including metadata copies."""
    if isinstance(value, dict):
        for key, child in value.items():
            if key == 'model_override' and child is not None:
                child['provider'] = 'mutated'
                child['spec'] = 'not the request'
            else:
                mutate_pairs(child)
    elif isinstance(value, list):
        for child in value:
            mutate_pairs(child)


class ModelInspectionCase(ModelLifecycleCase):
    def fixture(self):
        initialize(self.root, optional_groups=['90'])
        add_task(self.root, '01.01', title='Alpha', description='Ordinary prose.', labels=['core'],
                 aliases=['first'], priority=10, model_override=deepcopy(PAIR))
        add_task(self.root, '01.02', title='Beta', parent='01.01', requires=['01.01'], labels=['core'], priority=20)
        add_task(self.root, '01.10', title='Alpha', priority=10, model_override={'provider':'other','spec':'plain'})
        add_task(self.root, '02.01', title='Retired', model_override={'provider':'example','spec':'historical'})
        add_task(self.root, '02.02', title='Retired without override')
        add_task(self.root, '03.01', title='Complete', model_override={'provider':'example','spec':'done-request'})
        add_task(self.root, '90.01', title='Optional', model_override={'provider':'uninstalled','spec':'optional'})
        add_task(self.root, 'G01.1', title='Closing gate', model_override={'provider':'gate','spec':'verify'})
        change_sequence(self.root, 'add', 'delivery', title='Delivery', items=['01.01','01.02','G01.1'])
        done_task(self.root, '03.01', message='Actual evidence, not a model claim.')
        remove_tasks(self.root, ['02.01','02.02'])
        return Tracker(self.root)

    def invoke(self, *args, expected=0, json_mode=True):
        with redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()) as err:
            try:
                code = main(['--root',str(self.root),*args,*(['--json'] if json_mode else [])])
            except SystemExit as error:
                code = error.code
        self.assertEqual(code, expected, out.getvalue()+err.getvalue())
        # Comparison differences are successful data even with exit 1.
        success = expected in (0,1)
        self.assertEqual(err.getvalue() if success else out.getvalue(), '')
        text = out.getvalue() if success else err.getvalue()
        if not json_mode:
            return text
        envelope = json.loads(text)
        self.assertEqual(envelope['ok'], success)
        self.assertEqual(envelope['exit_code'], expected)
        return envelope['data'] if success else envelope['error']

    def incoming(self, tracker, pair, ident='01.01', *, raw=None):
        task = tracker.tasks[ident]
        metadata = deepcopy(task.metadata)
        metadata.pop('model_override', None)
        if pair is not None:
            metadata['model_override'] = deepcopy(pair)
        text = tracker.catalogue_text[:task.metadata_start] + (serialize_metadata(metadata) if raw is None else raw) + tracker.catalogue_text[task.metadata_end:]
        path = self.root/'incoming.md'
        path.write_bytes(text.encode('utf-8'))
        return path


class ModelReportTests(ModelInspectionCase):
    def test_all_individual_definition_builders_return_pair_or_null(self):
        tracker = self.fixture()
        report = tracker.inventory()
        for row in report['items']:
            task = tracker.tasks.get(row['task']) or tracker._archived_tasks[row['task']]
            self.assertEqual(row['model_override'], task.metadata.get('model_override'))
            self.assertEqual(row, {k:v for k,v in tracker.status(row['task']).items() if k != 'unit_model'})
            self.assertEqual(tracker.status(row['task'], history=True)['model_override'], row['model_override'])
            self.assertEqual(tracker.status(row['task'], dependencies=True)['model_override'], row['model_override'])
        self.assertEqual(tracker.status('first')['model_override'], PAIR)
        self.assertIsNone(tracker.status('01.02')['model_override'])
        self.assertNotIn('model_override', tracker.tasks['01.02'].metadata)
        for row in tracker.tree()['items']:
            self.assertEqual(row['model_override'], tracker.tasks[row['task']].model_override)
        self.assertEqual(tracker.next_task()['model_override'], PAIR)

    def test_context_members_and_sequence_gate_keep_their_own_pair(self):
        tracker = self.fixture()
        context = tracker.status('first', context=True)
        self.assertEqual(context['model_override'], PAIR)
        self.assertEqual(context['members'][0]['model_override'], PAIR)
        self.assertEqual(context['sequence_context']['gate']['model_override'], {'provider':'gate','spec':'verify'})
        self.assertIsNone(tracker.status('01.02', context=True)['model_override'])
        for sequence in tracker.sequence_status()['sequences']:
            for member in sequence['members']:
                self.assertEqual(member['model_override'], tracker.tasks[member['task']].model_override)
        self.assertNotIn('model_override', tracker.sequence_status('delivery'))
        self.assertEqual(tracker.status('02.01', context=True)['model_override'], {'provider':'example','spec':'historical'})

    def test_joint_context_keeps_completed_members_without_inheritance(self):
        initialize(self.root)
        add_task(self.root,'01.01',title='First',unit='together',model_override=deepcopy(PAIR))
        add_task(self.root,'01.02',title='Other',unit='together')
        done_task(self.root,'01.01',no_message=True)
        context=Tracker(self.root).status('01.02',context=True)
        self.assertIsNone(context['model_override'])
        self.assertEqual([m['model_override'] for m in context['members']], [PAIR,None])
        self.assertTrue(context['members'][0]['complete'])
        self.assertNotIn('model_aggregate',context)

    def test_all_returned_pairs_and_metadata_are_detached(self):
        tracker=self.fixture()
        builders=[tracker.inventory,tracker.tree,tracker.next_task,tracker.sequence_status,
                  lambda:tracker.status('first'),lambda:tracker.status('first',context=True),
                  lambda:tracker.status('02.01'),lambda:tracker.status('02.01',history=True),
                  lambda:tracker.status('first',dependencies=True),lambda:tracker.reopen_impact('03.01')]
        tasks=deepcopy({i:t.metadata for i,t in tracker.tasks.items()})
        state=deepcopy(tracker.state)
        for builder in builders:
            with self.subTest(builder=builder):
                before=builder(); changed=builder(); mutate_pairs(changed)
                self.assertEqual(builder(),before)
        row=tracker.status('first'); row['model_override']['spec']='different'
        self.assertEqual(row['metadata']['model_override'],PAIR)
        row['metadata']['model_override']['spec']='also different'
        self.assertEqual(tracker.tasks['01.01'].model_override,PAIR)
        self.assertEqual({i:t.metadata for i,t in tracker.tasks.items()},tasks)
        self.assertEqual(tracker.state,state)

    def test_history_uses_archived_request_not_current_request_or_execution_evidence(self):
        initialize(self.root)
        add_task(self.root,'01.01',title='History',model_override=deepcopy(PAIR))
        done_task(self.root,'01.01',message='Explicit user evidence.')
        remove_tasks(self.root,['01.01'],allow_done=True)
        restore_task(self.root,'01.01')
        edit_task(self.root,'01.01',changes={'model_override':{'provider':'new','spec':'today'}})
        history=Tracker(self.root).status('01.01',history=True)
        self.assertEqual(history['model_override'],{'provider':'new','spec':'today'})
        removed=[event for event in history['history'] if event['operation']=='remove']
        self.assertEqual(removed[0]['model_override'],PAIR)
        done=[event for event in history['history'] if event['operation']=='done']
        self.assertNotIn('model_override',done[0])
        self.assertEqual(done[0]['message'].strip(),'Explicit user evidence.')

    def test_dependency_and_impact_member_reports_are_detached(self):
        initialize(self.root)
        add_task(self.root,'01.01',title='Root')
        add_task(self.root,'01.02',title='Dependent',requires=['01.01'],model_override=deepcopy(PAIR))
        report=Tracker(self.root).status('01.01',dependencies=True)
        self.assertEqual(report['dependants'][0]['model_override'],PAIR)
        done_task(self.root,'01.01',no_message=True);done_task(self.root,'01.02',no_message=True)
        tracker=Tracker(self.root); impact=tracker.reopen_impact('01.01')
        self.assertIsNone(impact['model_override'])
        self.assertEqual(impact['affected'][0]['model_override'],PAIR)
        mutate_pairs(impact)
        self.assertEqual(tracker.reopen_impact('01.01')['affected'][0]['model_override'],PAIR)

    def test_reads_use_captured_snapshot_and_never_reparse_archives_for_inventory(self):
        tracker=self.fixture();before=tracker.inventory()
        edit_task(self.root,'01.01',changes={'model_override':{'provider':'new','spec':'later'}})
        with mock.patch('queuetie.tracker.read_tasks',side_effect=AssertionError('unexpected reparse')):
            self.assertEqual(tracker.inventory(),before)
            self.assertEqual(tracker.status('02.01')['model_override'],{'provider':'example','spec':'historical'})
        self.assertEqual(tracker.status('01.01')['model_override'],PAIR)

    def test_all_inspection_paths_preserve_files_and_need_no_provider(self):
        self.fixture();before=self.files()
        for args in [('status','--all'),('status','first'),('status','first','--context'),
                     ('status','02.01','--history'),('status','first','--dependencies'),
                     ('status','03.01','--impact'),('status','--sequence','delivery'),
                     ('status','--tree'),('next',),('plan',),('plan','--ready')]:
            self.invoke(*args)
        self.assertEqual(self.files(),before)

    def test_empty_selection_and_inventory_expose_absence_without_writes(self):
        initialize(self.root);(self.root/'.task-state.lock').unlink();before=self.files()
        self.assertIsNone(self.invoke('next')['model_override'])
        for options in [[],['--has-model'],['--no-model'],['--model-provider','uninstalled']]:
            row=self.invoke('status','--all',*options)
            self.assertEqual(row['items'],[])
            self.assertEqual((row['total'],row['matched'],row['displayed']),(0,0,0))
            self.assertIsNone(row['next_offset'])
        self.assertFalse((self.root/'.task-state.lock').exists());self.assertEqual(before,self.files())


class ModelFilterTests(ModelInspectionCase):
    def test_presence_filters_cover_pending_done_removed_optional_and_gates(self):
        tracker=self.fixture();all_=tracker.inventory()
        for present in (True,False):
            row=tracker.inventory(has_model=present)
            self.assertEqual(row['total'],all_['total']);self.assertEqual(row['totals'],all_['totals'])
            self.assertEqual(row['filters']['has_model'],present)
            self.assertEqual([r['task'] for r in row['items']],
                             [r['task'] for r in all_['items'] if (r['model_override'] is not None)==present])
        self.assertEqual([r['task'] for r in tracker.inventory(has_model=False)['items']],['01.02','02.02'])

    def test_exact_provider_or_and_composition_with_existing_filters(self):
        tracker=self.fixture()
        report=tracker.inventory(providers=['other','example','example'],labels=['core'],states=['pending'],
                                 groups=['01'],search='Alpha',min_priority=10,max_priority=10,has_model=True)
        self.assertEqual([r['task'] for r in report['items']],['01.01'])
        self.assertEqual(report['filters']['providers'],['example','other'])
        self.assertEqual(tracker.inventory(providers=['uninstalled'])['items'][0]['task'],'90.01')
        self.assertEqual(tracker.inventory(providers=['uninstalled-but-valid'])['matched'],0)
        self.assertEqual(tracker.inventory(providers=['exam'])['matched'],0)
        self.assertEqual(tracker.inventory(providers=['example'],states=['removed'])['items'][0]['task'],'02.01')
        self.assertEqual(tracker.inventory(providers=['example'],states=['done'])['items'][0]['task'],'03.01')

    def test_sort_page_counts_and_ties_apply_after_filtering(self):
        tracker=self.fixture()
        for sort in ('catalogue','id','priority','title'):
            full=tracker.inventory(has_model=True,sort=sort)
            ids=[];offset=0
            while True:
                page=tracker.inventory(has_model=True,sort=sort,limit=2,offset=offset)
                self.assertEqual(page['matched'],full['matched']);self.assertEqual(page['total'],full['total'])
                ids.extend(r['task'] for r in page['items'])
                if page['next_offset'] is None:break
                offset=page['next_offset']
            self.assertEqual(ids,[r['task'] for r in full['items']])
            tail=tracker.inventory(has_model=True,sort=sort,limit=2,offset=100)
            self.assertEqual(tail['displayed'],0);self.assertIsNone(tail['next_offset'])
        rows=tracker.inventory(providers=['other','example'],sort='priority')['items']
        self.assertEqual([r['task'] for r in rows[:2]],['01.01','01.10'])
        # Retain the independent eager row-first algorithm as an oracle for
        # combined provider/presence and historical filters, not just counts.
        from inspection_inventory_reference import reference_inventory
        for sort in ('catalogue','id','priority','title'):
            for filters in ({'has_model':True},{'has_model':False},{'providers':['example','other']},
                            {'providers':['example'],'states':['removed']},
                            {'providers':['example'],'states':['done']},
                            {'providers':['example','example'],'has_model':True,'labels':['core']},
                            {'providers':['missing']}):
                for offset,limit in ((0,None),(0,1),(1,2),(20,5)):
                    options=dict(sort=sort,offset=offset,limit=limit,**filters)
                    with self.subTest(options=options):
                        self.assertEqual(tracker.inventory(**options),reference_inventory(tracker,**options))

    def test_only_matching_page_builds_expensive_detached_rows(self):
        tracker=self.fixture()
        from queuetie.inventory import item_record
        with mock.patch('queuetie.inventory.item_record',wraps=item_record) as build:
            result=tracker.inventory(providers=['example'],sort='id',limit=1,offset=1)
        self.assertEqual(build.call_count,1)
        self.assertEqual(build.call_args.args[1],result['items'][0]['task'])
        with mock.patch('queuetie.inventory.item_record',side_effect=AssertionError('discarded row built')):
            self.assertEqual(tracker.inventory(providers=['missing'])['items'],[])

    def test_bad_provider_and_presence_values_are_errors_without_writes(self):
        tracker=self.fixture();before=self.files()
        bad=[{'providers':v} for v in ['example',None,{},[None],[True],[''],['Example'],['a.b'],['../x'],['a\n'],['x'*65]]]
        bad += [{'has_model':v} for v in [0,1,'yes',[],{}]]
        bad += [{'providers':['example'],'has_model':False}]
        for options in bad:
            with self.subTest(options=options),self.assertRaises(TaskError) as raised:
                tracker.inventory(**options)
            self.assertEqual(raised.exception.code,'invalid_arguments')
        self.assertEqual(before,self.files())

    def test_cli_filters_and_invalid_combinations_use_existing_envelope(self):
        tracker=self.fixture();before=self.files()
        self.assertEqual(self.invoke('status','--has-model','--model-provider','example'),
                         tracker.inventory(has_model=True,providers=['example']))
        self.assertEqual(self.invoke('status','--model-provider','example','--model-provider','other','--model-provider','example')['filters']['providers'],['example','other'])
        cases=[['--has-model','--no-model'],['--no-model','--model-provider','example'],['--model-provider','Bad']]
        for flag in ['--has-model','--no-model','--model-provider=example']:
            cases.extend([[flag,'first'],[flag,'--tree'],[flag,'--context'],[flag,'--history'],[flag,'--dependencies'],
                          [flag,'--impact'],[flag,'--sequence','delivery']])
        for flags in cases:
            with self.subTest(flags=flags):
                self.assertEqual(self.invoke('status',*flags,expected=2)['code'],'invalid_arguments')
        self.assertEqual(before,self.files())

    def test_search_stays_prose_only_and_filters_do_not_change_planning(self):
        tracker=self.fixture();before=deepcopy(tracker.plan());next_=tracker.next_task()
        self.assertEqual(tracker.inventory(search='inspect-only')['matched'],0)
        for opts in [{'providers':['example']},{'has_model':False},{'has_model':True}]:tracker.inventory(**opts)
        self.assertEqual(tracker.plan(),before);self.assertEqual(tracker.next_task(),next_)

    def test_completion_flags_remain_static_and_do_not_suggest_task_operands(self):
        with mock.patch('queuetie.shell_completion.Tracker',side_effect=AssertionError('completion read')):
            self.assertIn('--has-model',suggest(['status','--']))
            self.assertIn('--no-model',suggest(['status','--']))
            self.assertEqual(suggest(['status','--model-pro']),['--model-provider'])
            self.assertEqual(suggest(['status','--model-provider','example','']),[])
            self.assertEqual(suggest(['status','--no-model','']),[])
            sequence=suggest(['status','--sequence','delivery','--'])
            self.assertNotIn('--has-model',sequence);self.assertNotIn('--no-model',sequence)


class ModelComparisonPreviewTests(ModelInspectionCase):
    def test_add_replace_clear_and_exact_string_differences_are_metadata_only(self):
        tracker=self.fixture()
        pairs=[None,{'provider':'different','spec':PAIR['spec']},
               {'provider':'example','spec':PAIR['spec']+' '},
               {'provider':'example','spec':PAIR['spec'].replace('\r\n','\n')},
               {'provider':'example','spec':PAIR['spec'].replace('é\u0301','e\u0301\u0301')}]
        for pair in pairs:
            path=self.incoming(tracker,pair);before=self.files();row=compare_catalogues(tracker,path)
            self.assertEqual(row['metadata_changes'],[{'task':'01.01','fields':{'model_override':{'local':PAIR,'incoming':pair}}}])
            self.assertEqual(row['definition_changes'],[]);self.assertFalse(row['state_changes'])
            self.assertEqual(self.invoke('compare',str(path),expected=1),row)
            self.assertEqual(before,self.files())
        pair={'provider':'new','spec':'added'};path=self.incoming(tracker,pair,'01.02')
        self.assertEqual(compare_catalogues(tracker,path)['metadata_changes'][0]['fields']['model_override'],{'local':None,'incoming':pair})

    def test_key_order_equivalent_json_escaping_and_source_crlf_are_not_changes(self):
        tracker=self.fixture();task=tracker.tasks['01.01'];meta=deepcopy(task.metadata)
        meta['model_override']={'spec':PAIR['spec'],'provider':'example'}
        raw=json.dumps(meta,ensure_ascii=False).replace('<','\\u003c').replace('>','\\u003e')
        path=self.incoming(tracker,PAIR,raw=raw)
        path.write_bytes(path.read_bytes().replace(b'\n',b'\r\n'))
        self.assertFalse(any(compare_catalogues(tracker,path).values()))
        self.invoke('compare',str(path))

    def test_comparison_deltas_are_detached_from_local_snapshot(self):
        tracker=self.fixture();path=self.incoming(tracker,None);before=compare_catalogues(tracker,path)
        row=compare_catalogues(tracker,path)
        row['metadata_changes'][0]['fields']['model_override']['local']['spec']='mutated'
        self.assertEqual(tracker.tasks['01.01'].model_override,PAIR)
        self.assertEqual(compare_catalogues(tracker,path),before)

    def test_invalid_incoming_override_is_an_error_not_a_difference(self):
        tracker=self.fixture();meta=deepcopy(tracker.tasks['01.01'].metadata);meta['model_override']=None
        path=self.incoming(tracker,None,raw=json.dumps(meta));before=self.files()
        self.assertEqual(self.invoke('compare',str(path),expected=2)['code'],'invalid_data')
        self.assertEqual(before,self.files())

    def test_preview_add_replace_clear_batch_and_noop_deltas(self):
        self.fixture();before=self.files()
        row=self.invoke('edit','first','--model-provider','next-provider','--model-spec','next','--dry-run')
        self.assertEqual(row['fields']['01.01'],{'model_override':{'before':PAIR,'after':{'provider':'next-provider','spec':'next'}}})
        self.assertEqual(row['dependencies'],{'added':[],'removed':[]});self.assertEqual(row['eligibility_changes'],[])
        clear=self.invoke('edit','first','--clear-model','--dry-run')
        self.assertEqual(clear['fields']['01.01']['model_override'],{'before':PAIR,'after':None})
        batch=self.invoke('edit','first','--also','01.02','--model-provider','batch','--model-spec','same','--dry-run')
        self.assertEqual(batch['fields']['01.02']['model_override']['before'],None)
        self.assertEqual(batch['fields']['01.01']['model_override']['before'],PAIR)
        batch['fields']['01.01']['model_override']['before']['spec']='mutated'
        new=self.invoke('add','04.01','--title','Candidate','--model-provider','new','--model-spec','one','--dry-run')
        self.assertEqual(new['fields']['04.01']['model_override'],{'before':None,'after':{'provider':'new','spec':'one'}})
        none=self.invoke('edit','01.02','--clear-model','--dry-run')
        self.assertEqual(none['fields'],{})
        same=self.invoke('edit','first','--model-provider',PAIR['provider'],'--model-spec',PAIR['spec'],'--dry-run')
        self.assertEqual(same['fields'],{});self.assertFalse(any(f['changed'] for f in same['files']))
        self.assertEqual(before,self.files())

    def test_human_preview_names_field_and_exact_escaped_before_after(self):
        self.fixture()
        text=self.invoke('edit','first','--clear-model','--dry-run',json_mode=False)
        self.assertIn('01.01 model_override: '+model_text(PAIR)+' -> none (executor chooses)',text)
        self.assertNotIn('\x1b',text);self.assertNotIn('\u202e',text)


class ModelPresentationTests(ModelInspectionCase):
    def test_safe_full_display_is_reversible_and_compact_truncation_is_explicit(self):
        text=model_text(PAIR);provider,encoded=text.split(' ',1)
        self.assertEqual(provider,PAIR['provider']);self.assertEqual(json.loads(encoded),PAIR['spec'])
        self.assertTrue(text.isascii());self.assertFalse(any(ord(c)<32 or ord(c)==127 for c in text))
        compact=model_text(PAIR,compact=True)
        self.assertIn('(truncated)',compact)
        prefix=compact[len(provider)+1:].split(' ... (truncated)')[0]
        self.assertLessEqual(len(prefix),COMPACT_SPEC_LIMIT)
        self.assertTrue(PAIR['spec'].startswith(json.loads(prefix)))
        self.assertEqual(model_indicator(None),'')
        self.assertEqual(model_text(None),'none (executor chooses)')
        self.assertEqual(model_text({'provider':'x','spec':'short'},compact=True),'x "short"')

    def test_markdown_entities_preserve_all_syntax_without_injection(self):
        code=markdown_code(model_text(PAIR))
        inner=code.removeprefix('<code>').removesuffix('</code>')
        self.assertEqual(html.unescape(inner),model_text(PAIR))
        for unsafe in ('<script>','<!--','`','**','[x]','\\','\x1b','\u202e'):
            self.assertNotIn(unsafe,inner)
        self.assertIn('Requested settings, not execution evidence.',model_request_line(PAIR))

    def test_human_inventory_tree_sequence_detail_context_and_history_are_safe(self):
        self.fixture()
        for args in [('status','--all'),('status','--tree'),('status','--sequence','delivery'),
                     ('status','first'),('status','first','--context'),('status','first','--history'),
                     ('status','first','--dependencies'),('next',)]:
            with self.subTest(args=args):
                text=self.invoke(*args,json_mode=False)
                self.assertIn('example',text)
                for unsafe in ('\x1b','\x85','\u202e'):self.assertNotIn(unsafe,text)
        self.assertIn(model_text(PAIR),self.invoke('status','first',json_mode=False))
        self.assertEqual(self.invoke('next','--id',json_mode=False),'01.01\n')
        self.assertEqual(self.invoke('plan','--id',json_mode=False),'01.01\n')

    def test_handwritten_literal_bidi_and_c1_are_escaped_only_in_human_dump(self):
        self.fixture();tracker=Tracker(self.root);task=tracker.tasks['01.01']
        raw=json.dumps(task.metadata,ensure_ascii=False).replace('<','\\u003c').replace('>','\\u003e')
        original=tracker.catalogue_text[:task.metadata_start]+raw+tracker.catalogue_text[task.metadata_end:]
        atomic_write(tracker.config.tasks,original)
        tracker=Tracker(self.root);definition=tracker.tasks['01.01'].body
        self.assertIn('\u202e',definition)
        self.assertEqual(tracker.status('first',context=True)['members'][0]['definition'],definition)
        human=self.invoke('status','first','--context',json_mode=False)
        self.assertNotIn('\u202e',human);self.assertNotIn('\x85',human)
        self.assertIn('\\u202e',human)
        self.assertEqual(tracker.config.tasks.read_bytes(),original.encode())
        remove_tasks(self.root,['01.10'])
        self.assertIsInstance(display_definition(Tracker(self.root).status('01.10')['definition']),str)

    def test_human_comparison_and_preview_escape_handwritten_model_controls(self):
        tracker=self.fixture();task=tracker.tasks['01.01']
        raw=json.dumps(task.metadata,ensure_ascii=False).replace('<','\\u003c').replace('>','\\u003e')
        original=tracker.catalogue_text[:task.metadata_start]+raw+tracker.catalogue_text[task.metadata_end:]
        atomic_write(tracker.config.tasks,original)
        tracker=Tracker(self.root);incoming=self.incoming(tracker,None);before=self.files()
        for args,code in [(('compare',str(incoming)),1),(('edit','first','--clear-model','--dry-run'),0)]:
            with self.subTest(args=args):
                human=self.invoke(*args,expected=code,json_mode=False)
                for unsafe in ('\x1b','\x7f','\x85','\u202e'):self.assertNotIn(unsafe,human)
                self.assertIn('\\u202e',human)
        raw_preview=self.invoke('edit','first','--clear-model','--dry-run')
        self.assertIn('\u202e',raw_preview['catalogue_diff'])
        self.assertEqual(raw_preview['fields']['01.01']['model_override']['before'],PAIR)
        self.assertEqual(before,self.files())
        from queuetie.model_presentation import display_diff
        ordinary='--- source café\r\n+++ proposed\n\t+ordinary prose\n'
        self.assertEqual(display_diff(ordinary),ordinary)
        dangerous='\x00\x1b\x7f\x85\u2028\u2029\u202e\u2066'
        self.assertTrue(display_diff(dangerous).isascii())
        for char in dangerous:self.assertNotIn(char,display_diff(dangerous))

    def test_display_definition_does_not_reinterpret_fenced_metadata_examples(self):
        text='```html\n<!-- task: {"model_override": null} -->\n```\n'
        self.assertEqual(display_definition(text),text)


class ModelProjectionTests(ModelInspectionCase):
    def configure(self):
        self.fixture()
        with (self.root/'queuetie.toml').open('a') as f:
            f.write('\n[views]\npending="views/Pending Tasks.md"\ncompleted="views/Completed.md"\ndeferred="views/Deferred.md"\n')
        change_state(self.root,'sync')
        return Tracker(self.root)

    def test_queue_has_compact_indicators_and_full_pending_requests(self):
        tracker=self.configure();text=tracker.markdown()
        self.assertIn('## Explicit model requests',text)
        for ident in ('01.01','01.10','90.01','G01.1'):
            self.assertIn(model_request_line(tracker.tasks[ident].model_override),text)
        self.assertIn('(truncated)',html.unescape(text))
        self.assertNotIn('historical',text);self.assertNotIn('done-request',text)
        self.assertNotIn('model_resolution',text);self.assertNotIn('description_schema',text)
        self.assertEqual((self.root/'TODO.md').read_bytes(),text.encode())

    def test_full_pending_completed_deferred_views_keep_requests_not_execution_claims(self):
        tracker=self.configure()
        pending=(self.root/'views/Pending Tasks.md').read_text()
        completed=(self.root/'views/Completed.md').read_text()
        deferred=(self.root/'views/Deferred.md').read_text()
        self.assertIn(model_request_line(PAIR),pending)
        self.assertIn(model_request_line({'provider':'example','spec':'done-request'}),completed)
        self.assertIn(model_request_line({'provider':'uninstalled','spec':'optional'}),deferred)
        for text in (pending,completed,deferred):
            self.assertNotIn('model_resolution',text)
            self.assertNotIn('<script>',text);self.assertNotIn('\x1b',text);self.assertNotIn('\u202e',text)
        check_project(tracker,generated=True,strict_evidence=True)

    def test_off_view_closing_gate_keeps_model_request_in_acceptance_contract(self):
        tracker=self.configure()
        change_state(self.root,'defer',ident='G01.1',reason='Gate deferred')
        pending=(self.root/'views/Pending Tasks.md').read_text()
        self.assertIn('### Acceptance contract',pending)
        self.assertIn(model_request_line({'provider':'gate','spec':'verify'}),pending)
        self.assertIn(model_request_line({'provider':'gate','spec':'verify'}),(self.root/'views/Deferred.md').read_text())

    def test_model_only_edit_stales_views_and_sync_regenerates_them(self):
        tracker=self.configure();task=tracker.tasks['01.01'];metadata=deepcopy(task.metadata)
        metadata['model_override']={'provider':'changed','spec':' full\r\nrequest '}
        atomic_write(tracker.config.tasks,tracker.catalogue_text[:task.metadata_start]+serialize_metadata(metadata)+tracker.catalogue_text[task.metadata_end:])
        before=self.files()
        with self.assertRaises(TaskError):check_project(Tracker(self.root),generated=True)
        self.assertEqual(before,self.files())
        change_state(self.root,'sync');check_project(Tracker(self.root),generated=True,strict_evidence=True)
        self.assertIn(model_request_line(metadata['model_override']),(self.root/'views/Pending Tasks.md').read_text())
        self.assertIn(model_request_line(metadata['model_override']),(self.root/'TODO.md').read_text())

    def test_edit_preview_predicts_all_derived_file_changes_without_publishing(self):
        self.configure();before=self.files()
        row=self.invoke('edit','first','--clear-model','--dry-run')
        files={f['path']:f['changed'] for f in row['files']}
        self.assertTrue(files['TASKS.md']);self.assertTrue(files['TODO.md'])
        self.assertTrue(files['views/Pending Tasks.md'])
        self.assertFalse(files['views/Completed.md']);self.assertFalse(files['views/Deferred.md'])
        self.assertEqual(before,self.files())
        edit_task(self.root,'first',changes={'model_override':None})
        self.assertNotIn(model_request_line(PAIR),(self.root/'views/Pending Tasks.md').read_text())
        check_project(Tracker(self.root),generated=True,strict_evidence=True)

    def test_move_between_views_and_restore_preserve_full_request(self):
        self.configure();done_task(self.root,'01.01',message='Evidence from a separate executor.')
        self.assertIn(model_request_line(PAIR),(self.root/'views/Completed.md').read_text())
        self.assertNotIn(model_request_line(PAIR),(self.root/'views/Pending Tasks.md').read_text())
        reopen_task(self.root,'01.01',reason='Review again')
        self.assertIn(model_request_line(PAIR),(self.root/'views/Pending Tasks.md').read_text())
        # A separate independent item can be archived/restored without graph changes.
        pair={'provider':'other','spec':'plain'}
        remove_tasks(self.root,['01.10'])
        self.assertNotIn(model_request_line(pair),(self.root/'views/Pending Tasks.md').read_text())
        restore_task(self.root,'01.10')
        self.assertIn(model_request_line(pair),(self.root/'views/Pending Tasks.md').read_text())
        check_project(Tracker(self.root),generated=True,strict_evidence=True)

    def test_maximum_size_model_roundtrips_in_full_view_without_truncation(self):
        initialize(self.root);spec='<'*16384
        with (self.root/'queuetie.toml').open('a') as f:f.write('\n[views]\npending="READING.md"\n')
        add_task(self.root,'01.01',title='Large request',model_override={'provider':'x','spec':spec})
        text=(self.root/'READING.md').read_text();codes=re.findall(r'<code>(.*?)</code>',text)
        self.assertEqual(json.loads(html.unescape(codes[0]).split(' ',1)[1]),spec)
        self.assertNotIn('(truncated)',text)
        check_project(Tracker(self.root),generated=True)

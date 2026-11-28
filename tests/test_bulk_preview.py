"""28.03 combined proposals use actual graph/delivery facts, never oracle facts."""
from copy import deepcopy
from dataclasses import FrozenInstanceError
import json
import os
from pathlib import Path
import re
import tempfile
import unittest
from unittest import mock

from queuetie.api import ApiError, BulkPreview, Project

FIXTURES = Path(__file__).parent / 'fixtures/python_api'
CASES = {row['id']:row for row in json.loads((FIXTURES/'cases.json').read_text())['cases']}


def request(*operations, key='bulk:test', **options):
    return dict(schema_version=1, request_id=key, operations=list(operations), **options)


def edit(target, **changes): return dict(kind='edit', target=target, changes=changes)


def delivery(body, **extras):
    return dict(kind='delivery', request=dict(targets=[], source={}, destination=None, position=None,
        reason='Explicit reviewed correction', delivery=body, **extras))


def files(root):
    return {str(p.relative_to(root)):(p.read_bytes(),p.stat().st_mtime_ns,p.stat().st_mode)
            for p in root.rglob('*') if p.is_file()}


class BulkPreviewTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='qt bulk preview ')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()/'tasks'
        self.project = Project(self.root)
        self.project.command('initialize')
        for ident in ('01.01','01.02','02.01','G42.1','G43.1','G44.1'):
            self.project.command('add_task', dict(ident=ident, title='Task '+ident))
        self.project.command('edit_task', dict(ident='01.01',changes=dict(aliases=['compiler'])))
        for name, ident, gate in (('red','01.01','G42.1'),('blue','02.01','G43.1')):
            self.project.command('change_milestone',dict(operation='add', ident=name, title=name,
                items=[ident],gate=gate,convert_gate=True))
        self.project.command('change_sequence',dict(operation='add',ident='build',title='Build',items=['G42.1']))
        self.project.command('change_sequence',dict(operation='add',ident='ungated',title='Unordered',items=[]))

    def test_frozen_mixed_contract_case_is_a_real_detached_read_only_proposal(self):
        raw = deepcopy(CASES['mixed_forward_create_edit_sequence_delivery']['request'])
        old = deepcopy(raw)
        snapshot, before = self.project.capture(), files(self.root)
        result = self.project.preview(raw, snapshot=snapshot)
        self.assertIsInstance(result, BulkPreview)
        self.assertTrue(result.can_apply)
        self.assertEqual(result.created_ids, CASES['mixed_forward_create_edit_sequence_delivery']['expected']['created_ids'])
        self.assertEqual(result.data['fields']['01.03']['requires']['after'], ['task:01.04:completion'])
        self.assertEqual(result.data['sequences']['build']['after']['items'], ['01.04','01.03','G42.1'])
        self.assertEqual(result.required_actions['acknowledge_gates'], ['G42.1'])
        self.assertEqual(raw, old)
        result.data.clear()
        result.created_ids.clear()
        result.effects.clear()
        self.assertEqual(result.to_dict()['created_ids']['parser'], '01.03')
        with self.assertRaises(FrozenInstanceError): result.revision = 'changed'
        self.assertEqual(files(self.root), before)
        self.assertEqual(snapshot.status('01.01').data['priority'],100)
        self.assertEqual(self.project.preview(raw, snapshot=snapshot).revision,result.revision)

    def test_actual_request_reference_and_field_conflict_contract_cases(self):
        names = ['different_per_item_fields','disjoint_fields_same_target','alias_duplicate_field',
            'create_explicit_id_and_local_parent','duplicate_local_ref','unresolved_local_ref','new_alias_not_preexisting',
            'unguarded_container_is_unknown','ungated_implementation_allowed','ungated_acceptance_refused',
            'wrong_task_boundary','completion_in_bulk','retirement_in_bulk','disposition_field_is_not_consent',
            'unknown_request_field','two_delivery_proposals','edit_and_delivery_same_gate_field',
            'ordinary_sequence_overlaps_transfer','sequence_add_and_remove','boolean_priority_refused','delivery_companion_without_change']
        before, snapshot = files(self.root), self.project.capture()
        for name in names:
            with self.subTest(case=name):
                row = CASES[name]
                if 'error' in row['expected']:
                    with self.assertRaises(ApiError) as caught: self.project.preview(row['request'],snapshot=snapshot)
                    self.assertEqual(caught.exception.code,row['expected']['code'])
                    self.assertEqual(caught.exception.reason,row['expected']['error'])
                else:
                    result = self.project.preview(row['request'],snapshot=snapshot)
                    self.assertTrue(result.can_apply)
                    if 'created_ids' in row['expected']: self.assertEqual(result.created_ids,row['expected']['created_ids'])
        self.assertEqual(files(self.root),before)

    def test_real_final_graph_edge_reversal_and_atomic_rejection(self):
        self.project.command('edit_task',dict(ident='01.02',changes=dict(requires=['01.01'])))
        with self.assertRaises(ApiError): self.project.command('edit_task',dict(ident='01.01',changes=dict(requires=['01.02'])))
        before = files(self.root)
        result = self.project.preview(CASES['atomic_edge_reversal']['request'])
        self.assertTrue(result.can_apply)
        self.assertIn(dict(task='01.01', prerequisite='01.02',kind='requires'),result.data['dependencies']['added'])
        with self.assertRaises(ApiError) as caught: self.project.preview(CASES['combined_cycle_refused']['request'])
        self.assertEqual(caught.exception.reason,'dependency_cycle')
        self.assertTrue(caught.exception.details['cycle'])
        self.assertEqual(files(self.root),before)

    def test_alias_rebinding_uses_capture_and_revision_binds_allocation(self):
        snapshot = self.project.capture()
        raw = request(edit('compiler',aliases=[]),edit('01.02',aliases=['compiler']),
            dict(kind='create',ref='a',title='A',requires=['compiler'],description='$a stays prose'))
        result = self.project.preview(raw,snapshot=snapshot)
        self.assertEqual(result.data['fields']['01.03']['requires']['after'],['01.01'])
        self.assertEqual(result.data['fields']['01.03']['description']['after'],'$a stays prose')
        self.project.command('add_task',dict(title='Independent creation'))
        with mock.patch.object(Path,'read_bytes',side_effect=AssertionError('captured preview reread disk')):
            old = self.project.preview(raw,snapshot=snapshot)
        fresh = self.project.preview(raw)
        self.assertEqual(old.revision,result.revision)
        self.assertNotEqual(fresh.revision,old.revision)
        self.assertEqual(fresh.created_ids,dict(a='01.04'))

    def test_explicit_ids_reserved_before_auto_and_forward_parents(self):
        raw = request(dict(kind='create',ref='first',title='First',parent='$later'),
            dict(kind='create',ref='later',id='01.09',title='Parent'))
        result = self.project.preview(raw)
        self.assertEqual(result.created_ids,dict(first='01.10',later='01.09'))
        self.assertEqual(result.data['fields']['01.10']['parent']['after'],'01.09')

    def test_pending_ownership_swap_reuses_native_obligation_destinations(self):
        body = dict(milestones={'red':dict(items=['02.01']), 'blue':dict(items=['01.01'])},
            obligations=[dict(gate='G42.1',prerequisite='01.01',destination=dict(milestone='blue')),
                         dict(gate='G43.1',prerequisite='02.01',destination=dict(milestone='red'))])
        raw = request(edit('01.02',title='Different per-item value'),delivery(body))
        before = files(self.root)
        result = self.project.preview(raw)
        self.assertFalse(result.can_apply)
        self.assertEqual(result.required_actions['acknowledge_gates'],['G42.1','G43.1'])
        raw['operations'][1]['request']['actions'] = result.required_actions
        self.assertTrue(self.project.preview(raw).can_apply)
        raw['operations'][1]['request']['delivery']['obligations'].pop()
        missing = self.project.preview(raw)
        self.assertFalse(missing.can_apply)
        self.assertEqual(missing.data['delivery']['missing_obligations'],[dict(gate='G43.1',prerequisite='02.01')])
        self.assertEqual(files(self.root),before)

    def test_whole_units_required_ownership_and_new_gate_conversion(self):
        self.project.command('change_milestone',dict(operation='edit',ident='red',ownership='required',
            items=['01.01','01.02']))
        raw = request(dict(kind='create',ref='new-gate',id='G45.1',title='Explicit scope'),
            dict(kind='create',ref='a',title='A',unit='joint'),
            dict(kind='create',ref='b',title='B',unit='joint'),
            delivery(dict(milestones={'new-scope':dict(title='Future',items=['$a','$b'],gate='$new-gate')},
                          convert_gates=['$new-gate'])))
        result = self.project.preview(raw)
        self.assertEqual(result.data['delivery']['ownership']['01.03']['after'],['new-scope'])
        raw['operations'][3]['request']['actions'] = result.required_actions
        self.assertTrue(self.project.preview(raw).can_apply)
        raw['operations'][3]['request']['delivery']['milestones']['new-scope']['items'].pop()
        with self.assertRaises(ApiError): self.project.preview(raw)

    def test_native_withdrawal_selection_holds_and_release_effects(self):
        self.project.command('defer',dict(ident='01.01',reason='Retained hold',indefinite=True))
        result = self.project.preview(CASES['explicit_native_withdrawal']['request'])
        self.assertTrue(result.can_apply)
        self.assertEqual(result.required_actions['cancel_deferrals'],['01.01'])
        self.assertEqual(result.data['planning_changes']['01.01']['after'],'unplanned')
        self.project.command('undefer',dict(ident='01.01'))
        self.project.command('select',dict(ident='01.01'))
        self.project.command('change_release',dict(operation='add',ident='v1',title='Release',gate='G44.1',
            convert_gate=True,commitments=[dict(milestone='red')],requires=['milestone:red:acceptance']))
        raw = request(edit('01.01',requires=['02.01']),delivery(dict(gates={'G43.1':dict(after=[])})))
        result = self.project.preview(raw)
        self.assertEqual(result.required_actions['clear_selection'],['01.01'])
        self.assertEqual(result.effects['current_selection']['after'],None)
        self.assertIn('G44.1',result.effects['gate_effects'])

    def test_bounds_strict_data_and_no_project_work_for_invalid_envelopes(self):
        from queuetie.bulk_requests import admit, canonical, MAX_BYTES
        base = request(dict(kind='create',ref='a',title='A',description=''))
        size = len(canonical(base).encode('utf-8'))
        base['operations'][0]['description'] = '雪' * ((MAX_BYTES - size)//3) + 'x' * ((MAX_BYTES-size)%3)
        self.assertEqual(len(canonical(base).encode('utf-8')),MAX_BYTES)
        self.assertEqual(admit(base),base)
        oversized = deepcopy(base)
        oversized['operations'][0]['description'] += 'x'
        deep = {}
        cursor = deep
        for _ in range(33):
            cursor['nested'] = {}
            cursor = cursor['nested']
        cycle = {}
        cycle['self'] = cycle
        class Custom(dict):
            def items(self): raise AssertionError('custom hook executed')
        invalid = [oversized, deep, cycle, Custom(), request(edit('01.01',priority=True)),
                   request(edit('01.01',priority=float('nan'))), request(edit('01.01',title='\ud800')),
                   request(*[dict(kind='create',ref='a',title='A')]*1001),
                   request(edit('01.01',priority=2),model_validation='skip')]
        with mock.patch.object(Project,'capture',side_effect=AssertionError('invalid envelope captured project')):
            for raw in invalid:
                with self.subTest(shape=type(raw).__name__):
                    with self.assertRaises(ApiError): self.project.preview(raw)
        # Nested milestone/gate mutations and companion targets share the budget.
        raw = request(delivery(dict(gates={f'G{i:02}.1':dict(after=[]) for i in range(1000)})))
        with self.assertRaises(ApiError) as caught: self.project.preview(raw)
        self.assertEqual(caught.exception.details['limit'],'mutations')

    def test_thousand_creates_and_ten_thousand_references_have_constant_capture_and_parse_counts(self):
        import queuetie.snapshots as snapshots
        import queuetie.tracker as tracker
        import queuetie.bulk as bulk
        import queuetie.allocation as allocation
        refs = ['01.01','01.02','02.01','G42.1','G43.1']
        raw = request(*[dict(kind='create',ref=f'new-{i}',title=f'New {i}',requires=refs,after=refs) for i in range(1000)])
        before = files(self.root)
        with mock.patch.object(snapshots,'capture_project',wraps=snapshots.capture_project) as capture, \
             mock.patch.object(tracker,'read_tasks',wraps=tracker.read_tasks) as parse_tasks, \
             mock.patch.object(bulk,'_render',wraps=bulk._render) as render, \
             mock.patch.object(allocation,'reserved_ids',wraps=allocation.reserved_ids) as reservations:
            result = self.project.preview(raw)
        self.assertTrue(result.can_apply)
        self.assertEqual(len(result.created_ids),1000)
        self.assertEqual((capture.call_count,parse_tasks.call_count,render.call_count,reservations.call_count),(1,2,1,1))
        raw['operations'][-1]['requires'] = [*refs,'G44.1']
        with mock.patch('queuetie.sequence_transfer_impact.analyze_graph',side_effect=AssertionError('bounds failed late')):
            with self.assertRaises(ApiError) as caught: self.project.preview(raw)
        self.assertEqual(caught.exception.reason,'limit_exceeded')
        self.assertEqual(caught.exception.details['limit'],'references')
        self.assertEqual(files(self.root),before)

    def test_model_policy_is_explicit_provider_free_skip_and_graph_precedes_providers(self):
        from queuetie.model_validation import ModelAuthoringValidation
        pair = dict(provider='future',spec='raw $not-a-reference 雪')
        raw = request(edit('01.01',model_override=pair),model_validation='skip')
        result = self.project.preview(raw)
        self.assertEqual(result.data['model_validation']['results'][0]['model_resolution']['status'],'unchecked')
        raw['operations'].append(edit('01.01',requires=['01.01']))
        with mock.patch.object(ModelAuthoringValidation,'__call__',side_effect=AssertionError('provider before graph')):
            with self.assertRaises(ApiError): self.project.preview(raw)
        clear = self.project.preview(request(edit('01.01',model_override=None)))
        self.assertNotIn('model_validation',clear.data)

    def test_root_policy_and_snapshot_read_only_boundaries(self):
        snapshot = self.project.capture()
        raw = request(edit('01.01',priority=3))
        for project, reason in ((Project(self.root.parent/'different'),'root_mismatch'),
                                (Project(self.root,include_optional=True),'policy_mismatch')):
            with self.assertRaises(ApiError) as caught: project.preview(raw,snapshot=snapshot)
            self.assertEqual(caught.exception.reason,reason)
        # Deleted optional lock stays absent: preview does not initialize/repair it.
        lock = self.root/'.task-state.lock'
        self.assertTrue(lock.is_file())
        lock.unlink()
        before = files(self.root)
        self.assertTrue(self.project.preview(raw).can_apply)
        self.assertEqual(files(self.root),before)

    def test_delivery_only_review_matches_native_engine_and_disjoint_edits_compose(self):
        from queuetie.sequence_transfers import propose_transfer
        raw = request(delivery(dict(gates={'G42.1':dict(requires=['task:02.01:completion'])})))
        snapshot = self.project.capture()
        native = propose_transfer(snapshot._tracker,raw['operations'][0]['request'])
        result = self.project.preview(raw,snapshot=snapshot)
        for field in ('required_actions','missing_actions','unexpected_actions','can_apply','delivery','dependency_changes'):
            actual = result.effects[field] if field == 'dependency_changes' else result.data[field]
            self.assertEqual(actual,native[field],field)
        raw['operations'].insert(0,edit('01.02',labels=['separate']))
        raw['operations'][1]['request']['actions'] = result.required_actions
        self.assertTrue(self.project.preview(raw,snapshot=snapshot).can_apply)

    def test_provider_free_preview_and_explicit_real_missing_provider_policy(self):
        real_import = __import__
        def guard(name, globals=None, locals=None, fromlist=(), level=0):
            package = (globals or {}).get('__package__','')
            resolved = package.rsplit('.',level-1)[0] + '.' + name if level else name
            if resolved.startswith(('queuetie.provider_discovery','queuetie.provider_resolution','queuetie.provider_worker')):
                raise AssertionError('ordinary bulk preview loaded providers')
            return real_import(name,globals,locals,fromlist,level)
        with mock.patch('builtins.__import__',side_effect=guard):
            with self.assertRaises(AssertionError): __import__('provider_resolution',{'__package__':'queuetie'},None,(),1)
            self.project.preview(request(edit('01.01',priority=8)))
            skipped = request(edit('01.01',model_override=dict(provider='missing',spec='raw')),model_validation='skip')
            first = self.project.preview(skipped)
            self.assertEqual(first.revision,self.project.preview(skipped).revision)
        home = self.root.parent/'home'
        home.mkdir(mode=0o700)
        config = self.root/'queuetie.toml'
        config.write_text(config.read_text() + '\n[providers.discovery]\ninclude_user = false\ninclude_entry_points = false\n')
        self.project.command('sync')
        before = files(self.root)
        with mock.patch.dict(os.environ,dict(HOME=str(home),XDG_CONFIG_HOME=str(home/'config'),XDG_STATE_HOME=str(home/'state'))):
            raw = request(edit('01.01',model_override=dict(provider='absent_bulk_fixture',spec='raw')),model_validation='required')
            with self.assertRaises(ApiError) as caught: self.project.preview(raw)
            self.assertEqual(caught.exception.code,'model_validation_failed')
            raw['model_validation'] = 'auto'
            first = self.project.preview(raw)
            self.assertEqual(first.data['model_validation']['results'][0]['model_resolution']['status'],'unvalidated')
            self.assertEqual(first.revision,self.project.preview(raw).revision)
        self.assertEqual(files(self.root),before)

    def test_custom_paths_crlf_source_spans_and_true_noops_are_read_only(self):
        project = Project(self.root.parent/'custom')
        project.command('initialize',dict(paths=dict(tasks='data/catalogue.md',state='data/state.json',todo='reading.md',done='notes.md')))
        project.command('add_task',dict(ident='03.01',title='Old 雪',description='Original prose'))
        path = Path(project.root)/'data/catalogue.md'
        path.write_bytes(path.read_bytes().replace(b'\n',b'\r\n'))
        project.command('sync')
        before = files(Path(project.root))
        noop = project.preview(request(edit('03.01',priority=100)))
        self.assertFalse(noop.data['changed'])
        self.assertFalse(any(row['changed'] for row in noop.data['files']))
        result = project.preview(request(edit('03.01',title='New 雪',description='First\nSecond'),
            dict(kind='create',ref='a',id='03.02',title='Created')), detail=True)
        raw = result.data['catalogue'].encode()
        self.assertNotIn(b'\n',raw.replace(b'\r\n',b''))
        self.assertIn('data/catalogue.md',[row['path'] for row in result.data['files']])
        self.assertEqual(files(Path(project.root)),before)

    def test_pending_native_publication_is_not_recovered_by_preview(self):
        import queuetie.operations as operations
        original = operations.atomic_write
        def interrupted(path,text):
            original(path,text)
            if path.name == 'DONE.md': raise OSError('native intent before catalogue')
        with mock.patch.object(operations,'atomic_write',side_effect=interrupted):
            with self.assertRaises(ApiError): self.project.command('done_task',dict(ident='01.01',message='Evidence'))
        before = files(self.root)
        with self.assertRaises(ApiError) as caught: self.project.preview(request(edit('01.02',priority=4)))
        self.assertEqual(caught.exception.code,'recovery_pending')
        self.assertEqual(files(self.root),before)

    def test_documented_disposable_example_uses_supported_api(self):
        document = (Path(__file__).resolve().parents[1]/'docs/BULK-PREVIEWS.md').read_text(encoding='utf-8')
        code, = re.findall(r'^```python\n(.*?)^```',document,re.M|re.S)
        exec(compile(code,'docs/BULK-PREVIEWS.md','exec'),{})

    def test_legacy_explicit_planned_default_is_preserved_on_read_and_normalized_on_edit(self):
        path = self.root/'TASKS.md'
        path.write_text(path.read_text().replace('"unit": null','"unit": null, "disposition": "planned"',1))
        self.project.command('sync')
        before = files(self.root)
        noop = self.project.preview(request(edit('01.01',priority=100)))
        self.assertFalse(noop.data['changed'])
        changed = self.project.preview(request(edit('01.01',priority=7)))
        self.assertTrue(changed.can_apply)
        self.assertEqual(changed.data['fields']['01.01']['priority']['after'],7)
        self.assertEqual(files(self.root),before)


    def test_completed_claims_need_exact_native_delivery_reconciliation(self):
        for ident in ('01.01','G42.1'):
            self.project.command('done_task',dict(ident=ident,message='Retained actual evidence'))
        before = files(self.root)
        with self.assertRaises(ApiError) as caught:
            self.project.preview(request(edit('01.01',requires=['02.01'])))
        self.assertEqual(caught.exception.reason,'reconciliation_required')
        body = dict(gates={'G42.1':dict(requires=['02.01'])})
        raw = request(delivery(body))
        result = self.project.preview(raw)
        self.assertFalse(result.can_apply)
        self.assertEqual(result.missing_actions['reopen'],['G42.1'])
        raw['operations'][0]['request']['actions'] = result.required_actions
        approved = self.project.preview(raw)
        self.assertTrue(approved.can_apply)
        self.assertTrue(approved.data['effects']['completed_impact']['G42.1']['completion_records'])
        raw['operations'][0]['request']['actions']['reopen'].append('G43.1')
        self.assertEqual(self.project.preview(raw).unexpected_actions['reopen'],['G43.1'])
        self.assertEqual(files(self.root),before)


if __name__ == '__main__': unittest.main()

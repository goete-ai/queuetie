"""33.01 native testing decisions, preserved evidence and automation handoff."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from queuetie.api import ApiError, Project
from queuetie.catalogue import serialize_metadata, validate_metadata
from queuetie.operations import add_task
from queuetie.storage import atomic_write
from queuetie.tracker import Tracker
from python_bulk_scenario import waiting_writer, resume

SOURCE=Path(__file__).resolve().parents[1]
NO_TESTS=dict(run_tests='not_needed',new_tests='not_needed',rationale='Prose only; validate links, not executable behavior. café <!-- data -->')


def files(root):
    return {p.relative_to(root).as_posix():(p.read_bytes(),p.stat().st_mtime_ns,p.stat().st_mode&0o777)
            for p in root.rglob('*') if p.is_file() and not p.name.endswith('.lock')}


class TestGuidanceTests(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory(prefix='qt test guidance ');self.addCleanup(folder.cleanup)
        self.root=Path(folder.name).resolve();self.project=Project(self.root)
        self.project.command('initialize')
        self.add('01.01');self.add('01.02');self.add('G42.1')

    def add(self,ident,**fields):
        return self.project.command('add_task',dict(ident=ident,title='Example '+ident,**fields))

    def cli(self,*args,expected=0,human=False):
        result=subprocess.run([sys.executable,'-B','-m','queuetie','--root',str(self.root),*args,
            *([] if human else ['--json'])],env=dict(os.environ,PYTHONPATH=str(SOURCE/'src')),
            capture_output=True,text=True,encoding='utf-8',timeout=30)
        self.assertEqual(result.returncode,expected,result.stdout+result.stderr)
        self.assertNotIn('Traceback',result.stderr)
        return result.stdout if human else json.loads(result.stdout if expected==0 else result.stderr)

    def test_default_inherits_runner_without_parent_prose_or_scheduling_inference(self):
        before=files(self.root);captured=self.project.capture()
        for ident in ('01.01','G42.1'):
            row=captured.status(ident,context=True).data
            self.assertEqual(row['test_guidance'],dict(source='inherited',run_tests='inherit',new_tests='inherit',rationale=None))
            self.assertNotIn('test_guidance',row['metadata'])
            self.assertEqual(self.cli('status',ident,'--context')['data'],row)
        self.assertEqual(files(self.root),before)
        self.project.command('edit_task',dict(ident='01.01',changes=dict(test_guidance=NO_TESTS)))
        self.add('01.01.1',parent='01.01',description='No tests in this prose is not a native decision.')
        child=self.project.capture().status('01.01.1').data
        self.assertEqual(child['test_guidance']['source'],'inherited')
        self.assertEqual(child['test_guidance']['run_tests'],'inherit')

    def test_cli_and_callable_create_dotted_gate_and_inspect_detached_guidance(self):
        payload=json.dumps(NO_TESTS)
        result=self.cli('add','G37.2','--title','Caller acceptance still required',
            '--description','Explicit acceptance requires actual integration checks.', '--test-guidance',payload)['data']
        self.assertEqual(result['test_guidance'],dict(source='task',**NO_TESTS))
        self.assertFalse(result['complete'])
        self.add('01.01.1',test_guidance=dict(run_tests='required',new_tests='not_needed',rationale='Existing regression covers it.'))
        captured=self.project.capture();row=captured.status('G37.2',context=True).data
        self.assertIn('Explicit acceptance requires actual integration checks.',row['description'])
        row['test_guidance']['rationale']='forged'
        self.assertEqual(captured.status('G37.2').data['test_guidance']['rationale'],NO_TESTS['rationale'])
        self.assertIn('not_needed',self.cli('status','G37.2',human=True))
        self.assertIn('Test guidance:',self.cli('status','G37.2','--context',human=True))
        self.assertNotIn('<!-- data -->',(self.root/'TASKS.md').read_text())

    def test_invalid_guidance_fails_before_publication_or_allocation(self):
        invalid=[None,False,[],{'unknown':'x'},{'run_tests':False},{'run_tests':'skip'},
            {'run_tests':'not_needed'},{'new_tests':'not_needed','rationale':'   '},
            {'rationale':None},{'rationale':'bad\0'},{'rationale':'\ud800'},
            {'rationale':'é'*2049},{'rationale':'x'*4097}]
        for value in invalid:
            with self.subTest(value=repr(value)):
                before=files(self.root)
                # None is the callable clear/default value, but invalid stored/CLI data.
                if value is not None:
                    with self.assertRaises(ApiError):self.project.command('add_task',dict(title='Refused',test_guidance=value))
                self.cli('add','--title','Refused','--test-guidance',json.dumps(value),expected=2)
                self.assertEqual(files(self.root),before)
        before=files(self.root)
        for raw in ('{','{"run_tests":"inherit","run_tests":"not_needed"}'):
            self.cli('edit','01.01','--test-guidance',raw,expected=2)
            self.assertEqual(files(self.root),before)
        self.cli('edit','01.01','--test-guidance','{}','--clear-test-guidance',expected=2)
        self.cli('edit','--sequence','missing','--test-guidance','{}',expected=2)
        self.cli('edit','--milestone','missing','--clear-test-guidance',expected=2)
        self.assertEqual(files(self.root),before)

    def test_metadata_round_trip_and_read_validation_preserve_comment_safe_unicode(self):
        metadata=dict(requires=[],after=[],priority=7,unit=None,test_guidance=NO_TESTS)
        self.assertEqual(json.loads(serialize_metadata(metadata)),metadata)
        detached=validate_metadata(metadata);detached['test_guidance']['rationale']='changed'
        self.assertEqual(metadata['test_guidance']['rationale'],NO_TESTS['rationale'])
        self.project.command('edit_task',dict(ident='01.01',changes=dict(test_guidance=NO_TESTS)))
        text=(self.root/'TASKS.md').read_text();self.assertIn('\\u003c',text)
        (self.root/'TASKS.md').write_bytes(text.replace('\n','\r\n').encode())
        self.project.command('sync')
        self.project.command('edit_task',dict(ident='01.01',changes=dict(title='Renamed')))
        self.assertEqual(self.project.capture().status('01.01').data['metadata']['test_guidance'],NO_TESTS)
        before=files(self.root);self.project.capture().check(generated=True,strict_evidence=True)
        self.assertEqual(files(self.root),before)

    def test_batch_replace_clear_noop_and_unknown_target_are_atomic(self):
        args=dict(ident='01.01',also=['01.02'],changes=dict(test_guidance=NO_TESTS))
        preview=self.project.command('edit_task',args,dry_run=True)
        self.assertEqual(preview.data['fields']['01.01']['test_guidance']['after'],NO_TESTS)
        self.project.command('edit_task',args)
        before=files(self.root);self.project.command('edit_task',args)
        self.assertEqual(files(self.root),before)
        with self.assertRaises(ApiError):self.project.command('edit_task',dict(ident='01.01',also=['99.99'],changes=dict(test_guidance=None)))
        self.assertEqual(files(self.root),before)
        self.cli('edit','01.01','--also','01.02','--clear-test-guidance')
        for ident in ('01.01','01.02'):
            self.assertNotIn('test_guidance',self.project.capture().status(ident).data['metadata'])

    def test_guidance_edits_preserve_completion_history_through_reopen_remove_restore(self):
        self.project.command('done_task',dict(ident='01.01',message='Original verified evidence'))
        original=self.project.capture().status('01.01',history=True).data['history'];journal=(self.root/'DONE.md').read_bytes()
        self.project.command('edit_task',dict(ident='01.01',changes=dict(test_guidance=NO_TESTS)))
        self.assertEqual(self.project.capture().status('01.01',history=True).data['history'],original)
        self.project.command('reopen_task',dict(ident='01.01',reason='Truthful correction'))
        self.project.command('remove_tasks',dict(identifiers=['01.01']))
        archived=self.project.capture().status('01.01',history=True).data
        self.assertEqual(archived['test_guidance'],dict(source='task',**NO_TESTS))
        self.assertEqual(archived['history'][-1]['metadata']['test_guidance'],NO_TESTS)
        self.project.command('restore_task',dict(ident='01.01',reason='Restore retained definition'))
        self.assertEqual(self.project.capture().status('01.01').data['metadata']['test_guidance'],NO_TESTS)
        self.assertEqual((self.root/'DONE.md').read_bytes(),journal)
        self.assertEqual(Tracker(self.root).state['completions']['01.01'][0]['cycle'],original[0]['cycle'])

    def test_accepted_scoped_gate_guidance_is_not_a_new_acceptance_claim(self):
        self.project.command('change_milestone',dict(operation='add',ident='delivery',title='Delivery',items=['01.01'],gate='G42.1',convert_gate=True))
        self.project.command('done_task',dict(ident='01.01',message='Verified implementation'))
        self.project.command('done_task',dict(ident='G42.1',message='Explicit scoped acceptance'))
        history=self.project.capture().status('G42.1',history=True).data['history'];journal=(self.root/'DONE.md').read_bytes()
        self.cli('edit','G42.1','--test-guidance',json.dumps(NO_TESTS))
        final=self.project.capture()
        self.assertEqual(final.status('G42.1',history=True).data['history'],history)
        self.assertTrue(final.milestone_status('delivery').data['acceptance']['accepted'])
        self.assertEqual((self.root/'DONE.md').read_bytes(),journal)

    def test_off_plan_creation_interruption_sync_and_planning_preserve_guidance(self):
        def interrupt(path,text):
            atomic_write(path,text)
            if path.name=='TASKS.md':raise OSError('after authoritative creation')
        with mock.patch('queuetie.operations.atomic_write',side_effect=interrupt):
            with self.assertRaises(ApiError):self.add('02.01',disposition='unplanned',test_guidance=NO_TESTS)
        self.cli('sync')
        self.assertEqual(self.project.capture().status('02.01').data['metadata']['test_guidance'],NO_TESTS)
        self.project.command('disposition_tasks',dict(targets=['02.01'],disposition='planned',reason='Explicit commitment',group_only=True))
        self.assertEqual(self.project.capture().status('02.01').data['metadata']['test_guidance'],NO_TESTS)
        self.project.capture().check(generated=True,strict_evidence=True)

    def test_bulk_create_edit_clear_and_exact_retry_preserve_native_identity(self):
        request=dict(schema_version=1,request_id='testing:bulk',operations=[
            dict(kind='create',ref='new',title='Fresh',test_guidance=NO_TESTS),
            dict(kind='edit',target='G42.1',changes=dict(test_guidance=dict(run_tests='required')))])
        preview=self.project.preview(request);self.assertTrue(preview.can_apply)
        applied=self.project.apply(request,expected_revision=preview.revision)
        before=files(self.root);retry=self.project.apply(request,expected_revision=preview.revision)
        self.assertTrue(retry.already_applied);self.assertEqual(files(self.root),before)
        self.assertEqual(retry.created_ids,applied.created_ids)
        for ident in (applied.created_ids['new'],'G42.1'):
            self.assertEqual(self.project.capture().status(ident).data['test_guidance']['source'],'task')
        request=dict(schema_version=1,request_id='testing:clear',operations=[dict(kind='edit',target='G42.1',changes=dict(test_guidance=None))])
        self.project.apply(request,expected_revision=self.project.preview(request).revision)
        self.assertEqual(self.project.capture().status('G42.1').data['test_guidance']['source'],'inherited')

    def test_real_writer_stale_review_retains_new_guidance_and_no_partial_work(self):
        request=dict(schema_version=1,request_id='testing:race',operations=[dict(kind='edit',target='01.01',changes=dict(test_guidance=dict(run_tests='required')))])
        preview=self.project.preview(request)
        with waiting_writer(self.root,request,preview.revision) as pipe:
            self.cli('edit','01.01','--test-guidance',json.dumps(NO_TESTS))
            before=files(self.root);result=resume(pipe)
        self.assertFalse(result['ok']);self.assertEqual(result['reason'],'stale_revision')
        self.assertEqual(result['publication'],'not-started');self.assertEqual(files(self.root),before)

    def test_representative_consumer_inherits_defaults_and_keeps_acceptance_visible(self):
        path=SOURCE/'docs/examples/test_guidance.py';spec=importlib.util.spec_from_file_location('guidance_consumer',path)
        example=importlib.util.module_from_spec(spec);spec.loader.exec_module(example)
        self.project.command('edit_task',dict(ident='01.01',changes=dict(title='No tests (prose hint only)',description='Acceptance still requires the named integration check.')))
        before=files(self.root)
        self.assertEqual(example.recommendation(self.project,'01.01')['prompt'],'initial')

        self.assertEqual(example.recommendation(self.project,'01.01',default_run_tests=False)['prompt'],'initial_no_tests')
        self.assertEqual(files(self.root),before)
        self.project.command('edit_task',dict(ident='01.01',changes=dict(test_guidance=NO_TESTS)))
        result=example.recommendation(self.project,'01.01')
        self.assertEqual(result['prompt'],'initial_no_tests');self.assertTrue(result['acceptance_review_required'])
        self.assertIn('Acceptance still requires',result['context']['description'])
        conflict=dict(run_tests='not_needed',new_tests='required',rationale='Review this contradictory request.')
        self.project.command('edit_task',dict(ident='01.01',changes=dict(test_guidance=conflict)))
        result=example.recommendation(self.project,'01.01')
        self.assertEqual(result['prompt'],'initial');self.assertTrue(result['members'][0]['conflicting_guidance'])
        self.project.command('edit_task',dict(ident='01.01',changes=dict(test_guidance=NO_TESTS,unit='joint')))
        self.project.command('edit_task',dict(ident='01.02',changes=dict(unit='joint')))
        self.assertEqual(example.recommendation(self.project,'01.01')['prompt'],'initial')

    def test_mixed_model_authoring_binds_guidance_and_preserves_unrelated_fields(self):
        from queuetie.errors import TaskError
        from queuetie.model_authoring import capture_model_input
        from queuetie.operations import edit_task
        captured=capture_model_input(self.root,provider='example',spec='opaque',
            edit_targets=['01.01'],edit_fields=['test_guidance'])
        edit_task(self.root,'01.01',changes=dict(test_guidance=NO_TESTS))
        before=files(self.root)
        with self.assertRaises(TaskError):
            edit_task(self.root,'01.01',changes=dict(test_guidance=None),_model_input=captured)
        self.assertEqual(files(self.root),before)
        def independent(_):
            edit_task(self.root,'01.01',changes=dict(test_guidance=dict(new_tests='required')))
        edit_task(self.root,'01.01',changes=dict(model_override=dict(provider='example',spec='opaque')),
                  _model_validator=independent)
        self.assertEqual(self.project.capture().status('01.01').data['metadata']['test_guidance'],dict(new_tests='required'))
        def competing(_):
            edit_task(self.root,'01.01',changes=dict(test_guidance=NO_TESTS))
        with self.assertRaises(TaskError):
            edit_task(self.root,'01.01',changes=dict(test_guidance=None,model_override=dict(provider='example',spec='new')),
                      _model_validator=competing)
        self.assertEqual(self.project.capture().status('01.01').data['metadata']['test_guidance'],NO_TESTS)

    def test_captured_comparison_reports_advisory_metadata_without_execution_changes(self):
        before=self.project.capture()
        self.project.command('edit_task',dict(ident='01.01',changes=dict(test_guidance=NO_TESTS)))
        report=before.compare(self.project.capture()).data
        self.assertEqual(report['metadata_changes'],[dict(task='01.01',fields=dict(test_guidance=dict(local=None,incoming=NO_TESTS)))])
        for key in ('state_changes','definition_changes','task_order_changes','sequence_changes'):
            self.assertEqual(report[key],[])

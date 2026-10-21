"""29.01 label intent through native, supported API and bulk publication."""
from contextlib import contextmanager
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest import mock

from disposition_storage_support import without_scope_history
from queuetie.api import ApiError, Project
from queuetie.storage import atomic_write, state_lock
from queuetie.shell_completion import suggest

SOURCE=Path(__file__).resolve().parents[1]


def files(root):
    return {p.name:(p.read_bytes(),p.stat().st_mtime_ns,p.stat().st_mode&0o777)
            for p in root.iterdir() if p.is_file() and not p.name.endswith('.lock')}


def request(*rows, key='labels:test'):
    return dict(schema_version=1,request_id=key,operations=list(rows))


def edit(ident, **changes):return dict(kind='edit',target=ident,changes=changes)


class IncrementalLabelTests(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory(prefix='qt label deltas ');self.addCleanup(folder.cleanup)
        self.root=Path(folder.name).resolve();self.project=Project(self.root)
        self.project.command('initialize')
        for ident,labels in (('01.01',['kept','old']),('01.02',['other','old']),('01.03',[]),('G42.1',[])):
            self.project.command('add_task',dict(ident=ident,title=ident,labels=labels,
                aliases=['first'] if ident=='01.01' else []))
        self.project.command('change_milestone',dict(operation='add',ident='scope',title='Scope',
            items=['01.01','01.02','01.03'],gate='G42.1',convert_gate=True,ownership='required'))

    def change(self, changes, **extra):
        return self.project.command('edit_task',dict(ident='first',changes=changes,**extra))

    def cli(self,*args,expected=0):
        import os
        r=subprocess.run([sys.executable,'-B','-m','queuetie','--root',str(self.root),*args,'--json'],
            env=dict(os.environ,PYTHONPATH=str(SOURCE/'src')),capture_output=True,text=True,timeout=30)
        self.assertEqual(r.returncode,expected,r.stdout+r.stderr)
        return json.loads(r.stdout if expected==0 else r.stderr)

    def test_unicode_normalization_deduplication_and_explicit_per_target_sets(self):
        changes=dict(add_labels=[' CAFÉ ','Cafe\u0301','Straße'],remove_labels=[' OLD ','old'])
        original=deepcopy(changes);before=files(self.root)
        preview=self.project.command('edit_task',dict(ident='first',also=['01.02'],changes=changes),dry_run=True)
        self.assertEqual(preview.data['fields']['01.01']['labels'],dict(before=['kept','old'],after=['café','kept','strasse']))
        self.assertEqual(preview.data['fields']['01.02']['labels'],dict(before=['old','other'],after=['café','other','strasse']))
        self.assertEqual(preview.data['dependencies'],dict(added=[],removed=[]))
        self.assertEqual(preview.data['eligibility_changes'],[])
        self.assertEqual(files(self.root),before)
        self.change(changes,also=['01.02'])
        self.assertEqual(changes,original)
        self.assertEqual(self.project.capture().status('01.03').data['labels'],[])
        for name in ('DONE.md','TODO.md'):self.assertEqual(files(self.root)[name],before[name])
        # Label changes are recorded only by scope history (38.02).
        self.assertEqual(without_scope_history(files(self.root)['task-state.json'][0]),
                         without_scope_history(before['task-state.json'][0]))

    def test_empty_existing_and_absent_deltas_are_true_noops_and_replacement_still_clears(self):
        for changes in (dict(add_labels=[]),dict(remove_labels=[]),dict(add_labels=['KEPT']),
                        dict(remove_labels=['absent']),dict(add_labels=['kept'],remove_labels=['missing'])):
            before=files(self.root);result=self.change(changes)
            self.assertFalse(result.changed);self.assertEqual(files(self.root),before)
        raw=request(edit('first',add_labels=['kept'],remove_labels=[]))
        preview=self.project.preview(raw);before=files(self.root)
        result=self.project.apply(raw,expected_revision=preview.revision)
        self.assertFalse(result.changed);self.assertIsNone(result.data['operation_id'])
        self.assertEqual(files(self.root),before)
        self.change(dict(labels=[]));self.assertEqual(self.project.capture().status('first').data['labels'],[])
        self.change(dict(labels=['Replacement']));self.assertEqual(self.project.capture().status('first').data['labels'],['replacement'])

    def test_invalid_intent_targets_and_duplicate_writers_publish_nothing(self):
        invalid=[dict(add_labels='bug'),dict(remove_labels=None),dict(add_labels=['bad label']),
                 dict(add_labels=[True]),dict(add_labels=['CAFÉ'],remove_labels=['cafe\u0301']),
                 dict(labels=[],add_labels=[]),dict(labels=['old'],remove_labels=[])]
        for changes in invalid:
            before=files(self.root)
            with self.subTest(changes=changes),self.assertRaises(ApiError):self.change(changes,also=['01.02'])
            with self.assertRaises(ApiError):self.project.preview(request(edit('01.01',**changes)))
            self.assertEqual(files(self.root),before)
        for also in (['99.99'],['01.01']):
            before=files(self.root)
            with self.assertRaises(ApiError):self.change(dict(add_labels=['new']),also=also)
            self.assertEqual(files(self.root),before)
        for other in (edit('first',remove_labels=['old']),edit('01.01',labels=['new'])):
            with self.assertRaises(ApiError) as caught:self.project.preview(request(edit('01.01',add_labels=['new']),other))
            self.assertEqual(caught.exception.reason,'duplicate_field')
        with self.assertRaises(ApiError):self.project.preview(request(dict(kind='create',ref='new',title='N',add_labels=['new'])))

    def test_explicit_stored_empty_set_absent_removal_and_empty_delta_preserve_bytes(self):
        # A supported manually authored empty optional list must not be migrated
        # merely because the requested delta has no semantic effect.
        path=self.root/'TASKS.md'
        raw=path.read_text(encoding='utf-8')
        start=raw.index('<!-- task:',raw.index('**01.03'))
        end=raw.index(' -->',start)
        metadata=json.loads(raw[start+11:end]);metadata['labels']=[]
        path.write_text(raw[:start+11]+json.dumps(metadata)+raw[end:],encoding='utf-8')
        self.project.capture().check(generated=True,strict_evidence=True)
        for changes in (dict(remove_labels=['absent']),dict(add_labels=[]),dict(remove_labels=[])):
            before=files(self.root)
            result=self.project.command('edit_task',dict(ident='01.03',changes=changes))
            self.assertFalse(result.changed);self.assertEqual(files(self.root),before)
            raw=request(edit('01.03',**changes))
            preview=self.project.preview(raw);self.assertFalse(preview.data['changed'])
            self.assertFalse(self.project.apply(raw,expected_revision=preview.revision).changed)
            self.assertEqual(files(self.root),before)

    def test_heterogeneous_deltas_retry_normalization_and_no_stored_intent_fields(self):
        raw=request(edit('first',add_labels=[' CAFÉ ','cafe\u0301'],remove_labels=['OLD']),
            edit('01.02',add_labels=['different']),dict(kind='create',ref='new',title='N',labels=['created'],in_milestone='scope'))
        preview=self.project.preview(raw);self.assertTrue(preview.can_apply)
        first=self.project.apply(raw,expected_revision=preview.revision)
        canonical=deepcopy(raw);canonical['operations'][0].update(target='01.01',changes=dict(add_labels=['café'],remove_labels=['old']))
        before=files(self.root);again=self.project.apply(canonical,expected_revision=preview.revision)
        self.assertTrue(again.already_applied);self.assertEqual(first.data['operation_id'],again.data['operation_id'])
        self.assertEqual(first.created_ids,again.created_ids);self.assertEqual(files(self.root),before)
        snapshot=self.project.capture()
        self.assertEqual(snapshot.status('first').data['labels'],['café','kept'])
        self.assertEqual(snapshot.status('01.02').data['labels'],['different','old','other'])
        self.assertNotIn('add_labels',snapshot.status('first').data['metadata'])
        self.assertNotIn('remove_labels',snapshot.status('first').data['metadata'])
        snapshot.check(generated=True,strict_evidence=True)

    def test_stale_review_preserves_concurrent_labels_and_fresh_bulk_uses_current_set(self):
        raw=request(edit('first',add_labels=['new'],remove_labels=['old']))
        preview=self.project.preview(raw)
        self.change(dict(add_labels=['concurrent']))
        before=files(self.root)
        with self.assertRaises(ApiError) as caught:self.project.apply(raw,expected_revision=preview.revision)
        self.assertEqual(caught.exception.reason,'stale_revision');self.assertEqual(caught.exception.publication,'not-started')
        self.assertEqual(files(self.root),before)
        fresh=self.project.preview(raw);self.project.apply(raw,expected_revision=fresh.revision)
        self.assertEqual(self.project.capture().status('first').data['labels'],['concurrent','kept','new'])

    def test_native_writer_reloads_each_target_after_cooperating_cli_label_edit(self):
        ready,release=threading.Event(),threading.Event();errors=[]
        @contextmanager
        def paused(root):
            if threading.current_thread() is worker:
                ready.set();self.assertTrue(release.wait(20))
            with state_lock(root) as held:yield held
        def run():
            try:self.change(dict(add_labels=['ours'],remove_labels=['old']),also=['01.02'])
            except BaseException as error:errors.append(error)
        worker=threading.Thread(target=run)
        with mock.patch('queuetie.operations.state_lock',side_effect=paused):
            worker.start()
            try:
                self.assertTrue(ready.wait(20))
                self.cli('edit','01.01','--also','01.02','--add-labels','concurrent')
            finally:release.set();worker.join(25)
        self.assertFalse(worker.is_alive());self.assertEqual(errors,[])
        self.assertEqual(self.project.capture().status('01.01').data['labels'],['concurrent','kept','ours'])
        self.assertEqual(self.project.capture().status('01.02').data['labels'],['concurrent','other','ours'])

    def test_delta_bulk_interruption_recovers_original_intent_and_keeps_done(self):
        raw=request(edit('first',add_labels=['new'],remove_labels=['old']),edit('01.02',remove_labels=['old']))
        preview=self.project.preview(raw);done=(self.root/'DONE.md').read_bytes()
        def interrupted(path,text):
            atomic_write(path,text)
            if path.name=='TASKS.md':raise OSError('after label publication')
        with mock.patch('queuetie.operations.atomic_write',side_effect=interrupted),self.assertRaises(ApiError) as caught:
            self.project.apply(raw,expected_revision=preview.revision)
        self.assertEqual(caught.exception.publication,'authoritative')
        result=self.project.apply(raw,expected_revision=preview.revision)
        self.assertTrue(result.data['recovered']);self.assertTrue(self.project.apply(raw,expected_revision=preview.revision).already_applied)
        self.assertEqual((self.root/'DONE.md').read_bytes(),done)
        self.assertEqual(self.project.capture().status('01.01').data['labels'],['kept','new'])
        self.project.capture().check(generated=True,strict_evidence=True)

    def test_mixed_model_edit_binds_label_base_during_unlocked_validation(self):
        from queuetie.operations import edit_task
        from queuetie.errors import TaskError
        def validate(proposal):
            # This cooperating native writer must not be overwritten by a
            # previously computed label delta when validation returns.
            self.change(dict(add_labels=['concurrent']))
        # Native instrumentation controls the unlocked policy boundary; API
        # callers do not receive or supply this private hook.
        with self.assertRaises(TaskError) as caught:
            edit_task(self.root,'01.01',changes=dict(add_labels=['ours'],
                model_override=dict(provider='missing',spec='raw')), _model_validator=validate)
        self.assertEqual(caught.exception.code,'conflict')
        self.assertEqual(self.project.capture().status('01.01').data['labels'],['concurrent','kept','old'])
        self.assertIsNone(self.project.capture().status('01.01').data['model_override'])

    def test_completed_classification_preserves_ownership_order_acceptance_and_history(self):
        for ident in ('01.01','01.02','01.03','G42.1'):
            self.project.command('done_task',dict(ident=ident,message='Original '+ident))
        before=self.project.capture();done=(self.root/'DONE.md').read_bytes()
        self.change(dict(add_labels=['ready']),also=['01.02','G42.1'])
        raw=request(edit('01.01',remove_labels=['old']),edit('G42.1',add_labels=['accepted']))
        preview=self.project.preview(raw);self.assertFalse(any(preview.required_actions.values()))
        self.project.apply(raw,expected_revision=preview.revision);after=self.project.capture()
        self.assertEqual(after.milestone_status('scope').data['acceptance'],before.milestone_status('scope').data['acceptance'])
        self.assertEqual(after.milestone_status().data['ownership'],before.milestone_status().data['ownership'])
        for ident in ('01.01','01.02','01.03','G42.1'):
            self.assertEqual(after.status(ident,history=True).data['history'],before.status(ident,history=True).data['history'])
            self.assertEqual(after.status(ident).data['dependencies'],before.status(ident).data['dependencies'])
        self.assertEqual((self.root/'DONE.md').read_bytes(),done)

    def test_cli_noop_conflicts_container_guards_and_completion(self):
        self.cli('edit','first','--add-labels','BUG','--remove-labels','OLD')
        self.assertEqual(self.project.capture().status('first').data['labels'],['bug','kept'])
        before=files(self.root);self.cli('edit','first','--add-labels','--remove-labels')
        self.assertEqual(files(self.root),before)
        for args in (('edit','first','--labels','--add-labels'),('edit','first','--add-labels','BUG','--remove-labels','bug'),
                     ('edit','first','--add-labels','x','--add-labels','y'),
                     ('edit','--sequence','missing','--add-labels'),('edit','--milestone','scope','--remove-labels'),
                     ('edit','--release','missing','--add-labels'),('add','--title','N','--add-labels','x')):
            self.cli(*args,expected=2);self.assertEqual(files(self.root),before)
        prefix=['--root',str(self.root)]
        self.assertIn('--add-labels',suggest([*prefix,'edit','first','--']))
        self.assertEqual(suggest([*prefix,'edit','first','--remove-labels','b']),['bug'])
        self.assertNotIn('--add-labels',suggest([*prefix,'edit','--sequence','scope','--']))

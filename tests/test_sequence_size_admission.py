"""30.02 native final-count admission, diagnostics, revisions and recovery."""
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import replace
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from queuetie.api import ApiError, Project
from queuetie.config import Config
from queuetie.errors import TaskError
from queuetie.operations import change_state
from queuetie.storage import atomic_write, state_lock
from queuetie.tracker import Tracker

SOURCE = Path(__file__).resolve().parents[1]


def files(root):
    return {str(p.relative_to(root)): (p.read_bytes(), p.stat().st_mtime_ns, p.stat().st_mode & 0o777)
            for p in root.rglob('*') if p.is_file() and p.name != '.task-state.lock'}


def sequence(name, items):
    return dict(kind='sequence', operation='edit', id=name, fields=dict(items=items))


def bulk(*operations, key='size:bulk'):
    return dict(schema_version=1, request_id=key, operations=list(operations))


class SequenceSizeAdmissionTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix='qt size admission ')
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.project = Project(self.root)
        self.project.command('initialize')
        for ident in ('01.01','01.02','01.03','01.04','G42.1','02.01','02.02'):
            self.project.command('add_task', dict(ident=ident, title=ident,
                disposition='unplanned' if ident.startswith('02.') else 'planned'))
        for name, items in (('alpha',['01.01','01.02','G42.1']), ('beta',['01.03'])):
            self.project.command('change_sequence', dict(operation='add', ident=name, title=name, items=items))

    def configure(self, maximum=1, mode='enforce', basis='unfinished'):
        config = replace(Config.load(self.root), sequence_size=dict(max_members=maximum, mode=mode, basis=basis))
        config.config_file.write_text(config.text(), encoding='utf-8')

    def command(self, name, **arguments):
        return self.project.command(name, arguments)

    def cli(self, *args, expected=0, human=False):
        result = subprocess.run([sys.executable, '-B', '-m', 'queuetie', '--root', str(self.root),
            *args, *([] if human else ['--json'])], env=dict(os.environ, PYTHONPATH=str(SOURCE/'src')),
            text=True, capture_output=True, timeout=30)
        self.assertEqual(result.returncode, expected, result.stdout+result.stderr)
        self.assertNotIn('Traceback', result.stderr)
        return result.stdout if human else json.loads(result.stdout if expected==0 else result.stderr)

    def refuse(self, callback):
        before = files(self.root)
        with self.assertRaises(ApiError) as error: callback()
        self.assertEqual(error.exception.reason, 'sequence_size_exceeded')
        self.assertEqual(error.exception.publication, 'not-started')
        self.assertEqual(files(self.root), before)
        return error.exception.details['sequence_size']

    def move(self, target='01.04', destination='beta', position=1):
        tracker = Tracker(self.root)
        name = tracker.sequence_membership.get(target)
        source = None if name is None else dict(sequence=name, position=tracker.sequences[name].items.index(target))
        return dict(targets=[target], source={target:source}, destination=destination,
                    position=position, reason='Reviewed movement', request_id='size:move')

    def approve(self, request):
        request = deepcopy(request)
        report = self.project.command('move_tasks', dict(request=request), dry_run=True).data
        request['actions'] = report['required_actions']
        return request

    def test_append_cli_python_refusal_is_atomic_and_reserves_no_id(self):
        self.configure()
        assessment = self.refuse(lambda: self.command('add_task', title='New', in_sequence='beta'))
        before = files(self.root)
        error = self.cli('add', '--title', 'New', '--in-sequence', 'beta', expected=2)['error']
        self.assertEqual(error['details']['sequence_size'], assessment)
        self.assertEqual(error['details']['reason'], 'sequence_size_exceeded')
        self.assertEqual(files(self.root), before)
        self.assertIn('beta: 2 unfinished members exceeds maximum 1', error['message'])
        self.assertEqual(set(Tracker(self.root).tasks), {'01.01','01.02','01.03','01.04','G42.1','02.01','02.02'})
        with mock.patch('queuetie.operations.atomic_write', side_effect=AssertionError('publication forbidden')):
            self.refuse(lambda: self.command('add_task', ident='01.05', title='Explicit', in_sequence='beta'))

    def test_warning_append_preview_apply_and_human_reports_agree(self):
        self.configure(mode='warn')
        arguments = dict(ident='01.05', title='Warning append', in_sequence='beta')
        preview = self.project.command('add_task', arguments, dry_run=True).data
        before = files(self.root)
        cli = self.cli('add','01.05','--title','Warning append','--in-sequence','beta','--dry-run')['data']
        self.assertEqual(cli['sequence_size'], preview['sequence_size'])
        self.assertEqual(cli['warnings'], preview['warnings']); self.assertEqual(files(self.root), before)
        applied = self.project.command('add_task', arguments).data
        self.assertEqual(applied['sequence_size'], preview['sequence_size'])
        self.assertEqual(applied['warnings'], preview['warnings'])
        self.assertEqual([r['sequence'] for r in applied['warnings']], ['alpha','beta'])
        human = self.cli('edit','01.05','--priority','7', human=True)
        self.assertIn('Warning: Sequence beta has 2 unfinished members (maximum 1; mode warn).', human)

    def test_sequence_add_edit_exchange_reduction_and_removal_obey_final_count(self):
        self.command('add_task', ident='03.01', title='Another unsequenced member')
        self.configure()
        self.refuse(lambda: self.command('change_sequence', operation='add', ident='new', title='New', items=['01.04','03.01']))
        self.refuse(lambda: self.command('change_sequence', operation='edit', ident='beta', items=['01.03','01.04']))
        self.command('change_sequence', operation='edit', ident='alpha', items=['01.01','01.04','G42.1'])
        self.command('change_sequence', operation='edit', ident='alpha', items=['01.01','G42.1'])
        self.command('change_sequence', operation='remove', ident='alpha')
        self.assertNotIn('alpha', Tracker(self.root).sequences)
        self.assertIn('01.01', Tracker(self.root).tasks)

    def test_raw_batch_edits_on_oversized_completed_work_preserve_history(self):
        self.command('done_task', ident='01.01', message='Retained original pass')
        history = self.project.capture().status('01.01', history=True).data['history']
        journal = (self.root/'DONE.md').read_bytes()
        self.configure()
        preview = self.project.command('edit_task', dict(ident='01.01', also=['01.02'], changes=dict(priority=7)), dry_run=True)
        applied = self.command('edit_task', ident='01.01', also=['01.02'], changes=dict(priority=7))
        self.assertEqual(applied.data['sequence_size'], preview.data['sequence_size'])
        self.assertEqual(applied.data['warnings'], preview.data['warnings'])
        self.assertEqual(self.project.capture().status('01.01', history=True).data['history'], history)
        self.assertEqual((self.root/'DONE.md').read_bytes(), journal)
        self.assertEqual(Tracker(self.root).sequence_status('alpha')['items'], ['01.01','01.02','G42.1'])

    def test_move_preview_cli_python_refusal_and_authorized_warning_move(self):
        self.configure()
        request = self.approve(self.move())
        preview = self.project.command('move_tasks', dict(request=request), dry_run=True).data
        self.assertFalse(preview['can_apply'])
        assessment = self.refuse(lambda: self.command('move_tasks', request=request))
        self.assertEqual(assessment, preview['sequence_size'])
        path = self.root/'move.json'; path.write_text(json.dumps(request), encoding='utf-8')
        before = files(self.root)
        cli = self.cli('move','--request-file',str(path),'--dry-run')['data']
        self.assertEqual(cli['sequence_size'], assessment); self.assertFalse(cli['can_apply'])
        self.assertEqual(self.cli('move','--request-file',str(path),expected=2)['error']['details']['reason'], 'sequence_size_exceeded')
        self.assertEqual(files(self.root), before)
        self.configure(mode='warn')
        preview = self.project.command('move_tasks', dict(request=request), dry_run=True).data
        applied = self.command('move_tasks', request=request).data
        self.assertEqual(applied['sequence_size'], preview['sequence_size'])
        self.assertEqual(applied['warnings'], preview['warnings'])
        self.assertEqual(Tracker(self.root).sequences['beta'].items, ('01.03','01.04'))

    def test_explicit_planning_batch_cannot_grow_destination_past_cap(self):
        self.configure()
        arguments = dict(targets=['02.01','02.02'], disposition='planned', reason='Explicit commitment',
                         in_sequence='beta', at_end=True, request_id='size:plan')
        preview = self.project.command('disposition_tasks', arguments, dry_run=True).data
        self.assertFalse(preview['can_apply']); self.assertEqual(preview['sequence_size']['sequences'][1]['count'], 3)
        assessment = self.refuse(lambda: self.project.command('disposition_tasks', arguments))
        self.assertEqual(preview['sequence_size'], assessment)
        before = files(self.root)
        error = self.cli('disposition','02.01','--also','02.02','--to','planned','--reason','Explicit commitment',
                         '--in-sequence','beta','--at-end','--request-id','size:plan',expected=2)['error']
        self.assertEqual(error['details']['reason'], 'sequence_size_exceeded')
        self.assertEqual(files(self.root), before)
        self.configure(mode='warn')
        preview = self.project.command('disposition_tasks', arguments, dry_run=True).data
        applied = self.project.command('disposition_tasks', arguments).data
        self.assertEqual(applied['sequence_size'], preview['sequence_size'])
        self.assertEqual(applied['warnings'], preview['warnings'])

    def test_bulk_rejects_final_growth_but_allows_atomic_cross_sequence_exchange(self):
        self.configure()
        bad = bulk(sequence('alpha',['01.01','G42.1']), sequence('beta',['01.03','01.02']))
        preview = self.project.preview(bad)
        self.assertFalse(preview.can_apply)
        self.refuse(lambda: self.project.apply(bad, expected_revision=preview.revision))
        good = bulk(sequence('alpha',['01.01','01.03','G42.1']), sequence('beta',['01.02']), key='size:exchange')
        preview = self.project.preview(good)
        self.assertTrue(preview.can_apply)
        applied = self.project.apply(good, expected_revision=preview.revision)
        self.assertEqual(applied.data['sequence_size'], preview.data['sequence_size'])
        self.assertEqual(applied.data['warnings'], preview.data['warnings'])
        self.assertEqual(Tracker(self.root).sequences['beta'].items, ('01.02',))
        self.assertEqual(Tracker(self.root).sequences['alpha'].items, ('01.01','01.03','G42.1'))

    def test_bulk_create_allocation_is_not_reserved_when_size_refuses(self):
        self.configure()
        raw = bulk(dict(kind='create',ref='new',title='New'), sequence('beta',['01.03','$new']))
        preview = self.project.preview(raw)
        self.assertFalse(preview.can_apply); self.assertTrue(preview.created_ids)
        self.refuse(lambda: self.project.apply(raw, expected_revision=preview.revision))
        self.assertTrue(set(preview.created_ids.values()).isdisjoint(Tracker(self.root).tasks))

    def test_configuration_changes_invalidate_review_before_and_under_writer_lock(self):
        self.configure(maximum=3)
        captured = self.project.capture()
        raw = bulk(sequence('beta',['01.03','01.04']))
        preview = self.project.preview(raw)
        self.configure(maximum=1)
        before = files(self.root)
        with self.assertRaises(ApiError) as error:
            self.project.apply(raw, expected_revision=preview.revision)
        self.assertEqual(error.exception.reason, 'stale_revision'); self.assertEqual(files(self.root), before)
        with self.assertRaises(ApiError) as error:
            self.project.command('change_sequence', dict(operation='edit',ident='beta',items=['01.03','01.04']), expected_revision=captured.revision)
        self.assertEqual(error.exception.reason, 'stale_revision')
        self.configure(maximum=3)
        preview = self.project.preview(raw)
        @contextmanager
        def changed(root):
            self.configure(maximum=1)
            with state_lock(root) as held: yield held
        with mock.patch('queuetie.storage.state_lock', side_effect=changed):
            with self.assertRaises(ApiError) as error:
                self.project.apply(raw, expected_revision=preview.revision)
        self.assertEqual(error.exception.reason, 'stale_revision')
        self.assertEqual(Tracker(self.root).sequences['beta'].items, ('01.03',))
        self.assertIsNone(Tracker(self.root).state.get('pending_transfer'))

    def test_completed_prefix_bases_lowered_limits_and_true_noops_remain_available(self):
        self.command('done_task', ident='01.01', message='Original pass')
        for basis, count in (('unfinished',2),('total',3)):
            self.configure(maximum=1,basis=basis)
            preview = self.project.command('change_sequence', dict(operation='edit',ident='alpha',title='alpha'),dry_run=True)
            self.assertTrue(preview.data['can_apply'])
            row = preview.data['sequence_size']['sequences'][0]
            self.assertEqual(row['count'],count); self.assertFalse(row['refused'])
            raw = bulk(dict(kind='edit',target='01.02',changes=dict(priority=100)),key='size:noop:'+basis)
            report = self.project.preview(raw); before = files(self.root)
            applied = self.project.apply(raw, expected_revision=report.revision)
            self.assertFalse(applied.changed); self.assertEqual(files(self.root),before)
            self.assertTrue(applied.data['warnings'])

    def test_truthful_reopen_completion_and_reads_report_oversize_without_falsifying_history(self):
        self.command('done_task', ident='01.01', message='Original retained pass')
        cycles = deepcopy(Tracker(self.root).state['completions']); journal = (self.root/'DONE.md').read_bytes()
        self.configure()
        result = self.command('reopen_task', ident='01.01', reason='Truthful correction')
        self.assertTrue(result.data['warnings']); self.assertTrue(result.data['can_apply'])
        self.assertEqual(Tracker(self.root).state['completions'],cycles)
        self.assertEqual((self.root/'DONE.md').read_bytes(),journal)
        result = self.command('done_task', ident='01.01', message='New verified pass')
        self.assertTrue(result.data['warnings'])
        self.assertEqual(self.project.capture().check(generated=True,strict_evidence=True).data['result'],'ok')

    def test_compound_reopen_only_growth_recovers_and_config_conflicts_still_refuse(self):
        self.command('done_task', ident='01.01', message='Original retained pass')
        cycles = deepcopy(Tracker(self.root).state['completions']); journal=(self.root/'DONE.md').read_bytes()
        self.configure(maximum=2)
        request = self.approve(self.move('01.02','alpha',0))
        self.assertEqual(request['actions']['reopen'], ['01.01'])
        preview = self.project.command('move_tasks',dict(request=request),dry_run=True).data
        row = preview['sequence_size']['sequences'][0]
        self.assertTrue(preview['can_apply']); self.assertEqual(row['correction_count'],1)
        self.assertEqual((row['before_count'],row['count'],row['admission_before_count']),(2,3,3))
        def interrupted(path,text):
            atomic_write(path,text)
            if Path(path).name=='TASKS.md': raise OSError('after authoritative catalogue')
        with mock.patch('queuetie.operations.atomic_write',side_effect=interrupted):
            with self.assertRaises(ApiError): self.command('move_tasks',request=request)
        retained_config=(self.root/'queuetie.toml').read_bytes()
        self.configure(maximum=1)
        with self.assertRaises(TaskError) as error: change_state(self.root,'sync')
        self.assertEqual(error.exception.code,'conflict')
        self.assertIn('changed',str(error.exception))
        (self.root/'queuetie.toml').write_bytes(retained_config)
        self.cli('sync')
        settled = Tracker(self.root)
        self.assertIsNone(settled.state['pending_transfer'])
        self.assertEqual(settled.state['completions'],cycles); self.assertEqual((self.root/'DONE.md').read_bytes(),journal)
        self.assertNotIn('01.01',settled.done)
        before=files(self.root); retry=self.command('move_tasks',request=request).data
        self.assertTrue(retry['already_applied']); self.assertTrue(retry['warnings'])
        self.assertEqual(files(self.root),before)
        self.assertEqual(len(Tracker(self.root).state['sequence_transfers']),1)

    def test_bulk_interruption_sync_and_exact_retry_keep_one_event_and_size_warnings(self):
        self.configure(mode='warn')
        raw=bulk(sequence('beta',['01.03','01.04']),key='size:recover')
        preview=self.project.preview(raw)
        def interrupted(path,text):
            atomic_write(path,text)
            if Path(path).name=='TASKS.md': raise OSError('after authoritative bulk catalogue')
        with mock.patch('queuetie.operations.atomic_write',side_effect=interrupted):
            with self.assertRaises(ApiError): self.project.apply(raw,expected_revision=preview.revision)
        self.cli('sync')
        before=files(self.root); result=self.project.apply(raw,expected_revision=preview.revision)
        self.assertTrue(result.already_applied); self.assertTrue(result.data['warnings'])
        self.assertEqual(files(self.root),before)
        self.assertEqual(len(Tracker(self.root).state['sequence_transfers']),1)
        self.assertEqual(self.project.capture().check(generated=True,strict_evidence=True).data['result'],'ok')

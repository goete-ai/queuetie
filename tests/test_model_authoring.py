"""13.03: whole-pair authoring through real staged edits, not provider execution."""
from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
import io
import json
import os
from pathlib import Path
import selectors
import shlex
import shutil
import subprocess
import sys
from unittest import mock

from queuetie.cli import main
from queuetie.config import Config
from queuetie.errors import TaskError
from queuetie.model_authoring import capture_model_input
from queuetie.operations import add_task, edit_task, initialize, done_task, change_state
from queuetie.removal import remove_tasks
from queuetie.sequence_ops import change_sequence
from queuetie.shell_completion import suggest
from queuetie.tracker import Tracker
from test_product import ProductCase, ROOT


def pair(spec='opaque', provider='example'):
    return {'provider': provider, 'spec': spec}


class ModelAuthoringTests(ProductCase):
    def invoke(self, *args, expected=0, stdin=None):
        with redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()) as err:
            with mock.patch('sys.stdin', stdin if stdin is not None else io.StringIO('')):
                try:
                    code = main(['--root', str(self.root), *args, '--json'])
                except SystemExit as error:
                    code = error.code
        self.assertEqual(code, expected, out.getvalue() + err.getvalue())
        self.assertNotIn('Traceback', err.getvalue())
        if code:
            self.assertEqual(out.getvalue(), '')
            return json.loads(err.getvalue())['error']
        self.assertEqual(err.getvalue(), '')
        return json.loads(out.getvalue())['data']

    def override(self, ident='01.01'):
        return Tracker(self.root).tasks[ident].metadata.get('model_override')

    def test_add_explicit_and_automatic_ids_return_native_pair(self):
        initialize(self.root)
        for args, ident in ((['01.01'], '01.01'), ([], '01.02')):
            result = self.invoke('add', *args, '--title', 'Request', '--model-provider', 'example', '--model-spec', 'model')
            self.assertEqual(result['task'], ident)
            self.assertEqual(result['metadata']['model_override'], pair('model'))
            self.assertEqual(self.override(ident), pair('model'))
        self.cli('check', '--generated', '--strict-evidence')

    def test_add_without_override_and_explicit_clear_store_no_null(self):
        initialize(self.root)
        self.invoke('add', '--title', 'Default')
        self.invoke('add', '--title', 'Default explicitly', '--clear-model')
        for task in Tracker(self.root).tasks.values():
            self.assertNotIn('model_override', task.metadata)

    def test_api_add_and_edit_copy_whole_pair_without_mutating_callers(self):
        initialize(self.root)
        request = pair('  café\r\n\ufeff${HOME} $(touch marker)\t ')
        before = deepcopy(request)
        add_task(self.root, title='One', model_override=request)
        self.assertEqual(request, before)
        request['spec'] = 'changed by caller'
        self.assertEqual(self.override(), before)
        changes = {'model_override': pair('replacement', 'another')}
        original = deepcopy(changes)
        edit_task(self.root, '01.01', changes=changes)
        self.assertEqual(changes, original)
        self.assertEqual(self.override(), original['model_override'])
        self.assertFalse((self.root / 'marker').exists())

    def test_edit_replaces_both_fields_together_and_keeps_other_metadata(self):
        self.setup_tasks()
        edit_task(self.root, '01.01', changes={'labels':['kept'], 'aliases':['first'], 'priority':7})
        self.invoke('edit', 'first', '--model-provider', 'example', '--model-spec', 'one')
        before = Tracker(self.root).tasks['01.01']
        self.invoke('edit', '01.01', '--model-provider', 'another', '--model-spec', 'two')
        after = Tracker(self.root).tasks['01.01']
        self.assertEqual(after.description, before.description)
        self.assertEqual(after.metadata, {**before.metadata, 'model_override':pair('two', 'another')})

    def test_clear_pair_and_clear_absence_are_byte_mtime_noops(self):
        self.setup_tasks()
        self.invoke('edit', '01.01', '--model-provider', 'example', '--model-spec', 'one')
        self.invoke('edit', '01.01', '--clear-model')
        self.assertNotIn('model_override', Tracker(self.root).tasks['01.01'].metadata)
        before = self.files()
        self.invoke('edit', '01.01', '--clear-model')
        self.assertEqual(before, self.files())
        edit_task(self.root, '01.01', changes={'model_override':None})
        self.assertEqual(before, self.files())

    def test_identical_pair_noop_preserves_noncanonical_metadata_spelling(self):
        self.setup_tasks()
        edit_task(self.root, '01.01', changes={'model_override':pair('café')})
        path = self.root / 'TASKS.md'
        text = path.read_text().replace('"provider": "example", "spec": "caf\\u00e9"',
                                       '"spec" : "café",  "provider" : "example"')
        path.write_bytes(text.encode())
        change_state(self.root, 'sync')
        before = self.files()
        self.invoke('edit', '01.01', '--model-provider', 'example', '--model-spec', 'café')
        self.assertEqual(self.files(), before)

    def test_inline_exact_unicode_controls_and_structure_do_not_escape_metadata(self):
        self.setup_tasks()
        spec = '\ufeff  café\u0301\r\nX\rY\n\t\x01\x7f\u202e${HOME} -->\n<!-- task: {} -->\n```\n '
        self.invoke('edit', '01.01', '--model-provider', 'example', '--model-spec', spec)
        self.assertEqual(self.override(), pair(spec))
        self.assertEqual(len(Tracker(self.root).tasks), 2)
        self.assertEqual(Tracker(self.root).tasks['01.01'].description, 'First acceptance criteria.')
        self.cli('check', '--generated')

    def test_explicit_batch_aliases_replace_and_clear_all_in_requested_order(self):
        self.setup_tasks()
        add_task(self.root, '01.03', title='Untouched')
        edit_task(self.root, '01.01', changes={'aliases':['first']})
        edit_task(self.root, '01.02', changes={'aliases':['second'], 'model_override':pair('old','other')})
        untouched = Tracker(self.root).tasks['01.03'].body
        state, done = (self.root/'task-state.json').read_bytes(), (self.root/'DONE.md').read_bytes()
        row = self.invoke('edit','second','--also','first','--model-provider','example','--model-spec','same')
        self.assertEqual(row['tasks'], ['01.02','01.01'])
        self.assertEqual([item['metadata']['model_override'] for item in row['items']], [pair('same')]*2)
        self.invoke('edit','first','--also','second','--clear-model')
        self.assertIsNone(self.override('01.01')); self.assertIsNone(self.override('01.02'))
        self.assertEqual(Tracker(self.root).tasks['01.03'].body, untouched)
        self.assertEqual((self.root/'task-state.json').read_bytes(), state)
        self.assertEqual((self.root/'DONE.md').read_bytes(), done)

    def test_invalid_batch_targets_reject_entire_set_and_preserve_model(self):
        self.setup_tasks()
        edit_task(self.root,'01.01',changes={'aliases':['first'],'model_override':pair('old')})
        remove_tasks(self.root,['01.02'])
        for target in ('99.99','01.02','first','*'):
            with self.subTest(target=target):
                before=self.files()
                self.invoke('edit','01.01','--also',target,'--model-provider','example','--model-spec','new',expected=2)
                self.assertEqual(self.files(),before)
                self.assertEqual(self.override(),pair('old'))

    def test_invalid_shared_field_never_publishes_valid_model_subset(self):
        self.setup_tasks(); before=self.files()
        self.invoke('edit','01.01','--also','01.02','--model-provider','example','--model-spec','valid',
                    '--requires','01.01',expected=2)
        self.assertEqual(before,self.files())
        self.assertIsNone(self.override())

    def test_batch_preview_reports_atomic_pair_before_after_without_writes(self):
        self.setup_tasks(); edit_task(self.root,'01.02',changes={'model_override':pair('old')})
        (self.root/'.task-state.lock').unlink()
        before=self.files(); directory_mtime=self.root.stat().st_mtime_ns
        row=self.invoke('edit','01.01','--also','01.02','--model-provider','example','--model-spec','new','--dry-run')
        self.assertEqual(row['fields']['01.01']['model_override'],{'before':None,'after':pair('new')})
        self.assertEqual(row['fields']['01.02']['model_override'],{'before':pair('old'),'after':pair('new')})
        self.assertEqual(row['eligibility_changes'],[])
        self.assertEqual(row['dependencies'],{'added':[],'removed':[]})
        self.assertFalse(row['event_identity_reserved'])
        self.assertFalse((self.root/'.task-state.lock').exists())
        self.assertEqual(directory_mtime,self.root.stat().st_mtime_ns)
        self.assertEqual(before,self.files())

    def test_preview_clear_and_noop_use_same_field_contract(self):
        self.setup_tasks();edit_task(self.root,'01.01',changes={'model_override':pair('old')})
        before=self.files()
        row=self.invoke('edit','01.01','--clear-model','--dry-run')
        self.assertEqual(row['fields']['01.01']['model_override'],{'before':pair('old'),'after':None})
        self.assertEqual(before,self.files())
        row=self.invoke('edit','01.01','--model-provider','example','--model-spec','old','--dry-run')
        self.assertEqual(row['fields'],{});self.assertFalse(any(f['changed'] for f in row['files']))
        self.assertEqual(before,self.files())

    def test_auto_add_preview_does_not_reserve_id_and_apply_revalidates(self):
        initialize(self.root); (self.root/'.task-state.lock').unlink();before=self.files()
        row=self.invoke('add','--title','Candidate','--model-provider','example','--model-spec','one','--dry-run')
        self.assertEqual(row['candidate_id'],'01.01')
        self.assertEqual(row['fields']['01.01']['model_override'],{'before':None,'after':pair('one')})
        self.assertEqual(before,self.files());self.assertFalse((self.root/'.task-state.lock').exists())
        add_task(self.root,title='Other writer')
        row=self.invoke('add','--title','Candidate','--model-provider','example','--model-spec','one')
        self.assertEqual(row['task'],'01.02')

    def test_invalid_spec_never_allocates_an_id_or_creates_lock(self):
        initialize(self.root); (self.root/'.task-state.lock').unlink();before=self.files()
        for spec in ('',' \n','\0','\ud800','x'*16385,'é'*8193):
            with self.subTest(spec=repr(spec[:10])),mock.patch('queuetie.allocation.allocate_id') as alloc:
                self.invoke('add','--title','Invalid','--model-provider','example','--model-spec',spec,expected=2)
                alloc.assert_not_called()
                self.assertEqual(before,self.files());self.assertFalse((self.root/'.task-state.lock').exists())
        row=self.invoke('add','--title','Good','--model-provider','example','--model-spec','ok')
        self.assertEqual(row['task'],'01.01')

    def test_native_api_rejects_partial_pairs_and_independent_fields_without_writes(self):
        self.setup_tasks();before=self.files()
        for request in ({'provider':'example'},{'spec':'x'},{'provider':'example','spec':'x','extra':1},False,[],pair(provider='Bad')):
            with self.subTest(request=request):
                with self.assertRaises(TaskError):add_task(self.root,title='Invalid',model_override=request)
                with self.assertRaises(TaskError):edit_task(self.root,'01.01',changes={'model_override':request})
                self.assertEqual(before,self.files())
        for changes in ({'provider':'example'},{'model_spec':'x'}):
            with self.assertRaises(TaskError):edit_task(self.root,'01.01',changes=changes)
        self.assertEqual(before,self.files())

    def test_incomplete_conflicting_repeated_options_fail_before_input_or_editor(self):
        self.setup_tasks()
        cases=[['--model-provider','example'],['--model-spec','x'],['--model-spec-file','-'],
               ['--clear-model','--model-provider','example'],
               ['--model-provider','example','--model-spec','x','--model-spec-file','-'],
               ['--model-provider','example','--model-spec-file','-','--description-file','-'],
               ['--model-provider','example','--model-provider','another','--model-spec','x'],
               ['--model-provider','example','--model-spec','x','--model-spec','y'],
               ['--model-provider','example','--model-spec','','--model-spec','y'],
               ['--model-provider','example','--model-spec-file','-','--model-spec-file','-'],
               ['--clear-model','--clear-model'],['--clear-model','--model-spec','x']]
        for options in cases:
            with self.subTest(options=options):
                before=self.files();stream=mock.Mock();stream.buffer=stream
                with mock.patch('queuetie.authoring.prepare_editor') as editor:
                    row=self.invoke('edit','01.01',*options,expected=2,stdin=stream)
                    self.assertEqual(row['code'],'invalid_arguments')
                    stream.read.assert_not_called();editor.assert_not_called()
                self.assertEqual(before,self.files())

    def test_invalid_model_and_unsupported_editor_modes_never_launch_editor(self):
        self.setup_tasks()
        cases=[['--model-provider','Bad','--model-spec-file','-','--editor'],
               ['--model-provider','example','--model-spec',' ','--editor'],
               ['--model-provider','example','--model-spec','x','--editor','--dry-run'],
               ['--model-provider','example','--model-spec','x','--editor','--also','01.02']]
        for options in cases:
            stream=mock.Mock();stream.buffer=stream
            with self.subTest(options=options),mock.patch('queuetie.authoring.prepare_editor') as editor:
                self.invoke('edit','01.01',*options,expected=2,stdin=stream)
                editor.assert_not_called();stream.read.assert_not_called()

    def test_sequence_containers_reject_all_model_options_before_stdin(self):
        self.setup_tasks();change_sequence(self.root,'add','work',title='Work',items=['01.01','01.02'])
        for command in ('add','edit'):
            for flags in (['--clear-model'],['--model-provider','example','--model-spec-file','-']):
                before=self.files();stream=mock.Mock();stream.buffer=stream
                self.invoke(command,'--sequence','work','--title','Work',*flags,expected=2,stdin=stream)
                stream.read.assert_not_called();self.assertEqual(before,self.files())

    def test_gate_and_child_requests_are_local_not_inherited(self):
        self.setup_tasks();edit_task(self.root,'01.01',changes={'model_override':pair('parent')})
        add_task(self.root,'01.01.1',title='Child',parent='01.01')
        self.invoke('add','G01.1','--title','Gate','--model-provider','example','--model-spec','gate')
        self.assertIsNone(self.override('01.01.1'))
        self.assertEqual(self.override('G01.1'),pair('gate'))

    def test_completed_and_active_tasks_can_change_request_without_scheduling_change(self):
        self.setup_tasks();done_task(self.root,'01.01',no_message=True)
        change_state(self.root,'select',ident='01.02')
        before=Tracker(self.root); state=(self.root/'task-state.json').read_bytes();done=(self.root/'DONE.md').read_bytes()
        self.invoke('edit','01.01','--also','01.02','--model-provider','example','--model-spec','opaque')
        after=Tracker(self.root)
        self.assertEqual(before.edges,after.edges);self.assertEqual(before.done,after.done)
        self.assertEqual(before.active(),after.active())
        self.assertEqual((self.root/'task-state.json').read_bytes(),state)
        self.assertEqual((self.root/'DONE.md').read_bytes(),done)

    def test_description_inline_file_edits_preserve_override(self):
        self.setup_tasks();edit_task(self.root,'01.01',changes={'model_override':pair('old')})
        self.invoke('edit','01.01','--description','New prose')
        desc=self.root/'description.md';desc.write_bytes(b'File prose\r\n')
        self.invoke('edit','01.01','--description-file',str(desc))
        self.assertEqual(self.override(),pair('old'))
        self.assertEqual(Tracker(self.root).tasks['01.01'].description,'File prose')

    def test_unrelated_crlf_source_bytes_and_modes_survive_authoring(self):
        self.setup_tasks();path=self.root/'TASKS.md'
        path.write_bytes(path.read_bytes().replace(b'\n',b'\r\n'));path.chmod(0o640);change_state(self.root,'sync')
        original=Tracker(self.root);old=original.tasks['01.01'];other=original.tasks['01.02'].body
        spec='x\nY\rZ\r\n  '
        self.invoke('edit','01.01','--model-provider','example','--model-spec',spec)
        after=Tracker(self.root);new=after.tasks['01.01']
        self.assertEqual(after.catalogue_text[:new.metadata_start],original.catalogue_text[:old.metadata_start])
        self.assertEqual(after.catalogue_text[new.metadata_end:],original.catalogue_text[old.metadata_end:])
        self.assertEqual(after.tasks['01.02'].body,other)
        self.assertEqual(path.stat().st_mode&0o777,0o640)
        self.assertEqual(self.override(),pair(spec))

    def test_structural_authoring_does_not_execute_provider_named_files(self):
        self.setup_tasks();plugins=self.root/'.queuetie/providers';plugins.mkdir(parents=True)
        marker=self.root/'executed'
        (plugins/'example.py').write_text(f'from pathlib import Path\nPath({str(marker)!r}).touch()\nraise RuntimeError("not trusted")\n')
        self.invoke('edit','01.01','--model-provider','example','--model-spec','opaque')
        self.invoke('edit','01.01','--model-provider','missing','--model-spec','still opaque')
        self.assertFalse(marker.exists());self.assertEqual(self.override(),pair('still opaque','missing'))


class ModelInputTests(ProductCase):
    invoke = ModelAuthoringTests.invoke
    override = ModelAuthoringTests.override
    def test_file_and_stdin_match_inline_including_bom_and_mixed_newlines(self):
        self.setup_tasks();spec='\ufeff  café\r\nline\rlast\n\t  '
        path=self.root/'model spec.txt';path.write_bytes(spec.encode())
        self.invoke('edit','01.01','--model-provider','example','--model-spec-file',str(path))
        self.assertEqual(self.override(),pair(spec))
        self.invoke('edit','01.02','--model-provider','example','--model-spec-file','-',stdin=io.BytesIO(spec.encode()))
        self.assertEqual(self.override('01.02'),pair(spec))
        before=self.files()
        self.invoke('edit','01.01','--model-provider','example','--model-spec',spec)
        self.assertEqual(before,self.files())

    def test_literal_dash_filename_relative_path_and_root_are_unambiguous(self):
        self.setup_tasks();path=self.root/'-';path.write_bytes(b'file not stdin\n')
        with mock.patch('sys.stdin',io.BytesIO(b'wrong')):
            captured=capture_model_input(self.root,provider='example',spec_file=path)
            self.assertEqual(captured.value,pair('file not stdin\n'))
        self.invoke('edit','01.01','--model-provider','example','--model-spec-file',str(path))
        result=subprocess.run([sys.executable,'-m','queuetie','--root',str(self.root),'edit','01.02',
                              '--model-provider','example','--model-spec-file','./-','--json'],cwd=self.root,
                             env=dict(os.environ,PYTHONPATH=str(ROOT/'src')),input=b'wrong',capture_output=True,timeout=20)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(self.override('01.02'),pair('file not stdin\n'))

    def test_distinct_model_and_description_sources_allow_one_stdin_consumer(self):
        self.setup_tasks();model=self.root/'model.txt';model.write_bytes(b'model\r\n')
        self.invoke('edit','01.01','--model-provider','example','--model-spec-file',str(model),
                    '--description-file','-',stdin=io.BytesIO(b'description\n'))
        self.assertEqual(self.override(),pair('model\r\n'))
        self.assertEqual(Tracker(self.root).tasks['01.01'].description,'description')
        desc=self.root/'description.txt';desc.write_bytes(b'other description')
        self.invoke('edit','01.02','--model-provider','example','--model-spec-file','-',
                    '--description-file',str(desc),stdin=io.BytesIO(b'other model\n'))
        self.assertEqual(self.override('01.02'),pair('other model\n'))

    def test_invalid_file_and_stdin_contents_publish_nothing(self):
        self.setup_tasks();path=self.root/'spec.txt'
        for raw in (b'',b' \r\n',b'\xff',b'x\0',b'\xed\xa0\x80',b'x'*16385,'é'.encode()*8193):
            with self.subTest(raw=repr(raw[:10])):
                path.write_bytes(raw);before=self.files()
                error=self.invoke('edit','01.01','--model-provider','example','--model-spec-file',str(path),expected=2)
                self.assertEqual(error['code'],'invalid_data')
                self.assertEqual(self.files(),before)
                error=self.invoke('edit','01.01','--model-provider','example','--model-spec-file','-',stdin=io.BytesIO(raw),expected=2)
                self.assertEqual(error['code'],'invalid_data')
                self.assertEqual(self.files(),before)

    def test_byte_boundary_limits_binary_and_text_only_streams(self):
        initialize(self.root)
        for text in ('x'*16384,'é'*8192,'🧠'*4096,'<'*16384):
            for stream in (io.BytesIO(text.encode()),io.StringIO(text)):
                with self.subTest(width=len(text)),mock.patch('sys.stdin',stream):
                    value=capture_model_input(self.root,provider='example',spec_file='-')
                    self.assertEqual(value.value,pair(text))
        with mock.patch('sys.stdin',io.StringIO('é'*8193)),self.assertRaisesRegex(TaskError,'16384'):
            capture_model_input(self.root,provider='example',spec_file='-')

    def test_bounded_capture_stops_at_limit_plus_one_without_draining_stream(self):
        initialize(self.root);stream=io.BytesIO(b'x'*1000000)
        with mock.patch('sys.stdin',stream),self.assertRaisesRegex(TaskError,'16384'):
            capture_model_input(self.root,provider='example',spec_file='-')
        self.assertEqual(stream.tell(),16385);self.assertFalse(stream.closed)

    def test_short_reads_including_split_utf8_are_joined_before_decoding(self):
        initialize(self.root);chunks=iter([b'\xef',b'\xbb\xbf',b'caf\xc3',b'\xa9\r',b'\n',b''])
        stream=mock.Mock();stream.buffer=stream;stream.read.side_effect=lambda n:next(chunks)
        with mock.patch('sys.stdin',stream):captured=capture_model_input(self.root,provider='example',spec_file='-')
        self.assertEqual(captured.value,pair('\ufeffcafé\r\n'))
        self.assertEqual([call.args[0] for call in stream.read.call_args_list],[16385,16384,16382,16378,16376,16375])
        captured.validate(Config.load(self.root));captured.validate(Config.load(self.root))
        self.assertEqual(stream.read.call_count,6)

    def test_capture_once_is_reused_for_batch_and_validation(self):
        self.setup_tasks();stream=io.BytesIO(b'one request\n')
        with mock.patch('sys.stdin',stream):
            captured=capture_model_input(self.root,provider='example',spec_file='-')
        stream.close()
        edit_task(self.root,'01.01',also=['01.02'],_model_input=captured)
        self.assertEqual(self.override(),pair('one request\n'))
        self.assertEqual(self.override('01.02'),pair('one request\n'))
        value=captured.value;value['spec']='cannot mutate capture'
        self.assertEqual(captured.value,pair('one request\n'))

    def test_unavailable_broken_closed_and_invalid_streams_have_clean_errors(self):
        self.setup_tasks();closed=io.BytesIO(b'closed');closed.close()
        broken=mock.Mock();broken.buffer=broken;broken.read.side_effect=OSError('broken source')
        invalid=mock.Mock();invalid.buffer=invalid;invalid.read.return_value=None
        changing=mock.Mock();changing.buffer=changing;changing.read.side_effect=[b'first','second']
        for stream in (None,closed,broken,invalid,changing):
            with self.subTest(stream=type(stream).__name__):
                before=self.files()
                with mock.patch('sys.stdin',stream),self.assertRaises(TaskError):
                    capture_model_input(self.root,provider='example',spec_file='-')
                self.assertEqual(before,self.files())

    def test_missing_directory_fifo_and_managed_alias_files_fail_without_writes(self):
        self.setup_tasks();fifo=self.root/'pipe';os.mkfifo(fifo)
        symlink=self.root/'managed-link';symlink.symlink_to(self.root/'TASKS.md')
        hard=self.root/'managed-hard';os.link(self.root/'DONE.md',hard)
        for path in (self.root/'missing',self.root,fifo,self.root/'TASKS.md',symlink,hard):
            with self.subTest(path=path):
                before=self.files()
                self.invoke('edit','01.01','--model-provider','example','--model-spec-file',str(path),expected=2)
                self.assertEqual(before,self.files())

    def test_external_file_content_is_not_reread_during_apply(self):
        self.setup_tasks();path=self.root/'spec';path.write_bytes(b'captured')
        captured=capture_model_input(self.root,provider='example',spec_file=path)
        path.write_bytes(b'changed after capture')
        edit_task(self.root,'01.01',_model_input=captured)
        self.assertEqual(self.override(),pair('captured'))

    def test_changed_configuration_and_rebound_managed_input_abort(self):
        self.setup_tasks();path=self.root/'spec';path.write_bytes(b'captured')
        captured=capture_model_input(self.root,provider='example',spec_file=path)
        config=self.root/'queuetie.toml';config.write_bytes(config.read_bytes()+b'\n# changed\n')
        before=self.files()
        with self.assertRaisesRegex(TaskError,'configuration changed'):edit_task(self.root,'01.01',_model_input=captured)
        self.assertEqual(before,self.files())
        captured=capture_model_input(self.root,provider='example',spec_file=path)
        path.unlink();path.symlink_to(self.root/'TASKS.md');before=self.files()
        with self.assertRaisesRegex(TaskError,'separate'):edit_task(self.root,'01.01',_model_input=captured)
        self.assertEqual(before,self.files())

    def test_file_preview_captures_once_without_lock_or_identity_reservation(self):
        self.setup_tasks();stream=io.BytesIO(b'preview request\n')
        (self.root/'.task-state.lock').unlink();before=self.files()
        row=self.invoke('add','--title','Preview','--model-provider','example','--model-spec-file','-',
                        '--dry-run',stdin=stream)
        self.assertEqual(row['fields']['01.03']['model_override']['after'],pair('preview request\n'))
        self.assertEqual(stream.tell(),len(b'preview request\n'))
        self.assertEqual(self.files(),before);self.assertFalse((self.root/'.task-state.lock').exists())

    def test_slow_stdin_does_not_hold_writer_lock_or_lose_unrelated_edit(self):
        self.setup_tasks()
        code='''
import os, sys
from queuetie.cli import main
class Input:
    first = True
    @property
    def buffer(self): return self
    def read(self, size):
        if self.first:
            os.write(2, b'READING\\n')
            self.first = False
        return sys.__stdin__.buffer.read(size)
sys.stdin=Input()
raise SystemExit(main(['edit','01.01','--model-provider','example','--model-spec-file','-','--json']))
'''
        child=subprocess.Popen([sys.executable,'-c',code],cwd=self.root,env=dict(os.environ,PYTHONPATH=str(ROOT/'src')),
                               stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        try:
            with selectors.DefaultSelector() as selector:
                selector.register(child.stderr,selectors.EVENT_READ)
                self.assertTrue(selector.select(15),'reader did not reach input barrier')
            self.assertEqual(child.stderr.readline(),b'READING\n')
            self.cli('edit','01.02','--title','Independent writer finished')
            out,err=child.communicate(b'captured request\r\n',timeout=30)
            self.assertEqual(child.returncode,0,out+err)
            self.assertEqual(json.loads(out)['data']['metadata']['model_override'],pair('captured request\r\n'))
        finally:
            if child.poll() is None:child.kill()
            child.communicate()
        self.assertEqual(Tracker(self.root).tasks['01.02'].title,'Independent writer finished')


class ModelEditorTests(ProductCase):
    override = ModelAuthoringTests.override

    def setUp(self):
        super().setUp()
        self.case=self.root/'editor-case.json'
        self.env=dict(os.environ,PYTHONPATH=str(ROOT/'src'))
        self.env.pop('VISUAL',None)
        self.env['EDITOR']=shlex.join([sys.executable,str(ROOT/'tests/fake_editor.py'),str(self.case)])

    def editor(self, args, case, *, expected=0, raw=b''):
        self.case.write_text(json.dumps(case))
        result=subprocess.run([sys.executable,'-m','queuetie',*args,'--editor','--json'],cwd=self.root,
                              env=self.env,input=raw,capture_output=True,timeout=30)
        self.assertEqual(result.returncode,expected,result.stdout+result.stderr)
        self.assertNotIn(b'Traceback',result.stderr)
        if result.returncode:
            self.assertEqual(result.stdout,b'')
            data=json.loads(result.stderr)['error']
            draft=data['details'].get('draft_path')
            if draft:self.addCleanup(shutil.rmtree,Path(draft).parent,True)
            return data
        return json.loads(result.stdout)['data']

    def test_editor_add_and_alias_edit_apply_description_with_whole_pair(self):
        initialize(self.root)
        row=self.editor(['add','--title','Task','--aliases','first','--model-provider','example','--model-spec','one'],
                        {'text':'Editor description.\n'})
        self.assertEqual(row['metadata']['model_override'],pair('one'))
        self.assertEqual(row['description'],'Editor description.')
        row=self.editor(['edit','first','--model-provider','other','--model-spec','two'],{'text':'Revised prose.'})
        self.assertEqual(row['task'],'01.01');self.assertEqual(self.override(),pair('two','other'))
        self.assertEqual(row['description'],'Revised prose.')

    def test_editor_preserves_or_explicitly_clears_override(self):
        self.setup_tasks();edit_task(self.root,'01.01',changes={'model_override':pair('keep')})
        self.editor(['edit','01.01'],{'text':'Prose changed.'})
        self.assertEqual(self.override(),pair('keep'))
        self.editor(['edit','01.01','--clear-model'],{'text':'Prose again.'})
        self.assertIsNone(self.override())

    def test_unchanged_editor_and_pair_is_genuine_noop(self):
        self.setup_tasks();edit_task(self.root,'01.01',changes={'model_override':pair('keep')})
        managed=lambda:{p:(p.read_bytes(),p.stat().st_mtime_ns) for p in Config.load(self.root).managed_paths() if p.is_file()}
        before=managed()
        self.editor(['edit','01.01','--model-provider','example','--model-spec','keep'],{})
        self.assertEqual(managed(),before)

    def test_model_file_is_captured_before_editor_not_resampled_afterward(self):
        self.setup_tasks();path=self.root/'model.txt';path.write_bytes(b'original\r\n')
        command=[sys.executable,'-c',f'from pathlib import Path; Path({str(path)!r}).write_bytes(b"changed")']
        self.editor(['edit','01.01','--model-provider','example','--model-spec-file',str(path)],
                    {'text':'Authored prose.','commands':[command]})
        self.assertEqual(self.override(),pair('original\r\n'))
        self.assertEqual(path.read_bytes(),b'changed')

    def test_model_stdin_is_captured_before_description_editor(self):
        self.setup_tasks()
        self.editor(['edit','01.01','--model-provider','example','--model-spec-file','-'],
                    {'text':'Authored.'},raw='\ufeff café\r\n '.encode())
        self.assertEqual(self.override(),pair('\ufeff café\r\n '))

    def test_editor_failure_or_invalid_description_never_publishes_pair(self):
        self.setup_tasks();edit_task(self.root,'01.01',changes={'model_override':pair('old')})
        for case in ({'text':'Draft','exit':1},{'text':'<!-- task: {} -->'}):
            before=(self.root/'TASKS.md').read_bytes()
            row=self.editor(['edit','01.01','--model-provider','example','--model-spec','new'],case,expected=2)
            self.assertIn('draft_path',row['details'])
            self.assertEqual((self.root/'TASKS.md').read_bytes(),before)
            self.assertEqual(self.override(),pair('old'))

    def test_concurrent_model_target_change_conflicts_and_retains_draft(self):
        self.setup_tasks()
        command=[sys.executable,'-m','queuetie','edit','01.01','--model-provider','other','--model-spec','concurrent']
        row=self.editor(['edit','01.01','--model-provider','example','--model-spec','authored'],
                        {'text':'Authored prose.','commands':[command]},expected=2)
        self.assertEqual(row['code'],'conflict')
        self.assertEqual(self.override(),pair('concurrent','other'))
        self.assertEqual(Path(row['details']['draft_path']).read_text(),'Authored prose.')

    def test_config_change_during_editor_refuses_captured_spec_and_add(self):
        initialize(self.root);path=self.root/'model';path.write_bytes(b'captured')
        config=self.root/'queuetie.toml'
        command=[sys.executable,'-c',f'from pathlib import Path; p=Path({str(config)!r}); p.write_bytes(p.read_bytes()+b"\\n# changed\\n")']
        row=self.editor(['add','--title','Not published','--model-provider','example','--model-spec-file',str(path)],
                        {'text':'Draft','commands':[command]},expected=2)
        self.assertEqual(row['code'],'conflict');self.assertEqual(len(Tracker(self.root).tasks),0)
        self.assertIn('draft_path',row['details'])


class ModelCompletionTests(ProductCase):
    def test_parser_flags_are_suggested_but_not_on_sequence_containers(self):
        with mock.patch('queuetie.shell_completion.Tracker',side_effect=AssertionError('must not read project')):
            for command in ('add','edit'):
                self.assertEqual(suggest([command,'--model-']),['--model-provider','--model-spec','--model-spec-file','--model-validation'])
                self.assertEqual(suggest([command,'--clear-m']),['--clear-model'])
                self.assertEqual(suggest([command,'--sequence','work','--model-']),[])
                self.assertEqual(suggest([command,'--sequence','work','--clear-m']),[])
                self.assertEqual(suggest([command,'--model-provider','']),['claude','codex','deepseek','grok','kimi'])

    def test_bash_model_file_completion_with_spaces_and_equals_is_read_only(self):
        path=self.root/'model spec.txt';path.write_text('opaque')
        script='source "$1"; shift; COMP_WORDS=("$@"); COMP_CWORD=$((${#COMP_WORDS[@]}-1)); _queuetie_complete; printf "%s\\0" "${COMPREPLY[@]}"'
        for words in (['--model-spec-file','model'],['--model-spec-file=model']):
            before=self.files()
            result=subprocess.run(['bash','--noprofile','--norc','-c',script,'completion',
                                   str(ROOT/'src/queuetie/shell/queuetie.bash'),'queuetie','edit','01.01',*words],
                                  cwd=self.root,env=dict(os.environ,QUEUETIE_COMPLETION_PYTHON=sys.executable),
                                  capture_output=True,timeout=15)
            self.assertEqual(result.returncode,0,result.stderr)
            expected=('' if len(words)==2 else '--model-spec-file=')+'model spec.txt'
            self.assertIn(expected.encode(),result.stdout.split(b'\0'))
            self.assertEqual(before,self.files())

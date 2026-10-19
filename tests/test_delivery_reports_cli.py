"""Native CLI and generated delivery views share the detached reading report."""
import json
from unittest import mock

import test_delivery_reports as support
from disposition_storage_support import managed
from queuetie.errors import TaskError
from queuetie.operations import add_task, change_state, done_task
from queuetie.release_ops import change_release
from queuetie.shell_completion import suggest
from queuetie.storage import atomic_write
from queuetie.tracker import Tracker
from queuetie.validation import check_project
from test_product import ProductCase


class DeliveryReportCliTests(ProductCase):
    world=support.DeliveryReportTests.world
    accept=support.DeliveryReportTests.accept

    def test_native_authoring_preview_apply_and_filtered_reports_match_callable(self):
        self.world();path=self.root/'commitments.json'
        path.write_text(json.dumps([{'task':'01.01','milestone':'alpha'}]),encoding='utf-8')
        operands=('add','--release','v0','--title','Version zero','--gate','G45.1','--convert-gate',
                  '--commitments-file',str(path),'--requires','G42.1')
        before=managed(self.root)
        preview=json.loads(self.cli(*operands,'--dry-run','--json').stdout)['data']
        _,called=change_release(self.root,'add','v0',title='Version zero',gate='G45.1',convert_gate=True,
            commitments_file=path,requires=['G42.1'],dry_run=True)
        self.assertEqual(preview,called);self.assertEqual(before,managed(self.root))
        self.cli(*operands,'--expected-revision',preview['revision'])
        for mode,ident in (('--release','v1'),('--milestone','alpha')):
            native=json.loads(self.cli('status',mode,ident,'--label','visible','--limit','1','--json').stdout)['data']
            tracker=Tracker(self.root)
            called=(tracker.release_status if mode=='--release' else tracker.milestone_status)(ident,labels=['visible'],limit=1)
            self.assertEqual(native,called)
            self.assertTrue(any(r['task']=='09.01' for r in native['blockers']))
        self.assertEqual(json.loads(self.cli('status','--delivery','--json').stdout)['data'],Tracker(self.root).delivery_status())
        self.cli('check','--generated','--strict-evidence')

    def test_hostile_text_is_safe_and_generated_report_matches_read_only_cli(self):
        self.world()
        hostile='Hostile ``` <script> & \u202e\x1b[31m café'
        change_release(self.root,'edit','v1',title=hostile,description='```\n<script>\n```')
        config=self.root/'queuetie.toml'
        atomic_write(config,config.read_text()+'\n[views]\ndelivery="views/Delivery [all].md"\n')
        change_state(self.root,'sync');tracker=Tracker(self.root)
        path=self.root/'views/Delivery [all].md';text=path.read_text()
        self.assertNotIn('<script>',text);self.assertNotIn('\u202e',text);self.assertNotIn('\x1b',text)
        self.assertIn('\\u202e',text)
        projected=json.loads(text.split('```json\n',1)[1].split('\n```',1)[0])
        self.assertEqual(projected,tracker.delivery_status())
        before=self.files()
        self.cli('status','--release','v1');self.cli('status','--delivery','--limit','1','--json')
        self.cli('check','--generated','--strict-evidence')
        self.assertEqual(before,self.files())
        human=self.cli('status','--release','v1').stdout
        self.assertNotIn('\u202e',human);self.assertNotIn('\x1b',human)

    def test_generated_report_recovers_after_authoritative_write_without_accepting(self):
        self.world();config=self.root/'queuetie.toml'
        atomic_write(config,config.read_text()+'\n[views]\ndelivery="Delivery.md"\n')
        change_state(self.root,'sync');original=atomic_write
        def write(path,text):
            if path.name=='Delivery.md':raise OSError('derived view interrupted')
            return original(path,text)
        with mock.patch('queuetie.operations.atomic_write',side_effect=write):
            with self.assertRaises(OSError):change_release(self.root,'edit','v1',title='Published release title')
        self.assertEqual(Tracker(self.root).releases['v1'].title,'Published release title')
        with self.assertRaises(TaskError):check_project(Tracker(self.root),generated=True)
        change_state(self.root,'sync')
        self.assertFalse(Tracker(self.root).release_status('v1')['acceptance']['accepted'])
        check_project(Tracker(self.root),generated=True,strict_evidence=True)

    def test_invalid_native_combinations_and_completion_without_evidence_refuse(self):
        self.world();before=managed(self.root)
        for args in [('status','--release','v1','--sequence'),('status','--delivery','v1'),
                     ('edit','--release','v1','--items','01.01'),('status','--release','v1','--history'),
                     ('add','03.01','--title','Task','--commitments-file','missing.json'),
                     ('status','--release','v1','--limit','0')]:
            self.cli(*args,expected=2)
            self.assertEqual(before,managed(self.root))
        self.cli('done','G44.1','--no-message',expected=2)
        self.assertEqual(before,managed(self.root))

    def test_completion_candidates_address_releases_and_scope_filters(self):
        self.world();root=['--root',str(self.root)]
        self.assertEqual(suggest([*root,'status','--release','v']),['v1'])
        flags=suggest([*root,'status','--milestone','alpha','--'])
        self.assertIn('--label',flags);self.assertIn('--limit',flags);self.assertNotIn('--history',flags)
        self.assertIn('--commitments-file',suggest([*root,'edit','--release','v1','--']))

    def test_appended_release_preserves_existing_crlf_and_trailing_source_bytes(self):
        self.world();path=self.root/'TASKS.md'
        original=(path.read_text()+'\n\n\n').replace('\n','\r\n').encode('utf-8')
        atomic_write(path,original.decode('utf-8'));change_state(self.root,'sync')
        change_release(self.root,'add','v0',title='Version café',gate='G45.1',convert_gate=True,commitments=[])
        self.assertTrue(path.read_bytes().startswith(original))
        self.assertNotIn(b'\n',path.read_bytes().replace(b'\r\n',b''))
        check_project(Tracker(self.root),generated=True,strict_evidence=True)

    def test_release_completion_recovers_the_native_snapshot_and_cycle_once(self):
        self.world(complete=True)
        change_release(self.root,'edit','v1',requires=['G42.1','G43.1'])
        def write(path,text):
            atomic_write(path,text)
            if path.name=='DONE.md':raise OSError('interrupt after acceptance evidence')
        with mock.patch('queuetie.operations.atomic_write',side_effect=write):
            with self.assertRaises(OSError):done_task(self.root,'G44.1',message='Verified release')
        state=json.loads((self.root/'task-state.json').read_text())
        snapshot=state['pending_completion']['acceptance']
        self.assertEqual(snapshot['schema'],2)
        change_state(self.root,'sync')
        tracker=Tracker(self.root)
        self.assertEqual(tracker.release_status('v1')['acceptance']['snapshot'],snapshot)
        cycle=tracker.state['completions']['G44.1'][0]['cycle']
        done_task(self.root,'G44.1',message='Verified release')
        tracker=Tracker(self.root)
        self.assertEqual([r['cycle'] for r in tracker.state['completions']['G44.1']],[cycle])
        check_project(tracker,generated=True,strict_evidence=True)

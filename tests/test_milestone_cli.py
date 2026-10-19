"""Native CLI/callable parity and authoring refusals for delivery milestones."""
from __future__ import annotations

import json
from queuetie.milestone_ops import change_milestone
from queuetie.operations import add_task, initialize
from queuetie.shell_completion import suggest
from queuetie.tracker import Tracker
from test_product import ProductCase


class MilestoneCliTests(ProductCase):
    def setup(self):
        initialize(self.root)
        add_task(self.root,'01.01',title='First',aliases=['first'])
        add_task(self.root,'02.01',title='Independent')
        add_task(self.root,'G42.1',title='Accept')

    def test_native_roundtrip_preview_apply_inspect_and_callable_parity(self):
        self.setup()
        operands=('add','--milestone','feature','--title','Feature','--gate','G42.1',
                  '--convert-gate','--items','02.01','first')
        before=self.files()
        preview=json.loads(self.cli(*operands,'--dry-run','--json').stdout)['data']
        self.assertEqual(before,self.files())
        _,called=change_milestone(self.root,'add','feature',title='Feature',gate='G42.1',convert_gate=True,
                                 items=['02.01','first'],dry_run=True)
        self.assertEqual(preview,called)
        self.cli(*operands,'--expected-revision',preview['revision'],'--json')
        detail=json.loads(self.cli('status','--milestone','feature','--json').stdout)['data']
        self.assertEqual(detail,Tracker(self.root).milestone_status('feature'))
        self.assertEqual(detail['items'],['01.01','02.01'])
        self.assertFalse(detail['gate']['complete'])
        self.cli('edit','--milestone','feature','--ownership','required')
        self.cli('add','03.01','--title','Assigned','--in-milestone','feature')
        self.cli('add','03.02','--title','Idea','--disposition','unplanned')
        self.cli('status','--milestone')
        self.cli('check','--generated','--strict-evidence')

    def test_invalid_combinations_have_no_side_effects(self):
        self.setup(); before=self.files()
        for args in [('add','--milestone','feature','--title','Feature','--sequence'),
                     ('edit','--milestone','feature','--editor'),
                     ('add','--milestone','feature','--title','Feature','--unit','joint'),
                     ('status','--milestone','--all'),('edit','01.01','--gate','G42.1'),
                     ('add','03.01','--title','Idea','--disposition','unplanned','--in-milestone','feature')]:
            with self.subTest(args=args):
                self.cli(*args,expected=2)
                self.assertEqual(before,self.files())

    def test_file_input_and_safe_human_output(self):
        self.setup()
        description=self.root/'scope.md'; description.write_text('Unicode café 雪\n\nRetain scope.')
        self.cli('add','--milestone','feature','--title','Feature\u202e','--gate','G42.1','--convert-gate',
                 '--items','01.01','02.01','--description-file',str(description))
        human=self.cli('status','--milestone','feature').stdout
        self.assertIn('\\u202e',human)
        self.assertNotIn('\u202e',human)
        self.assertEqual(Tracker(self.root).milestones['feature'].description,description.read_text())

    def test_completion_candidates_share_native_milestone_selector(self):
        self.setup()
        change_milestone(self.root,'add','feature',title='Feature',gate='G42.1',convert_gate=True,
                         items=['01.01','02.01'])
        root=['--root',str(self.root)]
        self.assertEqual(suggest([*root,'status','--milestone','f']),['feature'])
        self.assertEqual(suggest([*root,'add','03.01','--in-milestone','f']),['feature'])
        flags=suggest([*root,'edit','--milestone','feature','--'])
        self.assertIn('--items',flags)
        self.assertNotIn('--unit',flags)

    def test_concurrent_planned_captures_preserve_all_milestone_members(self):
        from concurrent.futures import ThreadPoolExecutor
        self.setup()
        change_milestone(self.root,'add','feature',title='Feature',gate='G42.1',convert_gate=True,
                         items=['01.01','02.01'],ownership='required')
        def capture(ident):
            return self.cli('add',ident,'--title',ident,'--in-milestone','feature','--json')
        with ThreadPoolExecutor(max_workers=2) as workers:
            results=list(workers.map(capture,['03.01','03.02']))
        self.assertTrue(all(json.loads(result.stdout)['ok'] for result in results))
        self.assertEqual(Tracker(self.root).milestone_status('feature')['items'],['01.01','02.01','03.01','03.02'])
        self.cli('check','--generated','--strict-evidence')

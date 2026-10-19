"""Native scoped acceptance, shared previews and concurrent exact retries."""
from concurrent.futures import ThreadPoolExecutor
import json

from queuetie.journal import read_journal
from queuetie.milestone_ops import change_milestone
from queuetie.operations import add_task, done_task, initialize
from queuetie.tracker import Tracker
from test_product import ProductCase


class MilestoneAcceptanceCliTests(ProductCase):
    def setup_scope(self):
        initialize(self.root)
        add_task(self.root, '01.01', title='Implementation')
        add_task(self.root, 'G42.1', title='Acceptance', aliases=['accept-feature'])
        change_milestone(self.root, 'add', 'feature', title='Feature', items=['01.01'], gate='G42.1',
                         convert_gate=True, description='Review café 雪 <contract> & controls\u202e.')
        done_task(self.root, '01.01', message='Member verified.')

    def test_native_roundtrip_preview_and_callable_share_acceptance(self):
        self.setup_scope()
        before = self.files()
        called = done_task(self.root, 'G42.1', message='Accepted.', dry_run=True).preview['completion']['acceptance']
        preview = json.loads(self.cli('done','accept-feature','-m','Accepted.','--dry-run','--json').stdout)['data']
        self.assertEqual(preview['completion']['acceptance'], called)
        self.assertEqual(before, self.files())
        self.cli('done','accept-feature','-m','Accepted.','--expected-acceptance',called['revision'],'--json')
        status = json.loads(self.cli('status','--milestone','feature','--json').stdout)['data']
        self.assertTrue(status['acceptance']['accepted'])
        history = json.loads(self.cli('status','G42.1','--history','--json').stdout)['data']
        self.assertEqual(history['history'][-1]['acceptance'], status['acceptance']['snapshot'])
        human = self.cli('status','G42.1','--history').stdout
        self.assertIn('Accepted scope:', human)
        self.assertIn('\\u202e', human)
        self.assertNotIn('\u202e', human)
        self.cli('check','--generated','--strict-evidence')

    def test_concurrent_cli_writers_share_one_cycle_and_snapshot(self):
        self.setup_scope()
        preview = json.loads(self.cli('done','G42.1','-m','Concurrent acceptance.','--dry-run','--json').stdout)['data']
        revision = preview['completion']['acceptance']['revision']
        def complete(_):
            return self.cli('done','G42.1','-m','Concurrent acceptance.','--expected-acceptance',revision,'--json')
        with ThreadPoolExecutor(max_workers=3) as workers:
            results = list(workers.map(complete, range(3)))
        self.assertTrue(all(json.loads(r.stdout)['ok'] for r in results))
        rows = read_journal(self.root/'DONE.md').by_task['G42.1']
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0].acceptance['revision'], revision)
        self.assertEqual(len(Tracker(self.root).state['completions']['G42.1']),1)

    def test_stale_native_request_and_ordinary_task_token_are_refused(self):
        self.setup_scope()
        preview = json.loads(self.cli('done','G42.1','-m','Accepted.','--dry-run','--json').stdout)['data']
        revision = preview['completion']['acceptance']['revision']
        self.cli('edit','--milestone','feature','--description','Changed contract.')
        before = self.files()
        error = json.loads(self.cli('done','G42.1','-m','Accepted.','--expected-acceptance',revision,'--json',expected=2).stderr)
        self.assertEqual(error['error']['code'],'conflict')
        self.cli('done','01.01','-m','Member verified.','--expected-acceptance',revision,'--json',expected=2)
        self.assertEqual(before,self.files())

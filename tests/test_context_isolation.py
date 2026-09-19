"""Working-context reports are detached and respect actual Markdown structure."""
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from hardening_support import definition, staged


class ContextIsolationTests(unittest.TestCase):
    def setUp(self):
        temporary=tempfile.TemporaryDirectory(prefix='queuetie context ')
        self.addCleanup(temporary.cleanup)
        self.root=Path(temporary.name)

    def test_context_membership_mutation_does_not_change_validated_snapshot(self):
        tracker=staged(self.root,definition('01.1',unit='pair')+definition('01.2',unit='pair'))
        before=deepcopy(tracker.units)
        context=tracker.status('01.1',context=True)
        context['members'][0]['members'].append('99.99')
        self.assertEqual(tracker.units,before)
        self.assertEqual(tracker.plan()['forecast'][0]['tasks'],['01.1','01.2'])

    def test_context_edge_mutation_does_not_change_future_plan_or_impact(self):
        tracker=staged(self.root,definition('01.1')+definition('01.2',requires=['01.1']))
        before=deepcopy((tracker.edges,tracker.plan(),tracker.status('01.1',dependencies=True)))
        context=tracker.status('01.2',context=True)
        context['members'][0]['dependencies'][0]['kinds'].append('invented edge')
        self.assertEqual((tracker.edges,tracker.plan(),tracker.status('01.1',dependencies=True)),before)

    def test_normal_context_and_ready_reports_never_share_snapshot_lists(self):
        tracker=staged(self.root,definition('01.1')+definition('01.2',requires=['01.1']))
        before=deepcopy((tracker.units,tracker.edges))
        for report in [tracker.status('01.2'),tracker.status('01.2',context=True)['members'][0]]:
            report['members'].clear()
            report['dependencies'][0]['kinds'].clear()
        tracker.ready_units()[0]['tasks'].clear()
        self.assertEqual((tracker.units,tracker.edges),before)

    def test_fenced_fake_group_does_not_replace_real_introduction(self):
        text=('```markdown\n## 01 — False group\n[Wrong](wrong.md)\n```\n\n'
              '## 01 — Real group\n\n[Right](right.md)\n\n'+definition('01.1'))
        report=staged(self.root,text).status('01.1',context=True)
        self.assertEqual(report['group_context'],'## 01 — Real group\n\n[Right](right.md)')
        self.assertNotIn({'label':'Wrong','target':'wrong.md'},report['documents'])

    def test_only_fenced_group_has_no_actual_context(self):
        text='~~~markdown\n## 01 — Only an example\n~~~\n\n'+definition('01.1')
        self.assertEqual(staged(self.root,text).status('01.1',context=True)['group_context'],'')

    def test_fenced_anchor_and_heading_do_not_truncate_real_context(self):
        introduction=('## 01 — Actual group\n\nKeep all this prose.\n\n'
                      '```markdown\n<a id="todo-99-99"></a>\n## 02 — Example\n```\n\n'
                      '[Real](real.md)\n\n')
        tracker=staged(self.root,introduction+definition('01.1'))
        self.assertEqual(tracker.status('01.1',context=True)['group_context'],introduction.rstrip())

    def test_real_context_preserves_original_crlf_unicode_and_examples(self):
        introduction='## 01 — Café 東京\r\n\r\n~~~text\r\n## 02 — Example\r\n~~~\r\n\r\nKeep.\r\n\r\n'
        tracker=staged(self.root,introduction+definition('01.1',newline='\r\n'))
        before=tracker.catalogue_text
        self.assertEqual(tracker.status('01.1',context=True)['group_context'],introduction.rstrip())
        self.assertEqual(tracker.catalogue_text,before)

    def test_group_context_ends_at_real_next_heading(self):
        text='## 01 — First group\n\nProse.\n\n## Other section\n\nNot introductory.\n\n'+definition('01.1')
        self.assertEqual(staged(self.root,text).status('01.1',context=True)['group_context'],'## 01 — First group\n\nProse.')

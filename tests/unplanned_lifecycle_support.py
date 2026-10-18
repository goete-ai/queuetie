"""Native unplanned definitions and retained provenance for 26.04 tests."""
from copy import deepcopy
from pathlib import Path

from disposition_storage_support import PAIR, PATHS, forbid_providers, managed
from queuetie.commitments import disposition_tasks
from queuetie.notes import note_task
from queuetie.operations import initialize, add_task, done_task, change_state
from queuetie.storage import atomic_write
from queuetie.tracker import Tracker
from queuetie.validation import check_project
from test_product import ProductCase

IDENT = '01.003.0007'
ALIAS = 'retained-idea'


def create(root, *, custom=False, crlf=False, completed_history=True, views=False, disposition='unplanned'):
    root = Path(root)
    initialize(root, paths=PATHS if custom else None)
    add_task(root, IDENT, title='Keep café 雪', aliases=[ALIAS, 'literal-id'],
             labels=['review', 'research'], description='Raw scope.  \n\nKeep ${TEXT} literal.',
             model_override=deepcopy(PAIR),
             **({} if completed_history else dict(disposition=disposition, reason='Captured without commitment')))
    add_task(root, '02.01', title='Independent planned delivery')
    if completed_history:
        done_task(root, ALIAS, message='Actual success in the earlier execution cycle.')
        disposition_tasks(root, [ALIAS], disposition, reason='Reopened scope awaits explicit review',
                          actions={'reopen': [IDENT]})
    note_task(root, ALIAS, message='Retained observation, not completion.', request_id='initial-observation')
    tracker = Tracker(root)
    if crlf:
        atomic_write(tracker.config.tasks, tracker.catalogue_text.replace('\n', '\r\n'))
    if views:
        config = tracker.config.config_file
        with config.open('a', encoding='utf-8') as stream:
            stream.write('\n[views]\nreview = "reading/REVIEW.md"\n')
    with tracker.config.done.open('ab') as stream:
        stream.write(b'\nHandwritten historical note remains literal.\n')
    tracker.config.tasks.chmod(0o640)
    tracker.config.done.chmod(0o600)
    tracker.config.state.chmod(0o600)
    change_state(root, 'sync')
    return Tracker(root)


def retained(tracker):
    return dict(journal=tracker.file_bytes('done'),
                decisions=deepcopy(tracker.state.get('planning_events', [])),
                notes=deepcopy(tracker.state.get('notes', [])),
                completions=deepcopy(tracker.state.get('completions', {})),
                selections=deepcopy(tracker.state['selections']),
                deferral_events=deepcopy(tracker.state.get('deferral_events', [])))


class UnplannedLifecycleCase(ProductCase):
    def assert_review_only(self, tracker, ident=IDENT):
        row = tracker.status(ident)
        self.assertEqual(row['disposition'], 'unplanned')
        self.assertFalse(row['selectable'])
        self.assertEqual(row['delivery_membership'], dict(group_gates=[], sequence=None))
        self.assertNotIn(ident, [i for r in tracker.plan()['forecast'] for i in r['tasks']])
        if ident in tracker.tasks:
            self.assertIn(ident, [r['task'] for r in tracker.review(limit=None)['items']])
        else:
            self.assertNotIn(ident, [r['task'] for r in tracker.review(limit=None)['items']])

    def strict(self, root=None):
        tracker = Tracker(root or self.root)
        result = check_project(tracker, generated=True, strict_evidence=True)
        self.assertEqual(result['warnings'], [])
        return tracker

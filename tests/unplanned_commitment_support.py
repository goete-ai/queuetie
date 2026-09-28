"""Native fixtures and envelope assertions for task 26.02 (no contract oracle)."""
from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
from unittest import mock

from queuetie.cli import main
from queuetie.operations import initialize, add_task
from queuetie.tracker import Tracker
from queuetie.validation import check_project
from disposition_storage_support import managed, forbid_providers, PAIR
from test_product import ProductCase


def invoke(root, *words, stdin=None, human=False):
    args = ['--root', str(root), *map(str, words)] + ([] if human else ['--json'])
    with redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()) as err:
        with mock.patch('sys.stdin', stdin if stdin is not None else io.StringIO('')):
            try:
                code = main(args)
            except SystemExit as error:
                code = error.code
    return code, out.getvalue(), err.getvalue()


class CommitmentCase(ProductCase):
    def setUp(self):
        super().setUp()
        initialize(self.root)
        add_task(self.root, '01.01', title='Retain café', aliases=['idea'], labels=['review'],
                 description='Exact prose.  \n\nSecond paragraph.', model_override=dict(PAIR))

    def call(self, *words, expected=0, stdin=None):
        code, out, err = invoke(self.root, *words, stdin=stdin)
        self.assertEqual(code, expected, out + err)
        self.assertNotIn('Traceback', err)
        if code:
            self.assertEqual(out, '')
            return json.loads(err)['error']
        self.assertEqual(err, '')
        value = json.loads(out)
        self.assertTrue(value['ok'])
        self.assertEqual(value['schema_version'], 1)
        return value['data']

    def change(self, *words, **kwargs):
        return self.call('disposition', *words, **kwargs)

    def refused(self, *words, code=None, **kwargs):
        before = managed(self.root)
        error = self.change(*words, expected=2, **kwargs)
        if code:
            self.assertEqual(error['code'], code, error)
        self.assertEqual(managed(self.root), before)
        return error

    def strict(self):
        tracker = Tracker(self.root)
        report = check_project(tracker, generated=True, strict_evidence=True)
        self.assertEqual(report['result'], 'ok', report)
        return tracker

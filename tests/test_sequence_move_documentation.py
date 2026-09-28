"""Keep the public guide's actual shell workflow and grammar executable."""
import json
from pathlib import Path
import re
import shlex
import subprocess
import sys
import tempfile
import unittest

from queuetie.cli import build_parser
from queuetie.tracker import Tracker

SOURCE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SOURCE/'scripts'))
from release_support import clean_environment


class MoveDocumentationTests(unittest.TestCase):
    def test_all_bash_examples_execute_in_the_documented_order(self):
        guide = (SOURCE/'docs/SEQUENCE-MOVE-CLI.md').read_text()
        blocks = re.findall(r'```bash\n(.*?)\n```', guide, re.S)
        request, = re.findall(r'```json\n(.*?)\n```', guide, re.S)
        self.assertEqual(len(blocks), 4)
        with tempfile.TemporaryDirectory(prefix='qt move documented ') as directory:
            root = Path(directory)
            (root/'move-request.json').write_text(request, encoding='utf-8')
            env = dict(clean_environment(python=sys.executable), PYTHONPATH=str(SOURCE/'src'))
            prefix = 'queuetie() { '+shlex.quote(sys.executable)+' -m queuetie "$@"; }\n'
            for index, block in enumerate(blocks):
                result = subprocess.run(['bash', '-euc', prefix+block], cwd=root, env=env,
                                        text=True, capture_output=True, timeout=90)
                self.assertEqual(result.returncode, 0, (index, result.stdout, result.stderr))
                self.assertEqual(result.stderr, '')
            tracker = Tracker(root)
            self.assertEqual(tracker.sequences['alpha'].items, ('01.01',))
            self.assertEqual(tracker.sequences['beta'].items, ('01.02', '02.01'))
            self.assertEqual(tracker.sequences['empty'].items, ('01.03',))
            self.assertEqual(tracker.tasks['01.04'].disposition, 'unplanned')
            self.assertFalse(tracker.done)
            self.assertEqual(len(tracker.state['sequence_transfers']), 6)
            preview = json.loads((root/'move-preview.json').read_text())
            self.assertEqual(preview['command'], 'move')
            self.assertTrue(preview['data']['dry_run'])

    def test_documented_inline_flags_are_the_actual_static_parser(self):
        import argparse
        parser = build_parser()
        commands = next(a.choices for a in parser._actions if isinstance(a, argparse._SubParsersAction))
        flags = {name for a in commands['move']._actions for name in a.option_strings}
        guide = (SOURCE/'docs/SEQUENCE-MOVE-CLI.md').read_text()
        # Editor is explicitly documented as unsupported; the remaining named
        # flags in this paragraph must be the canonical parser, not aliases.
        for name in ('--source', '--to', '--position', '--detach', '--reason', '--request-id',
                     '--expected-revision', '--request-file', '--include-optional', '--dry-run', '--json',
                     '--acknowledge-gates', '--reopen', '--clear-selection', '--cancel-deferrals'):
            self.assertIn(name, flags)
            self.assertIn(name, guide)
        self.assertNotIn('--editor', flags)
        self.assertNotIn('transfer', commands)

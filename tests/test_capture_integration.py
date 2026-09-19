"""End-to-end capture through real public commands, not private helper injection."""
import os
import sys
from capture_scenario import run_scenario
from test_product import ProductCase, ROOT


class CaptureIntegrationTests(ProductCase):
    def test_capture_authoring_and_conflict_scenario(self):
        result=run_scenario([sys.executable,'-m','queuetie'],self.root/'scenario',
                            env=dict(os.environ,PYTHONPATH=str(ROOT/'src')))
        self.assertTrue(result['passed'])
        self.assertTrue(result['editor_conflict_preserved_draft'])
        self.assertTrue(result['independent_writer_finished_during_editor'])
        self.assertTrue(result['handwritten_journal_preserved'])

"""Run the same ordinary-command polish scenario as the installed package gate."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from polish_scenario import run_scenario


class PolishIntegrationTests(unittest.TestCase):
    def test_module_commands_combine_defaults_previews_json_and_completion(self):
        source=Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory(prefix='queuetie polish ') as root:
            report=run_scenario([sys.executable,'-m','queuetie'],Path(root)/'project',
                env=dict(os.environ,PYTHONPATH=str(source/'src')),
                completion_asset=source/'src/queuetie/shell/queuetie.bash')
        self.assertTrue(report['passed'])
        self.assertTrue(report['previews_preserved_bytes_and_mtimes'])
        self.assertTrue(report['no_unresolved_receipts'])


if __name__=='__main__':unittest.main()

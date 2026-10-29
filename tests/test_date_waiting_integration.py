"""Public source and fresh Bash-wrapper date-wait integration."""
import os
from pathlib import Path
import shutil
import sys
from date_waiting_scenario import run_scenario
from test_product import ProductCase, ROOT
from first_execution import setUpModule  # first executions get the scan allowance (44.09)


class DateWaitingIntegrationTests(ProductCase):
    def test_date_waiting_through_public_source_cli(self):
        report=run_scenario([sys.executable,'-m','queuetie'],self.root/'source scenario',
                            env=dict(os.environ,PYTHONPATH=str(ROOT/'src')))
        self.assertTrue(report['passed'])
        self.assertTrue(report['sequence_fallback_did_not_unlock_successor'])

    def test_date_waiting_through_fresh_wrapper_and_venv_reuse(self):
        source=self.root/'fresh source with spaces';source.mkdir()
        shutil.copytree(ROOT/'src',source/'src',ignore=shutil.ignore_patterns('__pycache__'))
        (source/'scripts').mkdir();shutil.copy2(ROOT/'scripts/bootstrap.py',source/'scripts/bootstrap.py')
        for name in ('queuetie','requirements.txt'):shutil.copy2(ROOT/name,source/name)
        env=dict(os.environ,QUEUETIE_PYTHON=sys.executable,PIP_NO_INDEX='1',PYTHONDONTWRITEBYTECODE='1')
        for key in ('QUEUETIE_VENV','BASH_ENV','ENV','PYTHONPATH'):env.pop(key,None)
        report=run_scenario([source/'queuetie'],self.root/'wrapper scenario',env=env)
        self.assertTrue(report['passed']);self.assertTrue(report['restore_did_not_resurrect_date'])
        marker=source/'.venv/.queuetie-bootstrap.json';before=marker.read_bytes(),marker.stat().st_mtime_ns
        import subprocess
        p=subprocess.run([str(source/'queuetie'),'--version'],env=env,text=True,capture_output=True,timeout=30)
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(before,(marker.read_bytes(),marker.stat().st_mtime_ns))

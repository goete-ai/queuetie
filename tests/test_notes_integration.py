"""Real source and bootstrapped wrapper note workflows, including editor input."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
from notes_scenario import run_scenario
from test_product import ProductCase, ROOT
sys.path.insert(0, str(ROOT / 'scripts'))
from release_support import FIRST_LAUNCH_TIMEOUT
from first_execution import setUpModule  # first executions get the scan allowance (44.09)


class NotesIntegrationTests(ProductCase):
    def test_public_source_note_workflow(self):
        report=run_scenario([sys.executable,'-m','queuetie'],self.root/'source project',
                            env=dict(os.environ,PYTHONPATH=str(ROOT/'src')))
        self.assertTrue(report['passed'])
        self.assertTrue(report['completion_evidence_preserved'])

    def test_fresh_wrapper_note_workflow_and_venv_reuse(self):
        source=self.root/'source with spaces';source.mkdir()
        shutil.copytree(ROOT/'src',source/'src',ignore=shutil.ignore_patterns('__pycache__'))
        (source/'scripts').mkdir();shutil.copy2(ROOT/'scripts/bootstrap.py',source/'scripts/bootstrap.py')
        for name in ('queuetie','requirements.txt'):shutil.copy2(ROOT/name,source/name)
        env=dict(os.environ,QUEUETIE_PYTHON=sys.executable,PIP_NO_INDEX='1',PYTHONDONTWRITEBYTECODE='1')
        for key in ('QUEUETIE_VENV','BASH_ENV','ENV','PYTHONPATH'):env.pop(key,None)
        report=run_scenario([source/'queuetie'],self.root/'project',env=env,first_timeout=FIRST_LAUNCH_TIMEOUT)
        self.assertTrue(report['passed'])
        marker=source/'.venv/.queuetie-bootstrap.json';before=marker.read_bytes(),marker.stat().st_mtime_ns
        result=subprocess.run([str(source/'queuetie'),'--version'],env=env,text=True,capture_output=True,timeout=30)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(before,(marker.read_bytes(),marker.stat().st_mtime_ns))

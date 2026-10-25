"""The resolved-inspection workflow through copied source and a real wrapper."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from model_resolved_inspection_scenario import run_scenario
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from release_support import copy_sources, clean_environment, manifest
from first_execution import setUpModule  # first executions get the scan allowance (44.09)


class ModelResolvedInspectionIntegrationTests(unittest.TestCase):
    def test_source_cli_resolved_inspection(self):
        with tempfile.TemporaryDirectory(prefix='qt model inspection source ') as name:
            root=Path(name);source=root/'source';before=copy_sources(ROOT,source)
            env=dict(clean_environment(python=sys.executable),PYTHONPATH=str(source/'src'))
            report=run_scenario([sys.executable,'-B','-m','queuetie'],root/'scenario',env=env)
            self.assertTrue(report['passed']);self.assertEqual(report['commands'],22)
            self.assertTrue(report['scheduling_unchanged']);self.assertEqual(manifest(source),before)

    def test_fresh_reused_wrapper_resolved_inspection(self):
        with tempfile.TemporaryDirectory(prefix='qt model inspection wrapper ') as name:
            root=Path(name);source=root/'source';before=copy_sources(ROOT,source)
            env=clean_environment(python=sys.executable)
            def version():
                p=subprocess.run([source/'queuetie','--version'],cwd=root,env=env,capture_output=True,text=True,timeout=120)
                self.assertEqual(p.returncode,0,p.stdout+p.stderr)
            version();marker=source/'.venv/.queuetie-bootstrap.json'
            stamp=marker.read_bytes(),marker.stat().st_mtime_ns
            report=run_scenario([source/'queuetie'],root/'scenario',env=env)
            self.assertTrue(report['passed']);self.assertEqual(report['commands'],22)
            self.assertTrue(all(r['argv'][0]==str(source/'queuetie') for r in report['records']))
            version();self.assertEqual(stamp,(marker.read_bytes(),marker.stat().st_mtime_ns))
            self.assertEqual(manifest(source),before)

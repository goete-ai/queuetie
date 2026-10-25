"""14.04 cleanup qualification in actual source and wrapper interpreters."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from provider_worker_limits_scenario import run_scenario
ROOT=Path(__file__).resolve().parents[1]
from first_execution import setUpModule  # first executions get the scan allowance (44.09)


class ProviderWorkerLimitsIntegrationTests(unittest.TestCase):
    def test_source_limits_cancellation_and_original_process_group_cleanup(self):
        with tempfile.TemporaryDirectory(prefix='queuetie limits source ') as directory:
            report=run_scenario(sys.executable,Path(directory)/'outside',
                                env=dict(os.environ,PYTHONPATH=str(ROOT/'src')))
            self.assertEqual([r['case'] for r in report['rows']],['cancel','exit','success','flood','interrupt','escaped'])
            self.assertTrue(all(row['leader_reaped'] for row in report['rows']))
            self.assertTrue(Path(report['origin']).resolve().is_relative_to(ROOT/'src'))

    def test_fresh_wrapper_limits_cancellation_and_descendants_from_outside_project(self):
        sys.path.insert(0,str(ROOT/'scripts'))
        from release_support import FIRST_LAUNCH_TIMEOUT,copy_sources,clean_environment
        with tempfile.TemporaryDirectory(prefix='queuetie limits wrapper ') as directory:
            root=Path(directory);source=root/'source';copy_sources(ROOT,source)
            env=clean_environment(python=sys.executable)
            command=[str(source/'queuetie'),'--version']
            # The first run executes a newly copied launcher and a new venv interpreter.
            first=subprocess.run(command,cwd=root,env=env,text=True,capture_output=True,timeout=FIRST_LAUNCH_TIMEOUT)
            self.assertEqual(first.returncode,0,first.stderr)
            marker=source/'.venv/.queuetie-bootstrap.json';saved=marker.read_bytes(),marker.stat().st_mtime_ns
            report=run_scenario(source/'.venv/bin/python',root/'outside',env=dict(env,PYTHONPATH=str(source/'src')))
            self.assertTrue(report['separate_clean_host_json'])
            self.assertTrue(Path(report['origin']).resolve().is_relative_to((source/'src').resolve()))
            second=subprocess.run(command,cwd=root,env=env,text=True,capture_output=True,timeout=30)
            self.assertEqual(second.returncode,0,second.stderr)
            self.assertEqual((marker.read_bytes(),marker.stat().st_mtime_ns),saved)

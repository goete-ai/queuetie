"""14.03: worker service in real source and fresh-wrapper interpreters."""
from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from provider_worker_scenario import run_scenario

ROOT=Path(__file__).resolve().parents[1]
from first_execution import setUpModule  # first executions get the scan allowance (44.09)


class ProviderWorkerIntegrationTests(unittest.TestCase):
    def test_source_worker_and_clean_host_json_from_outside_project(self):
        with tempfile.TemporaryDirectory(prefix='queuetie worker source ') as directory:
            report=run_scenario(sys.executable,Path(directory)/'outside',
                                env=dict(os.environ,PYTHONPATH=str(ROOT/'src')))
            self.assertTrue(report['typed_failures'])
            for origin in report['origins'].values():
                self.assertTrue(Path(origin).resolve().is_relative_to(ROOT/'src'))

    def test_fresh_wrapper_interpreter_isolated_workers_and_bootstrap_reuse(self):
        sys.path.insert(0,str(ROOT/'scripts'))
        from release_support import FIRST_LAUNCH_TIMEOUT,copy_sources,clean_environment
        with tempfile.TemporaryDirectory(prefix='queuetie worker wrapper ') as directory:
            root=Path(directory); source=root/'source with spaces'
            copy_sources(ROOT,source)
            env=clean_environment(python=sys.executable)
            command=[str(source/'queuetie'),'--version']
            # The first run executes a newly copied launcher and a new venv interpreter.
            first=subprocess.run(command,cwd=root,env=env,text=True,capture_output=True,timeout=FIRST_LAUNCH_TIMEOUT)
            self.assertEqual(first.returncode,0,first.stderr)
            marker=source/'.venv/.queuetie-bootstrap.json'
            saved=marker.read_bytes(),marker.stat().st_mtime_ns
            report=run_scenario(source/'.venv/bin/python',root/'outside',
                                env=dict(env,PYTHONPATH=str(source/'src')))
            self.assertTrue(report['selected_file_and_entry_point'])
            self.assertTrue(report['no_ambient_imports'])
            for origin in report['origins'].values():
                self.assertTrue(Path(origin).resolve().is_relative_to((source/'src').resolve()))
            second=subprocess.run(command,cwd=root,env=env,text=True,capture_output=True,timeout=30)
            self.assertEqual(second.returncode,0,second.stderr)
            self.assertEqual((marker.read_bytes(),marker.stat().st_mtime_ns),saved)

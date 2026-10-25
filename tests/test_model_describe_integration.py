"""Standalone description from a nonproject CWD through source and a real wrapper."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from model_describe_scenario import run_scenario, snapshot
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
from release_support import copy_sources, clean_environment, manifest
from first_execution import setUpModule  # first executions get the scan allowance (44.09)


class StandaloneModelDescriptionIntegrationTests(unittest.TestCase):
    def test_copied_source_nonproject_standalone_workflow(self):
        with tempfile.TemporaryDirectory(prefix='qt standalone source ') as name:
            root=Path(name);source=root/'source';before=copy_sources(ROOT,source)
            env=dict(clean_environment(python=sys.executable),PYTHONPATH=str(source/'src'))
            result=run_scenario([sys.executable,'-B','-m','queuetie'],root/'scenario',env=env)
            self.assertTrue(result['passed']);self.assertEqual(result['commands'],25)
            self.assertTrue(result['no_tracker_created']);self.assertTrue(result['all_inspections_readonly'])
            self.assertEqual(manifest(source),before)

    def test_fresh_wrapper_first_description_and_reused_workflow(self):
        with tempfile.TemporaryDirectory(prefix='qt standalone wrapper ') as name:
            root=Path(name);source=root/'source';before=copy_sources(ROOT,source)
            env=clean_environment(python=sys.executable)
            workspace=root/'first';workspace.mkdir();home=workspace/'home';home.mkdir(mode=0o700)
            env.update(HOME=str(home),XDG_CONFIG_HOME=str(home/'config'),XDG_STATE_HOME=str(home/'state'))
            initial=snapshot(workspace)
            # First actual command is describe, not init/version. The wrapper's
            # existing one-time venv setup is outside the no-tracker/read contract.
            p=subprocess.run([source/'queuetie','model','describe','--provider','absent',
                '--spec','opaque','--strict','--json'],cwd=workspace,env=env,capture_output=True,text=True,timeout=120)
            self.assertEqual(p.returncode,2,p.stdout+p.stderr);self.assertEqual(p.stdout,'')
            lines=p.stderr.splitlines()
            self.assertTrue(lines[0].startswith('queuetie: creating virtual environment at '),p.stderr)
            error=json.loads('\n'.join(lines[1:]))
            self.assertEqual(error['command'],'model');self.assertEqual(error['error']['code'],'model_validation_failed')
            self.assertEqual(snapshot(workspace),initial)
            marker=source/'.venv/.queuetie-bootstrap.json';stamp=marker.read_bytes(),marker.stat().st_mtime_ns
            result=run_scenario([source/'queuetie'],root/'scenario',env=env)
            self.assertTrue(result['passed']);self.assertEqual(result['commands'],25)
            self.assertEqual((marker.read_bytes(),marker.stat().st_mtime_ns),stamp)
            self.assertTrue(result['explicit_project_only']);self.assertEqual(manifest(source),before)

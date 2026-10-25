"""Native provider configuration plus authorized workers under source/wrapper."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from provider_configuration_scenario import run_scenario
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from release_support import clean_environment, copy_sources, manifest
from first_execution import setUpModule  # first executions get the scan allowance (44.09)


class ProviderConfigurationIntegrationTests(unittest.TestCase):
    def test_copied_source_configuration_and_authorized_worker(self):
        with tempfile.TemporaryDirectory(prefix='qt config source ') as directory:
            root=Path(directory);source=root/'source'; before=copy_sources(ROOT,source)
            env=clean_environment();env['PYTHONPATH']=str(source/'src')
            report=run_scenario(sys.executable,root/'scenario',env=env)
            self.assertTrue(report['selected_config_failure'])
            self.assertTrue(report['provider_isolation'])
            self.assertIn(str(source),report['origin'])
            self.assertEqual(manifest(source),before)

    def test_fresh_reused_wrapper_configuration_and_authorized_worker(self):
        with tempfile.TemporaryDirectory(prefix='qt config wrapper ') as directory:
            root=Path(directory);source=root/'source'; before=copy_sources(ROOT,source)
            env=clean_environment(python=sys.executable)
            def version():
                r=subprocess.run([str(source/'queuetie'),'--version'],cwd=root,env=env,
                                 text=True,capture_output=True,timeout=90)
                self.assertEqual(r.returncode,0,r.stdout+r.stderr)
            version()
            marker=source/'.venv/.queuetie-bootstrap.json';stamp=marker.read_bytes(),marker.stat().st_mtime_ns
            report=run_scenario(source/'.venv/bin/python',root/'scenario',env=dict(env,PYTHONPATH=str(source/'src')))
            self.assertTrue(report['ordinary_cli_provider_free'])
            self.assertEqual(len(report['cases']),8)
            version()
            self.assertEqual((marker.read_bytes(),marker.stat().st_mtime_ns),stamp)
            self.assertEqual(manifest(source),before)

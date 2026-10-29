"""15.08: the same audited discovery fixture in five actual installation modes."""
import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from verify_provider_discovery import qualify_mode
from provider_installation_scenario import PHASES, CONTROLS, PHASE_COUNTS
from first_execution import setUpModule  # first executions get the scan allowance (44.09)


@unittest.skipUnless(importlib.util.find_spec('setuptools'), 'discovery qualification requires the build backend')
class ProviderInstallationTests(unittest.TestCase):
    def qualify(self,mode):
        with tempfile.TemporaryDirectory(prefix='qt1508 '+mode+' ') as name:
            base=Path(name)
            report=qualify_mode(mode,base/'work',root=ROOT,output=base/'evidence')
            self.assertTrue(report['passed']);self.assertTrue(report['source_inputs_unchanged'])
            self.assertEqual(report['phases'],list(PHASES));self.assertEqual(report['controls'],list(CONTROLS))
            self.assertEqual(report['command_count'],sum(PHASE_COUNTS.values()))
            self.assertTrue(report['application_inputs_verified'])
            if mode=='wheel':
                self.assertTrue(report['artifacts']['sdist']['all_maintained_inputs_verified'])
                self.assertTrue(report['artifacts']['wheel']['packaged_fixtures_verified'])
            if mode=='wrapper':self.assertTrue(report['wrapper_reused'])
            if mode=='relocated':self.assertTrue(report['old_source_absent'])

    def test_shared_discovery_from_source(self):self.qualify('source')
    def test_shared_discovery_from_relocated_source(self):self.qualify('relocated')
    def test_shared_discovery_from_real_editable_installation(self):self.qualify('editable')
    def test_shared_discovery_from_verified_sdist_built_wheel(self):self.qualify('wheel')
    def test_shared_discovery_from_fresh_and_reused_wrapper(self):self.qualify('wrapper')

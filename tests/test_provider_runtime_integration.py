"""14.08: identical actual fault, CLI and teardown workflow in three installs."""
import importlib.util
from copy import deepcopy
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from verify_provider_runtime import qualify_mode
from provider_runtime_corpus import FAULTS
from provider_runtime_scenario import ORDINARY, PROBES, CONTROLS, validate_scenario
from first_execution import setUpModule  # first executions get the scan allowance (44.09)


@unittest.skipUnless(importlib.util.find_spec('setuptools'),'runtime wheel qualification needs the local build backend')
class ProviderRuntimeIntegrationTests(unittest.TestCase):
    def qualify(self,mode):
        with tempfile.TemporaryDirectory(prefix='qt runtime '+mode+' ') as temp:
            base=Path(temp)
            report=qualify_mode(mode,base/'work',root=ROOT,output=base/'evidence')
            self.assertTrue(report['passed']);self.assertTrue(report['source_inputs_unchanged'])
            self.assertEqual(report['faults'],list(FAULTS));self.assertEqual(report['ordinary'],list(ORDINARY))
            self.assertEqual(report['probes'],list(PROBES));self.assertEqual(report['controls'],list(CONTROLS))
            self.assertEqual(report['process_tree_cases'],6)
            evidence=json.loads((base/'evidence/scenario.json').read_text())
            self.assertTrue(validate_scenario(evidence))
            # Corrupt actual completed evidence rather than manufacturing a pass.
            for key in ('ordinary','probes','controls'):
                damaged=deepcopy(evidence);damaged[key].pop()
                self.assertFalse(validate_scenario(damaged))
            damaged=deepcopy(evidence);damaged['matrix_command']['pid']=-1
            self.assertFalse(validate_scenario(damaged))
            damaged=deepcopy(evidence);damaged['ordinary'][0]['guard']['ordinary']=False
            self.assertFalse(validate_scenario(damaged))
            damaged=deepcopy(evidence);damaged['probes'][3]['stderr']=damaged['probes'][6]['stderr']
            self.assertFalse(validate_scenario(damaged))
            if mode=='wheel':self.assertTrue(report['artifacts']['all_sdist_inputs_verified'])
            if mode=='wrapper':self.assertTrue(report['wrapper_reused'])

    def test_shared_runtime_faults_in_copied_source(self):self.qualify('source')
    def test_shared_runtime_faults_in_fresh_and_reused_wrapper(self):self.qualify('wrapper')
    def test_shared_runtime_faults_in_isolated_sdist_built_wheel(self):self.qualify('wheel')

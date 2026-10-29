"""14.08: corpus integrity, fail-closed evidence and positive fast-path controls."""
from copy import deepcopy
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from provider_runtime_corpus import CORPUS, FAULTS, load_corpus, render, corpus_fingerprint, validate_matrix
from provider_runtime_scenario import RUNTIME_GUARD, CONTROLS, ORDINARY, PROBES, decode_command, validate_scenario, fault_suite
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import verify_provider_runtime as qualification
from first_execution import setUpModule  # first executions get the scan allowance (44.09)


def matrix_evidence():
    """Synthetic validator input only; never execution/qualification evidence."""
    corpus = load_corpus()
    def value(provider,status,reason):
        return {'model_override':{'provider':provider,'spec':corpus['spec']},'model_resolution':{
            'status':status,'reason':reason,'description':{'raw':corpus['spec']} if status=='valid' else None}}
    worker = {'pid':1,'leader_reaped':True,'direct_child_already_reaped':True,'cleanup_errors':[],
              'stdout_bytes':0,'stderr_bytes':0,'capture_limit':4096}
    rows = [{'id':r['id'],'result':value(r['provider'],r['expected_status'],r['expected_reason']),
             'calls':{'discover':1,'workers':r['expected_workers']},
             'healthy_after':value('qt1408_healthy','valid',None),'healthy_calls':{'discover':1,'workers':1},
             'workers':[deepcopy(worker) for _ in range(r['expected_workers']+1)]} for r in corpus['cases']]
    return {'schema_version':1,'passed':True,'pid':1,'origin':'/fixture/queuetie/provider_resolution.py',
            'interpreter':'/fixture/python','corpus':corpus_fingerprint(),'cases':rows,'fixtures_unchanged':True,'tracker_unchanged':True,
            'fast_paths':{'requests':30,'discoveries':0,'workers':0},
            'bounded_work':{'requests':64,'workers':1,'discoveries':128,'hits':63,'retained_entries':1,
                'retained_bytes':10000,'byte_limit':262144,'detached':True,'failed_retries_workers':2,'closed_entries':0},
            'fd_observation':{'available':True,'before':4,'after':4},
            'all_worker_observations':[deepcopy(worker) for _ in range(sum(r['expected_workers'] for r in corpus['cases'])+len(FAULTS)+3)]}


class RuntimeCorpusTests(unittest.TestCase):
    def mutated(self,change):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp); data = load_corpus(); change(data)
            (folder/'matrix.json').write_text(json.dumps(data))
            with self.assertRaises(ValueError):load_corpus(folder)

    def test_exact_distinct_fault_inventory_and_native_raw_text(self):
        data = load_corpus(); self.assertEqual(len(data['cases']),26)
        self.assertEqual([r['id'] for r in data['cases']],list(FAULTS))
        self.assertEqual(len({r['provider'] for r in data['cases']}),26)
        self.assertEqual(data['spec'],'\ufeff  Ω🧠\r\n${LITERAL}\t')

    def test_public_fault_probe_is_a_valid_positive_negative_author_corpus(self):
        from queuetie.provider_conformance import ConformanceSuite
        for name in ('exception','wrong_result','flood_stdout','reject_spec'):
            suite = ConformanceSuite(fault_suite('qt1408_'+name,load_corpus()['spec']))
            self.assertEqual(len(suite.to_dict()['cases']),2)
            self.assertEqual({r['expect']['status'] for r in suite.to_dict()['cases']},{'valid','invalid'})

    def test_corpus_outcomes_match_the_production_vocabulary(self):
        from queuetie.provider_results import OUTCOME_REASONS
        for row in load_corpus()['cases']:
            self.assertIn(row['expected_reason'],OUTCOME_REASONS[row['expected_status']])

    def test_only_deliberately_invalid_fixture_fails_to_compile(self):
        for row in load_corpus()['cases']:
            with self.subTest(case=row['id']):
                code = render(row)
                if row['id']=='absent':self.assertIsNone(code);continue
                self.assertNotIn(b'__ACTION__',code);self.assertNotIn(b'__PROVIDER__',code)
                if row['id']=='syntax_error':
                    with self.assertRaises(SyntaxError):compile(code,'fixture.py','exec')
                else:compile(code,'fixture.py','exec')

    def test_corpus_and_template_fingerprints_cover_both_inputs(self):
        fingerprints = corpus_fingerprint()
        self.assertEqual(set(fingerprints),{'matrix.json','hostile.py'})
        self.assertTrue(all(len(d)==64 for d in fingerprints.values()))

    def test_missing_fault_rejected(self):self.mutated(lambda d:d['cases'].pop())
    def test_duplicate_fault_rejected(self):self.mutated(lambda d:d['cases'].append(d['cases'][0]))
    def test_reordered_faults_rejected(self):self.mutated(lambda d:d['cases'].reverse())
    def test_unknown_root_field_rejected(self):self.mutated(lambda d:d.update(extra=True))
    def test_noninteger_worker_expectation_rejected(self):self.mutated(lambda d:d['cases'][0].update(expected_workers=False))
    def test_provider_identity_mismatch_rejected(self):self.mutated(lambda d:d['cases'][0].update(provider='other'))
    def test_impossible_typed_outcome_rejected(self):self.mutated(lambda d:d['cases'][0].update(expected_status='valid'))

    def test_duplicate_json_fields_rejected_before_render(self):
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp);(p/'matrix.json').write_text('{"schema_version":1,"schema_version":1}')
            with self.assertRaises(ValueError):load_corpus(p)

    def test_invalid_template_is_not_silently_rendered(self):
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp);(p/'hostile.py').write_text('pass')
            with self.assertRaises(ValueError):render(load_corpus()['cases'][3],p)


class RuntimeEvidenceTests(unittest.TestCase):
    def test_complete_synthetic_evidence_passes_validator_only(self):
        self.assertTrue(validate_matrix(matrix_evidence()))

    def reject(self, change):
        r=matrix_evidence();change(r);self.assertFalse(validate_matrix(r))

    def test_missing_or_duplicated_case_cannot_pass(self):
        self.reject(lambda r:r['cases'].pop())
        self.reject(lambda r:r['cases'].append(r['cases'][0]))

    def test_changed_raw_request_cannot_pass(self):
        self.reject(lambda r:r['cases'][0]['result']['model_override'].update(spec='normalized'))

    def test_wrong_failure_category_cannot_pass(self):
        self.reject(lambda r:r['cases'][0]['result']['model_resolution'].update(reason='provider_untrusted'))

    def test_failed_interpretation_cannot_retain_a_description(self):
        self.reject(lambda r:r['cases'][0]['result']['model_resolution'].update(description={}))

    def test_untrusted_or_missing_provider_execution_cannot_pass(self):
        self.reject(lambda r:r['cases'][1]['calls'].update(workers=1))

    def test_unrelated_provider_failure_cannot_pass(self):
        self.reject(lambda r:r['cases'][4]['healthy_after']['model_resolution'].update(status='plugin_error'))

    def test_unreaped_worker_cleanup_error_and_oversized_capture_cannot_pass(self):
        for change in ({'leader_reaped':False},{'direct_child_already_reaped':False},
                       {'cleanup_errors':['reap failed']},{'stdout_bytes':4097}):
            self.reject(lambda r:r['cases'][0]['workers'][0].update(change))

    def test_cache_and_fast_path_call_counts_cannot_be_omitted(self):
        self.reject(lambda r:r['bounded_work'].update(workers=2))
        self.reject(lambda r:r['bounded_work'].update(discoveries=64))
        self.reject(lambda r:r['fast_paths'].update(discoveries=1))
        self.reject(lambda r:r['fast_paths'].update(workers=1))

    def test_cache_bytes_failed_retry_and_close_bounds_enforced(self):
        for change in ({'retained_bytes':262145},{'failed_retries_workers':1},{'closed_entries':1},{'detached':False}):
            self.reject(lambda r:r['bounded_work'].update(change))

    def test_fd_growth_or_changed_inputs_cannot_pass(self):
        self.reject(lambda r:r['fd_observation'].update(after=5))
        self.reject(lambda r:r.update(fixtures_unchanged=False))
        self.reject(lambda r:r.update(tracker_unchanged=False))

    def test_all_worker_observations_required_including_cache_checks(self):
        self.reject(lambda r:r['all_worker_observations'].pop())
        self.reject(lambda r:r['all_worker_observations'][-1].update(leader_reaped=False))

    def test_wrong_or_partial_or_forged_evidence_rejected(self):
        for value in (None,[],{}, {'passed':True}, {'schema_version':1,'passed':True}):
            self.assertFalse(validate_matrix(value));self.assertFalse(validate_scenario(value))
        self.reject(lambda r:r.update(corpus={}))

    def test_cli_channels_exit_code_and_envelope_checked(self):
        row={'exit_code':0,'stdout':json.dumps({'schema_version':1,'ok':True,'exit_code':0,'data':{}}),'stderr':''}
        self.assertEqual(decode_command(row,0),{})
        for change in ({'stderr':'plugin chatter'},{'exit_code':2},{'stdout':row['stdout']+'{}'}):
            with self.assertRaises((AssertionError,ValueError)):decode_command(dict(row,**change),0)


class RuntimeGuardTests(unittest.TestCase):
    def test_positive_controls_detect_all_forbidden_fast_path_actions(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);hook=root/'hooks';hook.mkdir();protected=root/'protected';protected.mkdir()
            (hook/'sitecustomize.py').write_text(RUNTIME_GUARD)
            candidate=protected/'candidate.py';candidate.write_text('pass')
            commands={
                'runtime_import':'import queuetie.provider_resolution',
                'discovery':f'import os; list(os.scandir({str(protected)!r}))',
                'source_read':f'open({str(candidate)!r}).read()',
                'direct_exec':f'exec(compile("pass",{str(candidate)!r},"exec"))',
                'worker':'import subprocess,sys;subprocess.run([sys.executable,"-c","pass"])',
                'network':'import socket;socket.getaddrinfo("localhost",80)'}
            for name,code in commands.items():
                with self.subTest(control=name):
                    policy={'folder':str(root),'token':name,'protected':[str(protected)],'basenames':[],
                            'ordinary':True,'read_source':False}
                    env=dict(os.environ,PYTHONPATH=str(hook)+os.pathsep+str(ROOT/'src'),
                             QT_DISCOVERY_GUARD=json.dumps(policy),PYTHONDONTWRITEBYTECODE='1',PYTHONNOUSERSITE='1')
                    result=subprocess.run([sys.executable,'-B','-c',code],cwd=root,env=env,capture_output=True,text=True,timeout=20)
                    self.assertEqual(result.returncode,1,result.stdout+result.stderr)
                    attempts=[json.loads(x) for x in (root/(name+'-attempts.jsonl')).read_text().splitlines()]
                    self.assertIn('provider_exec' if name=='direct_exec' else name,{a['kind'] for a in attempts})
                    self.assertEqual(len(list(root.glob(name+'-[0-9]*.json'))),1)


class RuntimeRunnerTests(unittest.TestCase):
    def test_modes_have_real_installation_and_public_probe_coverage(self):
        self.assertEqual(qualification.MODES,('source','wrapper','wheel'))
        self.assertEqual(len(ORDINARY),11);self.assertEqual(len(PROBES),12);self.assertEqual(len(CONTROLS),6)

    def test_existing_evidence_and_source_output_refused(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(FileExistsError):qualification.verify(Path(temp))
        with self.assertRaises(ValueError):qualification.verify(ROOT/'tests/new-evidence')
        with self.assertRaises(ValueError):qualification.verify(ROOT)

    def test_unknown_mode_rejected(self):
        with self.assertRaises(ValueError):qualification.verify('/unused',mode='invented')

    def test_missing_prerequisites_are_recorded_not_skipped(self):
        with tempfile.TemporaryDirectory() as temp,patch.object(qualification,'preflight',return_value=({},['missing backend'])),patch.object(qualification,'qualify_mode') as run:
            report=qualification.verify(Path(temp)/'evidence')
            self.assertFalse(report['passed']);self.assertEqual(report['status'],'setup_error');run.assert_not_called()

    def test_failed_and_interrupted_runs_retain_nonpassing_records(self):
        for error,status in ((ValueError('fixture failed'),'failed'),(KeyboardInterrupt(),'interrupted')):
            with self.subTest(status=status),tempfile.TemporaryDirectory() as temp,patch.object(qualification,'preflight',return_value=({},[])),patch.object(qualification,'qualify_mode',side_effect=error):
                output=Path(temp)/'evidence';report=qualification.verify(output,mode='source')
                self.assertFalse(report['passed']);self.assertEqual(report['status'],status)
                self.assertEqual(json.loads((output/'result.json').read_text())['passed'],False)

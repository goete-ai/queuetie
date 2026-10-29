"""Evidence validation, fixture safety and startup tripwire positive controls."""
from __future__ import annotations
from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from provider_installation_scenario import (CONTROLS, GUARD, NAMES, PHASES, PHASE_COUNTS,
                                           inject_fixtures, validate_report)
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import verify_provider_discovery as verification
from release_support import clean_environment
from first_execution import setUpModule  # first executions get the scan allowance (44.09)


def specimen():
    """Minimal complete evidence shape, not a substituted qualification run."""
    commands=[];n=0
    for phase in PHASES:
        for i in range(PHASE_COUNTS[phase]):
            n+=1;reads=phase=='reviewed_replacement' and i<2
            commands.append(dict(phase=phase,argv=['queuetie','providers', 'approve' if reads else 'list'],
                pid=n,expected=0,exit_code=0,read_source=reads,ordinary=False,attempts=[],
                stdout=json.dumps(dict(schema_version=1,ok=True,exit_code=0)),stderr='',
                guard=dict(active=True,pid=n,token=str(n),package='/runtime/queuetie',read_source=reads)))
    controls=[]
    for control in CONTROLS:
        n+=1
        kind={'package_import':'provider_import','entry_import':'provider_import','direct_exec':'provider_exec'}.get(control,control)
        controls.append(dict(control=control,pid=n,exit_code=1,guard=dict(active=True,pid=n,token=str(n),package='/runtime/queuetie'),
                             attempts=[dict(kind=kind,pid=n,token=str(n))]))
    return dict(schema_version=1,passed=True,phases=list(PHASES),controls=list(CONTROLS),commands=commands,
        control_records=controls,package='/runtime/queuetie',fixtures_unchanged=True,tracker_unchanged=True,
        guard_removed=True,missing_dependency=True,outside_installation=True,packaged_fixtures_verified=True)


class DiscoveryEvidenceTests(unittest.TestCase):
    def test_complete_shape_accepted_and_detached_caller_mutations_rejected(self):
        data=specimen();self.assertTrue(validate_report(data));changed=deepcopy(data)
        changed['commands'][0]['exit_code']=2
        self.assertFalse(validate_report(changed));self.assertTrue(validate_report(data))

    def test_missing_duplicate_reordered_phases_do_not_pass(self):
        for phases in (list(PHASES[:-1]),list(PHASES)+[PHASES[-1]],list(reversed(PHASES))):
            with self.subTest(phases=phases):
                d=specimen();d['phases']=phases;self.assertFalse(validate_report(d))

    def test_missing_or_duplicate_commands_fail_even_with_all_phase_labels(self):
        for transform in (lambda r:r.pop(3),lambda r:r.append(deepcopy(r[-1]))):
            d=specimen();transform(d['commands']);self.assertFalse(validate_report(d))

    def test_pid_token_package_and_guard_activation_are_bound(self):
        for key,value in [('pid',999),('token',''),('package','/wrong'),('active',False),('read_source',True)]:
            with self.subTest(key=key):
                d=specimen();d['commands'][0]['guard'][key]=value;self.assertFalse(validate_report(d))
        d=specimen();d['commands'][1]['guard']['token']=d['commands'][0]['guard']['token']
        self.assertFalse(validate_report(d))

    def test_swallowed_audit_attempts_and_missing_receipts_fail(self):
        d=specimen();d['commands'][0]['attempts']=[{'kind':'source_read'}];self.assertFalse(validate_report(d))
        d=specimen();d['commands'][0]['guard']={};self.assertFalse(validate_report(d))

    def test_inspection_cannot_permit_source_reads(self):
        d=specimen();d['commands'][0]['read_source']=True;d['commands'][0]['guard']['read_source']=True
        self.assertFalse(validate_report(d))

    def test_wrong_stream_envelope_or_exit_status_fails(self):
        for field,value in [('expected',False),('exit_code',1),('stdout','{}'),('stderr','plugin chatter')]:
            with self.subTest(field=field):
                d=specimen();d['commands'][0][field]=value;self.assertFalse(validate_report(d))

    def test_positive_controls_require_correct_event_and_pid(self):
        for key,value in [('kind','irrelevant'),('pid',999),('token','wrong')]:
            with self.subTest(key=key):
                d=specimen();d['control_records'][0]['attempts'][0][key]=value;self.assertFalse(validate_report(d))
        d=specimen();d['control_records'][0]['exit_code']=0;self.assertFalse(validate_report(d))

    def test_controls_cannot_be_omitted_or_reuse_a_command_receipt(self):
        d=specimen();d['control_records'].pop();self.assertFalse(validate_report(d))
        d=specimen();d['control_records'][0]['guard']['token']=d['commands'][0]['guard']['token']
        self.assertFalse(validate_report(d))

    def test_malformed_nested_evidence_returns_false_not_an_exception(self):
        for key,value in [('schema_version',True),('package',None),('control_records',[None]),('commands',[None])]:
            with self.subTest(key=key):
                d=specimen();d[key]=value;self.assertFalse(validate_report(d))
        for key,value in [('read_source','yes'),('ordinary',1),('guard',None)]:
            with self.subTest(key=key):
                d=specimen();d['commands'][0][key]=value;self.assertFalse(validate_report(d))
        for key,value in [('attempts',[None]),('guard',None),('exit_code',True)]:
            with self.subTest(key=key):
                d=specimen();d['control_records'][0][key]=value;self.assertFalse(validate_report(d))

    def test_all_integrity_conditions_required(self):
        for key in ('fixtures_unchanged','tracker_unchanged','guard_removed','missing_dependency',
                    'outside_installation','packaged_fixtures_verified','passed'):
            with self.subTest(key=key):
                d=specimen();d[key]=False;self.assertFalse(validate_report(d))


class DiscoveryFixtureTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.package=self.root/'src/queuetie/provider_plugins'
        self.package.mkdir(parents=True);self.initializer=self.package/'__init__.py'
        self.initializer.write_text('# original initializer\n')

    def test_broken_fixtures_are_hashed_without_importing_or_compiling(self):
        result=inject_fixtures(self.root)
        self.assertEqual(len(result),5);self.assertIn('queuetie/provider_plugins/__init__.py',result)
        self.assertTrue(self.initializer.read_text().startswith('# original initializer\n'))
        self.assertTrue(all(len(sha)==64 for sha in result.values()))
        self.assertIn('nonexistent_dependency',(self.package/(NAMES[3]+'.py')).read_text())

    def test_collision_rejected_before_any_writes(self):
        conflict=self.package/(NAMES[-1]+'.py');conflict.write_text('# user content\n')
        before={p.name:p.read_bytes() for p in self.package.iterdir()}
        with self.assertRaises(ValueError):inject_fixtures(self.root)
        self.assertEqual(before,{p.name:p.read_bytes() for p in self.package.iterdir()})

    def test_missing_shipped_package_is_not_silently_created(self):
        self.initializer.unlink()
        with self.assertRaises(ValueError):inject_fixtures(self.root)
        self.assertEqual(list(self.package.iterdir()),[])

    def test_invalid_mode_and_input_owned_output_rejected(self):
        with self.assertRaises(ValueError):verification.verify(self.root/'output',mode='imaginary',root=self.root)
        with self.assertRaises(ValueError):verification.verify(self.root/'docs/evidence',root=self.root)
        self.assertFalse((self.root/'output').exists());self.assertFalse((self.root/'docs').exists())

    def test_existing_evidence_is_never_overwritten(self):
        output=self.root/'verification/existing';output.mkdir(parents=True)
        report=output/'result.json';report.write_text('previous evidence')
        with self.assertRaises(FileExistsError):verification.verify(output,root=self.root)
        self.assertEqual(report.read_text(),'previous evidence')

    def test_preflight_failure_is_not_a_skipped_success(self):
        output=self.root/'verification/failure'
        with patch.object(verification,'preflight',return_value=({'system':'test'},['missing backend'])):
            result=verification.verify(output,root=self.root)
        self.assertFalse(result['passed']);self.assertEqual(result['status'],'setup_error')
        self.assertEqual(result['runs'],{});self.assertTrue(result['source_inputs_unchanged'])
        self.assertEqual(json.loads((output/'result.json').read_text()),result)

    def test_incomplete_installation_attempt_remains_failed_evidence(self):
        output=self.root/'verification/failure'
        with patch.object(verification,'preflight',return_value=({},[])), \
             patch.object(verification,'qualify_mode',side_effect=ValueError('injected failure')):
            result=verification.verify(output,root=self.root)
        self.assertFalse(result['passed']);self.assertEqual(result['status'],'failed')
        self.assertIn('injected failure',result['message']);self.assertEqual(result['runs'],{})

    def test_changed_source_cannot_pass_even_after_successful_mode(self):
        def change(*args,**kwargs):
            self.initializer.write_text('# changed\n');return {'passed':True}
        with patch.object(verification,'preflight',return_value=({},[])),patch.object(verification,'qualify_mode',side_effect=change):
            result=verification.verify(self.root/'verification/changed',mode='source',root=self.root)
        self.assertFalse(result['passed']);self.assertFalse(result['source_inputs_unchanged'])


class DiscoveryGuardTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);(self.root/'sitecustomize.py').write_text(GUARD)
        self.candidate=self.root/'qt1508_chosen.py';self.candidate.write_text('VALUE=1\n')
        self.env=dict(clean_environment(),PYTHONPATH=str(self.root)+os.pathsep+str(ROOT/'src'))

    def run_guard(self,code,*,read_source=False,opt_in=True):
        env=dict(self.env)
        if opt_in:env['QT_DISCOVERY_GUARD']=json.dumps(dict(folder=str(self.root),token='control',read_source=read_source,
                protected=[str(self.candidate)],basenames=['qt1508_chosen.py'],git_project=None))
        result=subprocess.run([sys.executable,'-B','-c',code],env=env,cwd=self.root,text=True,capture_output=True,timeout=15)
        rows=list(self.root.glob('control-[0-9]*.json'))
        attempts=self.root/'control-attempts.jsonl'
        return result,[json.loads(p.read_text()) for p in rows],attempts.read_text() if attempts.exists() else ''

    def test_guard_inactive_for_build_and_pip_without_explicit_opt_in(self):
        result,rows,attempts=self.run_guard(f'open({str(self.candidate)!r}).read()',opt_in=False)
        self.assertEqual(result.returncode,0,result.stderr);self.assertEqual(rows,[]);self.assertEqual(attempts,'')

    def test_receipt_matches_actual_interpreter_pid(self):
        result,rows,attempts=self.run_guard('import os; print(os.getpid())')
        self.assertEqual(result.returncode,0,result.stderr);self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]['pid'],int(result.stdout));self.assertEqual(attempts,'')

    def test_metadata_guard_blocks_source_read(self):
        result,rows,attempts=self.run_guard(f'open({str(self.candidate)!r}).read()')
        self.assertEqual(result.returncode,1);self.assertEqual(len(rows),1);self.assertIn('source_read',attempts)

    def test_explicit_review_can_read_but_cannot_execute(self):
        result,rows,attempts=self.run_guard(f'code=open({str(self.candidate)!r}).read(); exec(compile(code,{str(self.candidate)!r},"exec"))',read_source=True)
        self.assertEqual(result.returncode,1);self.assertIn('provider_exec',attempts);self.assertNotIn('source_read',attempts)

    def test_worker_launch_guard_has_positive_control(self):
        result,rows,attempts=self.run_guard('import subprocess,sys;subprocess.run([sys.executable,"-c","pass"])')
        self.assertEqual(result.returncode,1);self.assertIn('worker',attempts)

    def test_network_guard_has_positive_control(self):
        result,rows,attempts=self.run_guard('import socket;socket.getaddrinfo("localhost",80)')
        self.assertEqual(result.returncode,1);self.assertIn('network',attempts)

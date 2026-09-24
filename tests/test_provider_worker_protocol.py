"""14.03 protocol misuse: real subprocess peers, no real model provider needed."""
from __future__ import annotations

from dataclasses import replace
import hashlib
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

from queuetie.provider_contract import PluginIdentity
from queuetie.provider_json import RESULT_MAX_BYTES, ResultBoundaryError
from queuetie.provider_worker import WorkerTarget, execute_provider
from queuetie.provider_worker_protocol import (FrameReader, frame, control, request_message, read_request,
                                               read_control, read_identity)
from test_provider_worker import PAIR, IDENTITY, ROOT, source

BOOT = f'''import os,sys,json
sys.path.append({str(ROOT/'src')!r})
from queuetie.provider_api import ModelSpecResult,Diagnostic
from queuetie.provider_contract import PluginIdentity
from queuetie.provider_results import result_from_plugin,ModelResolution
from queuetie.provider_transport import encode_worker_reply
from queuetie.provider_worker_protocol import control,send,receive,read_request,read_control,identity_data,frame
incoming,outgoing,token=int(sys.argv[1]),int(sys.argv[2]),sys.argv[3]
identity=PluginIdentity(1,'fixture','1.0','fixture.model.v1')
'''
HELLO = "send(outgoing,control('hello',token,api_version=1))\ntarget,pair,config,expected=read_request(receive(incoming),token)\n"
LOADED = "send(outgoing,control('loaded',token,plugin=identity_data(identity)))\nread_control(receive(incoming),'parse',token,set())\n"
RESULT = "result=result_from_plugin(pair,identity,ModelSpecResult({'ok':True}))\npayload=encode_worker_reply(result,request_id=token)\n"


class WorkerMessageTests(unittest.TestCase):
    def target(self):
        return WorkerTarget('fixture','file','/selected/provider.py','0'*64)

    def test_target_locators_are_strict_data_and_not_discovery_queries(self):
        valid=self.target()
        self.assertEqual(WorkerTarget.from_dict(valid.to_dict()),valid)
        entry=WorkerTarget('fixture','entry_point','pkg.mod:exports.plugin',import_root='/installed')
        self.assertEqual(WorkerTarget.from_dict(entry.to_dict()),entry)
        for changes in ({'provider_id':'bad name'}, {'kind':'auto'}, {'target':'relative.py'},
                        {'target':'/tmp/../provider.py'}, {'target':'/tmp/file.pyc'}, {'sha256':'x'*64},
                        {'sha256':None}, {'import_root':'/extra'}, {'target':'/tmp/\ud800.py'}):
            with self.subTest(changes=changes), self.assertRaises(ValueError): replace(valid,**changes)
        for target in ('module', 'module:factory()', 'module:object[extra]', 'module:../object', 'module;evil:object'):
            with self.subTest(target=target), self.assertRaises(ValueError): replace(entry,target=target)
        with self.assertRaises(ResultBoundaryError): WorkerTarget.from_dict(dict(valid.to_dict(),approved=True))

    def test_request_roundtrip_carries_only_explicit_data(self):
        target=self.target(); config={'nested':[True,42,None,PAIR['spec']]}
        payload=request_message(target,PAIR,config,request_id='test',expected_plugin=IDENTITY)
        captured=read_request(payload,'test')
        self.assertEqual(captured,(target,PAIR,config,IDENTITY))
        self.assertIsNot(captured[1],PAIR)
        self.assertIsNot(captured[2],config)
        self.assertNotIn('approved',json.loads(payload))
        self.assertNotIn('environment',json.loads(payload))

    def test_request_rejects_unknown_keys_versions_raw_pairs_and_config(self):
        payload=request_message(self.target(),PAIR,{},request_id='test',expected_plugin=None)
        for key,value in (('api_version',True),('api_version',2),('protocol_version',1.0),('request_id','other'),
                          ('kind','parse'),('model_override',None),('config',[]),('expected_plugin',{}),('target',{})):
            doc=json.loads(payload); doc[key]=value
            with self.subTest(key=key,value=value),self.assertRaises(ResultBoundaryError):
                read_request(json.dumps(doc).encode(),'test')
        for node in ('root','target','config'):
            bad=payload.replace(b'"kind":"request"',b'"kind":"request","kind":"request"') if node=='root' else (
                payload.replace(b'"sha256":',b'"target":"duplicate","sha256":') if node=='target' else
                payload.replace(b'"config":{}',b'"config":{"x":1,"\\u0078":2}'))
            with self.subTest(node=node),self.assertRaises(ResultBoundaryError): read_request(bad,'test')
        doc=json.loads(payload);doc['model_override']['provider']='other'
        with self.assertRaises(ResultBoundaryError): read_request(json.dumps(doc).encode(),'test')

    def test_control_and_identity_enforce_exact_schemas(self):
        packet=control('hello','test',api_version=1)
        self.assertEqual(read_control(packet,'hello','test',{'api_version'})['api_version'],1)
        for fields in (set(),{'api_version','extra'}):
            with self.assertRaises(ResultBoundaryError): read_control(packet,'hello','test',fields)
        with self.assertRaises(ResultBoundaryError): read_control(packet,'loaded','test',{'api_version'})
        for value in (None,[],{}, {'provider':'fixture','api_version':1,'version':'1'}):
            with self.assertRaises(ResultBoundaryError): read_identity(value,'fixture')

    def test_frames_handle_fragmentation_coalescing_and_eof(self):
        packets=[b'{}',b'{"x":1}',b'x'*90000]
        wire=b''.join(frame(packet) for packet in packets)
        for step in (1,3,65536,len(wire)):
            with self.subTest(step=step):
                decoder=FrameReader();got=[]
                for offset in range(0,len(wire),step): got.extend(decoder.feed(wire[offset:offset+step]))
                decoder.finish();self.assertEqual(got,packets)
        for wire in (b'\x00',struct.pack('!I',10)+b'short'):
            decoder=FrameReader();decoder.feed(wire)
            with self.assertRaises(ResultBoundaryError): decoder.finish()

    def test_frames_reject_zero_and_oversized_lengths_before_payload(self):
        for size in (0,RESULT_MAX_BYTES+1,2**32-1):
            with self.assertRaises(ResultBoundaryError): FrameReader().feed(struct.pack('!I',size))
        for data in (b'',b'x'*(RESULT_MAX_BYTES+1),'not bytes'):
            with self.assertRaises(ResultBoundaryError): frame(data)


class HostWorkerProtocolTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='queuetie protocol peer ')
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.marker=self.root/'parsed'
        self.path=self.root/'fixture.py'
        self.path.write_text(source(prelude=f"open({str(self.marker)!r}, 'w').write('IMPORTED')"))
        self.target=WorkerTarget('fixture','file',str(self.path),hashlib.sha256(self.path.read_bytes()).hexdigest())

    def fake(self,program,*,expected=None):
        def command(incoming,outgoing,token):
            return [sys.executable,'-I','-S','-B','-u','-c',BOOT+program,str(incoming),str(outgoing),token]
        with patch('queuetie.provider_worker._worker_command',side_effect=command):
            return execute_provider(self.target,model_override=PAIR,config={},approved=True,expected_plugin=expected)

    def assert_protocol_failure(self,result):
        self.assertEqual(result.resolution.reason,'worker_protocol_error',result)
        self.assertEqual(result.resolution.status,'plugin_error')
        self.assertEqual(result.resolution.model_override,PAIR)
        self.assertIsNone(result.resolution.description)
        self.assertIsNotNone(result.returncode)

    def test_bad_handshake_never_releases_request_or_runs_provider(self):
        for packet in ("control('hello',token,api_version=True)","control('hello','other',api_version=1)",
                       "control('hello',token,api_version=2)","b'{}'",
                       "control('hello',token,api_version=1,extra=True)",
                       "control('hello',token,api_version=1).replace(b'\"protocol_version\":1',b'\"protocol_version\":2')"):
            with self.subTest(packet=packet):
                report=self.fake(f"send(outgoing,{packet})\nreceive(incoming)\nopen({str(self.marker)!r},'w').write('REQUEST LEAK')")
                self.assert_protocol_failure(report)
                self.assertIsNone(report.resolution.plugin)
                self.assertFalse(self.marker.exists())

    def test_handshake_cannot_be_forged_through_stdout(self):
        report=self.fake("print(control('hello',token,api_version=1).decode())")
        self.assertEqual(report.resolution.reason,'worker_terminated')
        self.assertIn(b'hello',report.stdout)
        self.assertFalse(self.marker.exists())

    def test_invalid_loaded_identity_is_rejected_before_parse_ack(self):
        for change in ("identity=PluginIdentity(2,'fixture','1.0','fixture.model.v1')",
                       "identity=PluginIdentity(1,'other','1.0','fixture.model.v1')",
                       "identity=PluginIdentity(1,'fixture','changed','fixture.model.v1')"):
            with self.subTest(change=change):
                report=self.fake(HELLO+change+'\n'+LOADED+f"open({str(self.marker)!r},'w').write('PARSED')",expected=IDENTITY)
                self.assert_protocol_failure(report)
                self.assertIsNone(report.resolution.plugin)
                self.assertFalse(self.marker.exists())

    def test_worker_cannot_return_valid_before_loaded_exchange(self):
        self.assert_protocol_failure(self.fake(HELLO+RESULT+'send(outgoing,payload)'))

    def test_result_is_bound_to_raw_request_correlation_and_complete_identity(self):
        mutations=("doc['request_id']='other'", "doc['data']['model_override']['spec']='changed'",
                   "doc['data']['model_resolution']['plugin']['version']='changed'",
                   "doc['data']['model_resolution']['description_schema']='changed'",
                   "doc['protocol_version']=True", "doc['data']['model_resolution']['plugin']=None")
        for mutation in mutations:
            with self.subTest(mutation=mutation):
                self.assert_protocol_failure(self.fake(HELLO+LOADED+RESULT+
                    'doc=json.loads(payload)\n'+mutation+"\nsend(outgoing,json.dumps(doc).encode())"))

    def test_duplicate_keys_and_trailing_frames_do_not_return_partial_success(self):
        for tail in ("send(outgoing,payload.replace(b'\"status\":\"valid\"',b'\"status\":\"valid\",\"status\":\"valid\"'))",
                     "send(outgoing,payload)\nsend(outgoing,payload)",
                     "send(outgoing,payload)\nos.write(outgoing,b'x')",
                     "os.write(outgoing,frame(payload)[:-1])",
                     "os.write(outgoing,b'\\x00\\x10\\x00\\x01')"):
            with self.subTest(tail=tail):
                self.assert_protocol_failure(self.fake(HELLO+LOADED+RESULT+tail))

    def test_repeat_loaded_or_unsolicited_control_is_rejected(self):
        for packet in ("control('loaded',token,plugin=identity_data(identity))", "control('hello',token,api_version=1)"):
            with self.subTest(packet=packet):
                self.assert_protocol_failure(self.fake(HELLO+LOADED+f'send(outgoing,{packet})'))

    def test_nonzero_exit_after_valid_reply_still_fails(self):
        report=self.fake(HELLO+LOADED+RESULT+'send(outgoing,payload)\nos._exit(17)')
        self.assertEqual(report.resolution.reason,'worker_terminated')
        self.assertEqual(report.returncode,17)
        self.assertIsNone(report.resolution.description)

    def test_success_requires_complete_protocol_eof_and_zero_exit(self):
        report=self.fake(HELLO+LOADED+RESULT+'send(outgoing,payload)')
        self.assertEqual(report.resolution.status,'valid')
        self.assertEqual(report.resolution.description,{'ok':True})
        self.assertEqual(report.returncode,0)

    def test_real_worker_rejects_bad_request_without_import(self):
        with patch('queuetie.provider_worker.request_message',return_value=b'{}'):
            report=execute_provider(self.target,model_override=PAIR,config={},approved=True)
        self.assert_protocol_failure(report)
        self.assertEqual(report.resolution.diagnostics[0].code,'invalid_worker_request')
        self.assertFalse(self.marker.exists())

    def test_real_worker_rejects_bad_parse_ack_without_call(self):
        path=self.root/'parse.py'
        path.write_text(source(f"open({str(self.marker)!r},'w').write('PARSED')\nreturn ModelSpecResult({{}})"))
        target=WorkerTarget('fixture','file',str(path),hashlib.sha256(path.read_bytes()).hexdigest())
        with patch('queuetie.provider_worker.control',return_value=control('parse','wrong')):
            report=execute_provider(target,model_override=PAIR,config={},approved=True)
        self.assert_protocol_failure(report)
        self.assertFalse(self.marker.exists())
        self.assertEqual(report.resolution.plugin,IDENTITY)

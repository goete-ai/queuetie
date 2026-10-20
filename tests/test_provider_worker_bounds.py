"""14.04: real bounded workers, cancellation, stream completeness and cleanup."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
import hashlib
import json
import os
from pathlib import Path
import signal
import struct
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

from queuetie.provider_api import ModelSpecResult
from queuetie.provider_limits import CancellationToken, WorkerLimits
from queuetie.provider_results import result_from_plugin
from queuetie.provider_transport import encode_worker_reply
from queuetie.provider_worker import WorkerTarget, execute_provider
from test_provider_worker import source, IDENTITY
from test_provider_worker_protocol import BOOT, HELLO, LOADED

PAIR={'provider':'fixture','spec':'exact é🧠\r\n'}


def await_file(path, *, timeout=15):
    """Explicit fixture barrier with a deadlock guard, not a speed benchmark."""
    deadline=time.monotonic()+timeout
    while not path.exists():
        if time.monotonic() >= deadline: raise AssertionError('fixture did not reach its barrier')
        time.sleep(0.01)
    return path.read_text()


def open_fds():
    # POSIX and Darwin, without relying on /proc. These tests open few handles.
    values=set()
    for fd in range(256):
        try: os.fstat(fd)
        except OSError: pass
        else: values.add(fd)
    return values


class ProviderWorkerBoundsTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='queuetie worker limits ')
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.number=0

    def target(self, code):
        self.number+=1
        path=self.root/f'plugin-{self.number}.py';path.write_text(code,encoding='utf-8')
        return WorkerTarget('fixture','file',str(path),hashlib.sha256(path.read_bytes()).hexdigest())

    def run_plugin(self, code=None, **kwargs):
        return execute_provider(self.target(source() if code is None else code),
                                model_override=kwargs.pop('pair',PAIR),config=kwargs.pop('config',{}),
                                approved=True,**kwargs)

    def failure(self,report,reason):
        self.assertEqual((report.resolution.status,report.resolution.reason),('plugin_error',reason),report)
        self.assertIsNone(report.resolution.description)
        self.assertEqual(report.resolution.model_override,PAIR)
        if report.pid is not None:
            self.assertTrue(report.cleanup.leader_reaped,report.cleanup)
            self.assertFalse(report.cleanup.errors)
            with self.assertRaises(ChildProcessError):os.waitpid(report.pid,os.WNOHANG)

    def test_success_reports_exact_effective_limits_and_complete_binary_streams(self):
        user=WorkerLimits(timeout_seconds=8,capture_max_bytes=10000)
        report=self.run_plugin(source("os.write(1,b'abc\\xff'); os.write(2,b'def\\x00'); return ModelSpecResult({})"),
                               user_limits=user,project_limits={'capture_max_bytes':4})
        self.assertEqual(report.resolution.status,'valid')
        self.assertEqual(report.stdout,b'abc\xff');self.assertEqual(report.stderr,b'def\x00')
        self.assertTrue(report.stdout_complete and report.stderr_complete)
        self.assertFalse(report.stdout_truncated or report.stderr_truncated)
        self.assertEqual(report.limits.capture_max_bytes,4)
        self.assertEqual(user.capture_max_bytes,10000)
        self.assertTrue(report.cleanup.leader_reaped)

    def test_exact_capture_boundary_succeeds_and_next_byte_fails_for_each_stream(self):
        for fd in (1,2):
            for n in (4096,4097):
                with self.subTest(fd=fd,n=n):
                    report=self.run_plugin(source(f"os.write({fd},b'x'*{n}); return ModelSpecResult({{}})"),
                                           project_limits={'capture_max_bytes':4096})
                    capture=report.stdout if fd==1 else report.stderr
                    truncated=report.stdout_truncated if fd==1 else report.stderr_truncated
                    self.assertEqual(capture,b'x'*4096)
                    self.assertEqual(truncated,n>4096)
                    if n==4096:self.assertEqual(report.resolution.status,'valid')
                    else:self.failure(report,'worker_output_limit')

    def test_zero_capture_budget_accepts_silence_but_rejects_one_byte(self):
        self.assertEqual(self.run_plugin(project_limits={'capture_max_bytes':0}).resolution.status,'valid')
        report=self.run_plugin(source("os.write(2,b'x'); return ModelSpecResult({})"),
                               project_limits={'capture_max_bytes':0})
        self.failure(report,'worker_output_limit');self.assertEqual(report.stderr,b'')
        self.assertTrue(report.stderr_truncated)

    def test_flood_during_import_or_parse_is_bounded_and_reaped(self):
        for stage in ('import','parse'):
            code="while True: os.write(1,b'x'*65536); os.write(2,b'y'*65536)"
            program=source(prelude=code) if stage=='import' else source(code)
            with self.subTest(stage=stage):
                report=self.run_plugin(program,project_limits={'capture_max_bytes':8192})
                self.failure(report,'worker_output_limit')
                self.assertLessEqual(len(report.stdout),8192);self.assertLessEqual(len(report.stderr),8192)
                self.assertTrue(report.stdout_truncated or report.stderr_truncated)
                self.assertFalse(report.stdout_complete and report.stderr_complete)

    def test_handshake_import_and_parse_hangs_share_timeout_outcome(self):
        for stage in ('import','parse'):
            code='import time\ntime.sleep(60)'
            with self.subTest(stage=stage):
                report=self.run_plugin(source(prelude=code) if stage=='import' else source(code),
                                       user_limits=WorkerLimits(timeout_seconds=0.8))
                self.failure(report,'worker_timeout')
                self.assertIn(report.phase,('handshake','import','parse'))
                self.assertFalse(report.stdout_complete and report.stderr_complete)
        def command(incoming,outgoing,token):
            return [sys.executable,'-I','-S','-B','-c','import time; time.sleep(60)']
        with patch('queuetie.provider_worker._worker_command',side_effect=command):
            report=self.run_plugin(user_limits=WorkerLimits(timeout_seconds=0.3))
        self.failure(report,'worker_timeout');self.assertEqual(report.phase,'handshake')

    def test_deadline_is_not_reset_on_import_parse_or_result_transitions(self):
        # Deterministic clock barrier, not a wall-clock throughput assertion.
        import queuetie.provider_worker as worker
        original=worker.decode_worker_reply
        real_time=time.monotonic
        expired=False
        def decode(*args,**kwargs):
            nonlocal expired
            result=original(*args,**kwargs);expired=True
            return result
        class Clock:
            @staticmethod
            def monotonic():return real_time()+(100 if expired else 0)
            sleep=staticmethod(time.sleep)
        with patch.object(worker,'decode_worker_reply',side_effect=decode),patch.object(worker,'time',Clock):
            report=self.run_plugin()
        self.failure(report,'worker_timeout')
        self.assertEqual(report.phase,'parse')

    def test_cancellation_during_import_and_parse_waits_for_real_barrier(self):
        for stage in ('import','parse'):
            with self.subTest(stage=stage):
                marker=self.root/f'entered-{stage}'
                body=f"open({str(marker)!r},'w').write('READY')\nimport time\ntime.sleep(60)"
                token=CancellationToken()
                with ThreadPoolExecutor(max_workers=1) as pool:
                    future=pool.submit(self.run_plugin,source(prelude=body) if stage=='import' else source(body),
                                       cancellation=token,user_limits=WorkerLimits(timeout_seconds=30))
                    try:await_file(marker)
                    finally:token.cancel()
                    report=future.result(timeout=15)
                self.failure(report,'worker_cancelled');self.assertEqual(report.phase,stage)

    def test_cancellation_during_handshake_never_imports_target(self):
        marker=self.root/'handshake'
        def command(incoming,outgoing,token):
            return [sys.executable,'-I','-S','-B','-c',
                    f"open({str(marker)!r},'w').write('READY'); import time; time.sleep(60)"]
        token=CancellationToken()
        with patch('queuetie.provider_worker._worker_command',side_effect=command),ThreadPoolExecutor(1) as pool:
            future=pool.submit(self.run_plugin,cancellation=token,user_limits=WorkerLimits(timeout_seconds=30))
            try:await_file(marker)
            finally:token.cancel()
            report=future.result(timeout=15)
        self.failure(report,'worker_cancelled');self.assertEqual(report.phase,'handshake')

    def test_a_result_followed_by_a_hung_exit_is_not_accepted_on_cancellation(self):
        marker=self.root/'at-exit'
        prelude=("import atexit,time\ndef delayed_exit():\n"
                 f"    open({str(marker)!r},'w').write('READY')\n    time.sleep(60)\natexit.register(delayed_exit)")
        token=CancellationToken()
        with ThreadPoolExecutor(1) as pool:
            future=pool.submit(self.run_plugin,source(prelude=prelude),cancellation=token,
                               user_limits=WorkerLimits(timeout_seconds=30))
            try:await_file(marker)
            finally:token.cancel()
            report=future.result(timeout=15)
        self.failure(report,'worker_cancelled');self.assertEqual(report.phase,'parse')

    def test_cancel_before_process_creation_closes_new_pipes(self):
        import queuetie.provider_worker as worker
        token=CancellationToken();original=worker._worker_command;before=open_fds()
        def command(*args):
            token.cancel();return original(*args)
        with patch.object(worker,'_worker_command',side_effect=command),patch.object(worker.subprocess,'Popen',side_effect=AssertionError('spawn')):
            report=self.run_plugin(cancellation=token)
        self.failure(report,'worker_cancelled');self.assertIsNone(report.pid)
        self.assertEqual(open_fds(),before)

    def test_real_host_sigint_propagates_after_reaping_and_closing_pipes(self):
        # An actual SIGINT is a cancellation request to the enclosing suite.
        # Exercise this intentional host interrupt in its own interpreter while
        # retaining every worker, pipe, descriptor and reaping assertion below.
        result = subprocess.run([sys.executable, '-B', '-m', 'unittest', '-v',
            'test_provider_worker_bounds.ProviderWorkerBoundsTests._check_host_sigint_cleanup'],
            env=dict(os.environ, PYTHONPATH=os.pathsep.join(str(Path(__file__).resolve().parents[1] / name)
                                                           for name in ('src', 'tests'))),
            capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def _check_host_sigint_cleanup(self):
        marker=self.root/'interrupt-ready';processes=[];before=open_fds()
        original=subprocess.Popen
        def start(*args,**kwargs):
            p=original(*args,**kwargs);processes.append(p);return p
        def interrupt():
            await_file(marker);os.kill(os.getpid(),signal.SIGINT)
        thread=threading.Thread(target=interrupt);thread.start()
        try:
            with patch('queuetie.provider_worker.subprocess.Popen',side_effect=start),self.assertRaises(KeyboardInterrupt):
                self.run_plugin(source(f"open({str(marker)!r},'w').write('READY')\nimport time\ntime.sleep(60)"),
                                user_limits=WorkerLimits(timeout_seconds=30))
        finally:thread.join(timeout=15)
        self.assertFalse(thread.is_alive());self.assertEqual(len(processes),1)
        self.assertIsNotNone(processes[0].returncode)
        self.assertTrue(processes[0].stdout.closed and processes[0].stderr.closed)
        self.assertEqual(open_fds(),before)
        with self.assertRaises(ChildProcessError):os.waitpid(processes[0].pid,os.WNOHANG)

    def test_repeated_interrupts_in_cleanup_are_deferred_without_global_handlers(self):
        original=subprocess.Popen;processes=[];raised=[];before=signal.getsignal(signal.SIGINT)
        def start(*args,**kwargs):
            p=original(*args,**kwargs);processes.append(p)
            real_poll=p.poll
            def poll():
                if len(raised)<2:raised.append(True);raise KeyboardInterrupt
                return real_poll()
            p.poll=poll
            return p
        with patch('queuetie.provider_worker.subprocess.Popen',side_effect=start),self.assertRaises(KeyboardInterrupt):
            self.run_plugin()
        self.assertEqual(len(raised),2);self.assertIsNotNone(processes[0].returncode)
        self.assertEqual(signal.getsignal(signal.SIGINT),before)

    def test_exact_full_reply_byte_budget_and_one_byte_too_small(self):
        description={'value':'x'*6000}
        result=result_from_plugin(PAIR,IDENTITY,ModelSpecResult(description))
        budget=len(encode_worker_reply(result,request_id='x'*32))
        code=source("return ModelSpecResult({'value':'x'*6000})")
        good=self.run_plugin(code,project_limits={'result_max_bytes':budget})
        self.assertEqual(good.resolution.description,description)
        bad=self.run_plugin(code,project_limits={'result_max_bytes':budget-1})
        self.failure(bad,'worker_output_limit')
        self.assertEqual(bad.resolution.diagnostics[0].code,'worker_result_limit')

    def test_small_result_limit_does_not_misclassify_handshake_or_truncate_raw_request(self):
        report=self.run_plugin(project_limits={'result_max_bytes':1})
        self.failure(report,'worker_output_limit');self.assertEqual(report.phase,'parse')
        self.assertEqual(report.resolution.plugin,IDENTITY)

    def test_description_depth_is_exact_and_independent_of_envelope_depth(self):
        def body(depth):
            return f"x={{}}\nfor _ in range({depth}-1): x={{'x':x}}\nreturn ModelSpecResult(x)"
        self.assertEqual(self.run_plugin(source(body(1)),project_limits={'description_max_depth':1}).resolution.description,{})
        good=self.run_plugin(source(body(8)),project_limits={'description_max_depth':8})
        self.assertEqual(good.resolution.status,'valid')
        bad=self.run_plugin(source(body(9)),project_limits={'description_max_depth':8})
        self.failure(bad,'worker_output_limit')
        self.assertEqual(bad.resolution.diagnostics[0].code,'worker_result_depth_limit')
        self.assertEqual(self.run_plugin(source(body(32))).resolution.status,'valid')

    def test_near_default_result_limit_and_dual_streams_do_not_deadlock(self):
        report=self.run_plugin(source("os.write(1,b'x'*65536)\nos.write(2,b'y'*65536)\n"
                                      "return ModelSpecResult({'value':'z'*1047000})"))
        self.assertEqual(report.resolution.status,'valid')
        self.assertEqual(len(report.resolution.description['value']),1047000)
        self.assertEqual(len(report.stdout),65536);self.assertEqual(len(report.stderr),65536)
        self.assertTrue(report.stdout_complete and report.stderr_complete)

    def test_structured_diagnostics_share_result_budget_and_are_never_truncated(self):
        body="return ModelSpecResult({}, (Diagnostic('warning','w'*1000,'warning'),))"
        report=self.run_plugin(source(body),project_limits={'result_max_bytes':800})
        self.failure(report,'worker_output_limit')
        self.assertNotIn('w'*1000,str(report.resolution.to_dict()))
        self.assertEqual(self.run_plugin(source(body)).resolution.status,'valid')

    def test_oversize_protocol_header_does_not_require_body_or_full_timeout(self):
        def command(incoming,outgoing,token):
            program=BOOT+HELLO+LOADED+"import struct; os.write(outgoing,struct.pack('!I',100000)); import time; time.sleep(60)"
            return [sys.executable,'-I','-S','-B','-u','-c',program,str(incoming),str(outgoing),token]
        with patch('queuetie.provider_worker._worker_command',side_effect=command):
            report=self.run_plugin(project_limits={'result_max_bytes':4096})
        self.failure(report,'worker_output_limit')
        self.assertEqual(report.resolution.diagnostics[0].code,'worker_result_limit')

    def test_malformed_peer_and_abrupt_exit_still_cleanup_with_custom_limits(self):
        for program,reason in ((BOOT+"os.write(outgoing,b'\\x00');os._exit(0)",'worker_protocol_error'),
                               (BOOT+"os._exit(29)",'worker_terminated')):
            def command(incoming,outgoing,token):
                return [sys.executable,'-I','-S','-B','-u','-c',program,str(incoming),str(outgoing),token]
            with self.subTest(reason=reason),patch('queuetie.provider_worker._worker_command',side_effect=command):
                report=self.run_plugin(project_limits={'result_max_bytes':1000,'capture_max_bytes':0})
            self.failure(report,reason)

    def test_repeated_successes_and_failures_do_not_leak_fds_or_waitable_children(self):
        before=open_fds()
        for n in range(12):
            report=self.run_plugin(source("os.write(1,b'x'*100);return ModelSpecResult({})"),
                                   project_limits={'capture_max_bytes':100 if n%2 else 10})
            self.assertTrue(report.cleanup.leader_reaped)
            with self.assertRaises(ChildProcessError):os.waitpid(report.pid,os.WNOHANG)
            self.assertEqual(open_fds(),before)

    def test_start_and_partial_pipe_failures_close_every_allocated_handle(self):
        before=open_fds();real_pipe=os.pipe;calls=[]
        def pipe():
            calls.append(True)
            if len(calls)==2:raise OSError('injected second pipe failure')
            return real_pipe()
        with patch('queuetie.provider_worker.os.pipe',side_effect=pipe):report=self.run_plugin()
        self.failure(report,'worker_terminated');self.assertIsNone(report.pid)
        self.assertEqual(open_fds(),before)
        with patch('queuetie.provider_worker.subprocess.Popen',side_effect=OSError('launch')):report=self.run_plugin()
        self.assertEqual(open_fds(),before)

    def test_cleanup_permission_error_is_not_reported_as_success(self):
        real=os.killpg
        def deny_term(pid,sig):
            if sig==signal.SIGTERM:raise PermissionError('secret diagnostic')
            return real(pid,sig)
        # The refusal must hit a still-running worker: macOS also refuses (EPERM)
        # signals to an exited, unreaped group, which cleanup treats as absent.
        hang=source(prelude='import time\ntime.sleep(30)')
        with patch('queuetie.provider_worker.os.killpg',side_effect=deny_term):
            report=self.run_plugin(hang,user_limits=WorkerLimits(timeout_seconds=1))
        self.assertEqual(report.resolution.reason,'worker_terminated')
        self.assertEqual(report.resolution.diagnostics[0].code,'worker_cleanup_failed')
        self.assertTrue(report.cleanup.leader_reaped)
        self.assertEqual(report.cleanup.errors,('cleanup_os_error',))
        self.assertNotIn('secret',repr(report))

    def test_lower_byte_budget_checks_canonical_unicode_not_just_wire_length(self):
        def command(incoming,outgoing,token):
            program=(BOOT+HELLO+LOADED+
                "result=result_from_plugin(pair,identity,ModelSpecResult({'text':'é'*1000}))\n"
                "payload=encode_worker_reply(result,request_id=token)\n"
                "send(outgoing,json.dumps(json.loads(payload),ensure_ascii=False).encode('utf-8'))")
            return [sys.executable,'-I','-S','-B','-u','-c',program,str(incoming),str(outgoing),token]
        with patch('queuetie.provider_worker._worker_command',side_effect=command):
            report=self.run_plugin(project_limits={'result_max_bytes':5000})
        self.failure(report,'worker_output_limit')
        self.assertEqual(report.resolution.diagnostics[0].code,'worker_result_limit')

    def test_native_utf8_maximum_still_succeeds_with_no_smaller_policy(self):
        pair={'provider':'fixture','spec':'🧠'*4096}
        report=self.run_plugin(source("return ModelSpecResult({'raw':raw_spec})"),pair=pair)
        self.assertEqual(report.resolution.status,'valid')
        self.assertEqual(report.resolution.description['raw'],pair['spec'])
        self.assertEqual(report.limits.spec_max_bytes,len(pair['spec'].encode('utf-8')))

    def test_unreaped_cleanup_is_explicit_instead_of_silent_success(self):
        import queuetie.provider_worker as worker
        from unittest.mock import Mock
        process=Mock(pid=987654321,returncode=None)
        process.poll.return_value=None
        process.wait.side_effect=subprocess.TimeoutExpired('fixture',0.1)
        with patch.object(worker.os,'killpg',side_effect=ProcessLookupError):
            cleanup=worker._stop(process,WorkerLimits(terminate_grace_seconds=0))
        self.assertFalse(cleanup.leader_reaped)
        self.assertIn('worker_not_reaped',cleanup.errors)
        self.assertEqual(cleanup.group_state,'absent')
        original=worker._stop
        def unconfirmed(p,limits):
            observed=original(p,limits)
            return replace(observed,leader_reaped=False,errors=('worker_not_reaped',))
        with patch.object(worker,'_stop',side_effect=unconfirmed):report=self.run_plugin()
        self.assertEqual(report.resolution.reason,'worker_terminated')
        self.assertEqual(report.resolution.diagnostics[0].code,'worker_not_reaped')
        self.assertEqual(report.resolution.model_override,PAIR)
        self.assertIsNone(report.resolution.description)

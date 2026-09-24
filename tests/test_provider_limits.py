"""14.04: host-owned limit policy; projects never grant a larger budget."""
from dataclasses import FrozenInstanceError, replace
import math
from threading import Thread
import unittest
from unittest.mock import patch

from queuetie.provider_limits import CancellationToken, WorkerLimits, resolve_worker_limits
from queuetie.provider_worker import WorkerTarget, execute_provider
from queuetie.provider_worker_protocol import FrameReader
from queuetie.provider_json import ResultBoundaryError, RESULT_MAX_BYTES


class ProviderLimitsTests(unittest.TestCase):
    def test_defaults_and_hard_maxima_preserve_native_contract(self):
        value = WorkerLimits()
        self.assertEqual(value.to_dict(), dict(timeout_seconds=5.0, spec_max_bytes=16384,
            result_max_bytes=1048576, capture_max_bytes=65536, description_max_depth=32,
            terminate_grace_seconds=0.2, reap_timeout_seconds=1.0))
        self.assertEqual(resolve_worker_limits(), value)
        self.assertEqual(replace(value, timeout_seconds=300, capture_max_bytes=RESULT_MAX_BYTES).timeout_seconds, 300.)

    def test_time_values_are_positive_finite_bounded_and_not_booleans(self):
        for name in ('timeout_seconds', 'terminate_grace_seconds', 'reap_timeout_seconds'):
            for value in (True, False, '5', None, math.nan, math.inf, -math.inf, -1, 301):
                with self.subTest(name=name, value=value), self.assertRaises(ValueError):
                    replace(WorkerLimits(), **{name: value})
        for name in ('timeout_seconds', 'reap_timeout_seconds'):
            with self.assertRaises(ValueError): replace(WorkerLimits(), **{name: 0})
        self.assertEqual(replace(WorkerLimits(), terminate_grace_seconds=0).terminate_grace_seconds, 0.)

    def test_byte_and_depth_limits_are_exact_integers_with_no_unlimited_sentinel(self):
        for name, top in (('spec_max_bytes',16384), ('result_max_bytes',1048576),
                          ('capture_max_bytes',1048576), ('description_max_depth',32)):
            for value in (True, False, 1.0, '1', None, -1, top+1):
                with self.subTest(name=name,value=value), self.assertRaises(ValueError):
                    replace(WorkerLimits(), **{name:value})
            with self.subTest(name=name):
                self.assertEqual(getattr(replace(WorkerLimits(), **{name:top}), name), top)
        for name in ('spec_max_bytes', 'result_max_bytes', 'description_max_depth'):
            with self.assertRaises(ValueError): replace(WorkerLimits(), **{name:0})
        self.assertEqual(replace(WorkerLimits(), capture_max_bytes=0).capture_max_bytes, 0)

    def test_project_can_only_tighten_every_execution_limit(self):
        user = WorkerLimits(timeout_seconds=12, spec_max_bytes=1000, result_max_bytes=2000,
                            capture_max_bytes=100, description_max_depth=10)
        project = dict(timeout_seconds=6, spec_max_bytes=900, result_max_bytes=1800,
                       capture_max_bytes=0, description_max_depth=3)
        value = resolve_worker_limits(user=user, project=project)
        for name in project: self.assertEqual(getattr(value,name), project[name])
        for name in project:
            with self.subTest(name=name), self.assertRaises(ValueError):
                resolve_worker_limits(user=user, project={name:getattr(user,name)+1})
        self.assertEqual(resolve_worker_limits(user=user, project={}), user)

    def test_user_can_raise_defaults_but_not_absolute_data_bounds(self):
        with self.assertRaises(ValueError): resolve_worker_limits(project={'timeout_seconds':10})
        user=WorkerLimits(timeout_seconds=10,capture_max_bytes=131072)
        self.assertEqual(resolve_worker_limits(user=user,project={'timeout_seconds':9}).timeout_seconds,9)
        with self.assertRaises(ValueError): WorkerLimits(result_max_bytes=RESULT_MAX_BYTES+1)

    def test_project_cannot_disable_limits_or_shorten_cleanup(self):
        for project in ([], 'none', False, {'unknown':1}, {'timeout_seconds':None},
                        {'terminate_grace_seconds':0}, {'reap_timeout_seconds':0.01},
                        {'user':{}}, {1:5}):
            with self.subTest(project=project),self.assertRaises(ValueError):
                resolve_worker_limits(project=project)
        low=resolve_worker_limits(project={'timeout_seconds':0.001})
        self.assertEqual(low.reap_timeout_seconds, WorkerLimits().reap_timeout_seconds)

    def test_policy_capture_is_immutable_detached_and_revalidates_corruption(self):
        project={'timeout_seconds':2}
        value=resolve_worker_limits(project=project); project['timeout_seconds']=300
        self.assertEqual(value.timeout_seconds,2)
        value.to_dict()['timeout_seconds']=300
        self.assertEqual(value.timeout_seconds,2)
        with self.assertRaises(FrozenInstanceError): value.timeout_seconds=300
        object.__setattr__(value,'result_max_bytes',True)
        with self.assertRaises(ValueError): resolve_worker_limits(user=value)
        with self.assertRaises(ValueError): resolve_worker_limits(user={})

    def test_limit_validation_never_reads_or_imports_plugins_or_spawns(self):
        target=WorkerTarget('fixture','file','/no/such/plugin.py','0'*64)
        with patch('queuetie.provider_worker.subprocess.Popen',side_effect=AssertionError('spawn')):
            with self.assertRaises(ValueError):
                execute_provider(target,model_override={'provider':'fixture','spec':'x'},config={},
                                 approved=True,project_limits={'timeout_seconds':6})

    def test_cancellation_token_is_one_way_thread_safe_and_not_serialized(self):
        token=CancellationToken();self.assertFalse(token.cancelled)
        threads=[Thread(target=token.cancel) for _ in range(5)]
        for t in threads:t.start()
        for t in threads:t.join()
        self.assertTrue(token.cancelled);token.cancel();self.assertTrue(token.cancelled)
        target=WorkerTarget('fixture','file','/no/such/plugin.py','0'*64)
        with patch('queuetie.provider_worker.subprocess.Popen',side_effect=AssertionError('spawn')):
            report=execute_provider(target,model_override={'provider':'fixture','spec':'x'},config={},
                                    approved=True,cancellation=token)
        self.assertEqual(report.resolution.reason,'worker_cancelled')
        self.assertEqual(report.phase,'not_started');self.assertIsNone(report.pid)
        self.assertIsNone(report.cleanup)
        with self.assertRaises(ValueError):
            execute_provider(target,model_override={'provider':'fixture','spec':'x'},config={},
                             approved=True,cancellation=lambda: True)

    def test_custom_spec_limit_counts_decoded_utf8_without_changing_storage(self):
        target=WorkerTarget('fixture','file','/no/such/plugin.py','0'*64)
        pair={'provider':'fixture','spec':'é🧠'}
        with patch('queuetie.provider_worker.subprocess.Popen',side_effect=AssertionError('spawn')):
            report=execute_provider(target,model_override=pair,config={},approved=True,
                                    project_limits={'spec_max_bytes':5})
        self.assertEqual(report.resolution.reason,'worker_input_limit')
        self.assertEqual(report.resolution.model_override,pair)
        self.assertIsNone(report.pid)

    def test_frame_lower_limit_is_checked_from_header_before_payload(self):
        import struct
        reader=FrameReader(max_bytes=4096)
        self.assertEqual(reader.feed(struct.pack('!I',4096)),[])
        self.assertEqual(reader.feed(b'x'*4096),[b'x'*4096]);reader.finish()
        for size,code in ((4097,'worker_result_limit'),(RESULT_MAX_BYTES+1,'invalid_worker_message')):
            reader=FrameReader(max_bytes=4096)
            with self.assertRaises(ResultBoundaryError) as caught: reader.feed(struct.pack('!I',size))
            self.assertEqual(caught.exception.code,code)
            self.assertLessEqual(len(reader.buffer),4)
        for value in (0,True,RESULT_MAX_BYTES+1):
            with self.assertRaises(ValueError):FrameReader(max_bytes=value)

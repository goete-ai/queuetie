"""14.03: real selected-provider isolation and strict control-plane integration."""
from __future__ import annotations

import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import py_compile
import signal
import subprocess
import sys
import tempfile
import textwrap
import time
import unittest
from unittest.mock import patch

from queuetie.provider_contract import PluginIdentity
from queuetie.provider_worker import WorkerTarget, execute_provider

ROOT = Path(__file__).resolve().parents[1]
PAIR = {'provider': 'fixture', 'spec': '\ufeff  café 🧠\r\n\t${HOME}\x1b\u202e'}
IDENTITY = PluginIdentity(1, 'fixture', '1.0', 'fixture.model.v1')


def source(body="return ModelSpecResult({'raw': raw_spec, 'config': config, 'pid': os.getpid()})",
           *, prelude='', provider='fixture', version=1, export='plugin = Plugin()'):
    return ("import os, sys\nfrom queuetie.provider_api import (ModelSpecResult, Diagnostic, "
            "InvalidModelSpecError, InvalidProviderConfigError)\n" + prelude + '\n'
            + "class Plugin:\n" + f"    api_version = {version!r}\n    provider_id = {provider!r}\n"
            + "    plugin_version = '1.0'\n    description_schema = 'fixture.model.v1'\n"
            + "    def parse_model_spec(self, raw_spec, *, config):\n"
            + textwrap.indent(body, '        ') + '\n' + export + '\n')


class ProviderWorkerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='queuetie worker cases ')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.counter = 0

    def target(self, code):
        self.counter += 1
        path = self.root / f'plugin {self.counter}.py'
        path.write_text(code, encoding='utf-8')
        return WorkerTarget('fixture', 'file', str(path), hashlib.sha256(path.read_bytes()).hexdigest())

    def run_plugin(self, code=None, *, config=None, target=None, **kwargs):
        return execute_provider(target or self.target(code or source()), model_override=PAIR,
                                config={} if config is None else config, approved=True, **kwargs)

    def assert_failure(self, result, reason, *, status='plugin_error'):
        self.assertEqual((result.resolution.status, result.resolution.reason), (status, reason), result)
        self.assertEqual(result.resolution.model_override, PAIR)
        self.assertIsNone(result.resolution.description)
        self.assertTrue(any(d.severity == 'error' for d in result.resolution.diagnostics))

    def test_success_is_a_different_process_with_exact_detached_input(self):
        config = {'nested': {'raw': PAIR['spec']}, 'list': [True, None, 42]}
        result = self.run_plugin(config=config, expected_plugin=IDENTITY)
        self.assertEqual(result.resolution.status, 'valid')
        self.assertEqual(result.resolution.plugin, IDENTITY)
        self.assertEqual(result.resolution.description['raw'], PAIR['spec'])
        self.assertEqual(result.resolution.description['config'], config)
        self.assertEqual(result.resolution.description['pid'], result.pid)
        self.assertNotEqual(result.pid, os.getpid())
        self.assertEqual(result.returncode, 0)
        self.assertNotIn('_queuetie_selected_', ' '.join(sys.modules))
        config['list'].append('new')
        self.assertEqual(result.resolution.description['config']['list'], [True, None, 42])

    def test_false_approval_never_reads_or_starts_a_candidate(self):
        target = WorkerTarget('fixture', 'file', str(self.root/'missing.py'), '0'*64)
        with patch('queuetie.provider_worker.subprocess.Popen', side_effect=AssertionError('spawn')):
            report = execute_provider(target, model_override=PAIR, config={'not_json': object()}, approved=False)
        self.assertEqual(report.resolution.status, 'unvalidated')
        self.assertEqual(report.resolution.reason, 'provider_untrusted')
        self.assertIsNone(report.pid)
        self.assertEqual((report.stdout, report.stderr), (b'', b''))

    def test_host_arguments_are_explicit_and_bound_before_spawn(self):
        target = self.target(source())
        with patch('queuetie.provider_worker.subprocess.Popen', side_effect=AssertionError('spawn')):
            for approved in (1, None, 'true'):
                with self.subTest(approved=approved), self.assertRaises(ValueError):
                    execute_provider(target, model_override=PAIR, config={}, approved=approved)
            with self.assertRaises(TypeError):
                execute_provider(target, model_override=PAIR, config={})
            with self.assertRaises(ValueError):
                execute_provider(target, model_override={'provider':'other','spec':'x'}, config={}, approved=True)
            with self.assertRaises(ValueError):
                execute_provider(target, model_override=None, config={}, approved=True)

    def test_non_json_config_cannot_carry_tracker_or_publication_handles(self):
        class HostHandle:
            def __repr__(self): raise AssertionError('must not inspect handle')
        cyclic = {}; cyclic['self'] = cyclic
        target = self.target(source())
        with patch('queuetie.provider_worker.subprocess.Popen', side_effect=AssertionError('spawn')):
            for config in ({'tracker': HostHandle()}, cyclic, {'x': float('nan')}, {'x': '\ud800'}, [], {1: 'x'}):
                with self.subTest(kind=type(config)):
                    result = self.run_plugin(target=target, config=config)
                    self.assert_failure(result, 'invalid_provider_config')
                    self.assertIsNone(result.pid)

    def test_configuration_mutation_is_confined_to_one_worker(self):
        config = {'values': [1]}
        code = source("config['values'].append(2)\nreturn ModelSpecResult({'values': config['values']})")
        first = self.run_plugin(code, config=config)
        second = self.run_plugin(code, config=config)
        self.assertEqual(config, {'values':[1]})
        self.assertEqual(first.resolution.description, {'values':[1,2]})
        self.assertEqual(second.resolution.description, first.resolution.description)
        self.assertNotEqual(first.pid, second.pid)

    def test_import_and_parse_output_including_binary_is_separate(self):
        code = source("os.write(1, b'parse\\xff')\nos.write(2, b'parse\\x00')\nreturn ModelSpecResult({'ok': True})",
            prelude="print('import stdout')\nprint('import stderr', file=sys.stderr)\nos.write(1, b'raw\\x1b')")
        report = self.run_plugin(code)
        self.assertEqual(report.resolution.status, 'valid')
        self.assertEqual(report.stdout, b'import stdout\nraw\x1bparse\xff')
        self.assertEqual(report.stderr, b'import stderr\nparse\x00')
        self.assertNotIn('import stdout', repr(report))

    def test_no_project_pythonpath_user_site_or_sibling_imports(self):
        poison = self.root/'poison'; poison.mkdir()
        for filename in ('json.py', 'pathlib.py', 'sitecustomize.py', 'usercustomize.py'):
            (poison/filename).write_text("raise RuntimeError('CWD OR ENV POISON')\n")
        (self.root/'worker_only_sibling.py').write_text("raise RuntimeError('SIBLING POISON')\n")
        code = source("""import json, pathlib
try:
    import worker_only_sibling
except ModuleNotFoundError:
    sibling_missing = True
return ModelSpecResult({'cwd': os.getcwd(), 'paths': sys.path, 'stdin': sys.stdin.read(),
    'home': os.environ.get('HOME'), 'secret': os.environ.get('PROVIDER_SECRET'),
    'pythonpath': os.environ.get('PYTHONPATH'), 'sibling_missing': sibling_missing,
    'isolated': sys.flags.isolated, 'no_site': sys.flags.no_site, 'no_user_site': sys.flags.no_user_site})""")
        cwd = os.getcwd()
        try:
            os.chdir(poison)
            with patch.dict(os.environ, PYTHONPATH=str(poison), PYTHONSTARTUP=str(poison/'json.py'), PROVIDER_SECRET='never forward'):
                report = self.run_plugin(code)
        finally:
            os.chdir(cwd)
        self.assertEqual(report.resolution.status, 'valid')
        data = report.resolution.description
        self.assertNotEqual(data['cwd'], str(poison))
        # HOME is passed as created; getcwd() reports the canonical path (macOS /private/var).
        self.assertEqual(os.path.realpath(data['home']), data['cwd'])
        self.assertFalse(Path(data['cwd']).exists())
        self.assertNotIn('', data['paths'])
        self.assertNotIn(str(poison), data['paths'])
        self.assertNotIn(str(self.root), data['paths'])
        self.assertEqual(data['stdin'], '')
        self.assertIsNone(data['secret']); self.assertIsNone(data['pythonpath'])
        self.assertTrue(data['sibling_missing'])
        self.assertEqual((data['isolated'], data['no_site'], data['no_user_site']), (1,1,1))

    def test_inheritable_host_file_descriptor_is_not_a_task_handle(self):
        path = self.root/'private-state'; path.write_text('host-only')
        fd = os.open(path, os.O_RDONLY)
        try:
            os.set_inheritable(fd, True)
            info = os.fstat(fd)
            code = source("""try:
    info = os.fstat(config['fd'])
    same = [info.st_dev, info.st_ino] == config['identity']
except OSError:
    same = False
return ModelSpecResult({'same_handle': same})""")
            result = self.run_plugin(code, config={'fd':fd, 'identity':[info.st_dev,info.st_ino]})
            self.assertEqual(result.resolution.description, {'same_handle':False})
        finally:
            os.close(fd)

    def test_changed_source_digest_rejects_before_execution(self):
        marker = self.root/'executed'
        target = self.target(source())
        Path(target.target).write_text(f"open({str(marker)!r}, 'w').write('BAD')\n")
        report = self.run_plugin(target=target)
        self.assert_failure(report, 'import_failed')
        self.assertEqual(report.resolution.diagnostics[0].code, 'candidate_changed')
        self.assertFalse(marker.exists())

    def test_file_loader_does_not_use_stale_bytecode(self):
        target = self.target(source("return ModelSpecResult({'value': 'old'})"))
        path = Path(target.target); before = path.stat()
        py_compile.compile(str(path), doraise=True)
        path.write_text(path.read_text().replace("'old'", "'new'"))
        os.utime(path, ns=(before.st_atime_ns, before.st_mtime_ns))
        target = WorkerTarget('fixture','file',str(path),hashlib.sha256(path.read_bytes()).hexdigest())
        self.assertEqual(self.run_plugin(target=target).resolution.description, {'value':'new'})

    def test_missing_nonregular_and_symlink_sources_fail_without_blocking(self):
        normal = self.target(source()); symlink = self.root/'link.py'; symlink.symlink_to(normal.target)
        fifo = self.root/'pipe.py'; os.mkfifo(fifo)
        directory = self.root/'directory.py'; directory.mkdir()
        for path in (self.root/'missing.py', symlink, fifo, directory):
            with self.subTest(path=path.name):
                target = WorkerTarget('fixture','file',str(path),normal.sha256)
                self.assert_failure(self.run_plugin(target=target), 'import_failed')

    def test_import_failures_and_missing_dependencies_are_distinct(self):
        for prelude, reason in (("raise RuntimeError('secret\\x1b')", 'import_failed'),
                ('import queuetie_missing_dependency_1403', 'missing_dependency'),
                ("from queuetie.provider_contract import PluginContractError\nraise PluginContractError('x','x','secret')", 'import_failed')):
            with self.subTest(reason=reason):
                report = self.run_plugin(source(prelude="print('before import failure')\n"+prelude))
                self.assert_failure(report, reason)
                self.assertEqual(report.stdout, b'before import failure\n')
                self.assertNotIn('secret', str(report.resolution.to_dict()))
        self.assert_failure(self.run_plugin('this is not python!'), 'import_failed')

    def test_export_and_interface_failures_do_not_parse(self):
        marker = self.root/'called'
        body = f"open({str(marker)!r}, 'w').write('BAD')\nreturn ModelSpecResult({{}})"
        for export in ('', 'plugin = None', 'plugin = Plugin', 'plugin = sys', 'plugin = object()'):
            with self.subTest(export=export):
                self.assert_failure(self.run_plugin(source(body, export=export)), 'invalid_plugin_interface')
        invalid = source(body).replace('raw_spec, *, config', 'raw_spec, config')
        self.assert_failure(self.run_plugin(invalid), 'invalid_plugin_interface')
        self.assertFalse(marker.exists())

    def test_api_and_provider_are_bound_before_parsing(self):
        for code, reason in ((source(version=2),'unsupported_api_version'),
                             (source(version=True),'invalid_plugin_interface'),
                             (source(provider='other'),'provider_identity_mismatch')):
            with self.subTest(reason=reason):
                report = self.run_plugin(code)
                self.assert_failure(report, reason)
                self.assertIsNone(report.resolution.plugin)
        marker = self.root/'parsed'
        report = self.run_plugin(source(f"open({str(marker)!r}, 'w').write('BAD')\nreturn ModelSpecResult({{}})"),
                                 expected_plugin=PluginIdentity(1,'fixture','other','fixture.model.v1'))
        self.assert_failure(report, 'provider_identity_mismatch')
        self.assertFalse(marker.exists())

    def test_parse_rejection_config_and_unexpected_errors_are_typed(self):
        for expression, status, reason in (
            ("InvalidModelSpecError('bad', diagnostics=(Diagnostic('bad.option','bad','error',0,1),))", 'invalid','invalid_model_spec'),
            ("InvalidProviderConfigError('unsupported configuration')",'plugin_error','invalid_provider_config'),
            ("RuntimeError('not in diagnostics')",'plugin_error','plugin_exception')):
            with self.subTest(reason=reason):
                report = self.run_plugin(source('raise '+expression))
                self.assert_failure(report, reason, status=status)
                self.assertEqual(report.resolution.plugin, IDENTITY)
                self.assertNotIn('not in diagnostics', str(report.resolution.to_dict()))

    def test_invalid_plugin_results_remain_typed(self):
        for body in ("return {'model':'not an SDK result'}", "return ModelSpecResult({'number':float('nan')})",
                     "x={}; x['self']=x; return ModelSpecResult(x)",
                     "return ModelSpecResult({}, (Diagnostic('oops','success error'),))"):
            with self.subTest(body=body):
                self.assert_failure(self.run_plugin(source(body)), 'invalid_plugin_result')

    def test_system_exit_and_keyboard_interrupt_are_child_failures(self):
        for statement in ('raise SystemExit(0)', 'raise SystemExit(23)', 'raise KeyboardInterrupt'):
            for stage in ('import','parse'):
                with self.subTest(statement=statement,stage=stage):
                    code = source(prelude=statement) if stage=='import' else source(statement)
                    report = self.run_plugin(code)
                    self.assert_failure(report,'worker_terminated')
                    self.assertEqual(report.phase, stage)

    def test_abrupt_exit_and_signal_do_not_pass_as_success(self):
        for stage in ('import','parse'):
            for code in (0, 23):
                with self.subTest(stage=stage,code=code):
                    statement = f'os._exit({code})'
                    program = source(prelude=statement) if stage=='import' else source(statement)
                    report = self.run_plugin(program)
                    self.assert_failure(report,'worker_terminated')
                    self.assertEqual(report.returncode, code)
        report = self.run_plugin(source('import signal\nos.kill(os.getpid(), signal.SIGTERM)'))
        self.assert_failure(report,'worker_terminated')
        self.assertEqual(report.returncode, -signal.SIGTERM)

    def test_unrelated_broken_candidates_are_not_enumerated(self):
        marker = self.root/'unrelated-executed'
        (self.root/'unrelated.py').write_text(f"open({str(marker)!r}, 'w').write('BAD')\nraise RuntimeError('broken')")
        with patch.object(importlib.metadata,'entry_points',side_effect=AssertionError('no discovery')):
            report = self.run_plugin()
        self.assertEqual(report.resolution.status,'valid')
        self.assertFalse(marker.exists())

    def test_entry_point_uses_selected_root_dotted_export_and_relative_dependency(self):
        package = self.root/'fixture_package'; package.mkdir()
        (package/'__init__.py').write_text("print('package init')\n")
        (package/'helper.py').write_text("VALUE='relative'\n")
        (package/'provider.py').write_text(source("return ModelSpecResult({'value': VALUE,'raw':raw_spec})",
            prelude='from .helper import VALUE\nfrom types import SimpleNamespace',
            export='exports = SimpleNamespace(plugin=Plugin())'))
        target = WorkerTarget('fixture','entry_point','fixture_package.provider:exports.plugin',import_root=str(self.root))
        result = self.run_plugin(target=target)
        self.assertEqual(result.resolution.description,{'value':'relative','raw':PAIR['spec']})
        self.assertEqual(result.stdout,b'package init\n')
        self.assertNotIn('fixture_package',sys.modules)

    def test_entry_point_wrong_export_and_identity_are_typed(self):
        path=self.root/'registered.py'; path.write_text(source())
        target=WorkerTarget('fixture','entry_point','registered:missing',import_root=str(self.root))
        self.assert_failure(self.run_plugin(target=target),'invalid_plugin_interface')
        path.write_text(source(provider='other'))
        target=WorkerTarget('fixture','entry_point','registered:plugin',import_root=str(self.root))
        self.assert_failure(self.run_plugin(target=target),'provider_identity_mismatch')

    def test_entry_point_will_not_fall_back_to_other_roots(self):
        (self.root/'cwd_only.py').write_text(source())
        empty=self.root/'empty'; empty.mkdir()
        target=WorkerTarget('fixture','entry_point','cwd_only:plugin',import_root=str(empty))
        with patch.dict(os.environ,PYTHONPATH=str(self.root)):
            self.assert_failure(self.run_plugin(target=target),'import_failed')
        outside=self.root/'outside'; outside.mkdir()
        (outside/'target.py').symlink_to(self.root/'cwd_only.py')
        target=WorkerTarget('fixture','entry_point','target:plugin',import_root=str(outside))
        self.assert_failure(self.run_plugin(target=target),'import_failed')

    def test_large_requests_replies_and_both_logs_cross_pipe_capacity(self):
        code=source("os.write(1,b'x'*60000)\nos.write(2,b'y'*60000)\nreturn ModelSpecResult({'config':config,'raw':raw_spec})")
        result=self.run_plugin(code,config={'large':'z'*200_000})
        self.assertEqual(result.resolution.status,'valid')
        self.assertEqual(len(result.resolution.description['config']['large']),200_000)
        self.assertEqual(result.stdout,b'x'*60000); self.assertEqual(result.stderr,b'y'*60000)

    def test_launch_failure_is_typed_without_exception_text(self):
        with patch('queuetie.provider_worker.subprocess.Popen',side_effect=OSError('secret failed command')):
            report=self.run_plugin()
        self.assert_failure(report,'worker_terminated')
        self.assertEqual(report.resolution.diagnostics[0].code,'worker_start_failed')
        self.assertNotIn('secret',str(report.resolution.to_dict()))

    def test_host_interrupt_propagates_after_reaping_worker(self):
        processes=[]
        def interrupt(process,*args):
            processes.append(process)
            raise KeyboardInterrupt
        with patch('queuetie.provider_worker._exchange',side_effect=interrupt):
            with self.assertRaises(KeyboardInterrupt): self.run_plugin(source('import time\ntime.sleep(30)'))
        self.assertEqual(len(processes),1)
        self.assertIsNotNone(processes[0].poll())

    def test_emergency_guards_reject_hangs_and_output_without_success(self):
        with patch('queuetie.provider_worker.WORKER_TIMEOUT_SECONDS',0.5):
            report=self.run_plugin(source(prelude='import time\ntime.sleep(30)'))
        self.assert_failure(report,'worker_timeout')
        self.assertIsNotNone(report.returncode)
        report=self.run_plugin(source(prelude="os.write(1,b'x'*70000)"))
        self.assert_failure(report,'worker_output_limit')
        self.assertEqual(len(report.stdout),65536)
        self.assertTrue(report.stdout_truncated)
        self.assertIsNotNone(report.returncode)


class WorkerCleanupTests(unittest.TestCase):
    def test_exited_unreaped_group_is_absent_not_a_cleanup_error(self):
        # macOS refuses killpg with EPERM (not ESRCH) while every member of the
        # group has exited but is unreaped. That must not turn a correctly
        # classified outcome into worker_terminated (23.04 finding).
        from queuetie.provider_limits import WorkerLimits
        from queuetie.provider_worker import _stop
        process = subprocess.Popen([sys.executable, '-c', 'pass'], start_new_session=True,
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.addCleanup(lambda: process.poll())
        if hasattr(os, 'waitid'):
            os.waitid(os.P_PID, process.pid, os.WEXITED | os.WNOWAIT)
        else:
            # CPython on macOS does not expose waitid. Observe the actual
            # zombie with the system ps without poll()/wait() reaping it.
            deadline = time.monotonic() + 10
            while True:
                state = subprocess.run(['ps', '-o', 'stat=', '-p', str(process.pid)],
                                       check=True, capture_output=True, text=True,
                                       timeout=10).stdout.strip()
                if state.startswith('Z'):
                    break
                self.assertLess(time.monotonic(), deadline, 'child did not exit unreaped')
                time.sleep(0.01)
        cleanup = _stop(process, WorkerLimits())
        self.assertEqual(cleanup.errors, ())
        self.assertTrue(cleanup.leader_reaped)
        self.assertEqual(process.returncode, 0)

    def test_refused_signal_to_a_running_leader_is_still_a_cleanup_error(self):
        from queuetie.provider_limits import WorkerLimits
        from queuetie.provider_worker import _stop
        process = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(30)'],
                                   start_new_session=True)
        self.addCleanup(process.wait)
        self.addCleanup(process.kill)
        real = os.killpg
        with patch('queuetie.provider_worker.os.killpg',
                   side_effect=lambda pid, sig: (_ for _ in ()).throw(PermissionError(1, 'refused'))
                   if sig == signal.SIGTERM else real(pid, sig)):
            cleanup = _stop(process, WorkerLimits())
        self.assertIn('cleanup_os_error', cleanup.errors)

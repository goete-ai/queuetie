"""15.05: reviewed byte identity, user authority and real worker boundaries."""
from __future__ import annotations
import dataclasses
import hashlib
import importlib
import json
import multiprocessing
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

from queuetie import provider_artifacts as artifacts
from queuetie import provider_trust as trust
from queuetie import provider_discovery as discovery
from queuetie import provider_entry_points as ep
from queuetie.provider_registry import build_provider_registry
from queuetie.provider_worker import execute_provider
from queuetie.provider_worker_protocol import WorkerTarget
from test_provider_worker import source

PAIR = {'provider': 'example', 'spec': '\ufeff  Ω\r\n${HOME}\x1b\u202e'}


def capture(root, project=None, provider='example'):
    candidates = build_provider_registry(discovery.discover_providers(additional_roots=[root])).candidates
    candidate, = [c for c in candidates if c.provider_id == provider and c.source == 'file']
    return artifacts.capture_artifact(candidate, project_root=project)


def concurrent_approval(root, project, state, provider):
    trust.UserTrustStore(Path(state), Path(project)).approve(capture(Path(root), Path(project), provider))


class ProviderTrustTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='qt trust Ω ')
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.project = self.root / 'project'; self.project.mkdir(mode=0o700)
        self.plugins = self.project / 'providers'; self.plugins.mkdir(mode=0o700)
        self.user = self.root / 'user'; self.user.mkdir(mode=0o700)
        self.state = self.user / 'state'
        self.store = trust.UserTrustStore(self.state, self.project)
        self.plugin = self.plugins / 'example.py'
        self.write(self.plugin, source(provider='example'))

    def write(self, path, text):
        path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        path.write_bytes(text if isinstance(text, bytes) else text.encode('utf-8'))
        path.chmod(0o600)
        return path

    def artifact(self): return capture(self.plugins, self.project)

    def declare(self, *files):
        return self.write(self.plugins / 'example.provider.json', json.dumps({'schema_version': 1, 'files': list(files)}))

    def approve(self):
        a = self.artifact(); self.store.approve(a)
        return a, self.store.authorize(a)

    def execute(self, handle, config=None):
        return handle.execute(model_override=PAIR, config={} if config is None else config)

    def state_bytes(self): return (self.state / 'provider-trust.json').read_bytes()

    def test_read_without_state_creates_nothing(self):
        before = sorted(self.root.rglob('*'))
        self.assertFalse(self.store.inspect(self.artifact()).trusted)
        self.assertEqual(self.store.snapshot(), {'schema_version': 1, 'approvals': {}, 'directories': {}})
        self.assertEqual(sorted(self.root.rglob('*')), before)

    def test_approval_is_local_private_detached_and_idempotent(self):
        a, handle = self.approve(); old = self.state_bytes()
        self.assertFalse(self.store.approve(a)['changed'])
        self.assertEqual(self.state_bytes(), old)
        self.assertEqual(self.state.stat().st_mode & 0o777, 0o700)
        for name in ('provider-trust.json', '.provider-trust.lock'):
            self.assertEqual((self.state / name).stat().st_mode & 0o777, 0o600)
        snapshot = self.store.snapshot(); snapshot['approvals'].clear()
        self.assertEqual(len(self.store.snapshot()['approvals']), 1)
        report = handle.decision.as_dict(); report['trusted'] = False
        self.assertTrue(handle.decision.trusted)
        self.assertEqual(handle.decision.scope, 'pinned_artifact')
        self.assertEqual(handle.decision.registry_assertion().scope, 'pinned_artifact')

    def test_revoke_reapprove_invalidates_old_lease(self):
        a, handle = self.approve()
        self.assertTrue(self.store.revoke(a)['changed'])
        before = self.state_bytes(); self.assertFalse(self.store.revoke(a)['changed'])
        self.assertEqual(self.state_bytes(), before)
        self.assertEqual(self.store.inspect(a).reason, 'approval_revoked')
        self.store.approve(a)
        self.assertTrue(self.store.inspect(a).trusted)
        with self.assertRaises(trust.ProviderTrustError) as error: handle.recheck()
        self.assertEqual(error.exception.code, 'authorization_changed')

    def test_revoke_remains_possible_when_source_disappears(self):
        a, _ = self.approve(); self.plugin.unlink()
        self.assertTrue(self.store.revoke(a)['changed'])
        self.assertTrue(next(iter(self.store.snapshot()['approvals'].values()))['revoked'])

    def test_content_and_helper_resource_and_declaration_changes_invalidate(self):
        self.write(self.plugins / 'helper.py', 'VALUE = 1\n')
        self.write(self.plugins / 'data.bin', b'\0\xff')
        declaration = self.declare('helper.py', 'data.bin')
        a, _ = self.approve()
        for path in (self.plugin, self.plugins / 'helper.py', self.plugins / 'data.bin', declaration):
            old = path.read_bytes()
            with self.subTest(file=path.name):
                path.write_bytes(old + b' ')
                self.assertEqual(self.store.inspect(a).reason, 'artifact_changed')
                fresh = self.artifact()
                self.assertFalse(self.store.inspect(fresh).trusted)
                path.write_bytes(old)
        self.assertTrue(self.store.inspect(a).trusted)

    def test_touch_without_byte_change_preserves_fingerprint(self):
        a, _ = self.approve(); s = self.plugin.stat()
        os.utime(self.plugin, ns=(s.st_atime_ns, s.st_mtime_ns + 1000000))
        self.assertEqual(a.fingerprint, self.artifact().fingerprint)
        self.assertTrue(self.store.inspect(a).trusted)

    def test_capture_and_approval_do_not_import_or_execute(self):
        self.write(self.plugin, 'raise RuntimeError("would load")\n')
        with patch.object(importlib, 'import_module', side_effect=AssertionError('import')), patch.object(subprocess, 'Popen', side_effect=AssertionError('spawn')):
            a = self.artifact(); self.store.approve(a)
            self.assertTrue(self.store.inspect(a).trusted)
        self.assertNotIn('example', sys.modules)

    def test_capture_is_immutable_and_wire_roundtrip_exact(self):
        a = self.artifact(); self.assertEqual(artifacts.decode_artifact(a.wire_bytes()), a)
        self.assertEqual(a.bytes_for('example.py'), self.plugin.read_bytes())
        report = a.as_dict(); report['files'][0]['sha256'] = '0' * 64
        self.assertNotEqual(a.as_dict(), report)
        with self.assertRaises(dataclasses.FrozenInstanceError): a.files = ()

    def test_wire_rejects_schema_duplicate_base64_and_extra_fields(self):
        raw = json.loads(self.artifact().wire_bytes())
        bad = [dict(raw, schema_version=True), dict(raw, extra=1)]
        v = json.loads(json.dumps(raw)); v['files'][0]['content'] = '***'; bad.append(v)
        for data in bad:
            with self.subTest(data=str(data)[:80]), self.assertRaises(artifacts.ArtifactError):
                artifacts.decode_artifact(json.dumps(data).encode())
        with self.assertRaises(artifacts.ArtifactError): artifacts.decode_artifact(b'{"schema_version":1,"schema_version":1}')

    def test_declaration_rejects_malformed_duplicate_and_unknown_fields(self):
        path = self.plugins / 'example.provider.json'
        for raw in ('{', '{"schema_version":1,"files":[],"files":[]}', '{"schema_version":true,"files":[]}', '{"schema_version":1,"files":[],"trust":true}'):
            with self.subTest(raw=raw):
                self.write(path, raw)
                with self.assertRaises(artifacts.ArtifactError): self.artifact()

    def test_declaration_rejects_escape_absolute_and_native_paths(self):
        for path in ('../evil.py', '/evil.py', 'a//b.py', 'a/./b.py', 'a\\b.py', 'native.so', '__pycache__/helper.pyc'):
            with self.subTest(path=path):
                self.declare(path)
                with self.assertRaises(artifacts.ArtifactError): self.artifact()

    def test_missing_and_duplicate_declared_dependencies_are_rejected(self):
        for values in (('missing.py',), ('example.py', 'example.py')):
            self.declare(*values)
            with self.assertRaises(artifacts.ArtifactError): self.artifact()

    def test_regular_file_and_total_capture_limits(self):
        with patch.object(artifacts, 'ARTIFACT_MAX_BYTES', 8), self.assertRaises(artifacts.ArtifactError): self.artifact()
        self.write(self.plugin, b'x' * (artifacts.ARTIFACT_FILE_MAX_BYTES + 1))
        with self.assertRaises(artifacts.ArtifactError): self.artifact()

    def test_declared_initializers_are_captured_and_new_initializer_invalidates(self):
        self.write(self.plugins / 'helpers' / 'value.py', 'VALUE = 1\n')
        self.declare('helpers/value.py'); a, _ = self.approve()
        self.write(self.plugins / 'helpers' / '__init__.py', 'VALUE = 2\n')
        b = self.artifact()
        self.assertIn('helpers/__init__.py', [f.path for f in b.files])
        self.assertFalse(self.store.inspect(a).trusted)
        self.assertFalse(self.store.inspect(b).trusted)

    def test_helpers_cannot_shadow_runtime_or_collide_modules(self):
        self.write(self.plugins / 'json.py', '')
        self.declare('json.py')
        with self.assertRaises(artifacts.ArtifactError): self.artifact()
        self.write(self.plugins / 'h.py', ''); self.write(self.plugins / 'h' / '__init__.py', '')
        self.declare('h.py', 'h/__init__.py')
        with self.assertRaises(artifacts.ArtifactError): self.artifact()

    def test_symlink_file_and_intermediate_helper_are_not_followed(self):
        other = self.write(self.root / 'other.py', '')
        reviewed = self.artifact()
        self.plugin.unlink(); self.plugin.symlink_to(other)
        with self.assertRaises(artifacts.ArtifactError): artifacts.recheck_artifact(reviewed)
        self.plugin.unlink(); self.write(self.plugin, source(provider='example'))
        (self.plugins / 'alias').symlink_to(self.root, target_is_directory=True)
        self.declare('alias/other.py')
        with self.assertRaises(artifacts.ArtifactError): self.artifact()

    def test_symlink_retarget_after_review_prevents_approval(self):
        a = self.artifact(); original = self.plugin.read_bytes(); self.plugin.unlink()
        target = self.write(self.root / 'same.py', original); self.plugin.symlink_to(target)
        with self.assertRaises(artifacts.ArtifactError): self.store.approve(a)
        self.assertFalse(self.store.inspect(a).trusted)

    def test_special_helper_file_rejected_without_blocking(self):
        os.mkfifo(self.plugins / 'pipe'); self.declare('pipe')
        start = time.monotonic()
        with self.assertRaises(artifacts.ArtifactError): self.artifact()
        self.assertLess(time.monotonic() - start, 2)

    def test_copied_projects_do_not_copy_authority(self):
        a, _ = self.approve(); other = self.root / 'copy'; shutil.copytree(self.project, other)
        b = capture(other / 'providers', other)
        self.assertNotEqual(a.fingerprint, b.fingerprint)
        self.assertFalse(trust.UserTrustStore(self.state, other).inspect(b).trusted)

    def test_project_configuration_cannot_approve_or_redirect_store(self):
        self.write(self.project / 'queuetie.toml', '[providers]\ntrust_all=true\ntrust_store="providers"\n')
        self.assertFalse(self.store.inspect(self.artifact()).trusted)
        with self.assertRaises(trust.ProviderTrustError): trust.UserTrustStore(self.project / 'state', self.project)
        with self.assertRaises(trust.ProviderTrustError): trust.UserTrustStore(self.plugins / 'state').approve(self.artifact())

    def test_user_environment_locations_are_captured_and_absolute(self):
        env = {'HOME': str(self.user)}
        s = trust.UserTrustStore.from_user_environment(project_root=self.project, environment=env)
        env['HOME'] = str(self.project)
        self.assertEqual(s.directory, self.user / '.local/state/queuetie')
        s = trust.UserTrustStore.from_user_environment(environment={'XDG_STATE_HOME': str(self.user), 'HOME': '/unused'})
        self.assertEqual(s.directory, self.user / 'queuetie')
        for env in ({}, {'HOME': 'relative'}, {'XDG_STATE_HOME': 'relative', 'HOME': str(self.user)}):
            with self.subTest(env=env), self.assertRaises((trust.ProviderTrustError, artifacts.ArtifactError)):
                trust.UserTrustStore.from_user_environment(environment=env)

    def test_unsafe_existing_store_directory_is_refused_not_chmodded(self):
        self.state.mkdir(mode=0o755); self.state.chmod(0o755)
        with self.assertRaises(trust.ProviderTrustError): self.store.approve(self.artifact())
        self.assertEqual(self.state.stat().st_mode & 0o777, 0o755)

    def test_store_symlinks_and_writable_ancestor_are_refused(self):
        elsewhere = self.root / 'elsewhere'; elsewhere.mkdir(mode=0o700)
        self.state.symlink_to(elsewhere, target_is_directory=True)
        with self.assertRaises(trust.ProviderTrustError): self.store.approve(self.artifact())
        self.state.unlink(); self.user.chmod(0o777)
        try:
            with self.assertRaises(trust.ProviderTrustError): self.store.approve(self.artifact())
        finally: self.user.chmod(0o700)

    def test_malformed_state_fails_closed_without_rewriting(self):
        a, _ = self.approve(); path = self.state / 'provider-trust.json'; old = path.read_bytes()
        for raw in (b'{', b'{"schema_version":1,"schema_version":1}', b'{"schema_version":true,"approvals":{},"directories":{}}'):
            with self.subTest(raw=raw):
                self.write(path, raw)
                with self.assertRaises(trust.ProviderTrustError): self.store.inspect(a)
                with self.assertRaises(trust.ProviderTrustError): self.store.approve(a)
                self.assertEqual(path.read_bytes(), raw)
        self.write(path, old)

    def test_forged_fingerprint_in_state_rejected(self):
        a, _ = self.approve(); value = self.store.snapshot()
        next(iter(value['approvals'].values()))['artifact']['fingerprint'] = '0' * 64
        self.write(self.state / 'provider-trust.json', json.dumps(value))
        with self.assertRaises(trust.ProviderTrustError): self.store.inspect(a)

    def test_unsafe_state_mode_link_or_fifo_rejected(self):
        a, _ = self.approve(); path = self.state / 'provider-trust.json'; raw = path.read_bytes()
        path.chmod(0o644)
        with self.assertRaises(trust.ProviderTrustError): self.store.inspect(a)
        path.chmod(0o600); os.link(path, self.root / 'hardlink')
        with self.assertRaises(trust.ProviderTrustError): self.store.inspect(a)
        (self.root / 'hardlink').unlink(); path.unlink()
        other = self.write(self.root / 'other-state', raw); path.symlink_to(other)
        with self.assertRaises(trust.ProviderTrustError): self.store.inspect(a)
        path.unlink(); os.mkfifo(path)
        with self.assertRaises(trust.ProviderTrustError): self.store.inspect(a)

    def test_missing_or_unsafe_lock_fails_closed(self):
        a, _ = self.approve(); lock = self.state / '.provider-trust.lock'
        lock.chmod(0o644)
        with self.assertRaises(trust.ProviderTrustError): self.store.inspect(a)
        lock.unlink()
        with self.assertRaises(trust.ProviderTrustError) as error: self.store.inspect(a)
        self.assertEqual(error.exception.code, 'missing_trust_lock')

    def test_failed_atomic_replace_keeps_prior_bytes_and_cleans_temporary(self):
        a, _ = self.approve(); old = self.state_bytes()
        with patch.object(trust.os, 'replace', side_effect=OSError('injected')):
            with self.assertRaises(trust.ProviderTrustError): self.store.revoke(a)
        self.assertEqual(self.state_bytes(), old)
        self.assertEqual(sorted(p.name for p in self.state.iterdir()), ['.provider-trust.lock', 'provider-trust.json'])

    def test_concurrent_cooperating_approvals_preserve_both_records(self):
        self.write(self.plugins / 'other.py', source(provider='other'))
        ctx = multiprocessing.get_context('spawn')
        processes = [ctx.Process(target=concurrent_approval, args=(str(self.plugins), str(self.project), str(self.state), p)) for p in ('example', 'other')]
        try:
            for p in processes: p.start()
            for p in processes: p.join(15); self.assertEqual(p.exitcode, 0)
        finally:
            for p in processes:
                if p.is_alive(): p.kill(); p.join()
        self.assertEqual(len(self.store.snapshot()['approvals']), 2)

    def test_lock_creation_enoent_is_retried_and_never_writes_unlocked(self):
        # 23.04: macOS can report ENOENT for O_CREAT while another process creates
        # the same lock; the writer used to continue without flock and lose updates.
        real_open, failures = os.open, []
        def flaky(path, flags, *args, **kwargs):
            if path == trust._LOCK and flags & os.O_CREAT and len(failures) < 2:
                failures.append(path); raise FileNotFoundError(2, 'racing creation')
            return real_open(path, flags, *args, **kwargs)
        locked = []
        real_flock = trust.fcntl.flock
        with patch.object(trust.os, 'open', side_effect=flaky), \
             patch.object(trust.fcntl, 'flock', side_effect=lambda fd, op: (locked.append(op), real_flock(fd, op))):
            self.approve()
        self.assertEqual(len(failures), 2)
        self.assertIn(trust.fcntl.LOCK_EX, locked)
        self.assertEqual(len(self.store.snapshot()['approvals']), 1)
        def missing(path, flags, *args, **kwargs):
            if path == trust._LOCK and flags & os.O_CREAT:
                raise FileNotFoundError(2, 'never appears')
            return real_open(path, flags, *args, **kwargs)
        before = (self.state / 'provider-trust.json').read_bytes()
        self.write(self.plugins / 'other.py', source(provider='other'))
        artifact = capture(self.plugins, self.project, 'other')
        with patch.object(trust.os, 'open', side_effect=missing), patch.object(trust.time, 'sleep'):
            with self.assertRaises(trust.ProviderTrustError) as raised:
                self.store.approve(artifact)
        self.assertEqual(raised.exception.code, 'trust_lock_unavailable')
        self.assertEqual((self.state / 'provider-trust.json').read_bytes(), before)

    def test_external_state_edit_is_not_overwritten(self):
        a, _ = self.approve(); calls = 0; real = trust.UserTrustStore._same_directory
        external = b'{"schema_version":1,"approvals":{},"directories":{}}\n'
        def interfere(store, fd):
            nonlocal calls
            calls += 1
            if calls == 2: self.write(self.state / 'provider-trust.json', external)
            return real(store, fd)
        with patch.object(trust.UserTrustStore, '_same_directory', interfere), self.assertRaises(trust.ProviderTrustError): self.store.revoke(a)
        self.assertEqual(self.state_bytes(), external)

    def test_replaced_lock_is_detected_before_publication(self):
        a, _ = self.approve(); calls = 0; real = trust.UserTrustStore._same_directory; old = self.state_bytes()
        def interfere(store, fd):
            nonlocal calls
            calls += 1
            if calls == 2:
                lock = self.state / '.provider-trust.lock'; lock.rename(self.state / 'old-lock'); self.write(lock, b'')
            return real(store, fd)
        with patch.object(trust.UserTrustStore, '_same_directory', interfere), self.assertRaises(trust.ProviderTrustError): self.store.revoke(a)
        self.assertEqual(self.state_bytes(), old)

    def test_directory_trust_is_distinct_nonrecursive_and_revocable(self):
        directory = self.user / 'providers'; directory.mkdir(mode=0o700)
        file = self.write(directory / 'example.py', source(provider='example'))
        s = trust.UserTrustStore(self.state, self.project)
        self.assertTrue(s.trust_directory(directory)['changed'])
        a = capture(directory); self.assertEqual(s.inspect(a).scope, 'user_directory')
        self.write(file, file.read_bytes() + b'\n')
        self.assertTrue(s.inspect(capture(directory)).trusted)
        self.assertFalse(s.inspect(a).trusted)
        nested = directory / 'nested'; nested.mkdir(mode=0o700)
        self.write(nested / 'example.py', source(provider='example'))
        self.assertFalse(s.inspect(capture(nested)).trusted)
        s.revoke_directory(directory); self.assertFalse(s.inspect(capture(directory)).trusted)

    def test_revoked_or_stale_pin_never_falls_back_to_directory_policy(self):
        directory = self.user / 'providers'; directory.mkdir(mode=0o700)
        p = self.write(directory / 'example.py', source(provider='example'))
        a = capture(directory); self.store.trust_directory(directory); self.store.approve(a)
        self.store.revoke(a); self.assertEqual(self.store.inspect(a).reason, 'approval_revoked')
        self.store.approve(a); self.write(p, p.read_bytes() + b'\n')
        self.assertEqual(self.store.inspect(capture(directory)).reason, 'artifact_changed')

    def test_directory_replacement_and_unsafe_declared_helper_parent(self):
        directory = self.user / 'providers'; directory.mkdir(mode=0o700)
        self.write(directory / 'example.py', source(provider='example'))
        self.store.trust_directory(directory)
        directory.rename(self.user / 'old-providers'); shutil.copytree(self.user / 'old-providers', directory)
        self.assertEqual(self.store.inspect(capture(directory)).reason, 'directory_replaced')
        self.store.trust_directory(directory)
        self.write(directory / 'h' / 'value.py', 'VALUE=1')
        self.write(directory / 'example.provider.json', '{"schema_version":1,"files":["h/value.py"]}')
        (directory / 'h').chmod(0o777)
        self.assertEqual(self.store.inspect(capture(directory)).reason, 'unsafe_user_provider_directory')

    def test_project_directory_cannot_be_trusted_as_user_directory(self):
        for directory in (self.project, self.plugins, self.root):
            with self.subTest(directory=directory), self.assertRaises(trust.ProviderTrustError): self.store.trust_directory(directory)

    def test_bundled_authority_is_running_installation_not_project_name(self):
        bundled = self.root / 'installed' / 'provider_plugins'; bundled.mkdir(parents=True, mode=0o700)
        self.write(bundled / 'example.py', source(provider='example'))
        with patch.object(discovery, '_PACKAGE_DIRECTORY', bundled.parent), patch('queuetie.provider_registry.bundled_provider_directory', return_value=bundled), patch.object(discovery, 'bundled_provider_directory', return_value=bundled), patch.object(artifacts, 'bundled_provider_directory', return_value=bundled), patch.object(trust, 'bundled_provider_directory', return_value=bundled):
            candidates = build_provider_registry(discovery.discover_providers(additional_roots=[self.plugins])).candidates
            b, = [c for c in candidates if c.source == 'bundled']; a = artifacts.capture_artifact(b)
            self.assertEqual(self.store.inspect(a).scope, 'bundled_installation')
            self.assertIsNone(self.store.inspect(a).registry_assertion())
            self.assertFalse(self.store.inspect(self.artifact()).trusted)
            with self.assertRaises(trust.ProviderTrustError) as error: self.store.revoke(a)
            self.assertEqual(error.exception.code, 'bundled_approval_not_applicable')
            self.assertFalse(self.state.exists())

    def test_approved_exact_raw_request_executes_in_different_process(self):
        _, handle = self.approve(); result = self.execute(handle)
        self.assertEqual(result.resolution.status, 'valid', result)
        self.assertEqual(result.resolution.description['raw'], PAIR['spec'])
        self.assertNotEqual(result.resolution.description['pid'], os.getpid())
        self.assertEqual(result.resolution.description['pid'], result.pid)

    def test_declared_helpers_and_binary_resources_execute_from_capture(self):
        self.write(self.plugins / 'helper.py', 'VALUE="reviewed"\n')
        self.write(self.plugins / 'data.bin', b'\0\xff')
        self.write(self.plugin, source(provider='example', prelude='import helper\nfrom pathlib import Path', body="return ModelSpecResult({'value':helper.VALUE,'data':list(Path(__file__).with_name('data.bin').read_bytes())})"))
        self.declare('helper.py', 'data.bin'); _, handle = self.approve()
        result = self.execute(handle)
        self.assertEqual(result.resolution.description, {'value': 'reviewed', 'data': [0, 255]}, result)

    def test_live_file_replacement_between_check_and_worker_cannot_substitute_code(self):
        helper = self.write(self.plugins / 'helper.py', 'VALUE="reviewed"\n')
        self.write(self.plugin, source(provider='example', prelude='import helper', body="return ModelSpecResult({'value':helper.VALUE})"))
        self.declare('helper.py'); _, handle = self.approve(); real = trust.execute_provider; old = helper.read_bytes()
        def raced(*args, **kwargs):
            helper.write_text('VALUE="substituted"\n')
            try: return real(*args, **kwargs)
            finally: helper.write_bytes(old)
        with patch.object(trust, 'execute_provider', raced): result = self.execute(handle)
        self.assertEqual(result.resolution.description, {'value': 'reviewed'}, result)

    def test_undeclared_import_is_refused_at_import_and_parse(self):
        self.write(self.plugins / 'not_approved.py', 'raise RuntimeError("should not load")')
        for import_time in (True, False):
            with self.subTest(import_time=import_time):
                self.write(self.plugin, source(provider='example', prelude='import not_approved' if import_time else '', body='return ModelSpecResult({})' if import_time else 'import not_approved\nreturn ModelSpecResult({})'))
                _, handle = self.approve(); result = self.execute(handle)
                self.assertEqual(result.resolution.reason, 'missing_dependency', result)
                self.assertIn('unapproved_dependency', [d.code for d in result.resolution.diagnostics])

    def test_revocation_before_spawn_prevents_execution(self):
        a, handle = self.approve(); self.store.revoke(a)
        with patch.object(trust, 'execute_provider', side_effect=AssertionError('spawn')), self.assertRaises(trust.ProviderTrustError): self.execute(handle)

    def test_revoke_during_parser_does_not_wait_for_worker_lock_and_discards_result(self):
        body = "from pathlib import Path\nimport time\nPath(config['started']).write_text('yes')\nwhile not Path(config['release']).exists(): time.sleep(0.01)\nreturn ModelSpecResult({})"
        self.write(self.plugin, source(provider='example', body=body)); a, handle = self.approve()
        started, release = self.root / 'started', self.root / 'release'; outcomes = []
        def worker():
            try: outcomes.append(self.execute(handle, {'started': str(started), 'release': str(release)}))
            except Exception as error: outcomes.append(error)
        t = threading.Thread(target=worker); t.start()
        try:
            deadline = time.monotonic() + 4
            while not started.exists() and t.is_alive() and time.monotonic() < deadline: time.sleep(0.01)
            self.assertTrue(started.exists(), outcomes)
            self.store.revoke(a)
        finally:
            release.touch(); t.join(8)
        self.assertFalse(t.is_alive()); self.assertEqual(len(outcomes), 1)
        self.assertIsInstance(outcomes[0], trust.ProviderTrustError)
        self.assertEqual(outcomes[0].code, 'approval_revoked')

    def test_artifact_document_hash_is_verified_before_loading(self):
        a = self.artifact(); path = self.write(self.root / 'artifact.json', a.wire_bytes())
        result = execute_provider(WorkerTarget('example', 'artifact', str(path), sha256='0' * 64), model_override=PAIR, config={}, approved=True)
        self.assertEqual(result.resolution.status, 'plugin_error')
        self.assertIsNone(result.resolution.description)

    def test_non_module_provider_identifiers_use_private_entry_module(self):
        for provider in ('my-provider', 'json', 'queuetie'):
            with self.subTest(provider=provider):
                self.write(self.plugins / (provider + '.py'), source(provider=provider))
                a = capture(self.plugins, self.project, provider); self.store.approve(a)
                result = self.store.authorize(a).execute(model_override={'provider': provider, 'spec': 'raw'}, config={})
                self.assertEqual(result.resolution.status, 'valid', result)

    def test_invalid_host_override_cannot_replace_authorized_target(self):
        _, handle = self.approve()
        for options in ({'approved': True}, {'target': object()}):
            with self.subTest(options=options), self.assertRaises(trust.ProviderTrustError):
                handle.execute(model_override=PAIR, config={}, **options)

    def test_entry_point_captures_declared_package_and_metadata_receipts(self):
        site = self.root / 'site'; site.mkdir(mode=0o700)
        info = site / 'demo-1.dist-info'; info.mkdir(mode=0o700)
        meta = self.write(info / 'METADATA', 'Metadata-Version: 2.1\nName: demo\nVersion: 1\nRequires-Dist: queuetie>=0.20.1\n')
        self.write(info / 'entry_points.txt', '[queuetie.providers]\nexample = demo:plugin\n')
        self.write(site / 'demo' / '__init__.py', source(provider='example'))
        self.write(site / 'demo' / 'helper.py', 'VALUE=1\n')
        with patch.object(sys, 'path', [str(site)]): installed = ep.capture_entry_points()
        candidate, = (row for row in build_provider_registry(discovery.discover_providers(entry_points=installed)).candidates
                          if row.source == 'entry_point')
        with self.assertRaises(artifacts.ArtifactError) as error: artifacts.capture_artifact(candidate)
        self.assertEqual(error.exception.code, 'dependency_declaration_required')
        self.write(site / 'demo' / 'example.provider.json', '{"schema_version":1,"files":["demo/helper.py"]}')
        a = artifacts.capture_artifact(candidate); self.store.approve(a)
        self.assertIn('demo/helper.py', [f.path for f in a.files])
        result = self.store.authorize(a).execute(model_override=PAIR, config={})
        self.assertEqual(result.resolution.status, 'valid', result)
        meta.write_bytes(meta.read_bytes() + b'\n')
        self.assertFalse(self.store.inspect(a).trusted)


if __name__ == '__main__': unittest.main()

"""15.01: mandatory installation-relative discovery, never provider execution."""
from dataclasses import FrozenInstanceError
import importlib
import importlib.abc
import importlib.metadata
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from queuetie import provider_discovery as discovery
from socket_fixture import create_socket_file


class BundledProviderDiscoveryTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(prefix='queuetie bundled Ω ')
        self.addCleanup(self.directory.cleanup)
        self.base = Path(self.directory.name).resolve()
        self.package = self.base / 'running installation' / 'queuetie'
        self.root = self.package / 'provider_plugins'
        self.root.mkdir(parents=True)
        self.anchor = patch.object(discovery, '_PACKAGE_DIRECTORY', self.package)
        self.anchor.start()
        self.addCleanup(self.anchor.stop)

    def candidate(self, name='example', data='raise AssertionError("must not run")\n', root=None):
        path = (root or self.root) / (name + '.py')
        path.write_text(data, encoding='utf-8')
        return path

    def test_bundled_root_is_required_even_when_empty(self):
        result = discovery.discover_providers()
        self.assertEqual(result.package_directory, str(self.package))
        self.assertTrue(result.complete)
        self.assertEqual(result.candidates, ())
        self.assertEqual([(r.path, r.source, r.required, r.status) for r in result.roots],
                         [(str(self.root), 'bundled', True, 'ok')])

    def test_directory_locator_performs_no_discovery_or_import(self):
        with patch.object(discovery.os, 'scandir', side_effect=AssertionError('must not scan')):
            self.assertEqual(discovery.bundled_provider_directory(), self.root)

    def test_filename_metadata_includes_broken_and_missing_export_candidates(self):
        for name, code in [('gamma', 'class !'), ('alpha', 'import nonexistent_dependency_xyz'),
                           ('beta', 'print("unexpected output")')]:
            self.candidate(name, code)
        result = discovery.discover_providers()
        self.assertEqual([c.provider_id for c in result.candidates], ['alpha', 'beta', 'gamma'])
        self.assertTrue(all(c.source == c.trust == 'bundled' for c in result.candidates))
        self.assertTrue(all(not c.disabled for c in result.candidates))
        self.assertTrue(result.complete)

    def test_discovers_only_safe_single_file_names_not_helpers_or_nested_packages(self):
        for name in ['ok', 'a-1_b', 'z'*64, '_helper', '__init__', 'Upper', 'one.two',
                     '1bad', 'ü', 'a'*65, 'line\nfeed']:
            self.candidate(name)
        for name in ['other.pyc', 'stub.pyi', '.hidden.py', 'module.PY', 'README.md']:
            (self.root / name).write_text('not code', encoding='utf-8')
        (self.root / 'nested').mkdir()
        self.candidate('hidden', root=self.root / 'nested')
        self.assertEqual([c.provider_id for c in discovery.discover_providers().candidates],
                         ['a-1_b', 'ok', 'z'*64])

    def test_enumeration_does_not_import_package_read_code_or_discover_entry_points(self):
        self.candidate()
        self.candidate('__init__')
        before = set(sys.modules)
        with patch('builtins.open', side_effect=AssertionError('source read')), \
             patch.object(Path, 'read_bytes', side_effect=AssertionError('source read')), \
             patch.object(Path, 'read_text', side_effect=AssertionError('source read')), \
             patch.object(importlib, 'import_module', side_effect=AssertionError('import')), \
             patch.object(importlib.util, 'find_spec', side_effect=AssertionError('spec search')), \
             patch.object(importlib.metadata, 'entry_points', side_effect=AssertionError('entry point search')):
            result = discovery.discover_providers()
        self.assertEqual([c.provider_id for c in result.candidates], ['example'])
        self.assertEqual(set(sys.modules), before)

    def test_disabled_candidate_remains_visible_with_same_identity_and_trust(self):
        self.candidate()
        first = discovery.discover_providers().candidates[0]
        second = discovery.discover_providers(disabled_providers=['example', 'absent', 'example'])
        self.assertTrue(second.complete)
        self.assertEqual(len(second.candidates), 1)
        current = second.candidates[0]
        self.assertTrue(current.disabled)
        self.assertEqual((current.candidate_id, current.path, current.trust),
                         (first.candidate_id, first.path, first.trust))

    def test_no_option_can_remove_the_bundled_directory(self):
        for keyword in ('bundled_root', 'include_bundled', 'project_root', 'root'):
            with self.subTest(keyword=keyword), self.assertRaises(TypeError):
                discovery.discover_providers(**{keyword: False})
        result = discovery.discover_providers(additional_roots=[], disabled_providers=[])
        self.assertTrue(result.roots[0].required)

    def test_cwd_argv_and_environment_cannot_redirect_root(self):
        outside = self.base / 'unrelated project'
        outside.mkdir()
        self.candidate()
        saved = Path.cwd()
        self.addCleanup(os.chdir, saved)
        os.chdir(outside)
        with patch.dict(os.environ, {'QUEUETIE_ROOT': str(outside),
                                     'QUEUETIE_PROVIDER_DIR': str(outside),
                                     'QUEUETIE_DISABLE_BUNDLED': '1',
                                     'XDG_CONFIG_HOME': str(outside), 'HOME': str(outside)}), \
             patch.object(sys, 'argv', ['elsewhere/queuetie', '--root', str(outside)]):
            result = discovery.discover_providers()
        self.assertEqual(result.roots[0].path, str(self.root))
        self.assertEqual([c.provider_id for c in result.candidates], ['example'])
        self.assertFalse(any(outside.iterdir()))

    def test_additional_roots_cannot_replace_or_shadow_bundled_candidates(self):
        other = self.base / 'project/src/queuetie/provider_plugins'
        other.mkdir(parents=True)
        self.candidate('same')
        self.candidate('same', root=other)
        result = discovery.discover_providers(additional_roots=[other], disabled_providers=['same'])
        self.assertEqual([(c.source, c.trust, c.disabled) for c in result.candidates],
                         [('bundled', 'bundled', True), ('file', 'untrusted', True)])
        self.assertNotEqual(result.candidates[0].candidate_id, result.candidates[1].candidate_id)
        self.assertEqual([r.required for r in result.roots], [True, False])

    def test_explicit_absolute_roots_are_deduplicated_and_ordered(self):
        a = self.base / 'a'; z = self.base / 'z'
        a.mkdir(); z.mkdir()
        self.candidate(root=a); self.candidate(root=z)
        first = discovery.discover_providers(additional_roots=[z, self.root, a, z])
        second = discovery.discover_providers(additional_roots=[a, z])
        self.assertEqual(first, second)
        self.assertEqual([r.path for r in first.roots], [str(self.root), str(a), str(z)])
        self.assertEqual(len(first.candidates), 2)

    def test_external_symlink_to_bundle_never_creates_a_second_bundled_root(self):
        self.candidate()
        alias = self.base / 'external-alias'
        alias.symlink_to(self.root, target_is_directory=True)
        result = discovery.discover_providers(additional_roots=[alias])
        self.assertEqual(len(result.candidates), 1)
        self.assertEqual([r.required for r in result.roots], [True, False])
        self.assertEqual(result.roots[1].status, 'unsafe')
        self.assertEqual(result.roots[1].source, 'file')
        self.assertEqual(result.candidates[0].source, 'bundled')

    def test_unreadable_provider_source_is_still_metadata_not_loaded(self):
        path = self.candidate()
        path.chmod(0)
        try:
            result = discovery.discover_providers()
            self.assertTrue(result.complete)
            self.assertEqual([c.provider_id for c in result.candidates], ['example'])
        finally:
            path.chmod(0o644)

    def test_missing_additional_root_does_not_hide_bundled_results(self):
        self.candidate()
        result = discovery.discover_providers(additional_roots=[self.base / 'absent'])
        self.assertFalse(result.complete)
        self.assertEqual([r.status for r in result.roots], ['ok', 'missing'])
        self.assertEqual([c.provider_id for c in result.candidates], ['example'])

    def test_missing_bundled_directory_is_visible_without_fallback(self):
        self.root.rmdir()
        other = self.base / 'lookalike'; other.mkdir()
        self.candidate(root=other)
        result = discovery.discover_providers(additional_roots=[other])
        self.assertEqual(result.roots[0].status, 'missing')
        self.assertEqual(result.roots[0].issues[0].code, 'root_missing')
        self.assertTrue(result.roots[0].required)
        self.assertFalse(result.complete)
        self.assertEqual([c.trust for c in result.candidates], ['untrusted'])

    def test_missing_installation_parent_does_not_create_any_directory(self):
        self.root.rmdir(); self.package.rmdir()
        result = discovery.discover_providers()
        self.assertEqual(result.roots[0].status, 'missing')
        self.assertFalse(self.package.exists())

    def test_symlink_root_cannot_label_project_files_bundled(self):
        other = self.base / 'untrusted'; other.mkdir()
        self.candidate(root=other)
        self.root.rmdir(); self.root.symlink_to(other, target_is_directory=True)
        result = discovery.discover_providers()
        self.assertFalse(result.complete)
        self.assertEqual(result.roots[0].status, 'unsafe')
        self.assertEqual(result.roots[0].issues[0].code, 'symlink_root')
        self.assertEqual(result.candidates, ())

    def test_regular_file_and_fifo_root_fail_without_reading(self):
        self.root.rmdir()
        for kind in ('regular', 'fifo'):
            with self.subTest(kind=kind):
                if kind == 'regular': self.root.write_bytes(b'not a directory')
                else: os.mkfifo(self.root)
                result = discovery.discover_providers()
                self.assertEqual(result.roots[0].status, 'unsafe')
                self.assertEqual(result.roots[0].issues[0].code, 'not_directory')
                self.assertEqual(result.candidates, ())
                self.root.unlink()

    def test_candidates_are_regular_nonsymlink_files_only(self):
        self.candidate('ordinary')
        other = self.base / 'other.py'; other.write_text('print("evil")')
        (self.root / 'link.py').symlink_to(other)
        (self.root / 'broken.py').symlink_to(self.base / 'missing')
        (self.root / 'dir.py').mkdir()
        os.mkfifo(self.root / 'fifo.py')
        create_socket_file(self.root / 'sock.py')
        result = discovery.discover_providers()
        self.assertTrue(result.complete)
        self.assertEqual([c.provider_id for c in result.candidates], ['ordinary'])
        self.assertEqual(len(result.roots[0].issues), 5)
        self.assertEqual({i.code for i in result.roots[0].issues},
                         {'symlink_candidate', 'non_regular_candidate'})

    def test_unavailable_root_is_reported_not_claimed_empty_success(self):
        with patch.object(discovery.os, 'open', side_effect=PermissionError('secret\x1b[31m')):
            result = discovery.discover_providers()
        self.assertEqual(result.roots[0].status, 'unavailable')
        self.assertEqual(result.roots[0].issues[0].code, 'root_unavailable')
        self.assertFalse(result.complete)
        self.assertNotIn('secret', json.dumps(result.as_dict()))

    def test_failed_candidate_stat_discards_partial_root_results(self):
        self.candidate('alpha'); self.candidate('beta')
        real = os.stat
        def failing(path, *args, **kwargs):
            if path == 'beta.py': raise PermissionError('denied')
            return real(path, *args, **kwargs)
        with patch.object(discovery.os, 'stat', side_effect=failing):
            result = discovery.discover_providers()
        self.assertEqual(result.roots[0].status, 'incomplete')
        self.assertEqual(result.candidates, ())
        self.assertEqual(result.roots[0].issues[0].code, 'candidate_unavailable')

    def test_scan_failure_closes_handles_and_discards_partial_results(self):
        self.candidate()
        real = os.scandir
        def broken(fd):
            class Entries:
                def __enter__(self):
                    def iterator():
                        with real(fd) as entries:
                            yield from entries
                        raise PermissionError('mid-scan')
                    return iterator()
                def __exit__(self, *args): return False
            return Entries()
        with patch.object(discovery.os, 'scandir', side_effect=broken):
            result = discovery.discover_providers()
        self.assertEqual(result.roots[0].status, 'unavailable')
        self.assertEqual(result.candidates, ())

    def test_replacing_root_during_scan_discards_bundled_trust(self):
        self.candidate()
        other = self.base / 'foreign'; other.mkdir()
        self.candidate('foreign', root=other)
        real = os.scandir
        def replace(fd):
            entries = real(fd)
            self.root.rename(self.package / 'old-root')
            self.root.symlink_to(other, target_is_directory=True)
            return entries
        with patch.object(discovery.os, 'scandir', side_effect=replace):
            result = discovery.discover_providers()
        self.assertEqual(result.roots[0].status, 'changed')
        self.assertEqual(result.candidates, ())

    def test_replacing_package_parent_during_scan_is_rejected(self):
        self.candidate()
        real = os.scandir
        def replace(fd):
            entries = real(fd)
            self.package.rename(self.package.with_name('old-package'))
            self.root.mkdir(parents=True)
            self.candidate('foreign')
            return entries
        with patch.object(discovery.os, 'scandir', side_effect=replace):
            result = discovery.discover_providers()
        self.assertEqual(result.roots[0].status, 'changed')
        self.assertEqual(result.candidates, ())

    def test_directory_membership_change_during_scan_is_reported(self):
        self.candidate()
        # Consecutive writes can share an inode timestamp tick. Give the real
        # injected addition an observable generation change without sleeping.
        stamp = self.root.stat()
        os.utime(self.root, ns=(stamp.st_atime_ns, stamp.st_mtime_ns - 86_400 * 1_000_000_000))
        real = os.scandir
        def change(fd):
            self.candidate('late')
            return real(fd)
        with patch.object(discovery.os, 'scandir', side_effect=change):
            result = discovery.discover_providers()
        self.assertEqual(result.roots[0].status, 'changed')
        self.assertEqual(result.candidates, ())

    def test_handles_are_closed_on_success_and_errors(self):
        real_open, real_close = os.open, os.close
        opened, closed = [], []
        def record_open(*args, **kwargs):
            fd = real_open(*args, **kwargs); opened.append(fd); return fd
        def record_close(fd):
            closed.append(fd); return real_close(fd)
        with patch.object(discovery.os, 'open', side_effect=record_open), \
             patch.object(discovery.os, 'close', side_effect=record_close):
            for _ in range(10):
                self.assertTrue(discovery.discover_providers().complete)
            self.root.rmdir()
            self.assertFalse(discovery.discover_providers().complete)
        from collections import Counter
        self.assertEqual(Counter(opened), Counter(closed))

    def test_snapshots_are_immutable_and_json_reports_detached(self):
        self.candidate()
        result = discovery.discover_providers()
        with self.assertRaises(FrozenInstanceError): result.candidates[0].disabled = True
        with self.assertRaises(FrozenInstanceError): result.roots[0].status = 'missing'
        report = result.as_dict()
        report['candidates'][0]['trust'] = 'wrong'
        report['roots'][0]['issues'].append({'code': 'fake'})
        report['candidates'].clear()
        self.assertEqual(result.as_dict()['candidates'][0]['trust'], 'bundled')
        self.assertEqual(result.roots[0].issues, ())
        self.assertEqual(json.loads(json.dumps(result.as_dict())), result.as_dict())

    def test_location_identity_stable_across_content_and_disable_changes(self):
        path = self.candidate()
        first = discovery.discover_providers().candidates[0]
        path.write_text('different and syntactically invalid !')
        second = discovery.discover_providers(disabled_providers=['example']).candidates[0]
        self.assertEqual(first.candidate_id, second.candidate_id)
        self.assertNotEqual(first.disabled, second.disabled)
        self.assertEqual(len(first.candidate_id.split(':')[1]), 64)

    def test_explicit_repeated_discovery_observes_membership_changes(self):
        first = discovery.discover_providers()
        path = self.candidate()
        second = discovery.discover_providers()
        path.unlink()
        third = discovery.discover_providers()
        self.assertEqual(first.candidates, third.candidates)
        self.assertEqual(len(second.candidates), 1)

    def test_root_and_disabled_input_validation(self):
        for roots in ('/tmp', b'/tmp', Path('/tmp')):
            with self.subTest(roots=roots), self.assertRaises(ValueError):
                discovery.discover_providers(additional_roots=roots)
        for root in ('relative', '../root', '/tmp/../elsewhere', '/tmp/\0bad', '/tmp/\ud800', b'/tmp'):
            with self.subTest(root=root), self.assertRaises(ValueError):
                discovery.discover_providers(additional_roots=[root])
        for disabled in ('example', b'example', ['Upper'], ['../evil'], [True]):
            with self.subTest(disabled=disabled), self.assertRaises(ValueError):
                discovery.discover_providers(disabled_providers=disabled)

    def test_plugin_module_in_sys_modules_cannot_redirect_discovery(self):
        from types import ModuleType
        lookalike = ModuleType('queuetie.provider_plugins')
        lookalike.__file__ = str(self.base / 'foreign' / '__init__.py')
        lookalike.__path__ = [str(self.base / 'foreign')]
        self.candidate()
        with patch.dict(sys.modules, {'queuetie.provider_plugins': lookalike}):
            result = discovery.discover_providers()
        self.assertEqual(result.roots[0].path, str(self.root))
        self.assertEqual([c.provider_id for c in result.candidates], ['example'])

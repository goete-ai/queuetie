"""15.02: captured user/project locations are metadata, never authorization."""
from collections import Counter
from dataclasses import FrozenInstanceError
import importlib
import importlib.metadata
import importlib.util
import json
import os
from pathlib import Path
import pwd
import socket
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from queuetie import provider_discovery as discovery


class FileProviderLocationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='queuetie file locations Ω ')
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name).resolve()
        self.package = self.base / 'installed package'
        self.bundled = self.package / 'provider_plugins'
        self.bundled.mkdir(parents=True)
        self.home = self.base / 'home'
        self.user = self.home / '.config/queuetie/providers'
        self.user.mkdir(parents=True)
        self.project = self.base / 'project'
        self.project.mkdir()
        self.cwd = self.base / 'unrelated cwd'
        self.cwd.mkdir()
        self.anchor = patch.object(discovery, '_PACKAGE_DIRECTORY', self.package)
        self.anchor.start()
        self.addCleanup(self.anchor.stop)

    def candidate(self, root, name='example', code='raise AssertionError("not loaded")\n'):
        root.mkdir(parents=True, exist_ok=True)
        path = root / (name + '.py')
        path.write_text(code, encoding='utf-8')
        return path

    def capture(self, **kwargs):
        return discovery.capture_file_locations(**dict(dict(environ={}, home=self.home), **kwargs))

    def discover(self, **kwargs):
        return discovery.discover_providers(file_locations=self.capture(**kwargs))

    def test_xdg_absolute_uses_only_the_selected_user_directory(self):
        xdg = self.base / 'XDG 配置'
        root = xdg / 'queuetie/providers'
        path = self.candidate(root)
        self.candidate(self.user, 'fallback')
        result = self.discover(environ={'XDG_CONFIG_HOME': str(xdg), 'HOME': str(self.home)})
        self.assertEqual([c.path for c in result.candidates], [str(path)])
        self.assertEqual(result.roots[1].locations[0].scope, 'user')
        self.assertEqual(result.candidates[0].trust, 'untrusted')
        self.assertEqual(result.candidates[0].source, 'file')
        self.assertTrue(result.roots[0].required)

    def test_unset_or_empty_xdg_uses_home_config_fallback(self):
        path = self.candidate(self.user)
        for env in ({'HOME': str(self.home)}, {'HOME': str(self.home), 'XDG_CONFIG_HOME': ''}):
            with self.subTest(env=env):
                captured = discovery.capture_file_locations(environ=env)
                self.assertEqual(captured.roots[0].path, str(self.user))
                self.assertFalse(captured.issues)
                self.assertEqual(discovery.discover_providers(file_locations=captured).candidates[0].path, str(path))

    def test_invalid_xdg_falls_back_without_using_cwd_or_exposing_environment(self):
        self.candidate(self.user)
        for value in ('relative', '../escape', '~/.config', '/bad/../root', '/bad\0', '/bad\ud800', 1):
            with self.subTest(value=value):
                result = self.discover(environ={'XDG_CONFIG_HOME': value, 'SECRET': 'not in result'})
                self.assertEqual([c.root for c in result.candidates], [str(self.user)])
                self.assertEqual(result.location_issues[0].code, 'ignored_xdg_config_home')
                self.assertTrue(result.complete)
                self.assertNotIn('not in result', json.dumps(result.as_dict()))

    def test_missing_home_uses_account_home_not_live_environment(self):
        with patch.object(pwd, 'getpwuid', return_value=SimpleNamespace(pw_dir=str(self.home))), \
             patch.dict(os.environ, {'HOME': '/ignored', 'XDG_CONFIG_HOME': '/ignored'}):
            captured = discovery.capture_file_locations(environ={})
        self.assertEqual(captured.roots[0].path, str(self.user))
        self.assertFalse(captured.issues)

    def test_invalid_home_is_reported_then_account_fallback_is_used(self):
        with patch.object(pwd, 'getpwuid', return_value=SimpleNamespace(pw_dir=str(self.home))):
            captured = discovery.capture_file_locations(environ={'HOME': 'relative'})
        self.assertEqual(captured.roots[0].path, str(self.user))
        self.assertEqual([i.code for i in captured.issues], ['ignored_home'])

    def test_no_home_is_incomplete_but_never_suppresses_bundled_scan(self):
        self.candidate(self.bundled)
        with patch.object(pwd, 'getpwuid', side_effect=KeyError('no account')):
            locations = discovery.capture_file_locations(environ={})
        result = discovery.discover_providers(file_locations=locations)
        self.assertFalse(result.complete)
        self.assertEqual([i.code for i in result.location_issues], ['user_home_unavailable'])
        self.assertEqual([c.trust for c in result.candidates], ['bundled'])
        self.assertEqual(locations.roots, ())

    def test_disabling_user_lookup_never_disables_bundled_lookup(self):
        self.candidate(self.user, 'external')
        self.candidate(self.bundled, 'internal')
        with patch.object(pwd, 'getpwuid', side_effect=AssertionError('unneeded home lookup')):
            locations = discovery.capture_file_locations(environ={}, include_user=False)
        result = discovery.discover_providers(file_locations=locations)
        self.assertTrue(result.complete)
        self.assertEqual([c.provider_id for c in result.candidates], ['internal'])

    def test_project_paths_bind_to_captured_root_not_caller_cwd(self):
        expected = self.candidate(self.project / 'plugins')
        self.candidate(self.cwd / 'plugins', 'wrong')
        saved = Path.cwd()
        self.addCleanup(os.chdir, saved)
        os.chdir(self.cwd)
        result = self.discover(project_root=self.project, project_roots=['plugins'])
        self.assertEqual([c.path for c in result.candidates], [str(expected)])
        self.assertEqual(result.project_root, str(self.project))
        self.assertEqual(result.candidates[0].trust, 'untrusted')

    def test_environment_lists_and_cwd_are_not_retained_live(self):
        self.candidate(self.user)
        self.candidate(self.project / 'plugins', 'project')
        env = {'HOME': str(self.home)}
        paths = ['plugins']
        captured = discovery.capture_file_locations(environ=env, project_root=self.project, project_roots=paths)
        env['XDG_CONFIG_HOME'] = str(self.cwd)
        paths[:] = ['other']
        before = discovery.discover_providers(file_locations=captured)
        with patch.dict(os.environ, env):
            saved = Path.cwd()
            try:
                os.chdir(self.cwd)
                after = discovery.discover_providers(file_locations=captured)
            finally:
                os.chdir(saved)
        self.assertEqual(before, after)
        self.assertEqual({c.provider_id for c in after.candidates}, {'example', 'project'})

    def test_relative_roots_require_project_anchor_and_reject_parent_traversal(self):
        for kwargs in ({'project_roots': ['plugins']}, {'project_root': 'relative'},
                       {'project_root': self.project, 'project_roots': ['../other']},
                       {'project_root': self.project, 'project_roots': ['plugins/../other']},
                       {'additional_roots': ['relative']}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                self.capture(**kwargs)

    def test_invalid_path_and_container_inputs_fail_before_discovery(self):
        bad = [dict(project_roots=x) for x in ('x', b'x', Path('x'), None)]
        bad += [dict(additional_roots=x) for x in ('/x', b'/x', Path('/x'), None)]
        bad += [dict(project_roots=[x]) for x in ('', '\0', '\ud800', b'/x', 1)]
        bad += [dict(additional_roots=[x]) for x in ('', '/x/../y', '/x\0', '/x\ud800', b'/x', 1)]
        bad += [dict(environ=[]), dict(home='relative'), dict(include_user=1)]
        with patch.object(discovery.os, 'scandir', side_effect=AssertionError('no scan')):
            for kwargs in bad:
                with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                    self.capture(**kwargs)
        with self.assertRaises(ValueError):
            discovery.discover_providers(file_locations={})

    def test_absolute_project_root_entries_work_without_a_project(self):
        expected = self.candidate(self.project / 'plugins')
        result = self.discover(project_roots=[expected.parent])
        self.assertIsNone(result.project_root)
        self.assertEqual([c.path for c in result.candidates], [str(expected)])
        self.assertEqual(result.roots[2].locations[0].scope, 'project')

    def test_overlapping_user_project_additional_origins_are_deduplicated(self):
        self.candidate(self.user)
        locations = self.capture(project_root=self.home, project_roots=['.config/queuetie/providers'],
                                 additional_roots=[self.user, self.user])
        result = discovery.discover_providers(file_locations=locations, additional_roots=[self.user])
        self.assertEqual(len(result.candidates), 1)
        self.assertEqual(len(result.roots), 2)
        self.assertEqual({r.scope for r in result.roots[1].locations}, {'user', 'project', 'additional'})
        self.assertEqual(len(result.roots[1].locations), 3)
        self.assertEqual(result.candidates[0].trust, 'untrusted')

    def test_resolved_parent_aliases_have_one_candidate_location(self):
        actual = self.base / 'actual'
        expected = self.candidate(actual / 'plugins')
        alias = self.base / 'parent alias'
        alias.symlink_to(actual, target_is_directory=True)
        result = self.discover(additional_roots=[actual/'plugins', alias/'plugins'])
        self.assertEqual([c.path for c in result.candidates], [str(expected)])
        report = next(r for r in result.roots if r.path == str(expected.parent))
        self.assertEqual(len(report.locations), 2)
        reverse = self.discover(additional_roots=[alias/'plugins', actual/'plugins'])
        self.assertEqual(result, reverse)

    def test_normalized_repeats_and_bundled_aliases_do_not_duplicate_or_reclassify(self):
        self.candidate(self.bundled)
        alias = self.base / 'installation alias'
        alias.symlink_to(self.package, target_is_directory=True)
        result = self.discover(project_roots=[self.bundled], additional_roots=[alias/'provider_plugins', self.bundled])
        self.assertEqual(len(result.candidates), 1)
        self.assertEqual(result.candidates[0].trust, 'bundled')
        self.assertEqual(result.roots[0].locations, ())
        self.assertEqual(len(result.roots), 2)  # bundled and empty user default

    def test_same_provider_at_distinct_locations_is_not_selected_or_merged(self):
        a = self.project / 'a'; b = self.project / 'b'
        for root in (a, b, self.user, self.bundled):
            self.candidate(root, 'codex')
        result = self.discover(project_root=self.project, project_roots=['b', 'a'])
        self.assertEqual(len(result.candidates), 4)
        self.assertEqual(len({c.candidate_id for c in result.candidates}), 4)
        self.assertEqual([c.trust for c in result.candidates].count('bundled'), 1)
        self.assertNotIn('selected', result.as_dict())

    def test_hardlinks_at_different_paths_keep_separate_location_identities(self):
        first = self.candidate(self.user)
        other = self.project / 'providers'; other.mkdir()
        os.link(first, other/first.name)
        result = self.discover(project_roots=[other])
        self.assertEqual(len(result.candidates), 2)
        self.assertNotEqual(result.candidates[0].candidate_id, result.candidates[1].candidate_id)

    def test_final_root_symlink_is_not_followed_even_when_it_points_inside_project(self):
        self.candidate(self.project / 'actual')
        alias = self.project / 'link'; alias.symlink_to(self.project/'actual', target_is_directory=True)
        result = self.discover(project_root=self.project, project_roots=['link'])
        root = next(r for r in result.roots if r.path == str(alias))
        self.assertEqual(root.status, 'unsafe')
        self.assertEqual(root.issues[0].code, 'symlink_root')
        self.assertFalse(result.candidates)

    def test_project_relative_ancestor_symlink_escape_is_reported_without_scanning_target(self):
        outside = self.base / 'outside'
        self.candidate(outside / 'providers')
        (self.project/'escape').symlink_to(outside, target_is_directory=True)
        locations = self.capture(project_root=self.project, project_roots=['escape/providers'])
        with patch.object(discovery, '_scan', wraps=discovery._scan) as scanned:
            result = discovery.discover_providers(file_locations=locations)
        unsafe = next(r for r in result.roots if any(i.code == 'project_escape' for i in r.issues))
        self.assertEqual(unsafe.status, 'unsafe')
        self.assertEqual(unsafe.locations[0].requested_path, str(self.project/'escape/providers'))
        self.assertFalse(result.candidates)
        self.assertNotIn(outside/'providers', [call.args[0] for call in scanned.call_args_list])

    def test_project_internal_parent_alias_can_be_canonicalized_and_deduplicated(self):
        actual = self.project/'actual'; expected = self.candidate(actual/'providers')
        (self.project/'alias').symlink_to(actual, target_is_directory=True)
        result = self.discover(project_root=self.project, project_roots=['actual/providers', 'alias/providers'])
        self.assertEqual([c.path for c in result.candidates], [str(expected)])
        root = next(r for r in result.roots if r.path == str(expected.parent))
        self.assertEqual(len(root.locations), 2)

    def test_dangling_and_looping_roots_return_diagnostics_without_fallback(self):
        (self.project/'dangling').symlink_to(self.project/'missing', target_is_directory=True)
        (self.project/'loop').symlink_to(self.project/'loop', target_is_directory=True)
        result = self.discover(project_root=self.project, project_roots=['dangling', 'loop/providers'])
        self.assertFalse(result.complete)
        self.assertFalse(result.candidates)
        external = [r for r in result.roots if r.path not in (str(self.bundled), str(self.user))]
        self.assertEqual(len(external), 2)
        self.assertTrue(all(r.status == 'unsafe' for r in external), external)

    def test_special_files_and_invalid_names_are_never_opened_or_recursed(self):
        for name in ('safe', 'a-1_b', 'z'*64, 'Upper', '_helper', '__init__', 'one.two', '1bad', 'ü', 'a'*65):
            self.candidate(self.user, name)
        (self.user/'nested').mkdir(); self.candidate(self.user/'nested', 'hidden')
        os.mkfifo(self.user/'fifo.py')
        (self.user/'dir.py').mkdir()
        (self.user/'link.py').symlink_to(self.user/'safe.py')
        sock = socket.socket(socket.AF_UNIX); self.addCleanup(sock.close)
        saved = Path.cwd()
        try:
            os.chdir(self.user); sock.bind('sock.py')
        finally:
            os.chdir(saved)
        self.candidate(self.user, 'unreadable').chmod(0)
        result = self.discover()
        self.assertEqual([c.provider_id for c in result.candidates], ['a-1_b', 'safe', 'unreadable', 'z'*64])
        self.assertTrue(result.complete)
        self.assertEqual({i.code for i in result.roots[1].issues}, {'symlink_candidate', 'non_regular_candidate'})

    def test_capture_and_discovery_do_not_read_source_import_or_use_entry_points(self):
        sentinel = self.base/'executed'
        code = f'from pathlib import Path\nPath({str(sentinel)!r}).touch()\n'
        self.candidate(self.user, code=code)
        self.candidate(self.project/'plugins', code=code)
        locations = self.capture(project_root=self.project, project_roots=['plugins'])
        before = set(sys.modules)
        with patch('builtins.open', side_effect=AssertionError('read')), \
             patch.object(Path, 'read_bytes', side_effect=AssertionError('read')), \
             patch.object(Path, 'read_text', side_effect=AssertionError('read')), \
             patch.object(importlib, 'import_module', side_effect=AssertionError('import')), \
             patch.object(importlib.util, 'find_spec', side_effect=AssertionError('find spec')), \
             patch.object(importlib.metadata, 'entry_points', side_effect=AssertionError('entry points')):
            result = discovery.discover_providers(file_locations=locations)
        self.assertEqual(len(result.candidates), 2)
        self.assertFalse(sentinel.exists())
        self.assertEqual(set(sys.modules), before)
        # Positive control proves the sentinel fixture would detect execution.
        exec(compile(code, '<positive control>', 'exec'), {})
        self.assertTrue(sentinel.is_file())

    def test_capture_only_resolves_paths_and_creates_no_directories(self):
        absent = self.base/'absent home'
        with patch.object(discovery.os, 'scandir', side_effect=AssertionError('scan')):
            captured = self.capture(home=absent, project_root=self.project, project_roots=['not created'])
        self.assertFalse(absent.exists())
        self.assertFalse((self.project/'not created').exists())
        self.assertEqual(len(captured.roots), 2)

    def test_empty_missing_and_unavailable_roots_are_distinct_and_other_roots_survive(self):
        self.candidate(self.bundled)
        empty = self.project/'empty'; empty.mkdir()
        blocked = self.project/'blocked/providers'
        self.candidate(blocked, 'blocked')
        real = discovery._open_directory_no_follow
        def fail(path):
            if path == blocked.parent:
                raise PermissionError('private error details')
            return real(path)
        locations = self.capture(project_root=self.project, project_roots=['empty', 'missing', 'blocked/providers'])
        with patch.object(discovery, '_open_directory_no_follow', side_effect=fail):
            result = discovery.discover_providers(file_locations=locations)
        self.assertFalse(result.complete)
        self.assertEqual({r.status for r in result.roots}, {'ok', 'missing', 'unavailable'})
        self.assertEqual([c.trust for c in result.candidates], ['bundled'])
        self.assertNotIn('private error', json.dumps(result.as_dict()))

    def test_parent_resolution_failure_is_reported_not_replaced_with_user_or_cwd(self):
        real = Path.resolve
        def fail(path, *args, **kwargs):
            if path == self.user.parent:
                raise PermissionError('private')
            return real(path, *args, **kwargs)
        with patch.object(Path, 'resolve', new=fail):
            locations = self.capture()
        self.assertEqual(locations.roots[0].resolution_error, 'root_unavailable')
        result = discovery.discover_providers(file_locations=locations)
        self.assertEqual(result.roots[1].status, 'unavailable')
        self.assertFalse(result.complete)

    def test_failed_candidate_stat_discards_only_that_external_root(self):
        self.candidate(self.user, 'a'); self.candidate(self.user, 'b')
        self.candidate(self.bundled, 'bundled')
        locations = self.capture()
        real = os.stat
        def fail(path, *args, **kwargs):
            if path == 'b.py':
                raise PermissionError('no metadata')
            return real(path, *args, **kwargs)
        with patch.object(discovery.os, 'stat', side_effect=fail):
            result = discovery.discover_providers(file_locations=locations)
        self.assertEqual(result.roots[1].status, 'incomplete')
        self.assertEqual([c.provider_id for c in result.candidates], ['bundled'])

    def test_alias_retarget_after_capture_cannot_redirect_the_captured_root(self):
        old = self.base/'old'; new = self.base/'new'
        a = self.candidate(old/'providers', 'old'); b = self.candidate(new/'providers', 'new')
        alias = self.base/'alias'; alias.symlink_to(old, target_is_directory=True)
        captured = self.capture(additional_roots=[alias/'providers'])
        alias.unlink(); alias.symlink_to(new, target_is_directory=True)
        result = discovery.discover_providers(file_locations=captured)
        self.assertEqual([c.path for c in result.candidates], [str(a)])
        self.assertEqual([c.path for c in self.discover(additional_roots=[alias/'providers']).candidates], [str(b)])

    def test_new_canonical_ancestor_symlink_after_capture_is_not_followed(self):
        parent = self.project/'real'; self.candidate(parent/'providers')
        captured = self.capture(project_root=self.project, project_roots=['real/providers'])
        parent.rename(self.project/'moved')
        parent.symlink_to(self.project/'moved', target_is_directory=True)
        result = discovery.discover_providers(file_locations=captured)
        report = next(r for r in result.roots if r.path == str(parent/'providers'))
        self.assertEqual(report.status, 'unsafe')
        self.assertEqual(report.issues[0].code, 'symlink_ancestor')
        self.assertFalse(result.candidates)

    def test_ancestor_replaced_during_scan_discards_partial_registry(self):
        parent = self.project/'real'; root = parent/'providers'; self.candidate(root)
        captured = self.capture(project_root=self.project, project_roots=['real/providers'])
        inode = root.stat().st_ino
        real = os.scandir
        def redirect(fd):
            result = real(fd)
            if os.fstat(fd).st_ino == inode:
                parent.rename(self.project/'moved')
                parent.symlink_to(self.project/'moved', target_is_directory=True)
            return result
        with patch.object(discovery.os, 'scandir', side_effect=redirect):
            result = discovery.discover_providers(file_locations=captured)
        report = next(r for r in result.roots if r.path == str(root))
        self.assertEqual(report.status, 'changed')
        self.assertFalse(result.candidates)

    def test_capture_and_reports_are_immutable_detached_and_json_ready(self):
        self.candidate(self.user)
        captured = self.capture()
        with self.assertRaises(FrozenInstanceError):
            captured.roots[0].scope = 'bundled'
        raw = captured.as_dict(); raw['roots'][0]['scope'] = 'wrong'; raw['roots'].clear()
        result = discovery.discover_providers(file_locations=captured)
        report = result.as_dict(); report['roots'][1]['locations'][0]['scope'] = 'wrong'
        self.assertEqual(result.roots[1].locations[0].scope, 'user')
        self.assertEqual(captured.roots[0].scope, 'user')
        self.assertEqual(json.loads(json.dumps(result.as_dict())), result.as_dict())
        for kwargs in (dict(path=Path('/x'), scope='user', requested_path='/x'),
                       dict(path='/x', scope='bundled', requested_path='/x')):
            with self.assertRaises(ValueError):
                discovery.FileProviderLocation(**kwargs)

    def test_disabled_and_content_changes_preserve_external_location_identity(self):
        path = self.candidate(self.user)
        locations = self.capture()
        first = discovery.discover_providers(file_locations=locations).candidates[0]
        path.write_text('syntax error !')
        second = discovery.discover_providers(file_locations=locations, disabled_providers=['example']).candidates[0]
        self.assertEqual(first.candidate_id, second.candidate_id)
        self.assertEqual(first.trust, second.trust)
        self.assertFalse(first.disabled); self.assertTrue(second.disabled)

    def test_repeated_resolution_and_scan_close_all_opened_descriptors(self):
        self.candidate(self.user)
        real_open, real_close = os.open, os.close
        opened, closed = [], []
        def open_fd(*args, **kwargs):
            fd = real_open(*args, **kwargs); opened.append(fd); return fd
        def close_fd(fd):
            closed.append(fd); return real_close(fd)
        locations = self.capture(project_roots=[self.project/'missing'])
        with patch.object(discovery.os, 'open', side_effect=open_fd), \
             patch.object(discovery.os, 'close', side_effect=close_fd):
            for _ in range(10):
                result = discovery.discover_providers(file_locations=locations)
                self.assertFalse(result.complete)
                self.assertEqual(len(result.candidates), 1)
        self.assertEqual(Counter(opened), Counter(closed))

    def test_generators_are_captured_once_and_repeated_scans_observe_new_files(self):
        consumed = []
        def roots():
            consumed.append('once')
            yield self.project
        locations = self.capture(additional_roots=roots())
        first = discovery.discover_providers(file_locations=locations)
        self.candidate(self.project)
        second = discovery.discover_providers(file_locations=locations)
        self.assertEqual(consumed, ['once'])
        self.assertFalse(first.candidates)
        self.assertEqual(len(second.candidates), 1)

    def test_direct_metadata_service_does_not_implicitly_read_user_settings(self):
        self.candidate(self.user)
        with patch.object(discovery, 'capture_file_locations', side_effect=AssertionError('implicit config')):
            self.assertEqual(discovery.discover_providers().candidates, ())

    def test_rejected_escape_cannot_hide_an_independently_requested_user_directory(self):
        expected = self.candidate(self.user)
        (self.project/'escape').symlink_to(self.home/'.config', target_is_directory=True)
        result = self.discover(project_root=self.project, project_roots=['escape/queuetie/providers'])
        self.assertEqual([c.path for c in result.candidates], [str(expected)])
        self.assertEqual(len(result.roots), 3)
        self.assertFalse(result.complete)
        self.assertTrue(any(i.code == 'project_escape' for r in result.roots for i in r.issues))

    def test_missing_explicit_xdg_does_not_fall_back_to_another_registry(self):
        self.candidate(self.user, 'must_not_fall_back')
        result = self.discover(environ={'XDG_CONFIG_HOME': str(self.base/'not-created')})
        self.assertFalse(result.complete)
        self.assertFalse(result.candidates)
        self.assertEqual(result.roots[1].status, 'missing')
        self.assertFalse((self.base/'not-created').exists())

    def test_fifo_as_external_parent_or_root_never_blocks_enumeration(self):
        fifo = self.project/'fifo'
        os.mkfifo(fifo)
        result = self.discover(project_root=self.project, project_roots=['fifo', 'fifo/providers'])
        self.assertEqual([r.status for r in result.roots].count('unsafe'), 2)
        self.assertFalse(result.candidates)
        self.assertFalse(result.complete)

    def test_ancestor_identity_race_is_changed_not_misreported_as_a_symlink(self):
        self.candidate(self.user)
        captured = self.capture()
        inode = self.user.parent.stat().st_ino
        real = os.fstat
        def changed(fd):
            value = real(fd)
            if value.st_ino == inode:
                return SimpleNamespace(st_dev=value.st_dev, st_ino=value.st_ino+1)
            return value
        with patch.object(discovery.os, 'fstat', side_effect=changed):
            result = discovery.discover_providers(file_locations=captured)
        self.assertEqual(result.roots[1].status, 'changed')
        self.assertEqual(result.roots[1].issues[0].code, 'root_changed')
        self.assertFalse(result.candidates)

    def test_shell_syntax_in_relative_paths_is_literal_not_expanded(self):
        expected = self.candidate(self.project/'~'/'$PROVIDERS'/'*.d')
        result = self.discover(project_root=self.project, project_roots=['~/$PROVIDERS/*.d'])
        self.assertEqual([c.path for c in result.candidates], [str(expected)])

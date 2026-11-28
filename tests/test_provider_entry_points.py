"""15.03: adversarial metadata, duplicate identity, active-interpreter boundaries."""
from dataclasses import FrozenInstanceError
import errno
import hashlib
import importlib
import importlib.metadata as metadata
import importlib.util
import json
import os
from pathlib import Path
import socket
import stat
import subprocess
import sys
import tempfile
import types
import unittest
from unittest.mock import patch
import warnings
import zipfile

from queuetie import provider_entry_points as ep
from queuetie import provider_discovery as discovery


class InstalledEntryPointTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='qt entry points Ω ')
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name).resolve()
        self.site = self.base/'site'; self.site.mkdir()
        self.paths = patch.object(sys, 'path', [str(self.site)])
        self.paths.start(); self.addCleanup(self.paths.stop)

    def dist(self, directory='demo-1.dist-info', *, root=None, name='demo', version='1',
             entries='[queuetie.providers]\nexample = unloaded.module:plugin\n', extra=''):
        root = root or self.site
        path = root/directory; path.mkdir(parents=True)
        (path/'METADATA').write_text(f'Metadata-Version: 2.3\nName: {name}\nVersion: {version}\n{extra}\n', encoding='utf-8')
        if entries is not None:
            (path/'entry_points.txt').write_text(entries, encoding='utf-8')
        return path

    def codes(self, result):
        return [i.code for i in result.issues]

    def test_empty_environment_and_explicit_absence_have_scope(self):
        result = ep.capture_entry_points()
        self.assertTrue(result.complete); self.assertEqual(result.candidates, ())
        value = result.inspect_provider('missing')
        self.assertEqual(value['status'], 'absent')
        self.assertEqual(value['reason'], 'provider_not_installed_in_active_interpreter')
        self.assertEqual(value['environment']['executable'], sys.executable)
        self.assertEqual(value['environment']['prefix'], sys.prefix)
        self.assertEqual(value['environment']['base_prefix'], sys.base_prefix)

    def test_fields_preserve_target_distribution_and_declared_dependencies(self):
        path = self.dist(name='Demo.Provider', version='1.2+local', extra='Requires-Python: >=3.11\nRequires-Dist: missing>=2\nRequires-Dist: other; extra == "gpu"\n')
        result = ep.capture_entry_points(); self.assertTrue(result.complete)
        candidate, = result.candidates
        self.assertEqual(candidate.provider_id, 'example')
        self.assertEqual(candidate.registration.object_target, 'unloaded.module:plugin')
        self.assertEqual(candidate.distribution.normalized_name, 'demo-provider')
        self.assertEqual(candidate.distribution.requires_dist, ('missing>=2', 'other; extra == "gpu"'))
        self.assertEqual(candidate.distribution.requires_python, '>=3.11')
        self.assertEqual(candidate.path, str(path)); self.assertEqual(candidate.root, str(self.site))
        self.assertEqual((candidate.source, candidate.trust), ('entry_point', 'untrusted'))
        self.assertFalse(candidate.as_dict()['distribution']['source_verified'])

    def test_no_import_find_spec_network_subprocess_or_metadata_hook(self):
        self.dist()
        (self.site/'unloaded.py').write_text('raise RuntimeError("never load")')
        class Hook:
            def find_distributions(self, context):
                raise AssertionError('arbitrary metadata hooks must not run')
        with patch.object(metadata.EntryPoint, 'load', side_effect=AssertionError('load')), \
             patch.object(importlib, 'import_module', side_effect=AssertionError('import')), \
             patch.object(importlib.util, 'find_spec', side_effect=AssertionError('find')), \
             patch.object(socket, 'socket', side_effect=AssertionError('network')), \
             patch.object(subprocess, 'Popen', side_effect=AssertionError('process')), \
             patch.object(sys, 'meta_path', [Hook()]):
            self.assertTrue(ep.capture_entry_points().complete)
        self.assertNotIn('unloaded', sys.modules)

    def test_duplicate_provider_and_distribution_names_are_not_collapsed(self):
        self.dist('first.dist-info'); self.dist('second.dist-info')
        result = ep.capture_entry_points()
        self.assertTrue(result.complete)
        self.assertEqual(len(result.candidates), 2)
        self.assertEqual(len({c.candidate_id for c in result.candidates}), 2)
        self.assertEqual(len(result.inspect_provider('example')['candidates']), 2)

    def test_two_installed_versions_remain_distinct(self):
        self.dist('demo-1.dist-info', version='1'); self.dist('demo-2.dist-info', version='2')
        self.assertEqual([c.distribution.version for c in ep.capture_entry_points().candidates], ['1', '2'])

    def test_registration_target_changes_identity_but_metadata_upgrade_does_not(self):
        path = self.dist(); first = ep.capture_entry_points().candidates[0]
        (path/'METADATA').write_text('Metadata-Version: 2.3\nName: demo\nVersion: 2\n')
        second = ep.capture_entry_points().candidates[0]
        self.assertEqual(first.candidate_id, second.candidate_id)
        self.assertNotEqual(first.distribution.metadata_fingerprint, second.distribution.metadata_fingerprint)
        (path/'entry_points.txt').write_text('[queuetie.providers]\nexample = different:plugin\n')
        self.assertNotEqual(first.candidate_id, ep.capture_entry_points().candidates[0].candidate_id)

    def test_duplicate_sys_path_and_parent_aliases_are_deduplicated(self):
        self.dist(); alias = self.base/'alias'; alias.symlink_to(self.site, target_is_directory=True)
        with patch.object(sys, 'path', [str(self.site), str(alias), str(self.site)]):
            result = ep.capture_entry_points()
        self.assertEqual(len(result.candidates), 1)
        self.assertEqual(result.environment.search_path, (str(self.site),))

    def test_deterministic_candidates_do_not_depend_on_search_order(self):
        other = self.base/'other'; self.dist(); self.dist(root=other)
        with patch.object(sys, 'path', [str(other), str(self.site)]): first = ep.capture_entry_points()
        with patch.object(sys, 'path', [str(self.site), str(other)]): second = ep.capture_entry_points()
        self.assertEqual(first.candidates, second.candidates)
        self.assertNotEqual(first.environment.search_path, second.environment.search_path)

    def test_legacy_extras_are_captured_without_resolution(self):
        self.dist(entries='[queuetie.providers]\nexample = module.sub : holder.plugin [gpu, fast]\n')
        candidate, = ep.capture_entry_points().candidates
        self.assertEqual(candidate.registration.extras, ('fast', 'gpu'))
        self.assertEqual(candidate.registration.object_target, 'module.sub:holder.plugin')
        self.assertEqual(candidate.registration.value, 'module.sub : holder.plugin [gpu, fast]')

    def test_malformed_names_and_targets_are_rejected_not_imported(self):
        invalid = [('UPPER', 'mod:plugin'), ('../x', 'mod:plugin'), ('x', 'mod'),
                   ('x', 'mod:factory()'), ('x', '../mod:plugin'), ('x', 'mod:plugin;run'),
                   ('x', 'mod:bad-name'), ('x', 'mod:class'), ('x', 'mod:obj [bad extra]'),
                   ('x', 'mod:obj []'), ('x', 'mod:obj [a,,b]'), ('x', 'mod:obj # comment')]
        for index, (name, value) in enumerate(invalid):
            self.dist(f'bad{index}.dist-info', entries=f'[queuetie.providers]\n{name} = {value}\n')
        result = ep.capture_entry_points()
        self.assertFalse(result.complete); self.assertFalse(result.candidates)
        self.assertEqual(len(result.issues), len(invalid))

    def test_invalid_sibling_registration_retains_valid_candidate(self):
        self.dist(entries='[queuetie.providers]\nexample = mod:plugin\nbad = mod:factory()\n')
        result = ep.capture_entry_points()
        self.assertEqual([c.provider_id for c in result.candidates], ['example'])
        self.assertFalse(result.complete)

    def test_duplicate_section_option_and_defaults_are_invalid(self):
        for index, text in enumerate(('[queuetie.providers]\nx = a:b\nx = c:d\n',
                '[queuetie.providers]\nx = a:b\n[queuetie.providers]\ny = c:d\n',
                '[DEFAULT]\nx = a:b\n[queuetie.providers]\ny = c:d\n')):
            self.dist(f'bad{index}.dist-info', entries=text)
        result = ep.capture_entry_points()
        self.assertEqual(self.codes(result), ['invalid_entry_point_metadata'] * 3)
        self.assertFalse(result.candidates)

    def test_invalid_utf8_and_missing_distribution_identity(self):
        a = self.dist('a.dist-info'); (a/'entry_points.txt').write_bytes(b'\xff')
        b = self.dist('b.dist-info'); (b/'METADATA').unlink()
        result = ep.capture_entry_points()
        self.assertEqual(set(self.codes(result)), {'invalid_entry_point_metadata', 'distribution_identity_missing'})
        self.assertFalse(result.candidates)

    def test_duplicate_or_malformed_distribution_fields(self):
        texts = ['Metadata-Version: 2.3\nName: demo\nName: another\nVersion: 1\n',
                 'Metadata-Version: 2.3\nName: ../demo\nVersion: 1\n',
                 'Metadata-Version: 2.3\nName: demo\nVersion: 1\x00bad\n',
                 'Metadata-Version: 2.3\nName: demo\nVersion: 1\nRequires-Python: >=3\nRequires-Python: >=2\n',
                 'Metadata-Version: 2.3\nName: demo\nVersion: 1\nmalformed line\n']
        for index, text in enumerate(texts):
            path = self.dist(f'bad{index}.dist-info'); (path/'METADATA').write_text(text)
        result = ep.capture_entry_points()
        self.assertEqual(self.codes(result), ['invalid_distribution_metadata'] * len(texts))

    def test_group_matching_is_exact_and_other_targets_ignored(self):
        self.dist(entries='[other.providers]\nBAD = invalid()\n[Queuetie.providers]\nx = invalid()\n')
        result = ep.capture_entry_points()
        self.assertTrue(result.complete); self.assertFalse(result.candidates)

    def test_metadata_receipts_bind_exact_bytes_and_missing_is_distinct(self):
        path = self.dist()
        (path/'RECORD').write_bytes(b'module.py,sha256=declared,123\n')
        candidate, = ep.capture_entry_points().candidates
        receipts = {r.filename:r for r in candidate.distribution.receipts}
        self.assertEqual(receipts['RECORD'].sha256, hashlib.sha256((path/'RECORD').read_bytes()).hexdigest())
        self.assertIsNone(receipts['SOURCES.txt'].sha256)
        (path/'SOURCES.txt').write_bytes(b'')
        new = ep.capture_entry_points().candidates[0]
        self.assertNotEqual(candidate.distribution.metadata_fingerprint, new.distribution.metadata_fingerprint)

    def test_receipts_do_not_read_or_trust_paths_declared_by_record(self):
        path = self.dist()
        (path/'RECORD').write_text('../../secret,sha256=fake,200\n/never-read,sha256=fake,1\n')
        with patch.object(metadata.Distribution, 'locate_file', side_effect=AssertionError('locate artifact')):
            result = ep.capture_entry_points()
        self.assertTrue(result.complete)
        self.assertFalse(result.candidates[0].distribution.as_dict()['source_verified'])

    def test_editable_origin_is_fingerprinted_but_url_is_not_disclosed(self):
        path = self.dist()
        raw = b'{"url":"https://token:secret@example.invalid/source","dir_info":{"editable":true}}'
        (path/'direct_url.json').write_bytes(raw)
        candidate, = ep.capture_entry_points().candidates
        self.assertEqual(candidate.distribution.layout, 'editable')
        self.assertNotIn('secret', json.dumps(candidate.as_dict()))
        self.assertEqual(next(r.sha256 for r in candidate.distribution.receipts if r.filename=='direct_url.json'), hashlib.sha256(raw).hexdigest())

    def test_malformed_direct_origin_rejects_incomplete_identity(self):
        for index, text in enumerate(('[1]', '{bad', '{"dir_info":{"editable":"yes"}}', '{"url":1,"url":2}')):
            path = self.dist(f'bad{index}.dist-info'); (path/'direct_url.json').write_text(text)
        result = ep.capture_entry_points()
        self.assertEqual(self.codes(result), ['invalid_distribution_metadata'] * 4)

    def test_source_mutation_does_not_claim_metadata_receipt_changed(self):
        self.dist(); source=self.site/'unloaded.py'; source.write_text('raise ValueError()')
        before=ep.capture_entry_points(); source.write_text('invalid syntax !')
        self.assertEqual(before, ep.capture_entry_points())
        self.assertFalse(before.candidates[0].as_dict()['distribution']['source_verified'])

    def test_no_recursive_source_scan_or_pth_execution(self):
        self.dist(root=self.site/'nested')
        sentinel=self.site/'sentinel'
        (self.site/'evil.pth').write_text(f'import pathlib;pathlib.Path({str(sentinel)!r}).touch()\n')
        self.assertFalse(ep.capture_entry_points().candidates);self.assertFalse(sentinel.exists())

    def test_metadata_symlinks_and_fifo_are_never_followed(self):
        real=self.dist('real.dist-info')
        (self.site/'alias.dist-info').symlink_to(real, target_is_directory=True)
        bad=self.dist('bad.dist-info'); (bad/'entry_points.txt').unlink()
        os.mkfifo(bad/'entry_points.txt')
        result=ep.capture_entry_points()
        self.assertEqual([c.path for c in result.candidates], [str(real)])
        self.assertEqual(set(self.codes(result)), {'metadata_directory_unavailable', 'unsafe_metadata_file'})

    def test_oversize_metadata_is_rejected_without_truncation(self):
        path=self.dist(); (path/'RECORD').write_bytes(b'x'*(ep.METADATA_MAX_BYTES+1))
        self.assertEqual(self.codes(ep.capture_entry_points()), ['metadata_too_large'])

    def test_changed_metadata_discards_distribution_not_other_roots(self):
        bad=self.dist('bad.dist-info'); good=self.dist('good.dist-info')
        original=ep._read
        count=0
        def read(fd,name,**options):
            nonlocal count
            raw=original(fd,name,**options)
            if name=='entry_points.txt' and raw is not None:
                count+=1
                if count==2:return raw+b'\n'
            return raw
        with patch.object(ep,'_read',side_effect=read):result=ep.capture_entry_points()
        self.assertEqual([c.path for c in result.candidates], [str(good)])
        self.assertIn('metadata_changed', self.codes(result))

    def test_changed_root_discards_its_partial_scan(self):
        self.dist()
        # Make the real injected addition observable even when consecutive
        # directory writes share an inode timestamp tick.
        stamp = self.site.stat()
        os.utime(self.site, ns=(stamp.st_atime_ns, stamp.st_mtime_ns - 86_400 * 1_000_000_000))
        original=ep._candidates
        def capture(*args):
            result=original(*args); (self.site/'new-file').touch();return result
        with patch.object(ep, '_candidates', side_effect=capture): result=ep.capture_entry_points()
        self.assertFalse(result.candidates);self.assertEqual(self.codes(result), ['metadata_root_changed'])

    def test_unavailable_metadata_reports_no_exception_text(self):
        self.dist()
        with patch.object(ep,'_read',side_effect=ep._MetadataError('metadata_unavailable')):
            result=ep.capture_entry_points()
        self.assertFalse(result.complete)
        self.assertEqual(result.inspect_provider('example')['status'],'incomplete')
        self.assertEqual(result.inspect_provider('example')['reason'],'installed_discovery_incomplete')

    def test_fresh_call_not_a_persistent_metadata_cache(self):
        first=ep.capture_entry_points(); path=self.dist(); second=ep.capture_entry_points()
        (path/'entry_points.txt').unlink(); third=ep.capture_entry_points()
        self.assertFalse(first.candidates);self.assertEqual(len(second.candidates),1);self.assertFalse(third.candidates)

    def test_returned_records_are_immutable_and_reports_detached(self):
        self.dist(); result=ep.capture_entry_points()
        with self.assertRaises(FrozenInstanceError):result.candidates[0].disabled=True
        value=result.as_dict();value['candidates'][0]['distribution']['requires_dist'].append('bad')
        value['environment']['search_path'].clear()
        self.assertEqual(result.candidates[0].distribution.requires_dist,())
        self.assertTrue(result.environment.search_path)
        self.assertEqual(json.loads(json.dumps(result.as_dict())),result.as_dict())

    def test_only_sys_path_not_path_virtual_env_or_python_environment_values(self):
        self.dist(root=self.base/'other')
        with patch.dict(os.environ, PATH=str(self.base/'other'),VIRTUAL_ENV=str(self.base/'other'),
                        PYTHONPATH=str(self.base/'other'),API_SECRET='do-not-print'):
            result=ep.capture_entry_points()
        self.assertFalse(result.candidates);self.assertNotIn('do-not-print',json.dumps(result.as_dict()))

    def test_relative_and_empty_path_capture_cwd_once(self):
        old=Path.cwd()
        try:
            os.chdir(self.base)
            with patch.object(sys,'path',['site','']):first=ep.capture_entry_points()
            os.chdir(self.site)
            self.assertEqual(first.environment.search_path,(str(self.site),str(self.base)))
        finally:os.chdir(old)

    def test_ignored_nonimportable_values_and_invalid_paths_have_diagnostics(self):
        with patch.object(sys,'path',[str(self.site),Path('/not-a-python-import-path'),'bad\0path']):
            result=ep.capture_entry_points()
        self.assertEqual(set(self.codes(result)),{'unsupported_search_path','invalid_search_path'})

    def test_ordinary_missing_sys_path_entries_are_not_errors(self):
        with patch.object(sys,'path',[str(self.base/'python313.zip')]):result=ep.capture_entry_points()
        self.assertTrue(result.complete);self.assertFalse(result.candidates)

    def test_bundled_and_files_remain_present_when_installed_capture_is_incomplete(self):
        self.dist(entries='[queuetie.providers]\nexample = bad()\n')
        package=self.base/'queuetie';bundled=package/'provider_plugins';bundled.mkdir(parents=True)
        (bundled/'example.py').write_text('raise RuntimeError()')
        external=self.base/'plugins';external.mkdir();(external/'example.py').write_text('bad syntax !')
        captured=ep.capture_entry_points()
        with patch.object(discovery,'_PACKAGE_DIRECTORY',package):
            result=discovery.discover_providers(additional_roots=[external],entry_points=captured)
        self.assertEqual([c.source for c in result.candidates],['bundled','file'])
        self.assertFalse(result.complete);self.assertTrue(result.roots[0].required)
        self.assertFalse(result.as_dict()['installed_complete'])

    def test_combined_duplicates_disabled_and_snapshot_preservation(self):
        self.dist();captured=ep.capture_entry_points();before=captured.as_dict()
        result=discovery.discover_providers(entry_points=captured,disabled_providers=['example'])
        self.assertTrue(result.candidates[-1].disabled)
        self.assertEqual(captured.as_dict(),before)
        self.assertEqual(result.as_dict()['installed_environment']['executable'],sys.executable)
        self.assertEqual(result.candidates[-1].trust,'untrusted')
        with self.assertRaises(ValueError):discovery.discover_providers(entry_points={})
        for invalid in [None,'UPPER','../bad',42]:
            with self.assertRaises(ValueError):captured.inspect_provider(invalid)

    def make_zip(self, duplicate=False):
        archive=self.base/'plugins.zip'
        with zipfile.ZipFile(archive,'w') as z:
            z.writestr('demo-1.dist-info/METADATA','Metadata-Version: 2.3\nName: demo\nVersion: 1\n')
            z.writestr('demo-1.dist-info/entry_points.txt','[queuetie.providers]\nexample = zipped:plugin\n')
            z.writestr('zipped.py','raise AssertionError("never import")')
            if duplicate:
                with warnings.catch_warnings():
                    warnings.simplefilter('ignore');z.writestr('demo-1.dist-info/entry_points.txt','changed')
        return archive

    def test_zip_metadata_supported_without_reading_python_members(self):
        archive=self.make_zip();original=zipfile.ZipFile.open;opened=[]
        def check(z,name,*a,**kw):
            n=name.filename if isinstance(name,zipfile.ZipInfo) else name
            self.assertFalse(n.endswith('.py'));opened.append(n)
            return original(z,name,*a,**kw)
        with patch.object(sys,'path',[str(archive)]),patch.object(zipfile.ZipFile,'open',new=check):
            result=ep.capture_entry_points()
        self.assertTrue(result.complete);self.assertEqual(result.candidates[0].distribution.layout,'zip')
        self.assertTrue(opened);self.assertNotIn('zipped',sys.modules)

    def test_duplicate_zip_metadata_and_broken_archives_are_rejected(self):
        archive=self.make_zip(duplicate=True)
        with patch.object(sys,'path',[str(archive)]):result=ep.capture_entry_points()
        self.assertEqual(self.codes(result),['duplicate_archive_metadata'])
        archive.write_bytes(b'broken')
        with patch.object(sys,'path',[str(archive)]):result=ep.capture_entry_points()
        self.assertEqual(self.codes(result),['metadata_archive_unavailable'])

    def test_legacy_egg_metadata_uses_pkg_info(self):
        path=self.dist('demo.egg-info');(path/'METADATA').rename(path/'PKG-INFO')
        result=ep.capture_entry_points()
        self.assertTrue(result.complete);self.assertEqual(result.candidates[0].distribution.layout,'legacy')

    def test_descriptor_count_is_stable_after_repeated_errors(self):
        path=self.dist();(path/'entry_points.txt').unlink();os.mkfifo(path/'entry_points.txt')
        fds=Path('/proc/self/fd')
        before=len(list(fds.iterdir())) if fds.exists() else None
        for _ in range(20):self.assertFalse(ep.capture_entry_points().complete)
        if before is not None:self.assertEqual(before,len(list(fds.iterdir())))

    def test_invalid_unicode_paths_have_utf8_serializable_diagnostics(self):
        with patch.object(sys, 'path', ['bad\ud800path']):
            result = ep.capture_entry_points()
        self.assertFalse(result.complete)
        self.assertEqual(result.issues[0].location, ascii('bad\ud800path'))
        json.dumps(result.as_dict(), ensure_ascii=False).encode('utf-8')
        bad = self.site / 'bad\udcfe.dist-info'
        try:
            bad.mkdir()
        except OSError as error:
            # macOS APFS refuses non-UTF-8 names (EILSEQ). Present the same name
            # through the directory listing; the product rejects it before opening.
            self.assertEqual(error.errno, errno.EILSEQ)
            real_scandir = os.scandir
            class Listing:
                def __init__(self, target):
                    self.inner = real_scandir(target)
                def __enter__(self):
                    return iter([*self.inner, types.SimpleNamespace(name=bad.name)])
                def __exit__(self, *exc):
                    self.inner.close()
            with patch.object(ep.os, 'scandir', side_effect=Listing):
                result = ep.capture_entry_points()
        else:
            result = ep.capture_entry_points()
        self.assertEqual(self.codes(result), ['invalid_metadata_location'])
        json.dumps(result.as_dict(), ensure_ascii=False).encode('utf-8')
        with patch.object(sys, 'executable', '/bad\udcfe/python'):
            result = ep.capture_entry_points()
        self.assertIn('invalid_interpreter_path', self.codes(result))
        json.dumps(result.as_dict(), ensure_ascii=False).encode('utf-8')

        target = self.site / 'bad-root\udcfe'
        alias = self.site / 'valid-alias'
        try:
            target.mkdir()
        except OSError as error:
            # APFS cannot hold the invalid target, so no real alias can reach it.
            # Resolve only this alias to that name inside the module under test.
            self.assertEqual(error.errno, errno.EILSEQ)
            class AliasPath(type(Path())):
                # The alias, and the CWD ('.') for an empty sys.path entry.
                def resolve(self, strict=False):
                    return Path(str(target)) if str(self) in (str(alias), '.') else super().resolve(strict=strict)
            invalid_target = False
            with patch.object(sys, 'path', [str(alias)]), patch.object(ep, 'Path', AliasPath):
                result = ep.capture_entry_points()
        else:
            invalid_target = True
            alias.symlink_to(target, target_is_directory=True)
            with patch.object(sys, 'path', [str(alias)]):
                result = ep.capture_entry_points()
        self.assertFalse(result.complete)
        self.assertEqual(result.environment.search_path, ())
        self.assertEqual(result.issues[0].location, ascii(str(target)))
        json.dumps(result.as_dict(), ensure_ascii=False).encode('utf-8')
        old_cwd = os.getcwd()
        try:
            if invalid_target:
                os.chdir(target)
            with patch.object(sys, 'path', ['']), patch.object(ep, 'Path', ep.Path if invalid_target else AliasPath):
                result = ep.capture_entry_points()
            self.assertFalse(result.complete)
            self.assertEqual(result.environment.search_path, ())
            json.dumps(result.as_dict(), ensure_ascii=False).encode('utf-8')
        finally:
            os.chdir(old_cwd)


class InstallationLinkTests(unittest.TestCase):
    """44.12: Homebrew keeps site-packages dist-info files as relative links into its keg.

    A metadata symlink is followed only when its real target is a regular file
    inside the interpreter's own prefixes or site directories; anything else
    stays refused, so installed discovery remains fail-closed.
    """
    setUp = InstalledEntryPointTests.setUp
    dist = InstalledEntryPointTests.dist
    codes = InstalledEntryPointTests.codes

    def keg(self, files=('METADATA', 'entry_points.txt'), *, name='demo-1.dist-info', target=None):
        prefix = self.base/'prefix'
        keg = prefix/'Cellar'/'python'/'1'/'lib'/'site-packages'
        real = self.dist(name, root=target or keg) if not (target or keg).joinpath(name).exists() else (target or keg)/name
        linked = prefix/'lib'/'site-packages'/name
        linked.mkdir(parents=True, exist_ok=True)
        for filename in files:
            (linked/filename).symlink_to(os.path.relpath(real/filename, linked))
        site = linked.parent
        self.paths.stop()
        # A second patch over setUp's: stop it too, or sys.path stays at a deleted
        # directory and later spawned children of the same run cannot import.
        self.paths = patch.object(sys, 'path', [str(site)]); self.paths.start(); self.addCleanup(self.paths.stop)
        roots = patch.object(ep, '_installation_roots', return_value=(str(prefix.resolve()),))
        roots.start(); self.addCleanup(roots.stop)
        return prefix, real, linked

    def test_links_inside_the_installation_are_followed_and_reported(self):
        prefix, real, linked = self.keg()
        result = ep.capture_entry_points()
        self.assertTrue(result.complete, [i.as_dict() for i in result.issues])
        candidate, = result.candidates
        self.assertEqual((candidate.provider_id, candidate.path), ('example', str(linked)))
        receipts = {r.filename: r.as_dict() for r in candidate.distribution.receipts}
        self.assertEqual(receipts['METADATA']['link'], str((real/'METADATA').resolve()))
        self.assertEqual(receipts['entry_points.txt']['link'], str((real/'entry_points.txt').resolve()))
        self.assertNotIn('link', receipts['RECORD'])
        self.assertEqual(result.links, tuple(sorted((str(linked/n), str((real/n).resolve()))
                                                    for n in ('METADATA', 'entry_points.txt'))))
        self.assertEqual(result.as_dict()['links'][0]['link'], str(linked/'METADATA'))
        # A complete scan proves absence, so a bundled provider can still be selected.
        self.assertEqual(result.inspect_provider('claude')['status'], 'absent')

    def test_ordinary_metadata_reports_no_link_fields(self):
        self.dist()
        result = ep.capture_entry_points()
        candidate, = result.candidates
        self.assertTrue(all('link' not in r.as_dict() for r in candidate.distribution.receipts))
        self.assertEqual(result.links, ())
        self.assertNotIn('links', result.as_dict())

    def test_links_leaving_the_installation_are_refused(self):
        outside = self.base/'outside'; outside.mkdir()
        self.keg(target=outside)
        result = ep.capture_entry_points()
        self.assertFalse(result.complete)
        self.assertEqual(set(self.codes(result)), {'metadata_link_outside_installation'})
        self.assertEqual(result.inspect_provider('claude')['status'], 'incomplete')

    def test_dangling_directory_and_fifo_targets_are_refused(self):
        prefix, real, linked = self.keg(files=('METADATA',))
        cases = {'dangling': 'metadata_unavailable', 'directory': 'unsafe_metadata_file', 'fifo': 'unsafe_metadata_file'}
        for case, code in cases.items():
            with self.subTest(case=case):
                (linked/'entry_points.txt').unlink(missing_ok=True)
                target = real/('target-' + case)
                if case == 'directory':
                    target.mkdir()
                elif case == 'fifo':
                    os.mkfifo(target)
                (linked/'entry_points.txt').symlink_to(os.path.relpath(target, linked))
                result = ep.capture_entry_points()
                self.assertEqual(self.codes(result), [code])
                self.assertFalse(result.complete)

    def test_without_installation_roots_every_link_stays_refused(self):
        prefix, real, linked = self.keg()
        with patch.object(ep, '_installation_roots', return_value=()):
            result = ep.capture_entry_points()
        self.assertEqual(self.codes(result), ['metadata_unavailable'])

    def test_installation_roots_are_this_interpreters_real_prefixes_and_site_directories(self):
        import site
        roots = ep._installation_roots()
        for value in (sys.prefix, sys.base_prefix, *site.getsitepackages()):
            self.assertIn(os.path.realpath(value), roots)
        self.assertEqual(len(roots), len(set(roots)))

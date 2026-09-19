"""Complete deterministic ZIPs, guarded extraction, and executable walkthroughs."""
from __future__ import annotations

import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
import build_bundle
import release_support
import verify_bundle
from release_scenario import run_scenario


class BundleTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='queuetie bundle tests ')
        self.addCleanup(self.tmp.cleanup)
        self.base=Path(self.tmp.name)
        self.root=self.base/'source'
        self.root.mkdir()
        for name in build_bundle.REQUIRED:
            path=self.root/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_text('fixture\n')
        (self.root/'pyproject.toml').write_text('[project]\nversion="1.2.3"\n')
        (self.root/'src/queuetie/__init__.py').write_text('__version__="1.2.3"\n')
        (self.root/'queuetie').chmod(0o755)
        self.archive=self.base/'fixture.zip'

    def mutate_zip(self, callback):
        target=self.base/'altered.zip'
        with zipfile.ZipFile(self.archive) as z,zipfile.ZipFile(target,'w') as output:
            for info in z.infolist():
                result=callback(info,z.read(info))
                if result is not None:
                    new_info,data=result;output.writestr(new_info,data)
        return target

    def test_manifest_covers_contents_modes_and_repeatable_bytes(self):
        first=build_bundle.build(self.root,self.archive)
        second=build_bundle.build(self.root,self.base/'second.zip')
        self.assertEqual(first['sha256'],second['sha256'])
        root,index=verify_bundle.extract_verified(self.archive,self.base/'extracted')
        self.assertEqual(index['version'],'1.2.3')
        self.assertEqual(index['files'],release_support.manifest(self.root,evidence=True))
        self.assertEqual(release_support.manifest(root,evidence=True),index['files'])
        self.assertEqual((root/'queuetie').stat().st_mode&0o777,0o755)
        self.assertTrue((self.base/'fixture.zip.sha256').read_text().startswith(first['sha256']))

    def test_excludes_runtime_cruft_and_unrelated_root_files(self):
        for name in ['.venv/bin/python','tests/__pycache__/test.pyc','src/queuetie.egg-info/PKG-INFO',
                     'build/compiled','dist/previous.zip','other-project/src/main.py','secrets.env']:
            p=self.root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text('not shipped')
        (self.root/'verification').mkdir();(self.root/'verification/retained.log').write_text('history evidence')
        build_bundle.build(self.root,self.archive)
        with zipfile.ZipFile(self.archive) as z:
            names=z.namelist()
            self.assertTrue(any(n.endswith('verification/retained.log') for n in names))
            self.assertFalse(any('not shipped' in z.read(n).decode() for n in names))

    def test_refuses_in_tree_output_missing_files_and_nonexecutable_wrapper(self):
        with self.assertRaisesRegex(ValueError,'outside'):build_bundle.build(self.root,self.root/'out.zip')
        (self.root/'queuetie').chmod(0o644)
        with self.assertRaisesRegex(ValueError,'executable'):build_bundle.build(self.root,self.archive)
        (self.root/'queuetie').chmod(0o755);(self.root/'TODO.md').unlink()
        with self.assertRaisesRegex(ValueError,'missing'):build_bundle.build(self.root,self.archive)
        self.assertFalse(self.archive.exists())

    def test_refuses_existing_archive_and_checksum_without_overwrite(self):
        self.archive.write_bytes(b'keep')
        with self.assertRaises(FileExistsError):build_bundle.build(self.root,self.archive)
        self.assertEqual(self.archive.read_bytes(),b'keep')
        self.archive.unlink();self.archive.with_suffix('.zip.sha256').write_text('keep')
        with self.assertRaises(FileExistsError):build_bundle.build(self.root,self.archive)
        self.assertFalse(self.archive.exists())

    def test_refuses_version_mismatch(self):
        (self.root/'src/queuetie/__init__.py').write_text('__version__="1.2.4"')
        with self.assertRaisesRegex(ValueError,'versions'):build_bundle.build(self.root,self.archive)

    def test_source_drift_prevents_final_archive_publication(self):
        original=build_bundle.manifest
        count=0
        def changed(*args,**kw):
            nonlocal count
            count+=1
            if count==2:(self.root/'README.md').write_text('changed')
            return original(*args,**kw)
        with mock.patch.object(build_bundle,'manifest',side_effect=changed):
            with self.assertRaisesRegex(ValueError,'changed'):build_bundle.build(self.root,self.archive)
        self.assertFalse(self.archive.exists())
        self.assertFalse(list(self.base.glob('.fixture.zip-*')))

    def test_altered_payload_is_rejected_before_any_extraction(self):
        build_bundle.build(self.root,self.archive)
        altered=self.mutate_zip(lambda info,data:(info,b'tampered') if info.filename.endswith('/README.md') else (info,data))
        target=self.base/'extracted'
        with self.assertRaisesRegex(ValueError,'mismatch'):verify_bundle.extract_verified(altered,target)
        self.assertFalse(target.exists())

    def test_missing_or_unmanifested_member_is_rejected(self):
        build_bundle.build(self.root,self.archive)
        altered=self.mutate_zip(lambda info,data:None if info.filename.endswith('/README.md') else (info,data))
        with self.assertRaisesRegex(ValueError,'membership'):verify_bundle.extract_verified(altered,self.base/'out')
        with zipfile.ZipFile(altered,'a') as z:z.writestr(build_bundle.zip_entry('queuetie-1.2.3/unlisted.txt',0o644),'extra')
        with self.assertRaisesRegex(ValueError,'membership'):verify_bundle.extract_verified(altered,self.base/'out')

    def test_mode_tampering_and_symlinks_are_rejected(self):
        build_bundle.build(self.root,self.archive)
        def alter(info,data):
            if info.filename.endswith('/queuetie'):info.external_attr=(stat.S_IFREG|0o644)<<16
            return info,data
        altered=self.mutate_zip(alter)
        with self.assertRaisesRegex(ValueError,'mismatch'):verify_bundle.extract_verified(altered,self.base/'out')
        def link(info,data):
            if info.filename.endswith('/README.md'):info.external_attr=(stat.S_IFLNK|0o777)<<16
            return info,data
        altered=self.mutate_zip(link)
        with self.assertRaisesRegex(ValueError,'ordinary file'):verify_bundle.extract_verified(altered,self.base/'out')

    def test_duplicate_archive_members_and_case_collisions_are_rejected(self):
        build_bundle.build(self.root,self.archive)
        with zipfile.ZipFile(self.archive,'a') as z:
            z.writestr(build_bundle.zip_entry('queuetie-1.2.3/readme.md',0o644),'collision')
        with self.assertRaisesRegex(ValueError,'case-insensitive'):verify_bundle.extract_verified(self.archive,self.base/'out')
        with zipfile.ZipFile(self.base/'duplicates.zip','w') as z:
            with self.assertWarns(UserWarning):
                z.writestr('root/file','one');z.writestr('root/file','two')
        with self.assertRaisesRegex(ValueError,'duplicate'):verify_bundle.extract_verified(self.base/'duplicates.zip',self.base/'out')

    def test_unsafe_paths_are_rejected(self):
        for path in ['../outside','/absolute','root/../outside','root//file','root/./file',
                     'root\\file','root/C:drive','root/line\nfile','']:
            with self.subTest(path=path),self.assertRaises(ValueError):verify_bundle.safe_name(path)

    def test_duplicate_manifest_keys_are_rejected(self):
        build_bundle.build(self.root,self.archive)
        def alter(info,data):
            if info.filename.endswith('/BUNDLE-MANIFEST.json'):
                data=data.replace(b'"schema": 1',b'"schema": 1, "schema": 1')
            return info,data
        altered=self.mutate_zip(alter)
        with self.assertRaisesRegex(ValueError,'duplicate JSON'):verify_bundle.extract_verified(altered,self.base/'out')

    def test_extract_refuses_existing_target(self):
        build_bundle.build(self.root,self.archive)
        target=self.base/'existing';(target/'queuetie-1.2.3').mkdir(parents=True)
        with self.assertRaises(FileExistsError):verify_bundle.extract_verified(self.archive,target)


class ReleaseWalkthroughTests(unittest.TestCase):
    def test_documented_source_workflow_uses_all_current_verbs(self):
        with tempfile.TemporaryDirectory(prefix='queuetie documentation workflow ') as directory:
            env=dict(os.environ,PYTHONPATH=str(ROOT/'src'),PYTHONDONTWRITEBYTECODE='1')
            result=run_scenario([sys.executable,'-B','-m','queuetie'],Path(directory)/'project',env=env)
            self.assertTrue(result['passed'])
            from queuetie.cli import COMMANDS
            verbs={row['argv'][row['argv'].index('--root')+2] for row in result['records']}
            self.assertEqual(verbs,set(COMMANDS))
            self.assertGreater(result['commands'],30)

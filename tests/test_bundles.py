"""Complete deterministic ZIPs, guarded extraction, and executable walkthroughs."""
from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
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
from first_execution import setUpModule  # first executions get the scan allowance (44.09)


class BundleTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='queuetie bundle tests ')
        self.addCleanup(self.tmp.cleanup)
        self.base=Path(self.tmp.name)
        self.root=self.base/'source'
        self.root.mkdir()
        for name in build_bundle.REQUIRED:
            path=self.root/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_text('fixture\n')
        # A source release requires the complete five-provider package. Use its
        # real declarations/data without importing providers or pinning hashes.
        for name in build_bundle.PROVIDER_REQUIRED:
            (self.root/name).write_bytes((ROOT/name).read_bytes())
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

    def assert_unpublished(self):
        self.assertFalse(self.archive.exists())
        self.assertFalse(self.archive.with_suffix('.zip.sha256').exists())
        self.assertFalse(list(self.base.glob('.fixture.zip-*')))

    def test_every_first_party_module_marker_declaration_and_resource_is_required(self):
        self.assertEqual(set(build_bundle.BUNDLED_PROVIDERS),
                         {'codex', 'claude', 'grok', 'kimi', 'deepseek'})
        self.assertIn('src/queuetie/provider_plugins/__init__.py', build_bundle.PROVIDER_REQUIRED)
        for relative in sorted(build_bundle.PROVIDER_REQUIRED):
            path=self.root/relative;original=path.read_bytes()
            with self.subTest(path=relative):
                try:
                    path.unlink()
                    with self.assertRaisesRegex(ValueError, 'missing') as caught:
                        build_bundle.build(self.root,self.archive)
                    self.assertIn(relative,str(caught.exception))
                    self.assert_unpublished()
                finally:
                    path.write_bytes(original)

    def test_invalid_provider_declaration_is_rejected_before_publication(self):
        path=self.root/'src/queuetie/provider_plugins/codex.provider.json'
        valid=json.loads(path.read_text())
        invalid=[
            '{', '[]', '{"schema_version":1,"schema_version":1,"files":[]}',
            json.dumps(dict(valid,schema_version=True)),
            json.dumps(dict(valid,schema_version=2)),
            json.dumps(dict(valid,files='codex_data/capabilities.json')),
            json.dumps(dict(valid,files=[])),
            json.dumps(dict(valid,unexpected=True)),
            json.dumps({'files':valid['files']}),
            '{"schema_version":NaN,"files":[]}',
        ]
        for document in invalid:
            with self.subTest(document=document):
                path.write_text(document)
                with self.assertRaisesRegex(ValueError,'provider (metadata|declaration)'):
                    build_bundle.build(self.root,self.archive)
                self.assert_unpublished()

    def test_unsafe_provider_declaration_paths_are_rejected_before_publication(self):
        path=self.root/'src/queuetie/provider_plugins/codex.provider.json'
        valid=json.loads(path.read_text())
        unsafe=['', '.', '..', '../outside.json', '/absolute.json', 'nested/../outside.json',
                './data.json', 'nested//data.json', 'nested\\data.json', 'C:/data.json',
                'nested/data.json/', '.git/config', '__pycache__/data.pyc', 'library.so',
                'line\nname.json', 'null\0name.json', '\ud800', 1, None, {}, []]
        for name in unsafe:
            with self.subTest(path=name):
                path.write_text(json.dumps(dict(valid,files=[*valid['files'],name])))
                with self.assertRaisesRegex(ValueError,'unsafe declared provider file'):
                    build_bundle.build(self.root,self.archive)
                self.assert_unpublished()

    def test_provider_declaration_must_include_every_required_resource_once(self):
        for provider in build_bundle.BUNDLED_PROVIDERS:
            path=self.root/build_bundle.PROVIDER_DIRECTORY/(provider+'.provider.json')
            original=path.read_bytes();valid=json.loads(original)
            for resource in valid['files']:
                with self.subTest(provider=provider,resource=resource):
                    try:
                        path.write_text(json.dumps(dict(valid,files=[name for name in valid['files']
                                                                    if name != resource])))
                        with self.assertRaisesRegex(ValueError,'omits revisioned resources'):
                            build_bundle.build(self.root,self.archive)
                        self.assert_unpublished()
                    finally:
                        path.write_bytes(original)
            path.write_text(json.dumps(dict(valid,files=[*valid['files'],valid['files'][0]])))
            with self.subTest(provider=provider,duplicate=True):
                try:
                    with self.assertRaisesRegex(ValueError,'duplicate declared provider files'):
                        build_bundle.build(self.root,self.archive)
                    self.assert_unpublished()
                finally:
                    path.write_bytes(original)

    def test_additional_declared_provider_inputs_must_be_selected_source_leaves(self):
        path=self.root/'src/queuetie/provider_plugins/codex.provider.json'
        valid=json.loads(path.read_text())
        extra='codex_data/future-review.json'
        path.write_text(json.dumps(dict(valid,files=[*valid['files'],extra])))
        with self.assertRaisesRegex(ValueError,'declares missing source inputs') as caught:
            build_bundle.build(self.root,self.archive)
        self.assertIn(extra,str(caught.exception));self.assert_unpublished()
        resource=self.root/build_bundle.PROVIDER_DIRECTORY/extra
        resource.write_text('{"revision":"future-reviewed-resource"}\n')
        build_bundle.build(self.root,self.archive)
        with zipfile.ZipFile(self.archive) as archive:
            self.assertEqual(archive.read('queuetie-1.2.3/'+build_bundle.PROVIDER_DIRECTORY+extra),
                             resource.read_bytes())

    def test_provider_resources_require_matching_revisions_and_schema_identity(self):
        data=self.root/'src/queuetie/provider_plugins/codex_data'
        cases=[('capabilities.json','[]','provider metadata'),
               ('capabilities.json','{"revision":""}','review revisions'),
               ('capabilities.json','{"revision":true}','review revisions'),
               ('sources.json','{"review_revision":"different"}','review revisions'),
               ('description-schema.json','{}','schema needs'),
               ('description-schema.json','{"$id":false}','schema needs')]
        for name,document,message in cases:
            path=data/name;original=path.read_bytes()
            with self.subTest(name=name,document=document):
                try:
                    path.write_text(document)
                    with self.assertRaisesRegex(ValueError,message):
                        build_bundle.build(self.root,self.archive)
                    self.assert_unpublished()
                finally:
                    path.write_bytes(original)

    def test_provider_completeness_does_not_import_their_modules_or_package(self):
        poisoned=[build_bundle.PROVIDER_DIRECTORY+'__init__.py',
                  *(build_bundle.PROVIDER_DIRECTORY+provider+'.py'
                    for provider in build_bundle.BUNDLED_PROVIDERS)]
        for relative in poisoned:
            (self.root/relative).write_text('raise AssertionError("provider imported during packaging")\n')
        build_bundle.build(self.root,self.archive)
        with zipfile.ZipFile(self.archive) as archive:
            for relative in poisoned:
                self.assertEqual(archive.read('queuetie-1.2.3/'+relative),(self.root/relative).read_bytes())

    def test_self_consistent_bundle_cannot_omit_a_required_provider_resource(self):
        build_bundle.build(self.root,self.archive)
        omitted='src/queuetie/provider_plugins/deepseek_data/sources.json'
        def alter(info,data):
            if info.filename=='queuetie-1.2.3/'+omitted:
                return None
            if info.filename.endswith('/'+build_bundle.MANIFEST_NAME):
                index=json.loads(data);del index['files'][omitted]
                data=json.dumps(index).encode('utf-8')
            return info,data
        altered=self.mutate_zip(alter)
        destination=self.base/'incomplete-extraction'
        with self.assertRaisesRegex(ValueError,'missing required'):
            verify_bundle.extract_verified(altered,destination)
        self.assertFalse(destination.exists())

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


class BundleExecutionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory(prefix='queuetie exact fixture ')
        cls.addClassCleanup(cls.temporary.cleanup)
        cls.base = Path(cls.temporary.name)
        source = cls.base / 'source with spaces'
        release_support.copy_sources(ROOT, source)
        shutil.rmtree(source / 'tests')
        (source / 'tests').mkdir()
        for name in ('test_workflow', 'test_second'):
            (source / 'tests' / (name + '.py')).write_text(
                'import unittest\nclass Example(unittest.TestCase):\n'
                '    def test_example(self): self.assertEqual(2 + 2, 4)\n')
        shutil.copy2(ROOT / 'tests/release_scenario.py', source / 'tests/release_scenario.py')
        cls.archive = cls.base / 'fixture.zip'
        build_bundle.build(source, cls.archive)
        cls.observed = verify_bundle.verify(cls.archive, cls.base / 'success', workers=2, timeout=60)

    def test_parallel_archive_executes_complete_cases_and_binds_owner_and_runtime(self):
        report = self.observed
        self.assertTrue(report['passed'], report.get('message', report))
        self.assertTrue(report['fresh_venv_created_and_reused'])
        self.assertTrue(report['workflow']['passed'])
        self.assertTrue(report['inputs_unchanged'])
        self.assertTrue(report['suite_identity_matches'])
        self.assertTrue(report['supervision_matches'])
        self.assertEqual(report['suite']['process_group'], report['suite_execution']['pid'])
        self.assertEqual(report['suite']['workers'], 2)
        self.assertEqual(report['suite']['counts']['tests'], 2)
        self.assertEqual({c['id'] for c in report['suite']['cases']}, {
            'test_workflow.Example.test_example', 'test_second.Example.test_example'})
        for run in report['suite']['runs']:
            self.assertTrue((self.base / 'success/modules' / run['report']).is_file())
        self.assertEqual(json.loads((self.base / 'success/unittest.json').read_text()),
                         json.loads((self.base / 'success/modules/report.json').read_text()))

    def test_successful_cases_cannot_hide_foreign_runtime_or_supervisor(self):
        wrong = dict(self.observed['environment'], python='0.0.0')
        with mock.patch.object(verify_bundle, 'preflight', return_value=(wrong, [])):
            report = verify_bundle.verify(self.archive, self.base / 'wrong-runtime', workers=2, timeout=60)
        self.assertTrue(verify_bundle.suite_passed(report['suite']))
        self.assertFalse(report['suite_identity_matches'])
        self.assertFalse(report['passed'])
        original = verify_bundle.run_process
        def wrong_owner(*args, **kwargs):
            receipt = original(*args, **kwargs)
            receipt['pid'] += 1
            return receipt
        with mock.patch.object(verify_bundle, 'run_process', side_effect=wrong_owner):
            report = verify_bundle.verify(self.archive, self.base / 'wrong-owner', workers=2, timeout=60)
        self.assertTrue(verify_bundle.suite_passed(report['suite']))
        self.assertFalse(report['supervision_matches'])
        self.assertFalse(report['passed'])

    def test_invalid_workers_preserve_new_evidence_paths(self):
        for workers in (0, 9, True, '2', None):
            with self.subTest(workers=workers), self.assertRaisesRegex(ValueError, 'workers'):
                verify_bundle.verify(self.archive, self.base / 'invalid', workers=workers)
            self.assertFalse((self.base / 'invalid').exists())

    def test_sequential_default_executes_complete_fixture_suite(self):
        report = verify_bundle.verify(self.archive, self.base / 'sequential', timeout=60)
        self.assertTrue(report['passed'], report.get('message', report))
        self.assertEqual(report['workers'], 1)
        self.assertNotIn('workers', report['suite'])
        self.assertEqual(report['suite']['counts']['tests'], 2)
        self.assertTrue(report['suite_identity_matches'])
        self.assertTrue(report['inputs_unchanged'])

"""Configuration is validated before any possibly blocking file read."""
import json
import os
from pathlib import Path
import subprocess
import sys
from unittest import mock
from queuetie.config import Config
from queuetie.errors import TaskError
from queuetie.storage import optional_regular_bytes
from test_product import ProductCase, ROOT


class ConfigAdmissionTests(ProductCase):
    def test_fifo_configuration_fails_cleanly_without_creating_tracker_files(self):
        path=self.root/'queuetie.toml'
        os.mkfifo(path)
        result=subprocess.run([sys.executable,'-m','queuetie','status','--json'],cwd=self.root,
                    env=dict(os.environ,PYTHONPATH=str(ROOT/'src')),text=True,capture_output=True,timeout=5)
        self.assertEqual(result.returncode,2)
        self.assertEqual(json.loads(result.stderr)['error']['code'],'invalid_data')
        self.assertIn('regular configuration file',result.stderr)
        self.assertEqual({p.name for p in self.root.iterdir()},{'queuetie.toml'})

    def test_missing_regular_and_invalid_configuration_preserve_existing_behavior(self):
        path=self.root/'queuetie.toml'
        self.assertIsNone(optional_regular_bytes(path))
        self.assertEqual(Config.load(self.root).raw,None)
        raw=b'# retained\r\nschema = 1\r\n'
        path.write_bytes(raw)
        self.assertEqual(Config.load(self.root).raw,raw)
        before=path.stat().st_mtime_ns
        self.assertEqual(optional_regular_bytes(path),raw)
        self.assertEqual(path.stat().st_mtime_ns,before)
        path.write_bytes(b'not TOML @@@')
        with self.assertRaises(TaskError): Config.load(self.root)

    def test_descriptor_type_check_covers_replacement_during_open(self):
        path=self.root/'queuetie.toml';path.write_text('schema = 1\n')
        real=os.open
        opened=[]
        def swap(name,flags,*args,**kwargs):
            path.unlink();os.mkfifo(path)
            fd=real(name,flags,*args,**kwargs);opened.append(fd);return fd
        with mock.patch('queuetie.storage.os.open',side_effect=swap):
            with self.assertRaisesRegex(TaskError,'regular configuration file'):
                optional_regular_bytes(path)
        with self.assertRaises(OSError):os.fstat(opened[0])

    def test_symlink_and_directory_configuration_are_rejected(self):
        target=self.root/'target';target.write_text('schema = 1\n')
        path=self.root/'queuetie.toml';path.symlink_to(target)
        with self.assertRaisesRegex(TaskError,'symlink'):Config.load(self.root)
        self.assertEqual(target.read_text(),'schema = 1\n')
        path.unlink();path.mkdir()
        with self.assertRaises((TaskError,OSError)):Config.load(self.root)

    def test_directory_rejection_closes_configuration_and_editor_descriptors(self):
        from queuetie.authoring import _read_draft
        real=os.open
        for reader in (optional_regular_bytes,_read_draft):
            opened=[]
            def observed(*args,**kwargs):
                fd=real(*args,**kwargs);opened.append(fd);return fd
            with self.subTest(reader=reader.__name__), mock.patch('queuetie.storage.os.open',side_effect=observed):
                with self.assertRaises((TaskError,OSError)):
                    reader(self.root)
                with self.assertRaises(OSError):os.fstat(opened[-1])

    def test_file_wrapper_construction_failure_closes_both_reader_descriptors(self):
        from queuetie.authoring import _read_draft
        path=self.root/'draft';path.write_text('keep')
        real=os.open
        for reader in (optional_regular_bytes,_read_draft):
            opened=[]
            def observed(*args,**kwargs):
                fd=real(*args,**kwargs);opened.append(fd);return fd
            with self.subTest(reader=reader.__name__), mock.patch('queuetie.storage.os.open',side_effect=observed), mock.patch('queuetie.storage.os.fdopen',side_effect=OSError('injected wrapper failure')):
                with self.assertRaisesRegex(OSError,'wrapper failure'):
                    reader(path)
                with self.assertRaises(OSError):os.fstat(opened[-1])
        self.assertEqual(path.read_text(),'keep')

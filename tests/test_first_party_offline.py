"""Fail-closed regressions for the 22.04 installation-level audit and inventory."""
from __future__ import annotations

import base64
from copy import deepcopy
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

from first_party_offline_support import (
    GUARD, OfflineAudit, STARTUP, validate_audit, verify_wheel,
)

ROOT = Path(__file__).resolve().parents[1]


class OfflineSentinelTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='qt offline guard Ω ')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.audit = OfflineAudit(self.root / 'audit', self.root / 'startup')
        self.context = self.audit.installed()
        self.context.__enter__()
        self.addCleanup(self.context.__exit__, None, None, None)
        self.env = dict(PATH=os.defpath, HOME=str(self.root), LANG='C.UTF-8',
                        PYTHONPATH=str(ROOT / 'src'), PYTHONDONTWRITEBYTECODE='1')

    def command(self, code='pass', *, level='metadata', role='parent'):
        env, policy = self.audit.prepare(self.env, level=level)
        policy['role'] = role
        env['QT_FIRST_PARTY_OFFLINE'] = json.dumps(policy)
        # Exactly the source injection used by isolated packaging probes.
        script = 'import sys; sys.path.insert(0, ' + repr(str(ROOT / 'src')) + ')\n'
        script += 'exec(' + repr(STARTUP if role == 'parent' else GUARD) + ')\n' + code
        with subprocess.Popen([sys.executable, '-I', '-B', '-c', script], env=env,
                cwd=self.root, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) as child:
            out, err = child.communicate(timeout=20)
        return child.returncode, out, err, policy, child.pid

    def test_genuine_network_control_and_metadata_controls_bound_to_pid(self):
        status, out, err, policy, pid = self.command()
        self.assertEqual((status, out, err), (0, '', ''))
        report = self.audit.collect(policy, pid)
        self.assertTrue(validate_audit(report))
        self.assertEqual(report['receipts'][0]['controls'], ['network', 'provider_exec', 'process'])
        self.assertEqual(report['receipts'][0]['package'], str(ROOT / 'src/queuetie'))

    def test_swallowed_real_import_is_still_a_failed_check(self):
        code = 'try:\n import queuetie.provider_plugins.codex\nexcept RuntimeError:\n pass\n'
        status, _, err, policy, pid = self.command(code)
        self.assertEqual(status, 0, err)
        with self.assertRaisesRegex(AssertionError, 'unexpected or missing sentinel event'):
            self.audit.collect(policy, pid)
        retained = self.audit.collect(policy, pid, verify=False)
        self.assertEqual(retained['events'][-1]['pid'], pid)
        self.assertIsNone(retained['events'][-1]['control'])
        events = (self.audit.directory / (policy['token'] + '-events.jsonl')).read_text()
        self.assertIn('"control": null', events)

    def test_swallowed_dns_in_parent_and_worker_remains_a_failure(self):
        for role in ('parent', 'worker'):
            with self.subTest(role=role):
                code = 'try:\n _qsocket.getaddrinfo("unexpected.invalid", 443)\nexcept RuntimeError:\n pass\n'
                status, _, err, policy, pid = self.command(code, level='runtime', role=role)
                self.assertEqual(status, 0, err)
                if role == 'parent':
                    with self.assertRaises(AssertionError):
                        self.audit.collect(policy, pid)
                events = [json.loads(line) for line in (self.audit.directory /
                    (policy['token'] + '-events.jsonl')).read_text().splitlines()]
                self.assertEqual(events[-1]['kind'], 'network')
                self.assertIsNone(events[-1]['control'])
                self.assertEqual(events[-1]['role'], role)

    def test_real_process_launch_is_denied_before_it_runs(self):
        marker = self.root / 'should not exist'
        code = 'import subprocess\nsubprocess.run([sys.executable,"-c",' + repr(
            'from pathlib import Path; Path(' + repr(str(marker)) + ').touch()') + '])'
        status, _, err, policy, pid = self.command(code)
        self.assertNotEqual(status, 0)
        self.assertIn('first-party offline sentinel: process', err)
        self.assertFalse(marker.exists())
        with self.assertRaises(AssertionError):
            self.audit.collect(policy, pid)

    def test_missing_pid_token_controls_or_activation_cannot_pass(self):
        status, _, err, policy, pid = self.command()
        self.assertEqual(status, 0, err)
        original = self.audit.collect(policy, pid)
        for field, value in [('pid', pid + 1), ('token', 'wrong'), ('active', False),
                             ('controls', []), ('role', 'worker')]:
            with self.subTest(field=field):
                report = deepcopy(original)
                report['receipts'][0][field] = value
                with self.assertRaises(AssertionError):
                    validate_audit(report)
        report = deepcopy(original)
        report['events'].pop()
        with self.assertRaises(AssertionError):
            validate_audit(report)
        with self.assertRaises(AssertionError):
            self.audit.collect(dict(policy, token='missing'), pid)

    def test_worker_uses_same_network_and_process_controls_without_site_startup(self):
        status, _, err, policy, pid = self.command(level='runtime', role='worker')
        self.assertEqual(status, 0, err)
        row = json.loads((self.audit.directory / (policy['token'] + '-' + str(pid) + '.json')).read_text())
        self.assertEqual(row['controls'], ['network', 'process'])
        self.assertEqual(row['role'], 'worker')

    def test_no_environment_opt_in_does_not_enable_hook(self):
        env = dict(self.env)
        result = subprocess.run([sys.executable, '-I', '-B', '-c', STARTUP],
            env=env, cwd=self.root, capture_output=True, text=True, timeout=20)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(list(self.audit.directory.iterdir()), [])

    def test_existing_hook_is_not_overwritten_or_removed(self):
        startup = self.root / 'occupied'
        startup.mkdir()
        path = startup / 'sitecustomize.py'
        path.write_bytes(b'# existing\n')
        other = OfflineAudit(self.root / 'other audit', startup)
        with self.assertRaises(FileExistsError):
            with other.installed():
                self.fail('must not enter')
        self.assertEqual(path.read_bytes(), b'# existing\n')

    def test_hook_is_removed_after_a_failed_scenario(self):
        other = OfflineAudit(self.root / 'failed audit', self.root / 'failed startup')
        with self.assertRaisesRegex(RuntimeError, 'scenario failure'):
            with other.installed():
                raise RuntimeError('scenario failure')
        self.assertFalse(other.hook.exists())


class CompleteWheelInventoryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.wheel = Path(self.temp.name) / 'example.whl'
        self.inputs = {'src/queuetie/__init__.py': dict(
            sha256=hashlib.sha256(b'# package\n').hexdigest(), size=10, mode=0o644)}
        self.contents = {'queuetie/__init__.py': b'# package\n',
                         'queuetie-1.dist-info/METADATA': b'Name: queuetie\nVersion: 1\n'}

    def build(self, *, tamper_record=False):
        rows = []
        for name, data in self.contents.items():
            hashed = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b'=').decode()
            rows.append([name, 'sha256=' + hashed, str(len(data))])
        if tamper_record:
            rows[0][2] = '0'
        rows.append(['queuetie-1.dist-info/RECORD', '', ''])
        record = io.StringIO()
        csv.writer(record).writerows(rows)
        files = dict(self.contents, **{'queuetie-1.dist-info/RECORD': record.getvalue().encode()})
        with zipfile.ZipFile(self.wheel, 'w') as archive:
            for name, data in files.items():
                info = zipfile.ZipInfo(name)
                info.create_system = 3
                info.external_attr = 0o100644 << 16
                archive.writestr(info, data)

    def test_every_application_leaf_and_record_is_verified(self):
        self.build()
        self.assertEqual(verify_wheel(self.wheel, self.inputs), dict(
            application_files=1, record_entries=3, requires_dist=[], complete_content_verified=True))

    def test_matching_record_cannot_hide_changed_application_content(self):
        self.contents['queuetie/__init__.py'] = b'# changed\n'
        self.build()
        with self.assertRaisesRegex(AssertionError, 'source content differs'):
            verify_wheel(self.wheel, self.inputs)

    def test_unexpected_missing_or_runtime_dependency_payload_fails(self):
        original = dict(self.contents)
        for change in ('extra', 'missing', 'dependency', 'foreign'):
            with self.subTest(change=change):
                self.contents = dict(original)
                if change == 'extra':
                    self.contents['queuetie/surprise.py'] = b'pass\n'
                elif change == 'missing':
                    del self.contents['queuetie/__init__.py']
                elif change == 'foreign':
                    self.contents['surprise.py'] = b'pass\n'
                else:
                    self.contents['queuetie-1.dist-info/METADATA'] += b'Requires-Dist: vendor-sdk\n'
                self.build()
                with self.assertRaises(AssertionError):
                    verify_wheel(self.wheel, self.inputs)

    def test_metadata_cannot_smuggle_a_traversal_or_symlink(self):
        self.contents['queuetie-1.dist-info/../outside'] = b'not metadata'
        self.build()
        with self.assertRaisesRegex(AssertionError, 'unsafe wheel member'):
            verify_wheel(self.wheel, self.inputs)
        del self.contents['queuetie-1.dist-info/../outside']
        self.build()
        with zipfile.ZipFile(self.wheel, 'a') as archive:
            link = zipfile.ZipInfo('queuetie-1.dist-info/link')
            link.create_system = 3
            link.external_attr = 0o120777 << 16
            archive.writestr(link, b'../outside')
        with self.assertRaisesRegex(AssertionError, 'unsafe wheel member'):
            verify_wheel(self.wheel, self.inputs)

    def test_bad_record_or_file_mode_cannot_pass(self):
        self.build(tamper_record=True)
        with self.assertRaisesRegex(AssertionError, 'RECORD content differs'):
            verify_wheel(self.wheel, self.inputs)
        self.build()
        self.inputs['src/queuetie/__init__.py']['mode'] = 0o755
        with self.assertRaisesRegex(AssertionError, 'source mode differs'):
            verify_wheel(self.wheel, self.inputs)


if __name__ == '__main__':
    unittest.main()

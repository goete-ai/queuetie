"""23.01: release-plan coverage/identity controls, never fabricated release results.

35.04: checker regressions use a matrix freshly derived from this checkout, so
each mutation reaches the invariant it targets even when the retained
docs/model-release-matrix.json is stale. Comparing the retained matrix with the
current candidate is the explicit release audit (the script's default run,
owned by 23.04), not a precondition for these regressions.
"""
from __future__ import annotations

from copy import deepcopy
import importlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import check_model_release_matrix as matrix
from first_execution import setUpModule  # first executions get the scan allowance (44.09)


class ModelReleaseMatrixTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Retained artifact: only its own structure/history is asserted here.
        cls.frozen = matrix.read_json(ROOT / matrix.MATRIX)
        # Controlled fresh baseline for checker behavior.
        cls.fresh = matrix.build_matrix(ROOT)

    def changed(self, transform):
        value = deepcopy(self.fresh)
        transform(value)
        return value

    def copy_root(self):
        temporary = tempfile.TemporaryDirectory(prefix='qt matrix source ü ')
        self.addCleanup(temporary.cleanup)
        source = Path(temporary.name) / 'source with spaces'
        # verification/ holds retained historical evidence that the matrix never
        # reads (see its 'historical' limitation); omitting it from each copy
        # keeps every audited input while avoiding ~0.4 GB of copying per test.
        shutil.copytree(ROOT, source, ignore=shutil.ignore_patterns(
            '.git', '.projector', '__pycache__', '.venv', '*.pyc', '*.egg-info', 'build', 'dist',
            'verification'))
        return source

    def assert_stale(self, sections, *named, **kwargs):
        """The audit must name exactly these stale sections and the drifted items."""
        root = kwargs.get('root', ROOT)
        with self.assertRaises(ValueError) as raised:
            # Value-only mutations against the unchanged checkout reuse the
            # class derivation; copied roots are always derived afresh.
            matrix.audit(kwargs.get('value', self.fresh), root, expected=self.fresh if root is ROOT else None)
        message = str(raised.exception)
        self.assertTrue(message.startswith('stale, missing or unsupported matrix ' + ', '.join(sections) + ' -- '), message)
        for item in named:
            self.assertIn(item, message)
        self.assertIn('refresh deliberately', message)
        return message

    def test_fresh_plan_matches_all_current_requirements_without_claiming_execution(self):
        result = matrix.audit(self.fresh)
        self.assertTrue(result['matrix_valid'])
        self.assertEqual(result['requirements'], 111)
        self.assertEqual(result['mapped_checks_executed'], 0)
        self.assertFalse(result['release_qualified'])
        self.assertFalse(result['live_service_verified'])
        self.assertNotIn('passed', result)
        self.assertEqual(self.fresh['execution_evidence'], [])
        self.assertEqual({row['execution'] for row in self.fresh['checks']}, {'planned'})

    def test_retained_matrix_audit_is_an_isolated_release_diagnostic(self):
        # The release audit compares the retained matrix with this checkout. It may
        # be stale between releases; then it must say what drifted, not cascade.
        try:
            result = matrix.audit(self.frozen)
        except ValueError as error:
            message = str(error)
            self.assertTrue(message.startswith('stale, missing or unsupported matrix '), message)
            self.assertIn('refresh deliberately', message)
            self.assertLess(len(message), 4000)
        else:
            self.assertTrue(result['matrix_valid'])
        # A deliberately stale baseline: one runtime file and one helper differ.
        stale = deepcopy(self.fresh)
        for section, path in (('source_identity', 'src/queuetie/cli.py'), ('execution_inputs', 'tests/path_fixtures.py')):
            row = next(r for r in stale[section]['files'] if r['path'] == path)
            row['sha256'] = '0' * 64
            stale[section]['sha256'] = matrix.pin_set(stale[section]['files'])
        message = self.assert_stale(['source_identity', 'execution_inputs'], 'source_identity: files changed: src/queuetie/cli.py',
                                    'execution_inputs: files changed: tests/path_fixtures.py', value=stale)
        self.assertNotIn('requirements', message.split(' -- ')[0])

    def test_drift_lists_added_removed_and_bounds_long_lists(self):
        stale = deepcopy(self.fresh)
        files = stale['execution_inputs']['files']
        removed = files.pop(0)
        files.append(dict(removed, path='tests/zz_unreviewed_helper.py'))
        message = self.assert_stale(['execution_inputs'], 'files added: ' + removed['path'],
                                    'files removed: tests/zz_unreviewed_helper.py', value=stale)
        for row in stale['source_identity']['files']:
            row['sha256'] = '1' * 64
        message = self.assert_stale(['source_identity', 'execution_inputs'], value=stale)
        self.assertRegex(message, r'files changed: [^|]*\(\+\d+ more\)')

    def test_all_53_implementation_owners_and_future_release_requirements_are_mapped(self):
        tasks = matrix.task_contracts(ROOT)
        self.assertEqual(len(tasks), 69)
        self.assertEqual(len([t for t in tasks if not t.startswith('G') and not t.startswith('23.')]), 53)
        rows = {row['id']: row for row in self.fresh['requirements']}
        for task in tasks:
            with self.subTest(task=task):
                row = rows['task.' + task]
                self.assertEqual(set(row['contract']['fields']),
                                 {'Scope', 'Acceptance criteria', 'Verification', 'Boundaries'})
                self.assertTrue(row['checks'])
                self.assertNotIn('complete', row['contract'])
        self.assertEqual(set(rows), {f'task.{t}' for t in tasks} | {
            f'plan.{section}.{i:02d}' for section, owners in matrix.PLAN_OWNERS.items()
            for i in range(1, len(owners) + 1)})

    def test_checks_have_real_nonempty_owners_and_none_are_orphaned(self):
        checks = {row['id']: row for row in self.fresh['checks']}
        referenced = {name for row in self.fresh['requirements'] for name in row['checks']}
        self.assertEqual(referenced, set(checks))
        for check in checks.values():
            self.assertEqual(check['cwd'], '.')
            self.assertEqual(check['execution'], 'planned')
            self.assertTrue(check['argv'])
            if check['kind'] == 'regression':
                self.assertTrue(check['test_methods'])
                self.assertEqual(check['argv'][-1], check['id'] + '.py')

    def test_every_discovery_trust_and_cli_status_owner_is_explicit(self):
        rows = {row['id']: row for row in self.fresh['requirements']}
        for task in ('15.01', '15.02', '15.03', '15.04', '15.05', '15.06', '15.07', '15.08',
                     '14.02', '14.05', '16.01', '16.04', '16.05', '16.06', '16.07'):
            self.assertTrue(rows['task.' + task]['checks'])
        self.assertIn('test_provider_entry_points_integration', rows['task.15.03']['checks'])
        self.assertIn('test_provider_trust_integration', rows['task.15.05']['checks'])
        self.assertIn('test_model_cli_contract_integration', rows['task.16.06']['checks'])

    def test_missing_duplicate_and_reassigned_requirement_rows_are_rejected(self):
        for transform in (
            lambda d: d['requirements'].pop(),
            lambda d: d['requirements'].append(deepcopy(d['requirements'][0])),
            lambda d: d['requirements'][0].update(checks=['test_docs']),
            lambda d: d['requirements'][0].update(text='TODO: implement coverage'),
        ):
            with self.subTest(transform=transform):
                self.assert_stale(['requirements'], value=self.changed(transform))

    def test_missing_changed_or_shell_replaced_commands_are_rejected(self):
        for transform in (
            lambda d: d['checks'].pop(),
            lambda d: d['checks'][0].update(argv=['sh', '-c', 'true']),
            lambda d: d['checks'][0].update(cwd='/tmp'),
            lambda d: d['checks'][0].update(execution='passed'),
            lambda d: d['checks'][0].update(inputs=[]),
        ):
            with self.subTest(transform=transform):
                self.assert_stale(['checks'], value=self.changed(transform))

    def test_placeholder_live_and_unavailable_platform_pass_claims_are_rejected(self):
        for evidence in (
            {'check': 'full-suite', 'outcome': 'passed', 'method': 'planned'},
            {'provider': 'codex', 'outcome': 'passed', 'scope': 'live-service'},
            {'check': 'platform-macos-intel-minimum', 'outcome': 'passed', 'actual_system': 'Linux'},
            {'check': 'platform-linux-minimum', 'outcome': 'passed', 'actual_python': '3.13'},
        ):
            with self.subTest(evidence=evidence):
                with self.assertRaisesRegex(ValueError, 'plan, not passing execution evidence'):
                    matrix.audit(self.changed(lambda d: d['execution_evidence'].append(evidence)), expected=self.fresh)
        with self.assertRaisesRegex(ValueError, 'unexpected or missing matrix fields'):
            matrix.audit(self.changed(lambda d: d.update(passed=True)), expected=self.fresh)

    def test_json_types_and_unknown_fields_cannot_alias_valid_schema(self):
        for value in (True, '1', 1.0, None, 2):
            with self.subTest(value=value):
                self.assert_stale(['schema_version'], value=self.changed(lambda d: d.update(schema_version=value)))
        with self.assertRaisesRegex(ValueError, 'unexpected or missing matrix fields'):
            matrix.audit(self.changed(lambda d: d.update(release_qualified=True)), expected=self.fresh)

    def test_audit_never_imports_providers_or_executes_mapped_commands(self):
        before = {name for name in sys.modules if name.startswith('queuetie.provider_plugins')}
        original = importlib.import_module

        def guarded(name, *args, **kwargs):
            if name.startswith('queuetie.provider_plugins'):
                raise AssertionError('matrix imported provider code')
            return original(name, *args, **kwargs)

        with patch('subprocess.Popen', side_effect=AssertionError('matrix launched a command')), \
             patch('importlib.import_module', side_effect=guarded):
            self.assertTrue(matrix.audit(self.fresh)['matrix_valid'])
        self.assertEqual(before, {name for name in sys.modules if name.startswith('queuetie.provider_plugins')})

    def test_new_plan_paragraph_requires_explicit_review_mapping(self):
        root = self.copy_root()
        path = root / 'docs/MODEL-OVERRIDES-PLAN.md'
        text = path.read_text().replace('## 2. Meaning, delegation', 'A new unmapped requirement.\n\n## 2. Meaning, delegation')
        path.write_text(text)
        with self.assertRaisesRegex(ValueError, 'unmapped paragraph'):
            matrix.audit(self.fresh, root)

    def test_acceptance_text_change_cannot_silently_reuse_old_matrix(self):
        root = self.copy_root()
        path = root / 'TASKS.md'
        text = path.read_text().replace('Reject partial pairs, unknown nested fields',
                                       'Reject partial pairs, NEW REQUIREMENT, unknown nested fields', 1)
        path.write_text(text)
        self.assert_stale(['requirements'], 'requirements changed: task.13.02', root=root)

    def test_daemon_completion_checkbox_does_not_change_frozen_requirements(self):
        root = self.copy_root()
        path = root / 'TASKS.md'
        # The unmodified copy validates against the fresh baseline; a completion
        # checkbox alone does not change frozen requirements.
        self.assertTrue(matrix.audit(self.fresh, root)['matrix_valid'])
        path.write_text(path.read_text().replace('- [ ] **23.01 —', '- [x] **23.01 —', 1))
        self.assertTrue(matrix.audit(self.fresh, root)['matrix_valid'])

    def test_preceding_gate_or_member_reopening_is_rejected(self):
        root = self.copy_root()
        path = root / 'TASKS.md'
        original = path.read_text()
        for task in ('G22.1', 'G13.1', '15.03', '22.04'):
            with self.subTest(task=task):
                path.write_text(original.replace(f'- [x] **{task} —', f'- [ ] **{task} —', 1))
                with self.assertRaisesRegex(ValueError, 'not complete'):
                    matrix.audit(self.fresh, root)
        path.write_text(original)

    def test_completion_state_must_bind_the_real_journal_record(self):
        root = self.copy_root()
        path = root / 'task-state.json'
        state = matrix.read_json(path)
        state['completions']['G22.1'][-1]['digest'] = '0' * 64
        path.write_text(json.dumps(state))
        with self.assertRaisesRegex(ValueError, 'state/journal mismatch'):
            matrix.audit(self.fresh, root)

    def test_historical_receipts_preserve_scope_and_no_claim_of_current_execution(self):
        self.assertEqual([r['gate'] for r in self.frozen['prerequisites']], list(matrix.GATES))
        for gate in self.frozen['prerequisites']:
            self.assertEqual(gate['evidence_kind'], 'historical-agent-completion-not-current-execution')
            self.assertTrue(gate['receipts'])
            for receipt in gate['receipts']:
                self.assertEqual(len(receipt['payload_sha256']), 64)
                self.assertEqual(len(receipt['cycle']), 32)
        self.assertIn('not independently rerun', self.frozen['limitations']['historical'])

    def test_provider_code_and_resources_are_pinned_even_without_version_bump(self):
        root = self.copy_root()
        for relative, provider in (('src/queuetie/provider_plugins/codex.py', 'codex'),
                                   ('src/queuetie/provider_plugins/grok_data/capabilities.json', 'grok'),
                                   ('src/queuetie/provider_plugins/kimi.provider.json', 'kimi')):
            path = root / relative
            old = path.read_bytes()
            path.write_bytes(old + b'\n')
            with self.subTest(path=relative):
                message = self.assert_stale(['source_identity', 'provider_knowledge'], 'files changed: ' + relative, root=root)
                self.assertIn('providers changed: ' + provider, message)
            path.write_bytes(old)

    def test_config_fixture_drift_is_rejected_with_unchanged_runtime(self):
        root = self.copy_root()
        path = root / 'tests/fixtures/provider_deepseek/cases.json'
        cases = matrix.read_json(path)
        cases['cases'][0]['config'] = {'synthetic_unreviewed_setting': True}
        path.write_text(json.dumps(cases))
        self.assert_stale(['execution_inputs', 'provider_knowledge'],
                          'files changed: tests/fixtures/provider_deepseek/cases.json', 'providers changed: deepseek', root=root)

    def test_all_five_provider_knowledge_schema_artifact_and_configurations_are_pinned(self):
        rows = self.frozen['provider_knowledge']['providers']
        self.assertEqual([r['provider'] for r in rows], list(matrix.PROVIDERS))
        for row in rows:
            with self.subTest(provider=row['provider']):
                self.assertTrue(row['source_observations'])
                self.assertEqual(row['identity']['provider_id'], row['provider'])
                self.assertEqual(row['identity']['description_schema'], f"queuetie.{row['provider']}.model.v1")
                self.assertEqual(matrix.pin_set(row['artifact_files']), row['portable_artifact_sha256'])
                self.assertEqual(matrix.pin_set(row['fixture_files']), row['fixture_sha256'])
                self.assertGreater(len(row['configuration_cases']), 1)
                self.assertTrue(any(c['value'] == {} for c in row['configuration_cases']))
                for config in row['configuration_cases']:
                    self.assertEqual(config['input_sha256'], matrix.digest(matrix.canonical(config['value']).encode('ascii')))
        self.assertEqual({r['id'] for r in self.frozen['provider_knowledge']['examples']}, {'demo_tokens', 'demo_json'})

    def test_empty_test_module_cannot_be_an_executable_owner(self):
        root = self.copy_root()
        (root / 'tests/test_model_override_contract.py').write_text('class Empty:\n    pass\n')
        with self.assertRaisesRegex(ValueError, 'empty or duplicate test owner'):
            matrix.audit(self.fresh, root)

    def test_placeholder_test_method_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / 'test_placeholder.py'
            for body in ('pass', '"only a docstring"\n        pass'):
                path.write_text('class Empty:\n    def test_nothing(self):\n        ' + body + '\n')
                with self.assertRaisesRegex(ValueError, 'placeholder test owner'):
                    matrix.test_methods(path)

    def test_changed_check_source_cannot_reuse_its_old_identity(self):
        root = self.copy_root()
        path = root / 'tests/test_model_checks.py'
        path.write_bytes(path.read_bytes() + b'\n# changed test source\n')
        self.assert_stale(['execution_inputs', 'checks'], 'files changed: tests/test_model_checks.py',
                          'checks changed: test_model_checks', root=root)

    def test_indirect_scenario_helper_drift_cannot_reuse_old_check_identity(self):
        root = self.copy_root()
        path = root / 'tests/provider_entry_points_scenario.py'
        path.write_bytes(path.read_bytes() + b'\n# changed indirect scenario\n')
        self.assert_stale(['execution_inputs'], 'files changed: tests/provider_entry_points_scenario.py', root=root)

    def test_corrupt_historical_payload_is_not_accepted_from_checkbox_alone(self):
        root = self.copy_root()
        path = root / 'DONE.md'
        text = path.read_text()
        marker = '<!-- task-completion: G22.1 cycle='
        start = text.index('\n', text.index(marker)) + 1
        path.write_text(text[:start] + 'ALTERED EVIDENCE\n' + text[start:])
        with self.assertRaisesRegex(ValueError, 'invalid prerequisite journal'):
            matrix.audit(self.fresh, root)

    def assert_members_contained(self, archive, extracted):
        # Compare canonical spellings: a resolved member under an unresolved
        # root (macOS /var/... versus /private/var/...) is still contained.
        root = extracted.resolve()
        for member in archive.getmembers():
            target = (extracted / member.name).resolve()
            self.assertTrue(target.is_relative_to(root), member.name)
            self.assertFalse(member.issym() or member.islnk(), member.name)

    def test_extraction_containment_uses_canonical_roots(self):
        # Independent of the frozen matrix: a synthetic archive extracted under
        # the default temporary root and under a symlink alias of it.
        with tempfile.TemporaryDirectory(prefix='qt matrix extraction ü ') as temporary:
            base = Path(temporary)
            (base / 'alias').symlink_to(base, target_is_directory=True)
            payload = base / 'payload.txt'; payload.write_text('delivered\n', encoding='utf-8')
            def archive_with(*members):
                path = base / 'archive.tar'
                with tarfile.open(path, 'w') as archive:
                    for name, kind in members:
                        info = tarfile.TarInfo(name)
                        if kind == 'file':
                            info.size = payload.stat().st_size
                            with payload.open('rb') as stream:
                                archive.addfile(info, stream)
                        else:
                            info.type, info.linkname = tarfile.SYMTYPE, '../../outside'
                            archive.addfile(info)
                return tarfile.open(path)
            for root in (base / 'extracted', base / 'alias' / 'extracted', base.resolve() / 'extracted'):
                with self.subTest(root=root), archive_with(('queuetie-1/a.txt', 'file')) as archive:
                    self.assert_members_contained(archive, root)
            for members in ((('../escape.txt', 'file'),), (('queuetie-1/link', 'symlink'),)):
                with self.subTest(members=members), archive_with(*members) as archive:
                    with self.assertRaises(AssertionError):
                        self.assert_members_contained(archive, base / 'extracted')

    def test_sdist_includes_matrix_and_fresh_extraction_runs_the_same_audit(self):
        from release_support import copy_sources
        with tempfile.TemporaryDirectory(prefix='qt matrix sdist ü ') as temporary:
            base = Path(temporary)
            source = base / 'clean source'
            copy_sources(ROOT, source)
            output = base / 'sdist'; output.mkdir()
            env = dict(os.environ, PIP_NO_INDEX='1', PYTHONDONTWRITEBYTECODE='1')
            env.pop('PYTHONPATH', None)
            command = [sys.executable, '-B', '-c',
                       'from setuptools.build_meta import build_sdist; import sys; print(build_sdist(sys.argv[1]))',
                       str(output)]
            built = subprocess.run(command, cwd=source, env=env, capture_output=True, text=True, timeout=180)
            self.assertEqual(built.returncode, 0, built.stdout + built.stderr)
            archives = list(output.glob('*.tar.gz'))
            self.assertEqual(len(archives), 1)
            extracted = base / 'extracted'; extracted.mkdir()
            with tarfile.open(archives[0], 'r:gz') as archive:
                self.assert_members_contained(archive, extracted)
                archive.extractall(extracted, filter='data')
            roots = list(extracted.iterdir())
            self.assertEqual(len(roots), 1)
            delivered = roots[0]
            self.assertEqual((delivered / matrix.MATRIX).read_bytes(), (ROOT / matrix.MATRIX).read_bytes())
            script = delivered / 'scripts/check_model_release_matrix.py'
            # The delivered checker audits the delivered tree against a fresh plan
            # of this checkout; equal identities show the pinned inputs shipped.
            candidate = base / 'candidate.json'
            candidate.write_text(json.dumps(self.fresh))
            audited = subprocess.run([sys.executable, '-B', str(script), '--matrix', str(candidate)], cwd=base, env=env,
                                     capture_output=True, text=True, timeout=90)
            self.assertEqual(audited.returncode, 0, audited.stdout + audited.stderr)
            report = json.loads(audited.stdout)
            self.assertTrue(report['matrix_valid'])
            self.assertEqual(report['mapped_checks_executed'], 0)
            self.assertEqual(report['source_identity'], self.fresh['source_identity']['sha256'])
            # Its retained matrix runs the same explicit release audit there:
            # valid, or an isolated stale diagnostic, never an execution claim.
            retained = subprocess.run([sys.executable, '-B', str(script)], cwd=base, env=env,
                                      capture_output=True, text=True, timeout=90)
            if retained.returncode:
                self.assertEqual(retained.returncode, 2, retained.stderr)
                error = json.loads(retained.stderr)
                self.assertEqual(error['mapped_checks_executed'], 0)
                self.assertIn('refresh deliberately', error['error'])

    def test_paths_modes_order_and_digest_scope_are_explicit(self):
        files = self.frozen['source_identity']['files']
        self.assertEqual([p['path'] for p in files], sorted({p['path'] for p in files}, key=lambda p: p.encode('utf-8')))
        self.assertEqual(matrix.pin_set(files), self.frozen['source_identity']['sha256'])
        for entry in files:
            self.assertIn(entry['mode'], ('100644', '100755'))
            self.assertNotIn('.git', Path(entry['path']).parts)
            self.assertNotIn('.projector', Path(entry['path']).parts)
        self.assertNotIn('TASKS.md', {p['path'] for p in files})
        for path in ('../outside', '/tmp/outside', 'src/../outside', '.git/config'):
            with self.assertRaises(ValueError):
                matrix.source_path(ROOT, path)

    def test_independent_platform_requirements_and_downstream_work_remain_planned(self):
        rows = {r['id']: r for r in self.fresh['checks']}
        platforms = matrix.read_json(ROOT / 'ci/platforms.json')['include']
        for platform in platforms:
            row = rows['platform-' + platform['id']]
            self.assertEqual(row['kind'], 'platform')
            self.assertEqual(row['execution'], 'planned')
            self.assertIn(platform['python'], row['argv'])
            self.assertIn(platform['system'], row['argv'])
        self.assertIn('07.01/G07.1', self.frozen['limitations']['platforms'])
        self.assertIn('23.02', self.frozen['limitations']['future-release'])
        self.assertNotIn('G07.1', matrix.GATES)


class ModelReleaseMatrixCommandTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='qt matrix command ü ')
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name)

    def invoke(self, *args):
        return subprocess.run([sys.executable, '-B', str(ROOT / 'scripts/check_model_release_matrix.py'), *map(str, args)],
                              cwd=self.base, env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'),
                              capture_output=True, text=True, timeout=90)

    def candidate(self):
        path = self.base / 'candidate.json'
        result = self.invoke('--refresh-candidate', path)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return path, json.loads(result.stdout)

    def test_unrelated_cwd_and_explicit_root_produce_only_a_matrix_audit(self):
        output = self.base / 'audit.json'
        candidate, _ = self.candidate()
        result = self.invoke('--root', ROOT, '--matrix', candidate, '--json-report', output)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(result.stderr, '')
        report = json.loads(result.stdout)
        self.assertEqual(report, matrix.read_json(output))
        self.assertTrue(report['matrix_valid'])
        self.assertEqual(report['mapped_checks_executed'], 0)
        self.assertFalse(report['release_qualified'])

    def test_refresh_candidate_is_plan_only_and_never_replaces_existing_files(self):
        retained = (ROOT / matrix.MATRIX).read_bytes()
        path, summary = self.candidate()
        self.assertEqual(summary['kind'], 'matrix-candidate-not-execution')
        self.assertEqual((summary['mapped_checks_executed'], summary['release_qualified']), (0, False))
        value = matrix.read_json(path)
        self.assertEqual(value['execution_evidence'], [])
        self.assertEqual({row['execution'] for row in value['checks']}, {'planned'})
        self.assertEqual(path.read_text(), json.dumps(value, indent=2, ensure_ascii=True) + '\n')
        before = path.read_bytes()
        for args in (('--refresh-candidate', path), ('--refresh-candidate', ROOT / matrix.MATRIX),
                     ('--refresh-candidate', self.base / 'other.json', '--matrix', path)):
            with self.subTest(args=args):
                result = self.invoke(*args)
                self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                self.assertEqual(result.stdout, '')
        self.assertEqual(path.read_bytes(), before)
        self.assertEqual((ROOT / matrix.MATRIX).read_bytes(), retained)
        self.assertFalse((self.base / 'other.json').exists())

    def test_stale_matrix_command_names_the_drift_without_executing(self):
        candidate, _ = self.candidate()
        value = matrix.read_json(candidate)
        row = next(r for r in value['execution_inputs']['files'] if r['path'] == 'tests/test_docs.py')
        row['sha256'] = '0' * 64
        value['execution_inputs']['sha256'] = matrix.pin_set(value['execution_inputs']['files'])
        stale = self.base / 'stale.json'; stale.write_text(json.dumps(value))
        result = self.invoke('--matrix', stale)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, '')
        error = json.loads(result.stderr)
        self.assertEqual((error['matrix_valid'], error['mapped_checks_executed']), (False, 0))
        self.assertTrue(error['error'].startswith('stale, missing or unsupported matrix execution_inputs -- '))
        self.assertIn('files changed: tests/test_docs.py', error['error'])

    def test_existing_report_is_never_overwritten(self):
        output = self.base / 'old.json'
        output.write_bytes(b'old execution evidence\n')
        result = self.invoke('--json-report', output)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(output.read_bytes(), b'old execution evidence\n')
        self.assertEqual(result.stdout, '')
        self.assertFalse(json.loads(result.stderr)['matrix_valid'])

    def test_source_alias_cannot_receive_report(self):
        alias = self.base / 'source-alias'
        alias.symlink_to(ROOT, target_is_directory=True)
        output = alias / 'matrix-must-not-exist.json'
        self.assertFalse(output.exists())
        result = self.invoke('--json-report', output)
        self.assertEqual(result.returncode, 2)
        self.assertFalse(output.exists())
        self.assertIn('outside the source tree', result.stderr)

    def test_malformed_duplicate_nonfinite_and_passing_claim_matrices_are_refused(self):
        path = self.base / 'matrix.json'
        for raw in ('{', '{"schema_version":1,"schema_version":1}', '{"value":NaN}',
                    '{"kind":"release-acceptance-plan","execution_evidence":[{"passed":true}]}'):
            with self.subTest(raw=raw):
                path.write_text(raw)
                result = self.invoke('--matrix', path)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, '')
                self.assertFalse(json.loads(result.stderr)['matrix_valid'])

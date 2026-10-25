"""Optional build-backend test: source distribution, wheel, and isolated installation."""
from __future__ import annotations
import importlib.util
import json
from queuetie import __version__
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest
import zipfile
from path_fixtures import located, within

SOURCE = Path(__file__).resolve().parents[1]
from first_execution import setUpModule  # first executions get the scan allowance (44.09)


@unittest.skipUnless(importlib.util.find_spec('setuptools'), 'distribution verification needs setuptools (requirements-dev.txt)')
class DistributionTests(unittest.TestCase):
    def test_sdist_wheel_and_offline_installed_cli_without_source_pythonpath(self):
        with tempfile.TemporaryDirectory(prefix='queuetie distribution ') as directory:
            root = Path(directory)
            source = root / 'source'
            shutil.copytree(SOURCE, source, ignore=shutil.ignore_patterns(
                '.venv', '__pycache__', '*.egg-info', 'build', 'dist', '*.lock', '.pytest_cache'))
            output = root / 'distributions'
            output.mkdir()
            env = dict(os.environ, PIP_NO_INDEX='1', PYTHONNOUSERSITE='1')
            env.pop('PYTHONPATH', None)
            def run(argv, cwd=source, expected=0):
                result = subprocess.run(argv, cwd=cwd, env=env, text=True, capture_output=True, timeout=120)
                self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
                return result
            run([sys.executable, '-c',
                 'from setuptools.build_meta import build_sdist; '
                 'import sys; build_sdist(sys.argv[1])', str(output)])
            sdist, = output.glob('*.tar.gz')
            with tarfile.open(sdist) as archive:
                names = archive.getnames()
                for relative in ('pyproject.toml', 'requirements.txt', 'queuetie', 'scripts/bootstrap.py',
                                 'tests/test_workflow.py', 'tests/test_product.py', 'tests/test_wrapper.py',
                                 'tests/fixtures/plymux/TASKS.md', 'tests/test_commands.py',
                                 'tests/test_removal.py', 'src/queuetie/removal.py', 'src/queuetie/cli.py',
                                 'src/queuetie/sequences.py', 'tests/test_sequences.py', 'tests/test_backlog.py',
                                 'src/queuetie/lifecycle.py', 'tests/test_lifecycle_recovery.py', 'tests/test_task_history.py',
                                 'src/queuetie/inventory.py', 'src/queuetie/dependencies.py', 'tests/test_inventory.py',
                                 'tests/test_discovery.py', 'tests/test_dependencies.py', 'tests/discovery_scenario.py',
                                 'src/queuetie/allocation.py', 'src/queuetie/text_input.py', 'src/queuetie/authoring.py',
                                 'tests/test_allocation.py', 'tests/test_capture.py', 'tests/test_text_input.py',
                                 'tests/test_authoring.py', 'tests/capture_scenario.py', 'tests/fake_editor.py',
                                 'tests/test_capture_integration.py', 'docs/CAPTURE.md',
                                 'src/queuetie/deferrals.py', 'tests/test_deferrals.py',
                                 'src/queuetie/notes.py', 'tests/test_notes.py', 'tests/notes_scenario.py',
                                 'tests/test_notes_integration.py', 'docs/NOTES.md',
                                 'src/queuetie/contract.py', 'src/queuetie/preview.py',
                                 'src/queuetie/shell_completion.py', 'src/queuetie/shell/queuetie.bash',
                                 'tests/test_contract.py', 'tests/test_previews.py', 'tests/test_defaults.py',
                                 'tests/test_shell_completion.py', 'tests/test_polish_integration.py',
                                 'tests/polish_scenario.py', 'tests/contract_scenario.py',
                                 'tests/waiting_scenario.py', 'tests/test_waiting_integration.py', 'docs/WAITING.md',
                                 'TASKS.md', 'TODO.md', 'DONE.md', 'task-state.json', 'task-policy.json',
                                 'queuetie.toml', 'scripts/seed_backlog.py', 'scripts/backlog-seed.json'):
                    self.assertTrue(any(n.endswith('/' + relative) for n in names), relative)
                self.assertFalse(any('/.venv/' in n or '/__pycache__/' in n for n in names))
                self.assertEqual(archive.getmember(f'queuetie-{__version__}/queuetie').mode & 0o111, 0o111)
            # Verify every maintained input, not a hand-maintained short subset.
            # Build the actual installed wheel from the delivered sdist, not the
            # original checkout; missing fixtures/scripts must be caught here.
            sys.path.insert(0, str(SOURCE / 'scripts'))
            from release_support import manifest, digest
            expected_inputs = manifest(source)
            unpacked = root / 'unpacked sdist'
            unpacked.mkdir()
            with tarfile.open(sdist) as archive:
                for relative, entry in expected_inputs.items():
                    member = archive.getmember(f'queuetie-{__version__}/' + relative)
                    self.assertEqual(digest(archive.extractfile(member).read()), entry['sha256'], relative)
                    self.assertEqual(member.mode & 0o777, entry['mode'], relative)
                for member in archive.getmembers():
                    relative = Path(member.name)
                    self.assertFalse(relative.is_absolute())
                    self.assertNotIn('..', relative.parts)
                    self.assertEqual(relative.parts[0], f'queuetie-{__version__}')
                    self.assertTrue(member.isdir() or member.isfile())
                    target = unpacked / relative
                    if member.isdir():
                        target.mkdir(parents=True, exist_ok=True)
                    else:
                        target.parent.mkdir(parents=True, exist_ok=True)
                        target.write_bytes(archive.extractfile(member).read())
                        target.chmod(member.mode & 0o777)
            delivered_source = unpacked / f'queuetie-{__version__}'
            run([sys.executable, '-c', 'from setuptools.build_meta import build_wheel; '
                 'import sys; build_wheel(sys.argv[1])', str(output)], cwd=delivered_source)
            wheel, = output.glob('*.whl')
            with zipfile.ZipFile(wheel) as archive:
                self.assertIn('queuetie/cli.py', archive.namelist())
                self.assertIn('queuetie/dispositions.py', archive.namelist())
                self.assertIn('queuetie/shell/queuetie.bash', archive.namelist())
                self.assertTrue(any(n.endswith('entry_points.txt') for n in archive.namelist()))
                self.assertFalse(any('fixtures/' in n for n in archive.namelist()))
            environment = root / 'installed env'
            run([sys.executable, '-m', 'venv', str(environment)])
            python = environment / 'bin/python'
            run([str(python), '-m', 'pip', 'install', '--disable-pip-version-check',
                 '--no-index', '--no-deps', str(wheel)])
            project = root / 'installed project'
            project.mkdir()
            command = str(environment / 'bin/queuetie')
            run([command, 'init'], cwd=project)
            run([command, 'add', '01.01', '--title', 'Installed package task'], cwd=project)
            run([command, 'edit', '01.01', '--priority', '3'], cwd=project)
            status = json.loads(run([command, 'status', '01.01', '--json'], cwd=project).stdout)['data']
            self.assertEqual(status['priority'], 3)
            run([command, 'done', '01.01', '-m', 'Installed invocation passed.'], cwd=project)
            run([command, 'add', '--sequence', 'delivery', '--title', 'Installed sequence',
                 '--items', '01.01'], cwd=project)
            inspected = json.loads(run([command, 'status', '--sequence', 'delivery', '--json'], cwd=project).stdout)['data']
            self.assertEqual(inspected['items'], ['01.01'])
            run([command, 'remove', '--sequence', 'delivery'], cwd=project)
            run([command, 'check', '--generated'], cwd=project)
            journal = (project / 'DONE.md').read_bytes()
            run([command, 'add', '01.02', '--title', 'Remove this pending item'], cwd=project)
            preview = json.loads(run([command, 'remove', '01.02', '--dry-run', '--json'], cwd=project).stdout)['data']
            self.assertEqual(preview['removed'], ['01.02'])
            run([command, 'remove', '01.02'], cwd=project)
            run([command, 'remove', '01.01', '--allow-done'], cwd=project)
            retired = json.loads(run([command, 'status', '01.01', '--json'], cwd=project).stdout)['data']
            self.assertEqual(retired['status'], 'removed')
            self.assertEqual((project / 'DONE.md').read_bytes(), journal)
            run([command, 'sync'], cwd=project)
            run([command, 'check', '--generated'], cwd=project)
            self.assertEqual(run([command, 'plan', '--id'], cwd=project).stdout.strip(), 'no_task')
            unknown = subprocess.run([command, 'complete', '--help'], cwd=project, env=env,
                                    text=True, capture_output=True, timeout=30)
            self.assertEqual(unknown.returncode, 2)
            self.assertIn("invalid choice: 'complete'", unknown.stderr)
            self.assertNotIn('retired', unknown.stderr)
            self.assertEqual(run([str(python), '-m', 'queuetie', '--version'], cwd=project).stdout.strip(), f'queuetie {__version__}')
            location = run([str(python), '-c', 'import queuetie; print(queuetie.__file__)'], cwd=project).stdout
            self.assertIn(str(environment), location)
            self.assertNotIn(str(SOURCE), location)

            # 17.02: declare and ship the exact data used by the actual bundled
            # worker. Comprehensive multi-mode Codex workflows remain 17.03.
            with zipfile.ZipFile(wheel) as archive:
                for name in ('codex.py', 'codex.provider.json', 'codex_data/capabilities.json',
                             'codex_data/description-schema.json', 'codex_data/sources.json'):
                    installed_name = 'queuetie/provider_plugins/' + name
                    self.assertIn(installed_name, archive.namelist())
                    self.assertEqual(archive.read(installed_name),
                                     (delivered_source/'src'/installed_name).read_bytes())
            codex = json.loads(run([command, 'model', 'describe', '--provider', 'codex',
                '--spec', '{"model":"gpt-5.2-codex","model_reasoning_effort":"high"}',
                '--strict', '--json'], cwd=project).stdout)['data']
            self.assertEqual(codex['model_resolution']['status'], 'valid')
            self.assertEqual(codex['model_resolution']['description']['requested'],
                             {'model':'gpt-5.2-codex','model_reasoning_effort':'high'})
            self.assertEqual(codex['model_resolution']['diagnostics'], [])
            codex_origin = run([str(python), '-c',
                'import queuetie.provider_plugins.codex as p; print(p.__file__)'], cwd=project).stdout
            self.assertIn(str(environment), codex_origin)
            self.assertNotIn(str(SOURCE), codex_origin)

            # 16.04: complete catalogue checks and independent unit policy from
            # the sdist-built wheel, with no source imports or project writes.
            from model_checks_scenario import run_scenario as model_checks_scenario
            checked_models = model_checks_scenario([command], root / 'model catalogue checks', env=env)
            self.assertTrue(checked_models['passed'])
            self.assertEqual(checked_models['commands'], 36)
            self.assertTrue(checked_models['all_checks_readonly'])
            self.assertTrue(checked_models['complete_scope_reports'])
            with zipfile.ZipFile(wheel) as archive:
                self.assertIn('queuetie/model_checks.py', archive.namelist())

            # 16.03: the same standalone no-tracker workflow from the sdist-built
            # wheel, outside all source PYTHONPATHs and project directories.
            from model_describe_scenario import run_scenario as model_describe_scenario
            standalone = model_describe_scenario([command], root / 'standalone model description', env=env)
            self.assertTrue(standalone['passed'])
            self.assertEqual(standalone['commands'], 25)
            self.assertTrue(standalone['no_tracker_created'])
            self.assertTrue(standalone['all_inspections_readonly'])
            self.assertTrue(standalone['explicit_project_only'])
            with zipfile.ZipFile(wheel) as archive:
                self.assertIn('queuetie/model_describe.py', archive.namelist())

            # 16.02: explicit task inspections use the installed resolver, without
            # changing recommendation/selection semantics or stored metadata.
            from model_resolved_inspection_scenario import run_scenario as resolved_inspection_scenario
            inspected_models = resolved_inspection_scenario([command], root / 'resolved model inspection', env=env)
            self.assertTrue(inspected_models['passed'])
            self.assertEqual(inspected_models['commands'], 22)
            self.assertTrue(inspected_models['no_persisted_resolution'])
            with zipfile.ZipFile(wheel) as archive:
                self.assertIn('queuetie/model_inspection.py', archive.namelist())

            # 16.01: the same public authoring policies from the installed wheel.
            from model_validation_scenario import run_scenario as model_validation_scenario
            authoring = model_validation_scenario([command], root / 'model policy acceptance', env=env)
            self.assertTrue(authoring['passed'])
            self.assertEqual(authoring['commands'], 20)
            self.assertTrue(authoring['no_partial_publication'])
            self.assertTrue(authoring['no_persisted_validation'])
            with zipfile.ZipFile(wheel) as archive:
                self.assertIn('queuetie/model_validation.py', archive.namelist())

            # 14.01: public types and explicit file/entry-point object checks from
            # the actual installed wheel, outside all source PYTHONPATHs.
            from provider_sdk_scenario import run_scenario as provider_sdk_scenario
            sdk = provider_sdk_scenario(python, root / 'provider SDK acceptance', env=env)
            self.assertTrue(sdk['passed'])
            self.assertTrue(sdk['expected_and_unexpected_errors'])
            self.assertTrue(within(sdk['api_origin'], environment), sdk['api_origin'])
            self.assertIn(str(environment), sdk['contract_origin'])
            self.assertFalse(within(sdk['api_origin'], SOURCE), sdk['api_origin'])
            with zipfile.ZipFile(wheel) as archive:
                for name in ('provider_api.py', 'provider_contract.py', 'py.typed'):
                    self.assertIn('queuetie/' + name, archive.namelist())

            # 14.02: strict typed outcomes and reply codec from that same wheel.
            from provider_results_scenario import run_scenario as provider_results_scenario
            outcome = provider_results_scenario(python, root / 'provider results acceptance', env=env)
            self.assertTrue(outcome['passed'])
            self.assertEqual(len(outcome['statuses']), 6)
            for origin in outcome['origins'].values():
                self.assertIn(str(environment), origin)
                self.assertNotIn(str(SOURCE), origin)
            with zipfile.ZipFile(wheel) as archive:
                for name in ('provider_json.py', 'provider_results.py', 'provider_transport.py'):
                    self.assertIn('queuetie/' + name, archive.namelist())

            # 14.03: selected file/entry-point execution in actual isolated workers.
            from provider_worker_scenario import run_scenario as provider_worker_scenario
            worker = provider_worker_scenario(python, root / 'provider worker acceptance', env=env)
            self.assertTrue(worker['passed'])
            self.assertTrue(worker['separate_binary_streams'])
            self.assertTrue(worker['selected_file_and_entry_point'])
            for origin in worker['origins'].values():
                self.assertIn(str(environment), origin)
                self.assertNotIn(str(SOURCE), origin)
            with zipfile.ZipFile(wheel) as archive:
                for name in ('provider_worker.py', 'provider_worker_process.py', 'provider_worker_protocol.py'):
                    self.assertIn('queuetie/' + name, archive.namelist())

            # 14.04: policy/cancellation and real descendants in that same wheel.
            from provider_worker_limits_scenario import run_scenario as provider_limits_scenario
            limits = provider_limits_scenario(python, root / 'provider limits acceptance', env=env)
            self.assertTrue(limits['passed'])
            self.assertEqual(len(limits['rows']), 6)
            self.assertTrue(all(row['leader_reaped'] for row in limits['rows']))
            self.assertTrue(limits['separate_clean_host_json'])
            self.assertIn(str(environment), limits['origin'])
            self.assertNotIn(str(SOURCE), limits['origin'])
            with zipfile.ZipFile(wheel) as archive:
                self.assertIn('queuetie/provider_limits.py', archive.namelist())

            # 14.05: the same lazy resolver through all three source origins,
            # an actually installed plugin wheel and captured dependencies.
            from provider_resolution_scenario import run_scenario as resolution_scenario
            resolved = resolution_scenario(python, root / 'provider resolution acceptance', env=env)
            self.assertTrue(resolved['passed'])
            self.assertTrue(resolved['all_origins'])
            self.assertTrue(resolved['ordinary_cli_provider_free'])
            self.assertTrue(resolved['no_fallback'])
            self.assertEqual(len(resolved['cases']), 12)
            self.assertIn(str(environment), resolved['origin'])
            self.assertNotIn(str(SOURCE), resolved['origin'])
            with zipfile.ZipFile(wheel) as archive:
                self.assertIn('queuetie/provider_resolution.py', archive.namelist())

            # 14.06: real installed/file/bundled invocation reuse and invalidation.
            from provider_invocation_scenario import run_scenario as invocation_scenario
            invoked = invocation_scenario(python, root / 'provider invocation acceptance', env=env)
            self.assertTrue(invoked['passed'])
            self.assertTrue(invoked['all_origins'])
            self.assertTrue(invoked['ordinary_cli_provider_free'])
            self.assertEqual(len(invoked['cases']), 10)
            self.assertIn(str(environment), invoked['origin'])
            self.assertNotIn(str(SOURCE), invoked['origin'])
            with zipfile.ZipFile(wheel) as archive:
                self.assertIn('queuetie/provider_invocation.py', archive.namelist())

            # 14.07: ship both real examples in the sdist, qualify the installed SDK.
            from provider_conformance_scenario import run_scenario as conformance_scenario
            checked = conformance_scenario(python, root / 'provider conformance acceptance', env=env,
                examples_root=delivered_source / 'docs/examples/providers')
            self.assertTrue(checked['passed'])
            self.assertEqual(len(checked['cases']), 8)
            self.assertIn(str(environment), checked['origin'])
            self.assertNotIn(str(SOURCE), checked['origin'])
            with zipfile.ZipFile(wheel) as archive:
                self.assertIn('queuetie/provider_conformance.py', archive.namelist())
                self.assertFalse(any(n.startswith('qt_demo_json/') for n in archive.namelist()))

            # 15.07: all public administration paths against an isolated installed
            # queuetie and a real provider wheel, with no source PYTHONPATH.
            from provider_admin_scenario import run_scenario as admin_scenario
            administered = admin_scenario(python, root / 'provider administration acceptance', env=env,
                examples_root=delivered_source / 'docs/examples/providers', command=[command])
            self.assertTrue(administered['passed'])
            self.assertTrue(administered['all_origins'])
            self.assertTrue(administered['fixtures_restored'])
            self.assertTrue(administered['ordinary_cli_provider_free'])
            self.assertEqual(len(administered['cases']), 10)
            self.assertIn(str(environment), administered['origin'])
            self.assertNotIn(str(SOURCE), administered['origin'])
            with zipfile.ZipFile(wheel) as archive:
                self.assertIn('queuetie/provider_admin.py', archive.namelist())
                self.assertIn('queuetie/provider_inspection.py', archive.namelist())

            # 15.01: mandatory package-relative discovery in the actual installed
            # wheel, no source PYTHONPATH, and no import even of package __init__.
            from provider_discovery_scenario import run_scenario as provider_discovery_scenario
            discovered = provider_discovery_scenario(python, root / 'provider discovery acceptance',
                package_directory=Path(location.strip()).parent, env=env)
            self.assertTrue(discovered['passed'])
            self.assertTrue(discovered['ordinary_cli_provider_free'])
            self.assertTrue(discovered['import_guard_positive_control'])
            self.assertTrue(discovered['fixtures_restored'])
            self.assertIn(str(environment), discovered['origin'])
            self.assertNotIn(str(SOURCE), discovered['origin'])
            with zipfile.ZipFile(wheel) as archive:
                self.assertIn('queuetie/provider_discovery.py', archive.namelist())
                self.assertIn('queuetie/provider_plugins/__init__.py', archive.namelist())

            # 15.02: the identical configured file-discovery scenario in the
            # actual sdist-built wheel, without source paths or provider imports.
            from provider_file_locations_scenario import run_scenario as file_locations_scenario
            file_locations = file_locations_scenario(python, root / 'external provider acceptance',
                package_directory=Path(location.strip()).parent, env=env)
            self.assertTrue(file_locations['passed'])
            self.assertTrue(file_locations['positive_control'])
            self.assertTrue(file_locations['ordinary_cli_provider_free'])
            self.assertTrue(file_locations['provider_sentinel_absent'])
            self.assertIn(str(environment), file_locations['origin'])
            self.assertNotIn(str(SOURCE), file_locations['origin'])

            # 15.03: real provider wheels, no provider import, and explicit
            # wrong-interpreter diagnostics in the actual sdist-built queuetie.
            from provider_entry_points_scenario import run_scenario as entry_points_scenario
            installed_entries = entry_points_scenario(python, root / 'entry point acceptance', env=env)
            self.assertTrue(installed_entries['passed'])
            self.assertTrue(installed_entries['wrong_interpreter_reported'])
            self.assertTrue(installed_entries['installed_import_positive_control'])
            self.assertTrue(installed_entries['ordinary_cli_provider_free'])
            self.assertIn(str(environment), installed_entries['origin'])
            self.assertNotIn(str(SOURCE), installed_entries['origin'])
            with zipfile.ZipFile(wheel) as archive:
                self.assertIn('queuetie/provider_entry_points.py', archive.namelist())

            # 15.04: one selection registry across actual bundled/file/installed
            # candidates, explicit replacement, and loaded-identity enforcement.
            from provider_registry_scenario import run_scenario as registry_scenario
            registry_report = registry_scenario(python, root / 'registry acceptance', env=env)
            self.assertTrue(registry_report['passed'])
            self.assertTrue(registry_report['provider_free_selection'])
            self.assertTrue(registry_report['worker_identity_rejected'])
            self.assertEqual(len(registry_report['cases']), 10)
            self.assertIn(str(environment), registry_report['origin'])
            self.assertNotIn(str(SOURCE), registry_report['origin'])
            with zipfile.ZipFile(wheel) as archive:
                self.assertIn('queuetie/provider_registry.py', archive.namelist())

            # 15.05: capture declared dependencies and execute only reviewed bytes
            # from the same source-free, isolated installed queuetie wheel.
            from provider_trust_scenario import run_scenario as trust_scenario
            trust_report = trust_scenario(python, root / 'trust acceptance', env=env)
            self.assertTrue(trust_report['passed'])
            self.assertTrue(trust_report['import_guard_positive_control'])
            self.assertTrue(trust_report['captured_dependencies'])
            self.assertTrue(trust_report['ordinary_cli_provider_free'])
            self.assertEqual(len(trust_report['cases']), 10)
            self.assertIn(str(environment), trust_report['origin'])
            self.assertNotIn(str(SOURCE), trust_report['origin'])
            with zipfile.ZipFile(wheel) as archive:
                for name in ('provider_trust.py', 'provider_artifacts.py', 'provider_artifact_loader.py'):
                    self.assertIn('queuetie/' + name, archive.namelist())

            # 15.06: native configuration through the same isolated sdist-built
            # wheel, with independently approved real worker execution.
            from provider_configuration_scenario import run_scenario as configuration_scenario
            configured = configuration_scenario(python, root / 'configuration acceptance', env=env)
            self.assertTrue(configured['passed'])
            self.assertTrue(configured['selected_config_failure'])
            self.assertTrue(configured['provider_isolation'])
            self.assertTrue(configured['ordinary_cli_provider_free'])
            self.assertEqual(len(configured['cases']), 8)
            self.assertIn(str(environment), configured['origin'])
            self.assertNotIn(str(SOURCE), configured['origin'])
            with zipfile.ZipFile(wheel) as archive:
                for name in ('configuration_schema.py', 'provider_configuration.py', 'strict_json.py', 'execution_limits.py'):
                    self.assertIn('queuetie/' + name, archive.namelist())

            # 13.02: exercise native storage through the actual sdist-built wheel,
            # with no source PYTHONPATH or installed provider dependency.
            from model_override_storage_scenario import run_scenario as model_storage_scenario
            model_storage = model_storage_scenario([command], root / 'model storage acceptance', env=env)
            self.assertTrue(model_storage['passed'])
            with zipfile.ZipFile(wheel) as archive:
                self.assertIn('queuetie/model_overrides.py', archive.namelist())

            # 13.03: the same whole-pair authoring/input/preview scenario must
            # work from the sdist-built installed wheel with no source PYTHONPATH.
            from model_authoring_scenario import run_scenario as model_authoring_scenario
            authored = model_authoring_scenario([command], root / 'model authoring acceptance', env=env)
            self.assertTrue(authored['passed'])
            with zipfile.ZipFile(wheel) as archive:
                self.assertIn('queuetie/model_authoring.py', archive.namelist())

            # 13.04: historical requests and interrupted removal recovery must
            # survive the same source-free installed-wheel command path.
            from model_lifecycle_scenario import run_scenario as model_lifecycle_scenario
            lifecycle = model_lifecycle_scenario([command], root / 'model lifecycle acceptance', env=env)
            self.assertTrue(lifecycle['passed'])
            self.assertTrue(lifecycle['provider_guard_active'])
            self.assertTrue(lifecycle['archive_receipt_conflict_no_writes'])

            # 13.06: exact unit summaries and unchanged scheduling are exercised
            # through the same source-free, sdist-built installed wheel.
            from model_units_scenario import run_scenario as model_units_scenario
            units = model_units_scenario([command], root / 'model units acceptance', env=env)
            self.assertTrue(units['passed'])
            self.assertTrue(units['provider_guard_active'])
            self.assertTrue(units['partial_completion_retains_members'])
            with zipfile.ZipFile(wheel) as archive:
                self.assertIn('queuetie/model_units.py', archive.namelist())

            # 13.07: the installed console command rejects stale model input,
            # pins aliases, and preserves independent fields during a real pipe read.
            from model_publication_scenario import run_scenario as model_publication_scenario
            publication = model_publication_scenario([command], root / 'model publication acceptance', env=env)
            self.assertTrue(publication['passed'])
            self.assertTrue(publication['provider_guard_active'])
            self.assertTrue(publication['alias_batch_conflict'])
            with zipfile.ZipFile(wheel) as archive:
                self.assertIn('queuetie/model_publication.py', archive.namelist())

            # 13.08: the complete native-field workflow is identical across all
            # launch forms, with real broken candidates inside this disposable
            # installation and no source runtime on the child's Python path.
            from model_structural_scenario import PHASES, run_scenario as structural_scenario
            structural = structural_scenario([command], root / 'model structural acceptance', env=env,
                                             package_directory=Path(location.strip()).parent)
            self.assertTrue(structural['passed'])
            self.assertEqual(structural['phases'], list(PHASES))
            self.assertTrue(structural['candidates_unchanged'])
            self.assertTrue(all(row['guard']['pid'] == row['pid'] for row in structural['commands']))

            # Parentage must work from the actual source-distribution-built wheel.
            from hierarchy_scenario import run_scenario as hierarchy_scenario
            hierarchy = hierarchy_scenario([command], root / 'hierarchy acceptance', env=env)
            self.assertTrue(hierarchy['passed'])
            with zipfile.ZipFile(wheel) as archive:
                self.assertIn('queuetie/hierarchy.py', archive.namelist())

            # 11.04: native automation also runs from the actual sdist-built wheel.
            from native_workflow_scenario import run_scenario as native_scenario
            native = native_scenario([command], root / 'native workflow acceptance', env=env)
            self.assertTrue(native['passed'])
            with zipfile.ZipFile(wheel) as archive:
                for module in ('identities.py', 'selection.py', 'views.py'):
                    self.assertIn('queuetie/' + module, archive.namelist())

            # 90.04: classification uses the exact same source-free installed workflow.
            from labels_scenario import run_scenario as labels_scenario
            labels = labels_scenario([command], root / 'label acceptance', env=env)
            self.assertTrue(labels['passed'])
            self.assertTrue(labels['archived_labels_restored'])
            with zipfile.ZipFile(wheel) as archive:
                self.assertIn('queuetie/labels.py', archive.namelist())

            # G01.1: a real installed-CLI workflow combines history, cycles,
            # durable recovery, strict checks and metadata-only comparison.
            project = root / 'integrity acceptance'
            project.mkdir()
            run([command, 'init', '--tasks-file', 'planning/TASKS.md',
                 '--todo-file', 'planning/TODO.md', '--done-file', 'history/DONE.md'], cwd=project)
            run([command, 'add', '--sequence', 'delivery', '--title', 'Installed integrity'], cwd=project)
            for ident in ('01.01', '01.02'):
                run([command, 'add', ident, '--title', 'Installed ' + ident, '--in-sequence', 'delivery'], cwd=project)
            journal_path = project / 'history/DONE.md'
            handwritten = journal_path.read_bytes() + b'\nHandwritten history stays intact.\n'
            journal_path.write_bytes(handwritten)
            run([command, 'done', '01.01', '-m', 'Repeated report.'], cwd=project)
            once = journal_path.read_bytes()
            run([command, 'done', '01.01', '-m', 'Repeated report.'], cwd=project)
            self.assertEqual(journal_path.read_bytes(), once)
            catalogue = project / 'planning/TASKS.md'
            catalogue.write_bytes(catalogue.read_bytes().replace(b'- [x] **01.01', b'- [ ] **01.01'))
            run([command, 'sync'], cwd=project)
            run([command, 'done', '01.01', '-m', 'Repeated report.'], cwd=project)
            self.assertTrue(journal_path.read_bytes().startswith(handwritten))
            self.assertEqual(journal_path.read_text().count('Repeated report.'), 2)
            fault = """
from unittest.mock import patch
from queuetie.cli import main
from queuetie.storage import atomic_write

def writer(path, text):
    atomic_write(path, text)
    if path.name == 'DONE.md':
        raise OSError('installed acceptance: interruption after journal publication')

with patch('queuetie.operations.atomic_write', side_effect=writer):
    assert main(['done', '01.02', '--no-message']) == 2
"""
            run([str(python), '-c', fault], cwd=project)
            pending = run([command, 'check', '--generated'], cwd=project, expected=2)
            self.assertIn('interrupted completion', pending.stderr)
            run([command, 'sync'], cwd=project)
            run([command, 'check', '--generated', '--strict-evidence'], cwd=project)
            state = json.loads((project / 'task-state.json').read_text())
            self.assertIsNone(state['pending_completion'])
            self.assertEqual(len(state['completions']['01.01']), 2)
            self.assertEqual(len(state['completions']['01.02']), 1)
            valid = journal_path.read_bytes()
            journal_path.write_bytes(valid.replace(b'Repeated report.', b'Tampered report.', 1))
            damaged = run([command, 'check'], cwd=project, expected=2)
            self.assertIn('altered', damaged.stderr)
            self.assertEqual(journal_path.read_bytes(), valid.replace(b'Repeated report.', b'Tampered report.', 1))
            journal_path.write_bytes(valid)
            incoming = project / 'incoming.md'
            incoming.write_text(catalogue.read_text().replace('"priority": 100', '"priority": 99', 1))
            compared = json.loads(run([command, 'compare', str(incoming)], cwd=project, expected=1).stdout)
            self.assertEqual(compared['metadata_changes'][0]['task'], '01.01')
            self.assertEqual(compared['metadata_changes'][0]['fields']['priority']['incoming'], 99)
            run([command, 'check', '--generated', '--strict-evidence'], cwd=project)

            # G02.1: public correction/history with explicit sequence/gate impact.
            project = root / 'lifecycle acceptance'
            project.mkdir()
            run([command, 'init'], cwd=project)
            for ident in ('01.01', '01.02', 'G01.1', '02.01'):
                run([command, 'add', ident, '--title', 'Lifecycle ' + ident], cwd=project)
            run([command, 'add', '--sequence', 'order', '--title', 'Ordered work', '--items', '01.01', '01.02'], cwd=project)
            journal_path = project / 'DONE.md'
            handwritten = journal_path.read_bytes() + b'\nHandwritten lifecycle acceptance notes.\n'
            journal_path.write_bytes(handwritten)
            for ident in ('01.01', '01.02', 'G01.1'):
                run([command, 'done', ident, '-m', 'Repeated acceptance message.'], cwd=project)
            run([command, 'select', '02.01'], cwd=project)
            before_journal = journal_path.read_bytes()
            impact = json.loads(run([command, 'status', '01.01', '--impact', '--json'], cwd=project).stdout)['data']
            self.assertEqual(impact['required_also'], ['01.02', 'G01.1'])
            run([command, 'reopen', '01.01', '--reason', 'Correct the acceptance'], cwd=project, expected=2)
            run([command, 'reopen', '01.01', '--reason', 'Correct the acceptance', '--also', '01.02', 'G01.1'], cwd=project)
            self.assertEqual(journal_path.read_bytes(), before_journal)
            self.assertEqual(json.loads(run([command, 'status', '--json'], cwd=project).stdout)['data']['current']['task'], '02.01')
            run([command, 'done', '01.01', '-m', 'Repeated acceptance message.'], cwd=project)
            run([command, 'edit', '--sequence', 'order', '--items', '01.02'], cwd=project)
            run([command, 'remove', '01.01', '--allow-done'], cwd=project)
            run([command, 'restore', '01.01', '--reason', 'Recover the same identity'], cwd=project)
            history = json.loads(run([command, 'status', '01.01', '--history', '--json'], cwd=project).stdout)['data']
            self.assertEqual([e['operation'] for e in history['history']], ['done', 'reopen', 'done', 'remove', 'restore'])
            self.assertTrue(journal_path.read_bytes().startswith(handwritten))
            run([command, 'edit', '--sequence', 'order', '--items', '01.01', '01.02'], cwd=project)
            for ident in ('01.02', 'G01.1'):
                run([command, 'done', ident, '-m', 'Repeated acceptance message.'], cwd=project)
            before_journal = journal_path.read_bytes()
            fault = """
from unittest.mock import patch
from queuetie.cli import main
from queuetie.storage import atomic_write

def writer(path, text):
    atomic_write(path, text)
    if path.name == 'TASKS.md':
        raise OSError('installed lifecycle acceptance: after catalogue publication')

with patch('queuetie.operations.atomic_write', side_effect=writer):
    assert main(['reopen', 'G01.1', '--reason', 'Review gate again']) == 2
"""
            run([str(python), '-c', fault], cwd=project)
            run([command, 'check'], cwd=project, expected=2)
            run([command, 'sync'], cwd=project)
            run([command, 'reopen', 'G01.1', '--reason', 'Review gate again'], cwd=project)
            self.assertEqual(journal_path.read_bytes(), before_journal)
            run([command, 'check', '--generated', '--strict-evidence'], cwd=project)
            state = json.loads((project / 'task-state.json').read_text())
            self.assertIsNone(state['pending_lifecycle'])
            self.assertEqual(state['current']['task'], '02.01')
            self.assertEqual(len(state['completions']['01.01']), 2)

            # G08.1: deep imported definitions and the optimized inspection path
            # must work from the wheel built out of the delivered sdist as well.
            from hardening_scenario import run_scenario as hardening_scenario
            hardening = hardening_scenario([command], root / 'hardening acceptance', env=env)
            self.assertTrue(hardening['passed'])
            self.assertTrue(hardening['deep_cycle_rejected_without_traceback'])

            # G09.1: the same malformed-input/scoped-comparison path in the installed wheel.
            from input_integrity_scenario import run_scenario as input_integrity_scenario
            self.assertTrue(input_integrity_scenario([command], root / 'input integrity acceptance', env=env)['passed'])

            # G03.1: use exactly the same real-command scenario outside source imports.
            from discovery_scenario import run_scenario
            discovery = run_scenario([command], root / 'discovery acceptance', env=env)
            self.assertTrue(discovery['passed'])
            self.assertTrue(discovery['inspections_preserved_bytes_and_mtimes'])
            self.assertTrue(discovery['hypothetical_matches_actual_ready_delta'])

            # G04.1: source-free installed capture with automatic IDs, stdin and real editor conflicts.
            from capture_scenario import run_scenario as capture_scenario
            capture = capture_scenario([command], root / 'capture acceptance', env=env, editor_python=python)
            self.assertTrue(capture['passed'])
            self.assertTrue(capture['independent_writer_finished_during_editor'])
            self.assertTrue(capture['editor_conflict_preserved_draft'])

            from contract_scenario import run_scenario as contract_scenario
            contract = contract_scenario([command], root / 'contract acceptance', env=env)
            self.assertTrue(contract['passed'])

            # G06.1: installed package assets and public commands share one contract.
            from polish_scenario import run_scenario as polish_scenario
            asset = run([str(python), '-c',
                         'from importlib.resources import files; print(files("queuetie").joinpath("shell/queuetie.bash"))'],
                        cwd=project).stdout.strip()
            polish = polish_scenario([command], root / 'polish acceptance', env=env,
                                     completion_asset=asset, python=python)
            self.assertTrue(polish['passed'])

            # G05.1: no-Git waiting and actual first-parent expiry via installed commands.
            from waiting_scenario import run_scenario as waiting_scenario
            waiting = waiting_scenario([command], root / 'waiting acceptance', env=env)
            self.assertTrue(waiting['passed'])
            self.assertTrue(waiting['sequence_filler_did_not_unlock_dependants'])
            self.assertTrue(waiting['deferral_history_survives_cancel_remove_restore'])

            # 90.01: exercise the same date scenario through the sdist-built wheel.
            from date_waiting_scenario import run_scenario as date_waiting_scenario
            dated = date_waiting_scenario([command], root / 'date waiting acceptance', env=env)
            self.assertTrue(dated['passed'])
            self.assertTrue(dated['history_and_handwritten_notes_preserved'])

            from notes_scenario import run_scenario as notes_scenario
            notes = notes_scenario([command], root / 'notes acceptance', env=env, editor_python=python)
            self.assertTrue(notes['passed'])
            self.assertTrue(notes['completion_evidence_preserved'])

            # 90.03: the same explicit-set edits and lifecycle guards run installed.
            from batch_scenario import run_scenario as batch_scenario
            batches = batch_scenario([command], root / 'batch acceptance', env=env)
            self.assertTrue(batches['passed'])
            self.assertTrue(batches['whole_request_validation'])

            # 13.05: the same exact raw/report/view contract from the delivered sdist.
            from model_inspection_scenario import run_scenario as model_inspection_scenario
            inspected = model_inspection_scenario([command], root / 'model inspection acceptance', env=env)
            self.assertTrue(inspected['passed'])
            self.assertTrue(inspected['provider_guard_active'])
            self.assertTrue(inspected['reads_preserved_bytes_modes_mtimes'])

            # 16.05: run the same human/metadata-only completion and diagnostic
            # guards with the installed Python and that wheel's own Bash asset.
            from model_presentation_scenario import run_scenario as presentation_scenario
            presentation = presentation_scenario([command], root / 'model presentation acceptance',
                env=env, completion_asset=asset, python=python)
            self.assertTrue(presentation['passed'])
            self.assertTrue(presentation['plugins_not_executed_by_completion'])
            self.assertTrue(presentation['credential_and_chatter_guards'])

            # 07.02/07.03: the exact newcomer/maintainer examples and all-verb
            # walkthrough also run through the sdist-built installed wheel.
            # 16.06: identical wire/error/signal/pipe acceptance in the installed wheel.
            from model_cli_contract_scenario import run_scenario as model_contract_scenario
            model_contract = model_contract_scenario([command], root / 'model CLI contract acceptance', env=env)
            self.assertTrue(model_contract['passed'])
            self.assertTrue(model_contract['worker_chatter_isolated'])
            self.assertTrue(model_contract['complete_policy_reports'])
            self.assertEqual(model_contract['interrupt_checks'], 5)
            self.assertEqual(model_contract['pipe_checks'], 7)

            # 16.07: real handoff/worker barriers, conflicts and editor recovery.
            from model_stale_publication_scenario import run_scenario as stale_publication_scenario
            stale = stale_publication_scenario([command], root / 'stale model publication acceptance', env=env)
            self.assertTrue(stale['passed'])
            self.assertEqual(stale['barrier_checks'], 9)
            self.assertTrue(stale['worker_lock_free'])
            self.assertTrue(stale['editor_draft_preserved'])

            # 16.08: the continuous local-provider lifecycle through this exact
            # sdist-built installed console script, with no source runtime path.
            from model_cli_workflow_scenario import run_scenario as integrated_scenario, scenario_passed
            integrated = integrated_scenario([command], root / 'complete model CLI workflow', env=env, python=python)
            self.assertTrue(scenario_passed(integrated))
            self.assertEqual(len(integrated['commands']), 103)
            self.assertEqual(len(integrated['barriers']), 6)
            self.assertTrue(all(str(environment) in r['guard']['package'] for r in integrated['commands']))
            self.assertTrue(all(str(SOURCE) not in p for r in integrated['commands'] for p in r['guard']['sys_path']))

            # 17.03: documented Codex examples, bindings, errors and the whole
            # frozen corpus use this exact sdist-built installed console script.
            from codex_cli_scenario import run_scenario as codex_scenario, scenario_passed as codex_passed, command_plan
            codex_workflow = codex_scenario([command], root / 'complete Codex workflow', env=env, python=python)
            self.assertTrue(codex_passed(codex_workflow))
            self.assertEqual(len(codex_workflow['commands']), sum(map(len, command_plan().values())))
            self.assertEqual(len(codex_workflow['probes'][0]['result']['cases']), 250)
            self.assertEqual(sum(row['attempts'] for row in codex_workflow['corpus']), 470)
            self.assertFalse(any(codex_workflow['probes'][0]['result']['vendor_sdk_present'].values()))
            self.assertTrue(all(str(environment) in row['guard']['package'] for row in codex_workflow['commands']))
            self.assertTrue(all(str(SOURCE) not in path for row in codex_workflow['commands']
                                for path in row['guard']['sys_path']))

            # 24.02: native dispositions, captured histories, canonical defaults
            # and refusals through this exact isolated sdist-built wheel.
            from disposition_storage_scenario import run_scenario as disposition_scenario
            dispositions = disposition_scenario([command], root / 'disposition storage acceptance', env=env)
            self.assertTrue(dispositions['passed'])
            self.assertTrue(dispositions['captured_disposition_history'])
            self.assertTrue(dispositions['preserved_notes_and_completion_evidence'])
            self.assertTrue(dispositions['malformed_input_publishes_nothing'])

            # 24.03: auditable reversible transitions and reconciliation use the
            # API installed from this sdist-built wheel, outside source imports.
            from disposition_transition_scenario import run_scenario as transition_scenario
            transitions = transition_scenario(python, root / 'planning transition acceptance', env=env)
            self.assertTrue(transitions['passed'])
            self.assertTrue(transitions['six_directions'])
            self.assertTrue(transitions['explicit_reconciliation'])
            self.assertTrue(transitions['retained_completion_evidence'])
            self.assertTrue(transitions['retry_identity'])
            self.assertTrue(transitions['no_providers'])
            self.assertTrue(within(transitions['api_origin'], environment), transitions['api_origin'])
            self.assertFalse(within(transitions['api_origin'], SOURCE), transitions['api_origin'])
            self.assertEqual(transitions['interpreter'], located(python))

            # 24.04: recommendation and gate scope use the same installed API
            # and CLI, including all-planned compatibility and truthful emptiness.
            from disposition_scheduling_scenario import run_scenario as scheduling_scenario
            scheduling = scheduling_scenario(python, root / 'planning scheduling acceptance', env=env)
            for key in ('passed', 'mixed_scope_exclusion', 'truthful_no_planned_work',
                        'strict_next_and_id_streams', 'planned_waits_preserved',
                        'gates_not_auto_completed', 'all_planned_compatibility', 'no_providers'):
                self.assertTrue(scheduling[key], key)
            self.assertTrue(within(scheduling['api_origin'], environment), scheduling['api_origin'])
            self.assertFalse(within(scheduling['api_origin'], SOURCE), scheduling['api_origin'])
            self.assertEqual(scheduling['interpreter'], located(python))

            # 24.05: filtered inventories, captured decision history and safe
            # read-only inspection from the wheel built from the actual sdist.
            from disposition_inspection_scenario import run_scenario as inspection_scenario
            inspected_planning = inspection_scenario(python, root / 'planning inspection acceptance', env=env)
            for key in ('passed', 'mixed_inventory_filters', 'full_count_pagination',
                        'retained_historical_values', 'safe_reason_rendering',
                        'read_only_detached', 'no_provider_launch', 'id_streams_preserved'):
                self.assertTrue(inspected_planning[key], key)
            self.assertTrue(within(inspected_planning['api_origin'], environment), inspected_planning['api_origin'])
            self.assertFalse(within(inspected_planning['api_origin'], SOURCE), inspected_planning['api_origin'])
            self.assertEqual(inspected_planning['interpreter'], located(python))

            # 24.06: one native mixed foundation fixture, including old closed
            # delivery scope, explicit reconciliation and captured evidence.
            from disposition_foundation_scenario import run_scenario as foundation_scenario
            foundations = foundation_scenario(python, root / 'planning foundation acceptance', env=env)
            for key in ('passed', 'mixed_native_capture', 'closed_scope_reconciliation',
                        'explicit_dependency_reconciliation', 'reviewed_input_freshness',
                        'truthful_completion_history', 'projections_read_only', 'no_providers'):
                self.assertTrue(foundations[key], key)
            for origin in foundations['api_origins'].values():
                self.assertIn(str(environment), origin)
                self.assertNotIn(str(SOURCE), origin)
            self.assertEqual(foundations['interpreter'], located(python))

            from release_scenario import run_scenario as release_scenario
            self.assertTrue(release_scenario([command], root / 'release acceptance', env=env)['passed'])
            from test_docs import run_examples
            examples = run_examples(command, root / 'installed documented examples', env=env)
            self.assertTrue(all(row['exit_code'] == 0 for row in examples))


if __name__ == '__main__':
    unittest.main()

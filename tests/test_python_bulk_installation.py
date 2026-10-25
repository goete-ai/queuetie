"""28.05 verified sdist/wheel; the source scenario in an offline empty venv."""
import json
from pathlib import Path
import sys
import tempfile

from python_bulk_scenario import run_scenario
import test_python_api_installation as support
from release_support import clean_environment, copy_sources, manifest
import tarfile
from release_support import digest


SOURCE = support.SOURCE
from first_execution import setUpModule  # first executions get the scan allowance (44.09)


class PythonBulkInstallationTests(support.PythonApiInstallationTests):
    # Reuse the subprocess helper without discovering the inherited build test.
    # The maintained individual scenario runs below against this same wheel.
    test_sdist_built_wheel_import_and_paired_cli_api_use_outside_source = None

    def test_sdist_built_wheel_bulk_workflow_without_optional_dependencies(self):
        with tempfile.TemporaryDirectory(prefix='qt bulk installed ') as folder:
            root = Path(folder).resolve()
            source = root / 'source'
            copy_sources(SOURCE, source)
            inputs = manifest(source)
            env = clean_environment(python=sys.executable)
            dist = root / 'dist'
            dist.mkdir()
            self.command([sys.executable, '-c', 'from setuptools.build_meta import build_sdist; '
                          'import sys; build_sdist(sys.argv[1])', dist], source, env)
            archive, = dist.glob('*.tar.gz')
            extraction = root / 'extracted'
            extraction.mkdir()
            with tarfile.open(archive) as stream:
                top = Path(stream.getmembers()[0].name).parts[0]
                for relative, entry in inputs.items():
                    member = stream.getmember(top+'/'+relative)
                    self.assertEqual(digest(stream.extractfile(member).read()), entry['sha256'], relative)
                    self.assertEqual(member.mode & 0o777, entry['mode'], relative)
                for member in stream.getmembers():
                    relative = Path(member.name)
                    self.assertFalse(relative.is_absolute())
                    self.assertNotIn('..', relative.parts)
                    self.assertTrue(member.isdir() or member.isfile())
                    target = extraction / relative
                    if member.isdir(): target.mkdir(parents=True, exist_ok=True)
                    else:
                        target.parent.mkdir(parents=True, exist_ok=True)
                        target.write_bytes(stream.extractfile(member).read())
                        target.chmod(member.mode & 0o777)
            delivered, = extraction.iterdir()
            self.command([sys.executable, '-c', 'from setuptools.build_meta import build_wheel; '
                          'import sys; build_wheel(sys.argv[1])', dist], delivered, env)
            wheel, = dist.glob('*.whl')
            installation = root / 'venv'
            self.command([sys.executable, '-m', 'venv', installation], root, env)
            python = installation / 'bin/python'
            self.command([python, '-m', 'pip', 'install', '--no-index', '--no-deps', wheel], root, env)
            self.assertNotIn('PYTHONPATH', env)
            probe = self.command([python, '-c', 'import importlib.metadata as m, json; '
                'd=m.distribution("queuetie"); print(json.dumps(dict(version=d.version, '
                'dependencies=d.requires or [], installed=sorted(x.metadata["Name"] for x in m.distributions()))))'], root, env)
            metadata = json.loads(probe.stdout)
            self.assertEqual(metadata['dependencies'], [])
            # Python 3.11's standard venv also seeds setuptools; 3.12+ omits it.
            self.assertEqual(set(metadata['installed'])-{'pip','setuptools'}, {'queuetie'})
            result = run_scenario(python, root / 'workflow', env=env,
                                  scenario=delivered / 'tests/python_bulk_scenario.py')
            self.assertTrue(result['passed'])
            self.assertEqual(len(result['example_phases']), 6)
            self.assertTrue(all(Path(path).is_relative_to(installation) and 'site-packages' in Path(path).parts
                                for path in result['origins'].values()))
            from python_api_scenario import run_scenario as individual_scenario
            individual = individual_scenario(python, root / 'individual', env=env,
                                             scenario=delivered / 'tests/python_api_scenario.py')
            self.assertTrue(individual['passed'])
            self.assertTrue(Path(individual['api_origin']).is_relative_to(installation))
            console = self.command([installation / 'bin/queuetie', '--root', root/'workflow/delivery café',
                                    'check','--generated','--strict-evidence','--json'], root, env)
            self.assertTrue(json.loads(console.stdout)['ok'])
            self.assertEqual(manifest(SOURCE), inputs, 'installed qualification changed maintained source')
            print('python-bulk-installed: '+json.dumps(dict(workflow=result, individual=individual,
                  metadata=metadata, sdist=digest(archive.read_bytes()), wheel=digest(wheel.read_bytes()),
                  input_files=len(inputs), preserved=True)), flush=True)

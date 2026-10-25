"""29.01 explicit source/installed parity acceptance; one offline wheel build."""
import json
from pathlib import Path
import sys
import tarfile
import tempfile
import test_python_api_installation as support
from incremental_labels_scenario import run_scenario
from release_support import clean_environment,copy_sources,digest,manifest

SOURCE=support.SOURCE
from first_execution import setUpModule  # first executions get the scan allowance (44.09)


class IncrementalLabelsInstallationTests(support.PythonApiInstallationTests):
    test_sdist_built_wheel_import_and_paired_cli_api_use_outside_source=None

    def test_installed_cli_and_python_label_deltas(self):
        with tempfile.TemporaryDirectory(prefix='qt installed label deltas ') as folder:
            root=Path(folder).resolve();source=root/'source';copy_sources(SOURCE,source)
            inputs=manifest(source);env=clean_environment(python=sys.executable)
            dist=root/'dist';dist.mkdir()
            self.command([sys.executable,'-c','from setuptools.build_meta import build_sdist; '
                'import sys; build_sdist(sys.argv[1])',dist],source,env)
            archive,=dist.glob('*.tar.gz');extraction=root/'extracted';extraction.mkdir()
            with tarfile.open(archive) as stream:
                top=Path(stream.getmembers()[0].name).parts[0]
                for relative,entry in inputs.items():
                    member=stream.getmember(top+'/'+relative)
                    self.assertEqual(digest(stream.extractfile(member).read()),entry['sha256'],relative)
                    self.assertEqual(member.mode&0o777,entry['mode'],relative)
                for member in stream.getmembers():
                    relative=Path(member.name);self.assertFalse(relative.is_absolute());self.assertNotIn('..',relative.parts)
                    self.assertTrue(member.isdir() or member.isfile());target=extraction/relative
                    if member.isdir():target.mkdir(parents=True,exist_ok=True)
                    else:
                        target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(stream.extractfile(member).read())
                        target.chmod(member.mode&0o777)
            delivered,=extraction.iterdir()
            self.command([sys.executable,'-c','from setuptools.build_meta import build_wheel; '
                'import sys; build_wheel(sys.argv[1])',dist],delivered,env)
            wheel,=dist.glob('*.whl');installation=root/'venv'
            self.command([sys.executable,'-m','venv',installation],root,env)
            python=installation/'bin/python'
            self.command([python,'-m','pip','install','--no-index','--no-deps',wheel],root,env)
            self.assertNotIn('PYTHONPATH',env)
            result=run_scenario(python,root/'project',env=env,scenario=delivered/'tests/incremental_labels_scenario.py')
            self.assertTrue(result['passed']);self.assertEqual(len(result['phases']),5)
            self.assertTrue(all(Path(p).is_relative_to(installation) and 'site-packages' in Path(p).parts
                                for p in result['origins'].values()))
            metadata=self.command([python,'-c','import importlib.metadata as m,json; '
                'print(json.dumps(dict(requires=m.requires("queuetie") or [], '
                'installed=sorted(d.metadata["Name"] for d in m.distributions()))))'],root,env)
            metadata=json.loads(metadata.stdout);self.assertEqual(metadata['requires'],[])
            self.assertEqual(set(metadata['installed'])-{'pip','setuptools'},{'queuetie'})
            self.assertEqual(manifest(SOURCE),inputs,'installation changed maintained source')
            print('incremental-labels-installed: '+json.dumps(dict(workflow=result,metadata=metadata,
                source_preserved=True,input_files=len(inputs),sdist=digest(archive.read_bytes()),
                wheel=digest(wheel.read_bytes()))),flush=True)

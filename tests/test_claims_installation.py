"""36.02 explicit source, launcher and offline-sdist-built-wheel acceptance."""
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest

from claims_scenario import run_scenario

SOURCE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(SOURCE/'scripts'))
from release_support import clean_environment,copy_sources,digest,manifest
from first_execution import setUpModule  # first executions get the scan allowance (44.09)


class ClaimsInstallationTests(unittest.TestCase):
    def command(self,argv,*,cwd,env):
        result=subprocess.run(list(map(str,argv)),cwd=cwd,env=env,text=True,capture_output=True,timeout=120)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        return result

    def qualified(self,report):
        self.assertTrue(report['passed'])
        for key in ('killed_claimant','expiry_reclaimed','joint_unit','history_preserved','unchanged_default','original_snapshot'):
            self.assertTrue(report[key],key)
        self.assertEqual(len([r for r in report['concurrency'] if r['winner']]),1)
        self.assertEqual([r['writes'] for r in report['concurrency'] if not r['winner']],[0])
        self.assertGreaterEqual(len(report['commands']),40)

    def test_connected_claims_from_source(self):
        before=manifest(SOURCE)
        with tempfile.TemporaryDirectory(prefix='qt claims source ') as d:
            report=run_scenario(sys.executable,Path(d)/'project',cli=[sys.executable,'-m','queuetie'],
                env=dict(clean_environment(),PYTHONPATH=str(SOURCE/'src')))
            self.qualified(report)
            self.assertEqual(Path(report['origins']['claims']).resolve(),SOURCE/'src/queuetie/claim_operations.py')
            self.assertEqual(before,manifest(SOURCE))
            print('claims-source: '+json.dumps(report),flush=True)

    def test_connected_claims_from_fresh_and_reused_launcher(self):
        with tempfile.TemporaryDirectory(prefix='qt claims launcher ') as d:
            root=Path(d).resolve();source=root/'source with spaces';inputs=copy_sources(SOURCE,source)
            env=clean_environment(python=sys.executable)
            self.command([source/'queuetie','--version'],cwd=root,env=env)
            marker=source/'.venv/.queuetie-bootstrap.json';identity=(marker.read_bytes(),marker.stat().st_mtime_ns)
            reports=[]
            for name in ('fresh','reused'):
                report=run_scenario(source/'.venv/bin/python',root/name,cli=[source/'queuetie'],env=dict(env,PYTHONPATH=str(source/'src')),
                                    scenario_path=source/'tests/claims_scenario.py')
                self.qualified(report);reports.append(report)
                self.assertTrue(all(Path(p).resolve().is_relative_to(source/'src') for p in report['origins'].values()))
                self.assertEqual((marker.read_bytes(),marker.stat().st_mtime_ns),identity)
            self.assertEqual(inputs,manifest(SOURCE));self.assertEqual(inputs,manifest(source))
            print('claims-launcher: '+json.dumps(dict(passed=True,reports=reports,bootstrap_reused=True)),flush=True)

    def test_connected_claims_from_offline_sdist_built_wheel(self):
        with tempfile.TemporaryDirectory(prefix='qt claims installed ') as d:
            root=Path(d).resolve();source=root/'source';inputs=copy_sources(SOURCE,source)
            env=clean_environment(python=sys.executable);dist=root/'dist';dist.mkdir()
            self.command([sys.executable,'-c','from setuptools.build_meta import build_sdist; import sys; build_sdist(sys.argv[1])',dist],cwd=source,env=env)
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
                        target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(stream.extractfile(member).read());target.chmod(member.mode&0o777)
            delivered,=extraction.iterdir()
            self.command([sys.executable,'-c','from setuptools.build_meta import build_wheel; import sys; build_wheel(sys.argv[1])',dist],cwd=delivered,env=env)
            wheel,=dist.glob('*.whl');installation=root/'installed';self.command([sys.executable,'-m','venv',installation],cwd=root,env=env)
            python=installation/'bin/python'
            self.command([python,'-m','pip','install','--no-index','--no-deps',wheel],cwd=root,env=env)
            self.assertNotIn('PYTHONPATH',env)
            # The scenario's own driver process runs the entry point, beyond this module's
            # first-execution fixture; its first execution happens here instead (07.01).
            self.command([installation/'bin/queuetie','--version'],cwd=root,env=env)
            report=run_scenario(python,root/'project',cli=[installation/'bin/queuetie'],env=env,
                                scenario_path=delivered/'tests/claims_scenario.py')
            self.qualified(report)
            self.assertTrue(all(Path(p).is_relative_to(installation) and 'site-packages' in Path(p).parts for p in report['origins'].values()))
            metadata=json.loads(self.command([python,'-c','import importlib.metadata as m,json; print(json.dumps(dict(requires=m.requires("queuetie") or [],installed=sorted(d.metadata["Name"] for d in m.distributions()))))'],cwd=root,env=env).stdout)
            self.assertEqual(metadata['requires'],[]);self.assertEqual(set(metadata['installed'])-{'pip','setuptools'},{'queuetie'})
            self.assertEqual(inputs,manifest(SOURCE))
            print('claims-installed: '+json.dumps(dict(workflow=report,metadata=metadata,source_preserved=True,
                sdist=digest(archive.read_bytes()),wheel=digest(wheel.read_bytes()))),flush=True)

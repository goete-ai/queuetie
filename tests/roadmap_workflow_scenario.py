"""40.03 connected roadmap example, CLI and generated views in source or installed Python.

The maintained example uses only queuetie.api. The CLI runs through
QUEUETIE_ROADMAP_CLI (a JSON argv prefix, for example a launcher) or, by
default, the same interpreter's `-m queuetie`.
"""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys


def files(root):
    return {p.relative_to(root).as_posix(): (p.read_bytes(), p.stat().st_mtime_ns)
            for p in root.rglob('*') if p.is_file() and not p.name.endswith('.lock')}


def exercise(directory, example_path):
    import queuetie.api as api
    directory = Path(directory).resolve()
    directory.mkdir(parents=True)
    spec = importlib.util.spec_from_file_location('maintained_roadmap', example_path)
    example = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(example)
    project = example.initialize(directory / 'roadmap café')
    root = Path(project.root)
    maintained = example.execute(project)
    assert maintained['passed'], maintained
    prefix = json.loads(os.environ['QUEUETIE_ROADMAP_CLI']) if 'QUEUETIE_ROADMAP_CLI' in os.environ \
        else [sys.executable, '-B', '-m', 'queuetie']
    commands = []

    def cli(*args, expected=0, json_mode=True):
        process = subprocess.run([*prefix, '--root', project.root, *args, *(['--json'] if json_mode else [])],
                                 cwd=directory, capture_output=True, text=True, encoding='utf-8', timeout=120)
        commands.append(dict(arguments=list(args), exit_code=process.returncode))
        assert process.returncode == expected, (args, process.stdout, process.stderr)
        if not json_mode:
            return process.stdout if expected == 0 else process.stderr
        envelope = json.loads(process.stdout if expected == 0 else process.stderr)
        assert envelope['ok'] == (expected == 0)
        return envelope['data' if expected == 0 else 'error']

    before = files(root)
    native = cli('status', '--roadmap')
    assert native == project.capture().roadmap_status().data, 'CLI and API reports differ'
    narrowed = cli('status', '--roadmap', '--only-release', 'v1', '--only-milestone', 'adapter', '--member-limit', '1')
    assert [m['milestone'] for r in narrowed['releases'] for m in r['milestones']] == ['adapter']
    human = cli('status', '--roadmap', json_mode=False)
    assert '## Release v1' in human and '<code>' not in human
    for bad in (('--only-release', 'v1'), ('--roadmap', '--blocker-paths'), ('--roadmap', '--only-release', 'nope')):
        cli('status', *bad, expected=2, json_mode=False)
    assert files(root) == before, 'roadmap reads wrote files'

    # Generated views: a hand edit is detected and sync repairs it.
    assert cli('check', '--generated', '--strict-evidence')['result'] == 'ok'
    view = root / 'views/Roadmap.md'
    original = view.read_bytes()
    view.write_bytes(original + b'\nHand edit.\n')
    cli('check', '--generated', expected=2, json_mode=False)
    cli('sync')
    assert view.read_bytes() == original
    assert cli('check', '--generated', '--strict-evidence')['result'] == 'ok'
    origins = {name: module.__file__ for name, module in sorted(sys.modules.items())
               if name.startswith('queuetie') and getattr(module, '__file__', None)}
    return dict(passed=True, python=sys.version, executable=sys.executable, api_origin=api.__file__,
                origins=origins, cli=prefix, example=str(example_path), example_result=maintained, commands=commands,
                phases=['maintained-public-api-example', 'cli-api-parity-and-filters', 'read-only-reads',
                        'generated-view-check-and-repair'])


def run_scenario(python, directory, *, env, scenario=None, example=None):
    scenario = Path(scenario or Path(__file__).resolve())
    example = Path(example or scenario.parents[1] / 'docs/examples/roadmap_views.py')
    result = subprocess.run([str(python), '-B', str(scenario), str(directory), str(example)],
                            cwd=Path(directory).parent, env=env, capture_output=True, text=True,
                            encoding='utf-8', timeout=600)
    assert result.returncode == 0, result.stdout + result.stderr
    assert not result.stderr, result.stderr
    return json.loads(result.stdout)


if __name__ == '__main__':
    print(json.dumps(exercise(sys.argv[1], sys.argv[2]), ensure_ascii=True))

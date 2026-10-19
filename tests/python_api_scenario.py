"""One paired CLI/API delivery workflow, executable in source or installed Python."""
import json
from pathlib import Path
import subprocess
import sys


def exercise(directory):
    import queuetie.api as api
    from queuetie.api import ApiError, Project
    roots = [Path(directory).resolve() / name for name in ('native', 'python')]
    project = Project(roots[1])
    commands = []
    phases = []

    def cli(*arguments):
        process = subprocess.run([sys.executable, '-B', '-m', 'queuetie', '--root', str(roots[0]),
                                  *arguments, '--json'], capture_output=True, text=True, timeout=60)
        commands.append(dict(arguments=list(arguments), exit_code=process.returncode))
        assert process.returncode == 0, process.stdout + process.stderr
        assert not process.stderr
        return json.loads(process.stdout)['data']

    cli('init')
    project.command('initialize')
    for ident in ('01.01', '02.01', 'G42.1', 'G43.1', 'G44.1'):
        cli('add', ident, '--title', 'Retained ' + ident, '--description', 'Contract café 雪')
        project.command('add_task', dict(ident=ident, title='Retained ' + ident, description='Contract café 雪'))
    for name, ident, gate in (('red', '01.01', 'G42.1'), ('blue', '02.01', 'G43.1')):
        cli('add', '--milestone', name, '--title', name, '--items', ident, '--gate', gate, '--convert-gate')
        project.command('change_milestone', dict(operation='add', ident=name, title=name,
                                               items=[ident], gate=gate, convert_gate=True))
    cli('edit', '--milestone', 'red', '--ownership', 'required')
    project.command('change_milestone', dict(operation='edit', ident='red', ownership='required'))
    release = dict(operation='add', ident='v1', title='Release one', gate='G44.1', convert_gate=True,
                   commitments=[dict(milestone='red'), dict(milestone='blue')],
                   requires=['milestone:red:acceptance', 'milestone:blue:acceptance'])
    payload = Path(directory) / 'commitments.json'
    payload.write_text(json.dumps(release['commitments']), encoding='utf-8')
    cli('add', '--release', 'v1', '--title', 'Release one', '--gate', 'G44.1', '--convert-gate',
        '--commitments-file', str(payload), '--requires', *release['requires'])
    project.command('change_release', release)
    phases.append('paired-native-definitions-and-prospective-ownership')

    native = Project(roots[0])
    assert project.capture().compare(native.capture()).data['definition_changes'] == []
    assert project.capture().milestone_status().data['ownership'] == native.capture().milestone_status().data['ownership']
    for ident in ('01.01', '02.01'):
        assert project.capture().status(ident).data['prerequisite_ready']
        assert native.capture().status(ident).data['prerequisite_ready']
    cli('done', '01.01', '-m', 'Implementation checked 01.01')
    project.command('done_task', dict(ident='01.01', message='Implementation checked 01.01'))
    before = project.capture()
    assert before.milestone_status('red').data['implementation_complete']
    assert not before.milestone_status('red').data['acceptance']['accepted']
    assert not native.capture().milestone_status('red').data['acceptance']['accepted']
    try:
        project.command('done_task', dict(ident='G42.1', no_message=True))
    except ApiError as error:
        assert error.code == 'invalid_arguments' and error.publication == 'not-started'
    else:
        raise AssertionError('evidence-free scoped acceptance succeeded')
    phases.append('independent-readiness-is-not-acceptance')

    for ident in ('G42.1', '02.01', 'G43.1', 'G44.1'):
        cli('done', ident, '-m', 'Explicit verification ' + ident)
        project.command('done_task', dict(ident=ident, message='Explicit verification ' + ident))
    for owner in (native, project):
        assert owner.capture().release_status('v1').data['acceptance']['accepted']
        owner.capture().check(generated=True, strict_evidence=True)
    phases.append('explicit-native-cycles-and-release-acceptance')

    cli('reopen', '01.01', '--also', 'G42.1', 'G44.1', '--reason', 'Recheck the changed implementation')
    project.command('reopen_task', dict(ident='01.01', also=['G42.1', 'G44.1'], reason='Recheck the changed implementation'))
    assert not project.capture().release_status('v1').data['acceptance']['accepted']
    # The previously captured result keeps its earlier generation independently.
    assert before.status('01.01').data['complete']
    for ident in ('01.01', 'G42.1', 'G44.1'):
        cli('done', ident, '-m', 'Requalified ' + ident)
        project.command('done_task', dict(ident=ident, message='Requalified ' + ident))
    for owner in (native, project):
        snapshot = owner.capture()
        assert snapshot.release_status('v1').data['acceptance']['accepted']
        for ident in ('G42.1', 'G44.1'):
            history = [row for row in snapshot.status(ident, history=True).data['history'] if row['operation'] == 'done']
            assert len(history) == 2 and history[0]['cycle'] != history[1]['cycle']
            assert history[0]['acceptance'] != history[1]['acceptance']
            assert all(row['acceptance_digest'] for row in history)
            assert history[0]['message'] == 'Explicit verification ' + ident + '\n'
        snapshot.check(generated=True, strict_evidence=True)
    compared = project.capture().compare(native.capture()).data
    assert not any(compared.values()), compared
    phases.append('paired-corrections-retain-frozen-history-and-unknown-provenance')
    return dict(passed=True, api_version=api.API_VERSION, api_origin=str(Path(api.__file__).resolve()),
                python=sys.executable, phases=phases, native_commands=commands,
                comparison=compared, roots=list(map(str, roots)))


def run_scenario(python, directory, *, env, scenario=None):
    process = subprocess.run([str(python), '-B', str(scenario or Path(__file__).resolve()), str(directory)],
                             cwd=Path(directory).parent, env=env, capture_output=True, text=True, timeout=180)
    assert process.returncode == 0, process.stdout + process.stderr
    assert not process.stderr, process.stderr
    return json.loads(process.stdout)


if __name__ == '__main__':
    print(json.dumps(exercise(sys.argv[1]), ensure_ascii=True))

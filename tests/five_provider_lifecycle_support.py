"""Audited, credential-free CLI fixtures for the five-provider lifecycle.

The inherited command machinery is the already exercised public-CLI audit
support. This harness creates no synthetic successful provider: successful
interpretations come from the installation's unchanged bundled source and the
expected descriptions come from retained, literal conformance fixtures.
"""
from __future__ import annotations

from contextlib import contextmanager
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import sys

from model_cli_workflow_support import (
    STARTUP, Workflow, offline_environment, require,
)


SOURCE = Path(__file__).resolve().parents[1]
PROVIDERS = ('codex', 'claude', 'grok', 'kimi', 'deepseek')
TASKS = {provider: f'01.{index:02d}' for index, provider in enumerate(PROVIDERS, 1)}


def canonical(value):
    return json.dumps(value, ensure_ascii=True, sort_keys=True, allow_nan=False,
                      separators=(',', ':'))


def fingerprints(root):
    root = Path(root)
    return {path.relative_to(root).as_posix(): {
        'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
        'mode': path.stat().st_mode & 0o777,
        'size': path.stat().st_size,
    } for path in sorted(root.rglob('*')) if path.is_file()
        and '__pycache__' not in path.parts and path.suffix not in ('.pyc', '.pyo')}


def literal_cases(root=SOURCE):
    """Select ordinary valid and structurally valid rejection cases literally."""
    result = {}
    for provider in PROVIDERS:
        path = Path(root) / f'tests/fixtures/provider_{provider}/conformance-1.json'
        suite = json.loads(path.read_text(encoding='utf-8'))
        require(suite['provider'] == provider, 'wrong retained provider corpus')
        cases = {
            state: next(case for case in suite['cases']
                if case['expect']['status'] == state and not case['config']
                and case['spec'].strip())
            for state in ('valid', 'invalid')
        }
        result[provider] = dict(identity=suite['identity'], cases=cases,
            source=path.relative_to(root).as_posix(),
            sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    return result


def assert_literal_resolution(actual, provider, fixtures, *, state='valid', source='bundled'):
    """Compare every interpretation field, not just a success label."""
    identity = fixtures[provider]['identity']
    expected = deepcopy(fixtures[provider]['cases'][state]['expect'])
    expected.update(validation_scope='local',
        plugin={'provider': provider, 'api_version': identity['api_version'],
                'version': identity['plugin_version']},
        description_schema=identity['description_schema'])
    require(canonical({key: value for key, value in actual.items() if key != 'provenance'})
            == canonical(expected), 'literal interpretation changed: ' + provider)
    provenance = actual['provenance']
    require(provenance['source'] == source, 'wrong provider origin: ' + provider)
    worker = provenance['worker']
    require(worker['returncode'] == 0 and type(worker['pid']) is int and worker['pid'] > 0,
            'literal resolution did not finish in an actual worker: ' + provider)
    require(worker['cleanup']['leader_reaped'] and worker['cleanup']['errors'] == [],
            'worker cleanup failed: ' + provider)
    require(worker['stdout']['retained_bytes'] == worker['stderr']['retained_bytes'] == 0,
            'bundled provider emitted incidental output: ' + provider)


def validation_result(data):
    return data['model_validation']['results'][0]['model_resolution']


def scheduling_projection(value):
    """Retain scheduling data while excluding only the documented decorations."""
    if isinstance(value, dict):
        return {key: scheduling_projection(item) for key, item in value.items()
                if key not in {'model_override', 'unit_model', 'model_resolution'}}
    if isinstance(value, list):
        return [scheduling_projection(item) for item in value]
    return value


FAILURE_HOOK = r'''
if 'QT_FIVE_LIFECYCLE_FAILURE' in os.environ:
    from pathlib import Path
    import queuetie.operations as _operations
    _failure = json.loads(os.environ['QT_FIVE_LIFECYCLE_FAILURE'])
    _original_write = _operations.atomic_write
    def _interrupted_write(path, text):
        _original_write(path, text)
        if str(path) == _failure['catalogue']:
            Path(_failure['receipt']).write_text(json.dumps(dict(
                pid=os.getpid(), path=str(path), published=True)))
            raise OSError('injected five-provider catalogue publication interruption')
    _operations.atomic_write = _interrupted_write
'''


class FiveProviderWorkflow(Workflow):
    """Shared real-command receipts, with an explicitly disposable installation."""

    def __init__(self, command, root, *, package_directory, fixture_root=SOURCE,
                 env=None, python=None, startup_directory=None, report_path=None):
        self.root = Path(root).resolve()
        self.package = Path(package_directory).resolve()
        require(self.package.is_relative_to(self.root.parent)
                and not self.package.is_relative_to(self.root),
                'provider substitutions require a sibling disposable installation')
        require((self.package / '__init__.py').is_file(), 'missing disposable package')
        self.root.mkdir(parents=True, exist_ok=False, mode=0o700)
        self.project, self.home, self.cwd, self.audit = (
            self.root / name for name in ('project Ω', 'home', 'outside', 'audit'))
        for directory in (self.project, self.home, self.cwd, self.audit):
            directory.mkdir(mode=0o700)
        self.command = list(map(str, command))
        self.python = str(python or sys.executable)
        self.environment = offline_environment(env)
        self.environment.update(HOME=str(self.home), XDG_CONFIG_HOME=str(self.home / 'config'),
                                XDG_STATE_HOME=str(self.home / 'state'))
        config = self.home / 'config/queuetie'
        config.mkdir(parents=True, mode=0o700)
        self.user_config = config / 'queuetie.toml'
        self.user_config.write_text('schema=1\n[providers.limits]\ntimeout_seconds=30\n')
        self.config = self.project / 'queuetie.toml'
        self.plugins = self.project / 'plugins'
        self.plugins.mkdir(mode=0o700)
        self.events = self.audit / 'worker-events.jsonl'
        self.bundled = self.package / 'provider_plugins'
        self.fixtures = literal_cases(fixture_root)
        self.hook = (Path(startup_directory) if startup_directory else self.audit) / 'sitecustomize.py'
        require(not self.hook.exists(), 'never replace an existing startup hook')
        self.report_path = Path(report_path) if report_path else None
        require(self.report_path is None or not self.report_path.exists(), 'never overwrite test receipts')
        prior = self.environment.get('PYTHONPATH')
        self.environment['PYTHONPATH'] = str(self.hook.parent) + (os.pathsep + prior if prior else '')
        self.report = dict(schema_version=1, task='22.03', providers=list(PROVIDERS),
            passed=False, status='running', phases=[], checks=[], commands=[], controls=[],
            barriers=[], faults=[], package=None, guard_removed=False,
            started_at=datetime.now(timezone.utc).isoformat(),
            environment_keys=sorted(self.environment),
            provider_inputs_before=fingerprints(self.bundled),
            fixtures={provider: {key: value for key, value in entry.items() if key != 'cases'}
                      | {'cases': {state: case['id'] for state, case in entry['cases'].items()}}
                      for provider, entry in self.fixtures.items()})
        self.phase = 'setup'
        self.save()
        # Prepare fallible reports/fixtures before installing a startup hook.
        # An exclusive-open failure must not remove somebody else's existing
        # path, including a dangling symlink rejected by open('x').
        owned = False
        try:
            with self.hook.open('x', encoding='utf-8') as stream:
                owned = True
                stream.write(STARTUP + FAILURE_HOOK)
        except BaseException:
            if owned:
                self.hook.unlink()
            raise

    def policy(self, **kwargs):
        policy = super().policy(**kwargs)
        policy['protected'].append(str(self.bundled))
        return policy

    def finish(self, proc, out, err, *, args, policy, expected, argv, human=False, control=None):
        # Compare's documented difference status is a success document on stdout.
        # All other commands retain the previously qualified stream decoder.
        if not (args and args[0] == 'compare' and expected == 1):
            return super().finish(proc, out, err, args=args, policy=policy,
                                  expected=expected, argv=argv, human=human, control=control)
        receipt = self.audit / (policy['token'] + '-' + str(proc.pid) + '.json')
        attempts = self.audit / (policy['token'] + '-attempts.jsonl')
        row = dict(phase=self.phase, argv=argv, cwd=str(self.cwd), pid=proc.pid,
            exit_code=proc.returncode, expected=expected, stdout=out.decode(), stderr=err.decode(),
            ordinary=policy['ordinary'], metadata_only=policy['metadata_only'], command='compare',
            human=False, control=None,
            guard=json.loads(receipt.read_text()) if receipt.exists() else None,
            attempts=[json.loads(line) for line in attempts.read_text().splitlines()]
                     if attempts.exists() else [])
        self.report['commands'].append(row)
        self.save()
        require(row['guard'] and row['guard']['pid'] == proc.pid
                and row['guard']['token'] == policy['token'] and row['guard']['active']
                and row['guard']['package'] == self.report['package'], 'compare guard missing')
        require(proc.returncode == 1 and not err and not row['attempts'], 'compare outcome mismatch')
        require(out.endswith(b'\n') and not out.endswith(b'\n\n'), 'compare stream framing')
        envelope = json.loads(out)
        require(set(envelope) == {'schema_version', 'command', 'ok', 'exit_code', 'data'}
                and envelope['schema_version'] == 1 and envelope['command'] == 'compare'
                and envelope['ok'] is True and envelope['exit_code'] == 1, 'compare envelope')
        return envelope['data']

    def configure(self, *, disabled=(), bindings=None, policy='auto'):
        text = self.base_config + '\n[views]\npending="views/Pending.md"\n'
        text += 'completed="views/Completed.md"\n'
        text += '\n[providers]\nauthoring_policy=' + json.dumps(policy) + '\n'
        text += 'disabled_candidates=' + json.dumps(list(disabled)) + '\n'
        text += '[providers.discovery]\ninclude_user=false\ninclude_entry_points=false\n'
        text += 'directories=["plugins"]\n'
        if bindings:
            text += '[providers.bindings]\n'
            text += ''.join(provider + '=' + json.dumps(candidate) + '\n'
                            for provider, candidate in sorted(bindings.items()))
        self.config.write_text(text, encoding='utf-8')

    def approve_candidate(self, provider, candidate):
        review = self.run('providers', 'show', provider, '--candidate', candidate,
                          '--review', metadata=True, readonly=True)
        require(not review['code_executed'], 'artifact review executed candidate')
        artifact = review['artifact']
        self.run('providers', 'approve', provider, '--candidate', candidate,
                 '--fingerprint', artifact['fingerprint'], metadata=True)
        return artifact

    @contextmanager
    def unavailable(self, provider):
        original = self.bundled / (provider + '.py')
        backup = self.audit / (provider + '.missing-source')
        require(original.is_file() and not backup.exists(), 'invalid unavailable fixture')
        original.rename(backup)
        try:
            yield
        finally:
            backup.rename(original)

    def interrupt_removal(self, task):
        receipt = self.audit / ('interrupted-' + task + '.json')
        self.environment['QT_FIVE_LIFECYCLE_FAILURE'] = json.dumps({
            'catalogue': str(self.project / 'TASKS.md'), 'receipt': str(receipt)})
        try:
            result = self.run('remove', task, expected=2, ordinary=True)
        finally:
            self.environment.pop('QT_FIVE_LIFECYCLE_FAILURE')
        require(receipt.is_file(), 'publication failure hook was never reached')
        observed = json.loads(receipt.read_text())
        row = self.report['commands'][-1]
        require(observed['pid'] == row['pid'] and observed['published'] is True,
                'fault receipt is not the real command')
        self.report['faults'].append(dict(task=task, token=row['guard']['token'], **observed))
        self.save()
        return result

    def close(self):
        self.report['provider_inputs_after'] = fingerprints(self.bundled)
        self.report['provider_inputs_unchanged'] = (
            self.report['provider_inputs_before'] == self.report['provider_inputs_after'])
        super().close()

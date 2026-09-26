"""16.06: the same version-1 wire contract through source, wrapper and wheel.

Only local synthetic providers run. Incidental binary/chatter/exception text must
never become a CLI document. Signal barriers are local fixture files, not timing
assumptions; deadlines only guard against hung test processes.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import signal
import subprocess
import time

RAW = '\ufeff café\r\n\t\x1b[31m\x85\u202e\u2028literal $(nothing) '
PRIVATE = ('PRIVATE-IMPORT', 'PRIVATE-PARSE', 'PRIVATE-EXCEPTION', 'AMBIENT-SECRET')
PLUGIN = '''import os, sys, time
from queuetie.provider_api import ModelSpecResult, Diagnostic, InvalidModelSpecError, InvalidProviderConfigError
os.write(1, b'PRIVATE-IMPORT\\xff\\x00\\n{"ok":true}\\n')
os.write(2, b'PRIVATE-IMPORT-STDERR\\x1b[31m\\n')
class Plugin:
 api_version=1
 provider_id="contract_demo"
 plugin_version="1.0"
 description_schema="contract_demo.model.v1"
 def parse_model_spec(self, raw_spec, *, config):
  os.write(1, b'PRIVATE-PARSE\\xff\\n')
  os.write(2, b'PRIVATE-PARSE-STDERR\\n')
  if raw_spec == "invalid":
   raise InvalidModelSpecError("rejected \\x1b[31m\\u202e", diagnostics=(Diagnostic("bad_spec", "bad \\r\\nvalue", "error", 0, 1),))
  if raw_spec == "crash": raise RuntimeError("PRIVATE-EXCEPTION")
  if raw_spec == "badresult": return object()
  if raw_spec == "config": raise InvalidProviderConfigError("invalid local setting")
  if raw_spec == "interrupt":
   with open(MARKER, "w") as f: f.write(str(os.getpid()))
   time.sleep(60)
  return ModelSpecResult({"raw": raw_spec, "credential_present": "OPENAI_API_KEY" in os.environ},
    diagnostics=(Diagnostic("notice", "local \\x1b[31m\\u202e warning", "warning"),))
plugin=Plugin()
'''


def snapshot(root):
    return {str(p.relative_to(root)): (p.stat().st_mode, p.stat().st_mtime_ns,
            p.read_bytes() if p.is_file() else None) for p in [root, *root.rglob('*')]}


def document(stdout, stderr, *, code, command):
    """A complete stream document, not a prefix that merely happens to parse."""
    assert not (stderr if code == 0 else stdout), (stdout, stderr)
    raw = stdout if code == 0 else stderr
    assert raw.endswith(b'\n') and not raw.endswith(b'\n\n'), raw
    assert all(c in (10, 13) or 32 <= c <= 126 for c in raw), raw
    doc = json.loads(raw)
    assert set(doc) == {'schema_version', 'command', 'ok', 'exit_code', 'data' if code == 0 else 'error'}, doc
    assert doc['schema_version'] == 1 and type(doc['schema_version']) is int, doc
    assert doc['command'] == command and doc['ok'] is (code == 0) and doc['exit_code'] == code, doc
    if code:
        assert set(doc['error']) == {'code', 'message', 'details'}, doc
        assert type(doc['error']['details']) is dict, doc
    assert all(token.encode() not in raw for token in PRIVATE), raw
    return doc['data'] if code == 0 else doc['error']


def run_scenario(command, root, *, env=None):
    root = Path(root); root.mkdir(mode=0o700, parents=True, exist_ok=False)
    project = root/'project'; project.mkdir(mode=0o700)
    home = root/'home'; home.mkdir(mode=0o700)
    outside = root/'outside'; outside.mkdir(mode=0o700)
    marker = root/'worker-ready'
    environment = dict(os.environ if env is None else env, HOME=str(home),
        XDG_CONFIG_HOME=str(home/'config'), XDG_STATE_HOME=str(home/'state'),
        PYTHONDONTWRITEBYTECODE='1', OPENAI_API_KEY=PRIVATE[-1])
    records = []

    def argv(args):
        return [*map(str, command), '--root', str(project), *map(str, args), '--json']

    def run(*args, code=0, readonly=True, stdin=None):
        before = snapshot(root) if readonly else None
        proc = subprocess.run(argv(args), cwd=outside, env=environment, input=stdin,
                              capture_output=True, timeout=90)
        row = dict(kind='command', argv=argv(args), expected=code, exit_code=proc.returncode,
                   stdout=proc.stdout.decode(), stderr=proc.stderr.decode(), readonly=readonly)
        records.append(row)
        assert proc.returncode == code, row
        result = document(proc.stdout, proc.stderr, code=code, command=args[0])
        if readonly: assert snapshot(root) == before, row
        return result

    def resolution(data, status, reason):
        assert data['model_resolution']['status'] == status, data
        assert data['model_resolution']['reason'] == reason, data
        assert set(data['model_resolution']) == {'status', 'reason', 'validation_scope', 'plugin',
            'description_schema', 'description', 'diagnostics', 'provenance'}, data
        return data['model_resolution']

    run('init', readonly=False)
    config = project/'queuetie.toml'
    config.write_text(config.read_text()+'\n[providers]\nauthoring_policy="skip"\n'
        '[providers.discovery]\ninclude_user=false\ninclude_entry_points=false\ndirectories=["plugins"]\n')
    plugins = project/'plugins'; plugins.mkdir(mode=0o700)
    (plugins/'contract_demo.py').write_text('MARKER='+repr(str(marker))+'\n'+PLUGIN)
    (plugins/'broken_plugin.py').write_text('this is deliberately invalid python !!!\n')
    (plugins/'contract_wait.py').write_text('import os, time\nwith open('+repr(str(marker))+', \"w\") as f: f.write(str(os.getpid()))\ntime.sleep(60)\n')
    # Metadata inventory and missing-provider show are successful observations.
    assert run('providers', 'list')['operation'] == 'list'
    assert run('providers', 'show', 'missing')['providers']['missing']['reason'] == 'provider_missing'
    missing = run('providers', 'show', 'missing', '--load', code=2)
    assert missing['code'] == 'provider_selection_failed' and missing['details']['reason'] == 'provider_missing'
    untrusted = run('providers', 'check', 'contract_demo', code=2)
    assert untrusted['code'] == 'provider_selection_failed'
    assert untrusted['details']['reason'] == 'provider_untrusted'
    artifacts = {}
    for provider in ('contract_demo', 'broken_plugin', 'contract_wait'):
        artifact = run('providers', 'show', provider, '--review')['artifact']
        artifacts[provider] = artifact
        receipt = run('providers', 'approve', provider, '--candidate', artifact['identity']['candidate_id'],
                      '--fingerprint', artifact['fingerprint'], readonly=False)
        assert receipt['operation'] == 'approve' and receipt['result']['changed']
    for action, options in [('show', ('--load',)), ('check', ())]:
        loaded = run('providers', action, 'contract_demo', *options)
        assert loaded['operation'] == action and loaded['passed']
        assert loaded['inspection']['status'] == 'loaded' and not loaded['inspection']['parser_called']
        assert loaded['worker']['stdout']['bytes'] > 0 and loaded['worker']['stderr']['bytes'] > 0
        failed = run('providers', action, 'broken_plugin', *options, code=2)
        assert failed['code'] == 'provider_plugin_failed' and not failed['details']['report']['passed']
        assert failed['details']['report']['inspection']['status'] == 'plugin_error'

    for spec, status, reason in [(RAW, 'valid', None), ('invalid', 'invalid', 'invalid_model_spec'),
            ('crash', 'plugin_error', 'plugin_exception'), ('badresult', 'plugin_error', 'invalid_plugin_result'),
            ('config', 'plugin_error', 'invalid_provider_config')]:
        result = run('model', 'describe', '--provider', 'contract_demo', '--spec-file', '-', stdin=spec.encode())
        value = resolution(result, status, reason)
        assert result['model_override'] == {'provider':'contract_demo', 'spec':spec}
        if status == 'valid':
            assert value['description'] == {'raw':spec, 'credential_present':False}
            resolution(run('model', 'describe', '--provider', 'contract_demo', '--spec', spec, '--strict'), status, reason)
        else:
            error = run('model', 'describe', '--provider', 'contract_demo', '--spec', spec, '--strict', code=2)
            assert error['code'] == 'model_validation_failed' and error['details']['required_status'] == 'valid'
            resolution(error['details'], status, reason)
            assert error['details']['model_override'] == result['model_override']
    resolution(run('model', 'describe', '--provider', 'missing', '--spec', RAW), 'unvalidated', 'provider_missing')
    unavailable = run('model', 'describe', '--provider', 'missing', '--spec', RAW, '--strict', code=2)
    assert unavailable['code'] == 'model_validation_failed'
    resolution(unavailable['details'], 'unvalidated', 'provider_missing')
    invalid = run('model', 'describe', '--provider', 'contract_demo', '--spec-file', '-', stdin=b'\xff', code=2)
    assert invalid['code'] == 'invalid_data'

    cases = [('01.01', RAW, 'contract_demo'), ('01.02', 'invalid', 'contract_demo'),
             ('01.03', 'crash', 'contract_demo'), ('01.04', RAW, 'missing'), ('01.05', None, None),
             ('01.06', 'invalid', 'contract_demo')]
    for ident, spec, provider in cases:
        options = ('--model-provider', provider, '--model-spec', spec) if spec is not None else ()
        added = run('add', ident, '--title', ident, *options, readonly=False)
        if spec is not None:
            result = added['model_validation']['results'][0]
            resolution(result, 'unchecked', 'validation_skipped')
    run('remove', '01.06', readonly=False)
    run('done', '01.02', '-m', 'Recorded external completion; not model execution.', readonly=False)
    # Raw reads remain raw, resolved reads can succeed with failed interpretation.
    for ident, status, reason in [('01.01','valid',None), ('01.02','invalid','invalid_model_spec'),
            ('01.03','plugin_error','plugin_exception'), ('01.04','unvalidated','provider_missing'),
            ('01.05','not_applicable','no_override'), ('01.06','invalid','invalid_model_spec')]:
        raw = run('status', ident)
        assert 'model_resolution' not in raw
        result = run('status', ident, '--resolve-model')
        resolution(result, status, reason)
        assert raw['model_override'] == result['model_override']
    inventory = run('status', '--all', '--resolve-model')
    assert len(inventory['items']) == len(cases)
    assert all('model_override' in r and 'model_resolution' in r for r in inventory['items'])
    # Full model-policy reports, including completed and archived entries, survive
    # failure. Unit policy is a separate consumer of the same existing envelope.
    for options in [('--models',), ('--strict-models',), ('--models','--model-scope','all')]:
        error = run('check', *options, code=2)
        report = error['details']['check']['model_check']
        assert error['code'] == 'model_validation_failed' and report['result'] == 'failed'
        assert report['counts']['tasks'] == (6 if 'all' in options else 5)
        assert report['counts']['live_completed'] == 1
        assert len(report['tasks']) == report['counts']['tasks'] and len(report['issues']) >= 3
        assert report['tasks'][1]['complete'] and report['tasks'][1]['model_resolution']['status'] == 'invalid'
    for policy in ('auto', 'required'):
        error = run('edit', '01.01', '--also', '01.05', '--model-provider', 'contract_demo',
                    '--model-spec', 'invalid', '--model-validation', policy, code=2)
        assert error['code'] == 'model_validation_failed' and error['details']['publication'] == 'not-started'
        report = error['details']['model_validation']
        assert not report['accepted'] and report['results'][0]['tasks'] == ['01.01','01.05']
        resolution(report['results'][0], 'invalid', 'invalid_model_spec')
    run('edit', '01.01', '--also', '01.05', '--unit', 'mixed', readonly=False)
    error = run('check', '--single-model-units', code=2)
    assert error['code'] == 'model_validation_failed'
    assert error['details']['check']['model_check']['issues'][0]['code'] == 'single_model_unit_mixed'
    assert 'model_check' not in run('check', '--generated', '--strict-evidence')
    for args in [('model','describe','--provider','contract_demo','--spec','x','--bad'),
                 ('providers','list','--bad'), ('check','--model-scope','all'),
                 ('status','01.01','--resolve-model','--bad')]:
        assert run(*args, code=2)['code'] == 'invalid_arguments'

    original = config.read_bytes()
    config.write_bytes(original+b'\n[providers.settings.contract_demo]\napi_key="AMBIENT-SECRET"\n')
    for args in [('providers','list'), ('status','01.01'), ('model','describe','--provider','contract_demo','--spec','x')]:
        error = run(*args, code=2)
        assert error['code'] == 'provider_configuration_failed' and error['details']['reason'] == 'prohibited_secret_setting'
    config.write_bytes(original)
    # A bad user configuration becomes resolution data in describe; strictness,
    # not a second JSON protocol, turns that complete result into a policy error.
    bad_user = home/'bad.toml'; bad_user.write_text('schema = 1\n[providers]\nunknown_field=true\n')
    opts = ('model','describe','--provider','contract_demo','--spec','x','--user-config',str(bad_user))
    resolution(run(*opts), 'plugin_error', 'invalid_provider_config')
    error = run(*opts, '--strict', code=2)
    assert error['code'] == 'model_validation_failed'
    resolution(error['details'], 'plugin_error', 'invalid_provider_config')
    invalid_trust = home/'invalid-trust'; invalid_trust.mkdir(mode=0o700)
    (invalid_trust/'provider-trust.json').write_text('malformed')
    error = run('providers','list','--trust-store',str(invalid_trust), code=2)
    assert error['code'] == 'provider_trust_failed'

    # Real host interruption while the approved worker is running. The worker
    # announces readiness before the parent sends SIGINT; no timing-based guess.
    def interrupt(args):
        marker.unlink(missing_ok=True)
        before = snapshot(project)
        proc = subprocess.Popen(argv(args), cwd=outside, env=environment, stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
        pid = None
        try:
            deadline = time.monotonic()+30
            while not marker.exists() or not marker.read_text():
                assert proc.poll() is None, proc.communicate()
                if time.monotonic() > deadline: raise TimeoutError('worker did not reach the interruption barrier')
                time.sleep(0.01)
            pid = int(marker.read_text())
            proc.send_signal(signal.SIGINT)
            stdout, stderr = proc.communicate(timeout=30)
            assert proc.returncode == 130, (stdout, stderr)
            error = document(stdout, stderr, code=130, command=args[0])
            assert error['code'] == 'interrupted'
            assert snapshot(project) == before
            try: os.kill(pid, 0)
            except ProcessLookupError: pass
            else: raise AssertionError('worker survived host interruption')
            records.append(dict(kind='interrupt', argv=argv(args), exit_code=proc.returncode,
                                stdout=stdout.decode(), stderr=stderr.decode(), worker_reaped=True))
        finally:
            if proc.poll() is None:
                os.killpg(proc.pid, signal.SIGKILL); proc.communicate(timeout=10)
            marker.unlink(missing_ok=True)
    interrupt(('providers','show','contract_wait','--load'))
    interrupt(('model','describe','--provider','contract_demo','--spec','interrupt'))
    run('add','01.07','--title','Signal fixture','--model-provider','contract_demo','--model-spec','interrupt',readonly=False)
    interrupt(('status','01.07','--resolve-model'))
    interrupt(('check','--models'))
    interrupt(('edit','01.01','--model-provider','contract_demo','--model-spec','interrupt','--model-validation','required'))
    run('remove','01.07',readonly=False)

    def broken_pipe(args, error=False):
        before = snapshot(root)
        read, write = os.pipe(); os.close(read)
        try:
            proc = subprocess.run(argv(args), cwd=outside, env=environment, stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE if error else write, stderr=write if error else subprocess.PIPE, timeout=90)
        finally: os.close(write)
        assert proc.returncode == 0, proc
        assert (proc.stdout if error else proc.stderr) == b'', proc
        assert snapshot(root) == before
        records.append(dict(kind='broken_pipe', argv=argv(args), exit_code=0,
                            closed_stream='stderr' if error else 'stdout', other_stream_empty=True))
    broken_pipe(('model','describe','--provider','contract_demo','--spec','x'*16000))
    broken_pipe(('model','describe','--provider','contract_demo','--spec','invalid','--strict'), error=True)
    broken_pipe(('providers','list'))
    broken_pipe(('providers','show','missing','--load'), error=True)
    broken_pipe(('check','--models'), error=True)
    broken_pipe(('model','describe','--bad'), error=True)
    broken_pipe(('status','01.01','--resolve-model'))
    # Revocation is a separate authority mutation, not task state or completion.
    a = artifacts['contract_demo']
    before = snapshot(project)
    receipt = run('providers','revoke','contract_demo','--candidate',a['identity']['candidate_id'],readonly=False)
    assert receipt['operation'] == 'revoke' and snapshot(project) == before
    failed = run('providers','check','contract_demo',code=2)
    assert failed['code'] in {'provider_trust_failed','provider_selection_failed'}
    return dict(passed=True, commands=sum(r['kind']=='command' for r in records),
                interrupt_checks=sum(r['kind']=='interrupt' for r in records),
                pipe_checks=sum(r['kind']=='broken_pipe' for r in records), records=records,
                single_envelope=True, complete_policy_reports=True, typed_codes=True,
                worker_chatter_isolated=True, readonly_inputs_unchanged=True)

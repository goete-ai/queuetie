"""Isolated host for the 14.08 adversarial matrix (not production code).

Counters wrap real services; they never substitute results. Every worker is the
installed product's bounded worker. No test subreaper or signal policy is applied
here; descendant coverage runs in its own explicitly scoped test supervisor.
"""
from __future__ import annotations
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import sys
import time
from unittest.mock import patch

from provider_runtime_corpus import load_corpus, render, corpus_fingerprint, validate_matrix


def require(condition, detail):
    if not condition:
        raise AssertionError(detail)


def files(root):
    import hashlib
    return {str(p.relative_to(root)): (hashlib.sha256(p.read_bytes()).hexdigest(), p.stat().st_mode & 0o777)
            for p in sorted(Path(root).rglob('*')) if p.is_file() and '__pycache__' not in p.parts}


def setup(root):
    from queuetie.config import Config, DEFAULT_FILES
    from queuetie.provider_configuration import capture_provider_configuration
    from queuetie.provider_artifacts import capture_artifact
    from queuetie.provider_trust import UserTrustStore
    root = Path(root); root.mkdir(mode=0o700, parents=True, exist_ok=False)
    project, home = root/'project', root/'home'
    project.mkdir(mode=0o700); home.mkdir(mode=0o700)
    plugins = project/'plugins'; plugins.mkdir(mode=0o700)
    corpus = load_corpus()
    for row in corpus['cases']:
        content = render(row)
        if content is not None:
            p = plugins/(row['provider']+'.py'); p.write_bytes(content); p.chmod(0o600)
    settings = {'discovery': {'directories':['plugins'], 'include_user':False, 'include_entry_points':False},
                'limits': {'capture_max_bytes':4096},
                'settings': {'qt1408_cancel_parse': {'barrier':str(root/'cancel-ready')}}}
    cfg = Config(project, dict(DEFAULT_FILES), providers=settings)
    cfg.config_file.write_text(cfg.text(), encoding='utf-8')
    captured = capture_provider_configuration(project=Config.load(project), load_user=False)
    disabled = next(c for c in captured.registry(captured.discover()).candidates if c.provider_id == 'qt1408_disabled')
    settings['disabled_candidates'] = [disabled.candidate_id]
    cfg = Config(project, dict(DEFAULT_FILES), providers=settings)
    cfg.config_file.write_text(cfg.text(), encoding='utf-8')
    captured = capture_provider_configuration(project=Config.load(project), load_user=False)
    # Real tracker bytes make the resolution preservation check non-vacuous.
    from contextlib import redirect_stdout, redirect_stderr
    from io import StringIO
    from queuetie.cli import main
    for args in (['init'], ['add','02.01','--title','Captured task definition',
                           '--model-provider','qt1408_healthy','--model-spec',corpus['spec']]):
        out, err = StringIO(), StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(['--root',str(project),*args,'--json'])
        require(code == 0 and not err.getvalue(), ('fixture tracker setup',out.getvalue(),err.getvalue()))
    captured = capture_provider_configuration(project=Config.load(project), load_user=False)
    trust = UserTrustStore(home/'trust', project)
    for candidate in captured.registry(captured.discover()).candidates:
        if candidate.provider_id.startswith('qt1408_') and candidate.provider_id != 'qt1408_untrusted':
            trust.approve(capture_artifact(candidate, project_root=project))
    return corpus, project, home, captured, trust


def run_matrix(root):
    from queuetie import provider_resolution as resolution_module
    from queuetie.provider_resolution import ProviderResolver
    from queuetie.provider_trust import AuthorizedArtifact
    from queuetie.provider_configuration import capture_provider_configuration
    from queuetie.config import Config
    from queuetie.provider_limits import CancellationToken
    from queuetie.provider_invocation import InvocationLimits
    corpus, project, home, cfg, trust = setup(root)
    root = Path(root)
    baseline = files(project)
    calls = {'discover':0,'workers':0}; observations = []
    original_execute, original_discover = AuthorizedArtifact.execute, type(cfg).discover
    def counted_discover(self, *a, **kw):
        calls['discover'] += 1
        return original_discover(self, *a, **kw)
    def counted_execute(self, *a, **kw):
        calls['workers'] += 1
        result = original_execute(self, *a, **kw)
        require(result.pid is not None, 'authorized execution did not start a worker')
        try:
            os.waitpid(result.pid, os.WNOHANG)
        except ChildProcessError:
            reaped = True
        else:
            reaped = False
        observations.append({'pid':result.pid,'leader_reaped':result.cleanup.leader_reaped,
            'direct_child_already_reaped':reaped,'cleanup_errors':list(result.cleanup.errors),
            'stdout_bytes':len(result.stdout),'stderr_bytes':len(result.stderr),
            'capture_limit':result.limits.capture_max_bytes})
        return result
    def delta(old):
        return {k:calls[k]-old[k] for k in calls}
    def descriptors():
        return len(list(Path('/proc/self/fd').iterdir())) if Path('/proc/self/fd').is_dir() else None
    before_fd = descriptors()
    report = {'schema_version':1,'passed':False,'pid':os.getpid(),'origin':resolution_module.__file__,
              'interpreter':sys.executable,'corpus':corpus_fingerprint(),'cases':[]}
    healthy_pair = {'provider':'qt1408_healthy','spec':corpus['spec']}
    with patch.object(type(cfg), 'discover', counted_discover), patch.object(AuthorizedArtifact, 'execute', counted_execute):
        healthy = ProviderResolver(cfg, trust)
        for expected in corpus['cases']:
            old = calls.copy(); first_worker = len(observations)
            pair = {'provider':expected['provider'],'spec':corpus['spec']}
            # Only known blocking fixtures use the tighter deadline; ordinary
            # workers retain their default budget on slow qualification hosts.
            chosen = (capture_provider_configuration(project=Config.load(project), load_user=False,
                       invocation={'limits':{'timeout_seconds':1.5}})
                      if expected['id'] in ('import_hang','parse_hang') else cfg)
            resolver = ProviderResolver(chosen, trust)
            if expected['id'] == 'cancel_parse':
                token = CancellationToken()
                with ThreadPoolExecutor(max_workers=1) as pool:
                    future = pool.submit(resolver.resolve, pair, cancellation=token)
                    deadline = time.monotonic()+15
                    try:
                        while not (root/'cancel-ready').exists() and not future.done():
                            if time.monotonic() >= deadline:
                                raise AssertionError('cancellation fixture did not reach its parse barrier')
                            time.sleep(0.005)
                        require((root/'cancel-ready').exists(), 'worker failed before cancellation barrier')
                    finally:
                        token.cancel()
                    resolved = future.result(timeout=15)
            else:
                resolved = resolver.resolve(pair)
            actual = resolved.resolution
            require((actual.status,actual.reason)==(expected['expected_status'],expected['expected_reason']),
                    (expected['id'], resolved.to_dict()))
            require(actual.model_override==pair, 'raw request changed at failure boundary')
            expected_calls = {'discover':1,'workers':expected['expected_workers']}
            require(delta(old)==expected_calls, (expected['id'],'unexpected work',delta(old)))
            if expected['id'] == 'noise':
                require(resolved.stdout==b'IMPORT\x00\xff\n' and resolved.stderr==b'PARSE\x1b[31m\x00\xff\n', 'noise was lost or mixed')
            row = {'id':expected['id'],'calls':delta(old),'result':resolved.to_dict()}
            old = calls.copy()
            recovery = healthy.resolve(healthy_pair)
            require(recovery.resolution.status=='valid', ('healthy provider poisoned by',expected['id']))
            row.update(healthy_after=recovery.to_dict(),healthy_calls=delta(old),workers=observations[first_worker:])
            report['cases'].append(row)
        old = calls.copy()
        for _ in range(10):
            require(healthy.resolve(None).resolution.status=='not_applicable', 'no-override fast path')
            require(healthy.resolve(healthy_pair,mode='inspect').resolution.status=='unchecked', 'inspect fast path')
            require(healthy.resolve(healthy_pair,mode='skip').resolution.status=='unchecked', 'skip fast path')
        report['fast_paths'] = {'requests':30,'discoveries':delta(old)['discover'],'workers':delta(old)['workers']}
        old = calls.copy()
        scope = healthy.invocation(limits=InvocationLimits(max_entries=2,max_bytes=262144,max_providers=2))
        with scope:
            first = scope.resolve(healthy_pair)
            corrupt = first.to_dict(); corrupt['model_resolution']['description']['raw']='caller mutation'
            for _ in range(63):
                r = scope.resolve(healthy_pair)
                require(r.resolution.description=={'raw':corpus['spec']}, 'cache result alias')
                require(r.provenance['invocation']['cache_hit'], 'repeat was not cached')
            info = scope.cache_info()
        report['bounded_work'] = {'requests':64,'workers':delta(old)['workers'],
            'discoveries':delta(old)['discover'],'hits':info['hits'],'retained_entries':info['entries'],
            'retained_bytes':info['retained_bytes'],'byte_limit':262144,'detached':True,
            'closed_entries':scope.cache_info()['entries']}
        old = calls.copy()
        with healthy.invocation() as scope:
            for _ in range(2):
                r = scope.resolve({'provider':'qt1408_exception','spec':corpus['spec']})
                require(r.resolution.reason=='plugin_exception','failed retry outcome')
                require(scope.cache_info()['entries']==0,'plugin failure was cached')
        report['bounded_work']['failed_retries_workers'] = delta(old)['workers']
    after_fd = descriptors()
    report.update(fd_observation={'available':before_fd is not None,'before':before_fd,'after':after_fd},
                  fixtures_unchanged=files(project)==baseline,tracker_unchanged=files(project)==baseline,
                  passed=True,all_worker_observations=observations,project=str(project),trust_store=str(trust.directory))
    report['passed'] = validate_matrix(report,corpus)
    (root/'matrix-result.json').write_text(json.dumps(report,ensure_ascii=True,indent=2)+'\n',encoding='utf-8')
    require(report['passed'], 'incomplete runtime matrix evidence')
    return report


if __name__ == '__main__':
    print(json.dumps(run_matrix(Path(sys.argv[1])),ensure_ascii=True))

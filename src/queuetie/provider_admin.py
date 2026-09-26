"""Explicit provider administration. No tracker or publication handles are used.

Metadata views read configuration, installation/directory metadata and stored
approval records, never provider source. Recorded selection is a preview, NOT
fresh authorization. Execution independently captures and authorizes the selected
artifact. Only approve/revoke may mutate user authorization state.
"""
from __future__ import annotations

from dataclasses import asdict
import hashlib
import json
import math
from pathlib import Path
import re
import sys

from . import __version__
from .config import CONFIG_NAME, Config, discover_root
from .contract import error_exit_code, report_error, success, write_json
from .errors import TaskError
from .model_overrides import PROVIDER
from .provider_artifacts import ArtifactError, capture_artifact
from .provider_configuration import capture_provider_configuration
from .provider_conformance import ConformanceInputError, check_provider, read_suite
from .provider_json import ResultBoundaryError, encode_json_object
from .provider_registry import CandidateTrust, RegistryInputError, ProviderSelectionError
from .provider_resolution import ProviderResolver
from .provider_trust import UserTrustStore, ProviderTrustError

ADMIN_MAX_BYTES = 1024 * 1024
_CANDIDATE = re.compile(r'(bundled|file|entry_point):[0-9a-f]{64}\Z')
_HEX = re.compile(r'[0-9a-f]{64}\Z')


def _error(reason: str, *, code='invalid_data', category='provider_administration', **details):
    # Callers assign the category at its originating boundary. Reasons are
    # machine-readable diagnostics, never text searched for an English keyword.
    raise TaskError('Provider operation failed: ' + reason, code=code,
                    details={'category': category, 'reason': reason, **details})


def _report(value: dict) -> dict:
    # One bounded detached response. Never truncate a successful administration
    # receipt or expose source bytes/worker chatter as if they were a JSON result.
    return json.loads(encode_json_object(value, max_bytes=ADMIN_MAX_BYTES, max_depth=36))


def _project(args):
    if args.no_project:
        return None
    path = (args.root or discover_root()).resolve()
    if not path.is_dir():
        _error('project_directory_missing', code='invalid_arguments')
    return path if args.root is not None or (path / CONFIG_NAME).exists() or (path / 'TASKS.md').exists() else None


def _store(args, project):
    return (UserTrustStore(args.trust_store, project) if args.trust_store is not None else
            UserTrustStore.from_user_environment(project_root=project))


def _configuration(args, project):
    discovery = {}
    if args.provider_directory is not None:
        discovery['directories'] = args.provider_directory
    if args.no_entry_points:
        discovery['include_entry_points'] = False
    if args.no_user_directory:
        discovery['include_user'] = False
    invocation = {'discovery': discovery}
    if getattr(args, 'candidate', None) and getattr(args, 'provider', None):
        invocation['bindings'] = {args.provider: args.candidate}
    return capture_provider_configuration(project=Config.load(project) if project is not None else None,
        user_config_path=args.user_config, load_user=not args.no_user_config, invocation=invocation)


def _worker_data(worker):
    return {'pid': worker.pid, 'exit_code': worker.returncode, 'phase': worker.phase,
            'limits': asdict(worker.limits) if worker.limits else None,
            'cleanup': (asdict(worker.cleanup) | {'errors': list(worker.cleanup.errors)}) if worker.cleanup else None,
            'stdout': {'bytes': len(worker.stdout), 'sha256': hashlib.sha256(worker.stdout).hexdigest(),
                       'truncated': worker.stdout_truncated, 'complete': worker.stdout_complete},
            'stderr': {'bytes': len(worker.stderr), 'sha256': hashlib.sha256(worker.stderr).hexdigest(),
                       'truncated': worker.stderr_truncated, 'complete': worker.stderr_complete}}


class ProviderAdministration:
    """Host-side data operations. Creating this object does no discovery or imports."""
    def __init__(self, configuration, store):
        self.resolver = ProviderResolver(configuration, store)  # validates context alignment
        self.configuration, self.store = configuration, store

    def metadata(self, provider=None):
        cfg = self.configuration
        cfg.assert_current()
        discovery = cfg.discover()
        registry = cfg.registry(discovery)
        state = self.store.snapshot()
        root = cfg.file_locations.project_root
        pins = {key: pin for key, pin in state['approvals'].items()
                if pin['artifact']['identity']['project_root'] == root}
        by_candidate = {pin['artifact']['identity']['candidate_id']: (key, pin) for key, pin in pins.items()}
        assertions, observations = [], {}
        for candidate in registry.candidates:
            cid = candidate.candidate_id
            pin = by_candidate.get(cid)
            directory = state['directories'].get(candidate.as_dict()['candidate']['root'])
            status, key = ('bundled_installation' if candidate.source == 'bundled' else 'untrusted'), None
            if candidate.source != 'bundled' and pin:
                key, record = pin
                status = 'revoked' if record['revoked'] else 'pinned_recorded'
                if not record['revoked']:
                    assertions.append(CandidateTrust(candidate.provider_id, cid, 'pinned_artifact'))
            elif candidate.source == 'file' and directory is not None:
                path = Path(candidate.as_dict()['candidate']['root'])
                project_overlap = root is not None and (path.is_relative_to(root) or Path(root).is_relative_to(path))
                status = 'directory_revoked' if directory['revoked'] else ('project_directory_forbidden' if project_overlap else 'directory_recorded')
                if status == 'directory_recorded':
                    assertions.append(CandidateTrust(candidate.provider_id, cid, 'user_directory'))
            observations[cid] = dict(state=status, approval_key=key, verification='not_checked')
        # Keep absent approved registrations so preview cannot silently fall back.
        known = {c.candidate_id for c in registry.candidates}
        for pin in pins.values():
            ident = pin['artifact']['identity']
            if not pin['revoked'] and ident['candidate_id'] not in known:
                assertions.append(CandidateTrust(ident['provider'], ident['candidate_id'], 'pinned_artifact'))
        registry = cfg.registry(discovery, trust_assertions=tuple(assertions))
        providers = sorted({c.provider_id for c in registry.candidates} | {b.provider_id for b in registry.bindings}
                           | {pin['artifact']['identity']['provider'] for pin in pins.values()})
        if provider is not None:
            providers = [provider]
        selections = {p: registry.inspect_provider(p) for p in providers}
        rows = []
        for candidate in registry.candidates:
            if provider is not None and candidate.provider_id != provider:
                continue
            row = candidate.as_dict()
            selected = selections[candidate.provider_id]['selected']
            selected_id = selected['candidate']['candidate_id'] if selected else None
            binding = next((b.candidate_id for b in registry.bindings if b.provider_id == candidate.provider_id), None)
            row.update(trust_observation=observations[candidate.candidate_id],
                       selected_preview=selected_id == candidate.candidate_id,
                       bound=binding == candidate.candidate_id)
            rows.append(row)
        approvals = []
        for key, pin in sorted(pins.items()):
            ident = pin['artifact']['identity']
            if provider is None or provider == ident['provider']:
                approvals.append(dict(key=key, provider=ident['provider'], candidate_id=ident['candidate_id'],
                    project_root=ident['project_root'], root=ident['root'], fingerprint=pin['artifact']['fingerprint'],
                    revoked=pin['revoked'], verification='not_checked', present=ident['candidate_id'] in known))
        cfg.assert_current()
        return _report(dict(schema_version=1, operation='list' if provider is None else 'show',
            metadata_only=True, selection_is_preview=True, trust_verified=False,
            interpreter={'executable': sys.executable, 'version': sys.version, 'prefix': sys.prefix,
                         'base_prefix': sys.base_prefix, 'queuetie_version': __version__},
            configuration={'fingerprint': cfg.fingerprint, 'capture_fingerprint': cfg.capture_fingerprint,
                           'sources': [s.as_dict() for s in cfg.sources]},
            trust_store=str(self.store.directory), project_root=root,
            discovery=discovery.as_dict(), candidates=rows, providers=selections, approvals=approvals,
            directory_policies=[dict(path=path, revoked=rule['revoked'], device=rule['device'], inode=rule['inode'],
                                     verification='not_checked') for path, rule in sorted(state['directories'].items())]))

    def review(self, provider, candidate_id):
        """Capture explicitly addressed files without imports or implicit approval."""
        cfg = self.configuration
        cfg.assert_current()
        registry = cfg.registry(cfg.discover())
        matches = [c for c in registry.candidates if c.provider_id == provider and
                   (candidate_id is None or c.candidate_id == candidate_id)]
        if len(matches) != 1:
            _error('review_requires_one_candidate', code='provider_selection_failed', candidates=[c.as_dict() for c in matches])
        artifact = capture_artifact(matches[0], project_root=cfg.file_locations.project_root)
        cfg.assert_current()
        return artifact

    def load(self, provider, *, suite=None, repeats=2, timeout=60.0):
        cfg = self.configuration
        # Preparation always performs fresh authorization, never the recorded
        # trust assertions used solely for metadata preview above.
        selection, authorized, assessments = self.resolver.prepare_provider(provider)
        cfg.assert_current()
        if suite is None:
            worker = authorized.inspect(user_limits=cfg.limits)
            data = dict(inspection=worker.inspection.to_dict(), worker=_worker_data(worker),
                        passed=worker.inspection.status == 'loaded', conformance=None,
                        check_scope='interface_only')
        else:
            checked = check_provider(authorized, suite, repeats=repeats, timeout_seconds=timeout,
                                     user_limits=cfg.limits)
            data = dict(passed=checked.passed, conformance=checked.to_dict(), check_scope='conformance',
                        inspection=None, worker=None)
        authorized.recheck()
        cfg.assert_current()
        return _report(dict(schema_version=1, provider=provider, metadata_only=False,
            selection=selection.as_dict(), assessments=assessments,
            artifact=authorized.artifact.as_dict(),
            authorization={'scope': authorized.decision.scope, 'trusted': True,
                           'fingerprint': authorized.decision.artifact_fingerprint},
            configuration_fingerprint=cfg.fingerprint, configuration_capture_fingerprint=cfg.capture_fingerprint,
            **data))


def _validate_args(args, parser):
    action = args.provider_action
    provider, candidate = getattr(args, 'provider', None), getattr(args, 'candidate', None)
    if args.include_optional:
        parser.error('--include-optional does not apply to provider administration')
    if args.no_project and args.root is not None:
        parser.error('--no-project cannot be combined with --root')
    if args.no_user_config and args.user_config is not None:
        parser.error('--no-user-config cannot be combined with --user-config')
    if provider is not None and PROVIDER.fullmatch(provider) is None:
        parser.error('expected a native lowercase provider identifier')
    if candidate is not None and _CANDIDATE.fullmatch(candidate) is None:
        parser.error('--candidate requires an exact listed candidate ID')
    if action == 'check':
        if args.suite is None and (args.repeats is not None or args.timeout is not None):
            parser.error('--repeats and --timeout require --suite')
        if args.timeout is not None and (not math.isfinite(args.timeout) or not 0 < args.timeout <= 300):
            parser.error('--timeout must be finite, positive, and at most 300 seconds')
    if action in {'approve', 'revoke'}:
        directory = args.trust_directory
        key = getattr(args, 'approval', None)
        digest = getattr(args, 'fingerprint', None)
        if directory is not None:
            if provider is not None or candidate is not None or key is not None or digest is not None:
                parser.error('--trust-directory is a separate policy scope, not an artifact operation')
        elif key is not None:
            if _HEX.fullmatch(key) is None or provider is not None or candidate is not None:
                parser.error('--approval requires one listed key, without provider/candidate')
        elif provider is None or candidate is None:
            parser.error('artifact operations require both PROVIDER and --candidate')
        if action == 'approve' and directory is None and (digest is None or _HEX.fullmatch(digest) is None):
            parser.error('approval requires the exact --fingerprint from show --review')
        if action == 'revoke' or directory is not None:
            if any((args.provider_directory is not None, args.user_config is not None,
                    args.no_user_config, args.no_user_directory, args.no_entry_points)):
                parser.error('stored-record/directory trust operations do not read discovery or provider configuration')


def _operate(args):
    project = _project(args)
    store = _store(args, project)
    action = args.provider_action
    if action in {'approve', 'revoke'} and args.trust_directory is not None:
        path = args.trust_directory
        # Do not resolve through symlinks. The store owns no-follow verification.
        result = store.trust_directory(path) if action == 'approve' else store.revoke_directory(path)
        return _report(dict(operation=action, scope='user_directory', directory=str(path),
            trust_store=str(store.directory), result=result,
            notice='Explicit broad directory policy; not a content fingerprint or a sandbox.'))
    if action == 'revoke':
        state = store.snapshot()
        key = args.approval
        if key is None:
            keys = [k for k, pin in state['approvals'].items()
                    if pin['artifact']['identity']['provider'] == args.provider
                    and pin['artifact']['identity']['candidate_id'] == args.candidate
                    and pin['artifact']['identity']['project_root'] == (str(project) if project is not None else None)]
            if len(keys) != 1:
                _error('approval_missing', code='provider_trust_failed')
            key = keys[0]
        pin = state['approvals'].get(key)
        if pin is None:
            _error('approval_missing', code='provider_trust_failed')
        receipt = _report(dict(operation='revoke', scope='pinned_artifact', approval_key=key,
                          artifact=pin['artifact'], trust_store=str(store.directory)))
        receipt['result'] = store.revoke_approval(key, expected_fingerprint=receipt['artifact']['fingerprint'])
        return receipt
    # Parse the full corpus before any potential worker execution.
    suite = read_suite(args.suite) if action == 'check' and args.suite is not None else None
    if suite is not None and suite.provider != args.provider:
        _error('suite_provider_mismatch')
    cfg = _configuration(args, project)
    admin = ProviderAdministration(cfg, store)
    if action == 'list':
        result = admin.metadata(args.provider)
        result['operation'] = 'list'
        return result
    if action == 'show' and not args.load:
        if args.review:
            artifact = admin.review(args.provider, args.candidate)
            return _report(dict(operation='show', provider=args.provider, scope='artifact_review',
                metadata_only=False, code_executed=False, approved=False, artifact=artifact.as_dict()))
        return admin.metadata(args.provider)
    if action == 'approve':
        artifact = admin.review(args.provider, args.candidate)
        if artifact.fingerprint != args.fingerprint:
            _error('reviewed_fingerprint_changed', code='conflict')
        # Validate/size-check the receipt before making a persistent decision.
        receipt = _report(dict(operation='approve', scope='pinned_artifact', artifact=artifact.as_dict(),
                               trust_store=str(store.directory)))
        cfg.assert_current()
        receipt['result'] = store.approve(artifact)
        return receipt
    result = admin.load(args.provider, suite=suite,
                        repeats=getattr(args, 'repeats', None) or 2,
                        timeout=getattr(args, 'timeout', None) or 60.0)
    result['operation'] = action
    if not result['passed']:
        _error('provider_check_failed' if action == 'check' else 'provider_load_failed',
               code='provider_plugin_failed', report=result)
    return result


def _human(data):
    if 'candidates' in data:
        print(f"Providers: {len(data['candidates'])} candidates. Selection is a metadata preview, not authorization.")
        print('Interpreter:', json.dumps(data['interpreter']['executable'], ensure_ascii=True))
        for row in data['candidates']:
            c = row['candidate']
            print('  ' + json.dumps(c['provider_id'], ensure_ascii=True) + '  ' + c['candidate_id'] +
                  '  ' + c['source'] + '  ' + row['trust_observation']['state'] +
                  ('  disabled' if row['disabled'] else '') + ('  selected-preview' if row['selected_preview'] else ''))
        if not data['candidates']:
            print('No matching provider candidates.')
    # Full structured detail is ASCII-safe: no terminal escapes, bidi or partial
    # strings that could disguise the scope of an approval/revocation.
    print(json.dumps(data, ensure_ascii=True, allow_nan=False, indent=2))


def run_cli(args, parser):
    _validate_args(args, parser)
    try:
        result = _operate(args)
        if args.json:
            write_json(success('providers', result))
        else:
            _human(result)
        return 0
    except KeyboardInterrupt:
        error = TaskError('Provider operation interrupted; review user trust state before retrying.', code='interrupted')
        code = 130
    except BrokenPipeError:
        return 0
    except TaskError as caught:
        error, code = caught, error_exit_code(caught)
    except (ArtifactError, ProviderTrustError, ConformanceInputError, RegistryInputError, ResultBoundaryError) as caught:
        # Exception *types* select the failure class; their typed reason code
        # is retained separately. Corpus/host-report structural errors remain
        # invalid_data rather than pretending a provider was executed.
        categories = ((ProviderTrustError, 'provider_trust_failed'),
                      (ArtifactError, 'provider_artifact_failed'),
                      (RegistryInputError, 'provider_configuration_failed'))
        category = next((value for kind, value in categories if isinstance(caught, kind)), 'invalid_data')
        reason = caught.code
        error = TaskError('Provider operation failed: ' + reason, code=category,
                          details={'category': 'provider_administration', 'reason': reason})
        code = 2
    except ProviderSelectionError as caught:
        error = TaskError('Provider selection failed: ' + caught.code, code='provider_selection_failed',
                          details={'category': 'provider_selection', 'reason': caught.code, 'selection': caught.as_dict()})
        code = 2
    except UnicodeError:
        error = TaskError('Provider input is not valid Unicode.', code='invalid_data',
                          details={'category': 'provider_administration', 'reason': 'invalid_unicode'})
        code = 2
    except OSError:
        error = TaskError('Provider filesystem or output operation failed.', code='io_error',
                          details={'category': 'provider_administration', 'reason': 'io_error'})
        code = 2
    report_error('providers', error, json_mode=args.json, exit_code=code)
    if not args.json:
        if error.details:
            print(json.dumps(error.details, ensure_ascii=True, indent=2), file=sys.stderr)
    return code

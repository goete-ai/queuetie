"""Command-scoped provider policy for explicit model authoring (16.01).

Used through the existing unlocked model-publication hook. Constructing a hook
and explicitly skipping validation do not import provider services. Reports are
command observations, never task metadata or execution evidence. Accepted attempts
return a host-only receipt for non-executing checks at the publication boundary.
"""
from __future__ import annotations

from copy import deepcopy
import json

from .config import Config
from .errors import TaskError, require
from .model_publication import ModelProposal

POLICIES = ('auto', 'required', 'skip')
_UNAVAILABLE = frozenset({'provider_missing', 'provider_disabled', 'provider_untrusted'})


def accepts(policy: str, status: str, reason: str | None) -> bool:
    """Fail closed on inappropriate or unknown outcomes, not message text."""
    require(type(policy) is str and policy in POLICIES, 'invalid model validation policy',
            code='invalid_arguments')
    if policy == 'skip':
        return status == 'unchecked' and reason == 'validation_skipped'
    return status == 'valid' or (policy == 'auto' and status == 'unvalidated' and reason in _UNAVAILABLE)


def _unchecked(request: dict) -> dict:
    # Same data shape as ModelResolution, without importing optional providers.
    return {'model_override': deepcopy(request), 'model_resolution': {
        'status': 'unchecked', 'reason': 'validation_skipped', 'validation_scope': 'local',
        'plugin': None, 'description_schema': None, 'description': None,
        'diagnostics': [], 'provenance': None}}


class ModelAuthoringValidation:
    """One proposal -> one transient report; inject into add/edit's model hook.

    Repeated pairs are evaluated once per proposal and refer to all addressed
    canonical IDs in input order. The hook never receives a writable tracker.
    Explicit/project skip bypasses user policy I/O (it cannot affect this choice)
    and all provider work. A user-default skip is discovered by configuration
    capture only; it still never opens trust, discovers candidates or runs code.
    """
    def __init__(self, policy: str | None = None):
        require(policy is None or type(policy) is str and policy in POLICIES,
                'invalid model validation policy', code='invalid_arguments')
        self.requested_policy = policy
        self._report = None

    @property
    def report(self) -> dict | None:
        return None if self._report is None else json.loads(self._report)

    def __call__(self, proposal: ModelProposal):
        require(type(proposal) is ModelProposal and bool(proposal.requests),
                'model authoring requires a complete proposal', code='invalid_arguments')
        require(self._report is None, 'model authoring validation was already used', code='invalid_arguments')
        project = Config.load(proposal.root)
        require(project.raw == proposal.config, 'project configuration changed before model validation; retry',
                code='conflict')
        setting = project.providers.as_dict().get('authoring_policy')
        policy = self.requested_policy if self.requested_policy is not None else setting
        origin = 'invocation' if self.requested_policy is not None else 'project'
        configuration = None
        store = None
        if policy != 'skip':
            from .provider_configuration import capture_provider_configuration
            configuration = capture_provider_configuration(project=project,
                invocation={} if self.requested_policy is None else {'authoring_policy': self.requested_policy})
            policy = configuration.authoring_policy
            origin = configuration.as_dict()['origins']['authoring_policy']

        groups = {}
        for row in proposal.requests:
            groups.setdefault((row.provider, row.spec), []).append(row.task)
        results = []
        if policy == 'skip':
            for (provider, spec), tasks in groups.items():
                results.append({'tasks': tasks, **_unchecked({'provider': provider, 'spec': spec})})
        else:
            from .provider_resolution import ProviderResolver, ProviderResolution
            from .provider_results import ModelResolution
            from .provider_api import Diagnostic
            from .provider_trust import UserTrustStore, ProviderTrustError
            try:
                store = UserTrustStore.from_user_environment(project_root=proposal.root)
            except ProviderTrustError as error:
                # Never bypass a broken authority context, even for auto mode.
                for (provider, spec), tasks in groups.items():
                    failed = ModelResolution(model_override={'provider': provider, 'spec': spec},
                        status='plugin_error', reason='provider_trust_error',
                        diagnostics=(Diagnostic(error.code, 'Provider authorization context is unavailable.'),))
                    results.append({'tasks': tasks, **ProviderResolution(failed).to_dict()})
            else:
                with ProviderResolver(configuration, store).invocation() as invocation:
                    for (provider, spec), tasks in groups.items():
                        value = invocation.resolve({'provider': provider, 'spec': spec})
                        results.append({'tasks': tasks, **value.to_dict()})
        if configuration is not None:
            configuration.assert_current()
        accepted = all(accepts(policy, row['model_resolution']['status'],
                               row['model_resolution']['reason']) for row in results)
        report = dict(policy=policy, policy_source=origin, accepted=accepted, results=results)
        self._report = json.dumps(report, ensure_ascii=True, allow_nan=False)
        if not accepted:
            raise TaskError('model validation policy rejected the proposed override; no task changes were published',
                code='model_validation_failed', details={'model_validation': self.report, 'publication': 'not-started'})
        if configuration is not None:
            from .provider_publication import ProviderPublicationReceipt
            return ProviderPublicationReceipt.capture(proposal, configuration, store, self.report)
        # Explicit/project skip retains the provider-free publication seam.
        return None


def human_validation(report: dict) -> list[str]:
    """Safe command-only explanation; never print incidental provider output."""
    lines = []
    for result in report['results']:
        value = result['model_resolution']
        label = 'Warning: ' if value['status'] == 'unvalidated' else ''
        # Quote all dynamic text, including plugin-owned diagnostics, reversibly.
        tasks = ', '.join(result['tasks'])  # canonical IDs, validated by the tracker
        reason = '' if value['reason'] is None else ' (' + json.dumps(value['reason'], ensure_ascii=True) + ')'
        lines.append(f"{label}Model validation [{report['policy']}] for {tasks}: {value['status']}{reason}.")
        for diagnostic in value['diagnostics']:
            lines.append('  ' + diagnostic['severity'] + ' ' + json.dumps(diagnostic['code'], ensure_ascii=True)
                         + ': ' + json.dumps(diagnostic['message'], ensure_ascii=True))
    return lines

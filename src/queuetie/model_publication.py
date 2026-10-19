"""Internal, provider-free staging seam for native model authoring.

A hook receives immutable proposed requests after full graph validation and runs
outside both reader and writer locks. A later locked rebuild checks the reviewed
fields and identities while retaining unrelated edits. The optional host-only
provider receipt extends this seam without invoking hooks or workers while the
publisher holds its writer lock.
"""
from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
from typing import Callable, TYPE_CHECKING

if TYPE_CHECKING:
    from .provider_publication import ProviderPublicationReceipt

from .errors import TaskError, require


def _reference_signature(tracker, token):
    canonical = tracker.resolve_reference(token)
    from .references import parse, inspect
    return json.dumps(inspect(tracker, canonical), sort_keys=True) if parse(canonical) else canonical


def _field_signature(tracker, ident, fields):
    task = tracker.tasks.get(ident)
    if task is None:
        return None
    values = {field: getattr(task, field) if field in {'title', 'description', 'disposition'}
              else task.metadata.get(field) for field in fields}
    # A remove/restore or complete/reopen cycle must not look like an unchanged
    # target merely because the requested field returned to its original value.
    # A disposition change alters the addressed task's planning context even
    # when the model pair being edited did not change. Missing/explicit planned
    # remain equivalent; unrelated edits retain their field-scoped behavior.
    values.update(complete=task.done, disposition=task.disposition,
                  completions=tracker.state.get('completions', {}).get(ident, []),
                  lifecycle=[e for e in tracker.state.get('lifecycle', []) if ident in e['tasks']])
    return json.dumps(values, sort_keys=True, ensure_ascii=True, separators=(',', ':'))


@dataclass(frozen=True)
class ModelPublicationRevision:
    """Optimistic target/field guard, never a writable Tracker or a stored receipt."""
    root: Path
    operation: str
    targets: tuple[str, ...]
    config: bytes | None
    policy: bytes | None
    fields: tuple[str, ...]
    signatures: tuple[tuple[str, str | None], ...]
    references: tuple[tuple[str, str, str], ...]
    candidate: str | None = None

    @classmethod
    def capture(cls, tracker, *, operation, targets=(), fields=(), references=(), candidate=None):
        resolved = tuple(tracker.resolve_id(i) for i in targets)
        require(len(set(resolved)) == len(resolved), 'duplicate edit target through alias', code='invalid_arguments')
        for ident in resolved:
            require(ident in tracker.tasks, f'{ident}: model edit requires a live task',
                    code='conflict' if ident in tracker.state.get('removed', {}) else 'unknown_identity')
        bindings = [('task', token, ident) for token, ident in zip(targets, resolved)]
        bindings.extend(('reference', token, _reference_signature(tracker, token)) for token in references)
        fields = tuple(sorted(fields))
        return cls(tracker.root, operation, tuple(targets), tracker.config.raw, tracker.policy_bytes,
                   fields, tuple((ident, _field_signature(tracker, ident, fields)) for ident in resolved),
                   tuple(bindings), candidate)

    def validate(self, tracker, *, operation, targets=()):
        require((tracker.root, operation, tuple(targets)) == (self.root, self.operation, self.targets),
                'model publication revision belongs to a different operation or target', code='conflict')
        require((tracker.config.raw, tracker.policy_bytes) == (self.config, self.policy),
                'project configuration or policy changed during model authoring; review and retry', code='conflict')
        for kind, token, expected in self.references:
            try:
                actual = tracker.resolve_id(token) if kind == 'task' else _reference_signature(tracker, token)
            except TaskError:
                actual = None
            require(actual == expected, f'{token}: reference changed during model authoring; review and retry',
                    code='conflict', details={'reference': token, 'expected': expected, 'actual': actual})
        for ident, signature in self.signatures:
            require(_field_signature(tracker, ident, self.fields) == signature,
                    f'{ident}: edited fields or task lifecycle changed during model authoring; review and retry',
                    code='conflict', details={'task': ident, 'fields': list(self.fields)})
        if self.candidate is not None:
            require(self.candidate not in tracker.tasks and self.candidate not in tracker.state.get('removed', {}),
                    f'{self.candidate}: prepared add candidate was taken; review and retry', code='conflict',
                    details={'candidate_id': self.candidate, 'publication': 'not-started'})


@dataclass(frozen=True)
class ProposedModelRequest:
    task: str
    provider: str
    spec: str


@dataclass(frozen=True)
class ModelProposal:
    """Only these immutable inputs may inform the hook's model interpretation.

    The task IDs identify the proposed requests, not mutable task objects. No
    catalogue/state handle or publisher is given to the hook. The provider
    integration additionally binds its own code, trust and dependency snapshots.
    """
    root: Path
    operation: str
    config: bytes | None
    policy: bytes | None
    requests: tuple[ProposedModelRequest, ...]

    @classmethod
    def capture(cls, tracker, operation, ids):
        return cls(tracker.root, operation, tracker.config.raw, tracker.policy_bytes,
                   tuple(ProposedModelRequest(i, **tracker.tasks[i].metadata['model_override']) for i in ids))


ModelPrepublicationHook = Callable[[ModelProposal], "ProviderPublicationReceipt | None"]


def run_model_prepublication(hook: ModelPrepublicationHook, proposal: ModelProposal):
    """Run unlocked, accepting None or the concrete host-only provider receipt.

    Arbitrary callback objects are never carried into the locked publisher.
    Ordinary provider-free hooks retain their existing None return contract.
    """
    require(callable(hook), 'model pre-publication hook must be callable', code='invalid_arguments')
    result = hook(proposal)
    if result is not None:
        from .provider_publication import ProviderPublicationReceipt
        require(type(result) is ProviderPublicationReceipt,
                'model pre-publication hook must return None or a host provider receipt', code='invalid_data')
        require(result.proposal == proposal, 'model validation receipt belongs to another proposal', code='conflict',
                details={'publication': 'not-started'})
    return result

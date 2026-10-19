"""Read-only human projection of a composed transfer report.

No public command grammar lives here. Both accepted and incomplete proposals
use the same report. Values are complete and JSON-escaped (including controls,
bidi characters and newlines); rendering cannot execute provider work or reserve
an operation identity.
"""
from __future__ import annotations

import json


def human_transfer(report: dict) -> str:
    """Render all reviewed effects without mutating or abbreviating the report."""
    preview = report.get('dry_run', True)
    status = ('explicit decisions required' if not report['can_apply'] else
              'already applied' if report.get('already_applied') else
              'no change' if not report['changed'] else
              'ready to apply' if preview else 'applied')
    lines = ['Milestone reorganization' if 'delivery' in report else 'Sequence transfer', 'Status: ' + status,
             'No completion evidence is created. Earlier completion records are preserved.']
    if preview:
        lines.append('This preview reserves no identity; application revalidates its inputs.')
    fields = (
        ('request', 'Explicit request'),
        ('revision', 'Reviewed revision'),
        ('operation_id', 'Retained operation identity'),
        ('effects_basis', 'Effect evidence basis'),
        ('memberships', 'Membership before and after'),
        ('sequences', 'Sequence generations'),
        ('delivery', 'Milestone ownership, obligations and acceptance closure'),
        ('planning_changes', 'Planning dispositions'),
        ('planning_context', 'Planning definition and eligibility context'),
        ('required_actions', 'Required companion actions'),
        ('associated_actions', 'Explicitly approved companion actions'),
        ('missing_actions', 'Missing explicit actions'),
        ('unexpected_actions', 'Unexpected explicit actions'),
        ('action_context', 'Captured companion effects'),
        ('correction_reason', 'Reopen rationale'),
        ('target_contexts', 'Target relationship context'),
        ('preserved_definitions', 'Preserved definitions and model overrides'),
        ('gate_effects', 'Gate acceptance effects'),
        ('dependency_changes', 'Effective dependency changes'),
        ('completed_impact', 'Completed work and dependency witnesses'),
        ('completed_prefixes', 'Completed prefixes'),
        ('current_selection', 'Selection eligibility'),
        ('fields', 'Definition changes'),
        ('eligibility_changes', 'Eligibility changes'),
        ('files', 'Affected files'),
        ('catalogue_diff', 'Exact catalogue diff'),
    )
    for key, title in fields:
        if key in report:
            lines.extend((title + ':', json.dumps(report[key], ensure_ascii=True, indent=2)))
    return '\n'.join(lines) + '\n'

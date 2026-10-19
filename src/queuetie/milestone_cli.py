"""Thin native CLI adapter for the shared milestone operations."""
from __future__ import annotations

import json

from .contract import success, write_json
from .milestone_ops import change_milestone
from .tracker import Tracker


def validate_arguments(args, parser):
    milestone = getattr(args, 'milestone', False)
    if not milestone:
        if any(getattr(args, key, None) is not None for key in ('gate', 'ownership', 'expected_revision')) or getattr(args, 'convert_gate', False):
            # Other command families own their own expected-revision operands.
            if args.command in {'add', 'edit'}:
                parser.error('--gate, --convert-gate, --ownership and --expected-revision require --milestone')
        if getattr(args, 'sequence', False) and getattr(args, 'in_milestone', None) is not None:
            parser.error('--in-milestone assigns tasks, not sequence containers')
        if getattr(args, 'in_milestone', None) is not None and getattr(args, 'disposition', None) in {'unplanned', 'rejected'}:
            parser.error('off-plan capture cannot use --in-milestone')
        return
    if getattr(args, 'sequence', False) or getattr(args, 'include_optional', False):
        parser.error('--milestone cannot combine with --sequence or --include-optional')
    if args.command == 'status':
        flags = ('tree', 'all', 'review', 'rejected', 'id', 'dependencies', 'history', 'impact', 'context', 'resolve_model')
        values = ('search', 'state', 'disposition', 'parent', 'group', 'label', 'model_provider', 'has_model',
                  'min_priority', 'max_priority', 'sort', 'limit', 'offset')
        if any(getattr(args, key, False) for key in flags) or any(getattr(args, key, None) is not None for key in values):
            parser.error('status --milestone accepts only an optional milestone ID, --root and --json')
    else:
        if not args.task:
            parser.error('--milestone requires a milestone ID')
        forbidden = ('priority', 'unit', 'labels', 'aliases', 'in_sequence', 'in_milestone', 'group', 'parent',
                     'model_provider', 'model_spec', 'model_spec_file', 'model_validation', 'disposition', 'reason', 'reason_file')
        flags = ('editor', 'reason_editor', 'clear_model', 'clear_unit', 'clear_parent', 'also')
        if any(getattr(args, key, None) is not None for key in forbidden) or any(getattr(args, key, False) for key in flags):
            parser.error('milestone fields are title, description, items, gate, explicit gate requires/after, conversion and ownership policy')


def run_cli(root, args):
    if args.command == 'status':
        result = Tracker(root).milestone_status(args.task)
    else:
        _, result = change_milestone(root, args.command, args.task, title=args.title,
            description=args.description, description_file=args.description_file, items=args.items,
            gate=args.gate, convert_gate=args.convert_gate, requires=args.requires, after=args.after,
            ownership=args.ownership, dry_run=args.dry_run, expected_revision=args.expected_revision)
    if args.json:
        write_json(success(args.command, result))
    else:
        # Authored descriptions, titles and paths are escaped in full, including
        # terminal controls and bidi text; no provider discovery or execution.
        print(json.dumps(result, indent=2, ensure_ascii=True))
    return 0

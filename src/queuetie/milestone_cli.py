"""Thin native CLI adapter for the shared milestone operations."""
from __future__ import annotations

import json

from .contract import success, write_json
from .milestone_ops import change_milestone
from .tracker import Tracker


def validate_arguments(args, parser):
    milestone = getattr(args, 'milestone', False)
    release = getattr(args, 'release', False)
    delivery = getattr(args, 'delivery', False)
    if sum((milestone, release, delivery, getattr(args, 'sequence', False))) > 1:
        parser.error('choose one task, sequence, milestone, release or delivery view')
    if getattr(args, 'commitments_file', None) is not None and not release:
        parser.error('--commitments-file requires --release')
    if release and (getattr(args, 'ownership', None) is not None or getattr(args, 'items', None) is not None):
        parser.error('release uses --commitments-file; ownership and items belong to milestones')
    if release and getattr(args, 'description_file', None) == '-' and getattr(args, 'commitments_file', None) == '-':
        parser.error('description and commitments cannot share stdin')
    if delivery and getattr(args, 'task', None):
        parser.error('--delivery is a project view; address --milestone or --release for one scope')
    milestone = milestone or release or delivery
    if not milestone:
        creation_review = args.command == 'add' and getattr(args, 'disposition', None) == 'rejected' and not getattr(args, 'sequence', False)
        if (any(getattr(args, key, None) is not None for key in ('gate', 'ownership')) or
                getattr(args, 'expected_revision', None) is not None and not creation_review or getattr(args, 'convert_gate', False)):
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
        flags = ('tree', 'all', 'labels', 'review', 'rejected', 'id', 'dependencies', 'history', 'impact', 'context', 'resolve_model')
        if any(getattr(args, key, False) for key in flags):
            parser.error('delivery scope views accept inventory filters, not task history/tree/context modes')
    else:
        if not args.task:
            parser.error('--milestone requires a milestone ID')
        forbidden = ('priority', 'unit', 'labels', 'add_labels', 'remove_labels', 'aliases', 'in_sequence', 'in_milestone', 'group', 'parent',
                     'model_provider', 'model_spec', 'model_spec_file', 'model_validation', 'disposition', 'reason', 'reason_file', 'test_guidance')
        flags = ('clear_test_guidance', 'editor', 'reason_editor', 'clear_model', 'clear_unit', 'clear_parent', 'also')
        if any(getattr(args, key, None) is not None for key in forbidden) or any(getattr(args, key, False) for key in flags):
            parser.error('milestone fields are title, description, items, gate, explicit gate requires/after, start barriers, conversion and ownership policy')


def run_cli(root, args):
    if args.command == 'status':
        names = dict(search='search', state='states', disposition='dispositions', parent='parents', group='groups',
                     label='labels', label_mode='label_mode', model_provider='providers', has_model='has_model', min_priority='min_priority',
                     max_priority='max_priority', sort='sort', limit='limit', offset='offset')
        filters = {dest:getattr(args, key) for key,dest in names.items() if getattr(args,key,None) is not None}
        if getattr(args, 'blocker_detail', None) is not None:
            filters['blocker_detail'] = args.blocker_detail
        tracker = Tracker(root)
        result = (tracker.delivery_status(**filters) if getattr(args,'delivery',False) else
                  tracker.release_status(args.task,**filters) if getattr(args,'release',False) else
                  tracker.milestone_status(args.task,**filters))
    elif getattr(args, 'release', False):
        from .release_ops import change_release
        _, result = change_release(root,args.command,args.task,title=args.title,description=args.description,
            description_file=args.description_file,commitments_file=args.commitments_file,gate=args.gate,
            convert_gate=args.convert_gate,requires=args.requires,after=args.after,dry_run=args.dry_run,
            expected_revision=args.expected_revision,start_requires=args.start_requires,start_after=args.start_after)
    else:
        _, result = change_milestone(root, args.command, args.task, title=args.title,
            description=args.description, description_file=args.description_file, items=args.items,
            gate=args.gate, convert_gate=args.convert_gate, requires=args.requires, after=args.after,
            ownership=args.ownership, dry_run=args.dry_run, expected_revision=args.expected_revision,
            start_requires=args.start_requires, start_after=args.start_after)
    if args.json:
        write_json(success(args.command, result))
    else:
        # Authored descriptions, titles and paths are escaped in full, including
        # terminal controls and bidi text; no provider discovery or execution.
        print(json.dumps(result, indent=2, ensure_ascii=True))
    return 0

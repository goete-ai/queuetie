"""`queuetie apply`: preview or publish one bulk proposal from a request file (48.02).

The verb runs `Project.preview` (`--dry-run`) and `Project.apply` on the
unchanged bulk request schema, so CLI and Python results are the same. See
docs/CLI-SCRIPTING.md and docs/BULK-PUBLICATION.md.
"""
from .errors import require

EPILOG = ('Preview with --dry-run, then apply with --expected-revision: either the proposal revision '
          'the preview reports, or the whole-generation token from `queuetie revision`. Either token '
          'is refused once anything changes. With a generation token, name every required action '
          '(gate acknowledgements, reopenings, cleared selections, cancelled deferrals) in the '
          "request's actions; apply refuses with missing_actions otherwise. Use the same request_id "
          'to retry safely. The request is the Python bulk schema (schema_version 1): at most '
          '1 MiB and 1000 operations. Providers never run.')


def add_arguments(parser, *, once):
    parser.epilog = EPILOG
    parser.add_argument('--request-file', action=once, required=True, metavar='FILE',
                        help='complete UTF-8 JSON bulk request; - reads stdin')
    parser.add_argument('--dry-run', action='store_true',
                        help='review the proposal without writes: required actions, changes and its revision')
    parser.add_argument('--expected-revision', action=once, metavar='SHA256',
                        help='required to apply: the proposal revision from --dry-run, or `queuetie revision`')


def _actions(actions):
    named = [f'{kind} {", ".join(ids)}' for kind, ids in actions.items() if ids]
    return '; '.join(named) or 'none'


def _human(result, *, dry_run, request_file):
    if dry_run:
        print(f"Bulk proposal {result['request_id']}: {len(result['request']['operations'])} operations; "
              f"{'changes the catalogue' if result['changed'] else 'no changes'}.")
        print('Required actions:', _actions(result['required_actions']))
        print('Missing actions:', _actions(result['missing_actions']))
        if any(result['unexpected_actions'].values()):
            print('Unexpected actions:', _actions(result['unexpected_actions']))
        if result['created_ids']:
            print('Would create:', ', '.join(f'{ref} as {ident}' for ref, ident in result['created_ids'].items()))
        if result.get('catalogue_diff'):
            print('\n' + result['catalogue_diff'].rstrip())
        print('\nProposal revision:', result['revision'])
        if result['can_apply']:
            print(f"Apply with: queuetie apply --request-file {request_file} --expected-revision {result['revision']}")
        else:
            print('Cannot apply as written: name exactly the required actions in the request, then preview again.')
        return
    if result['already_applied']:
        print(f"Bulk request {result['request_id']} was already applied (operation {result['operation_id']}); nothing changed.")
    elif not result['changed']:
        print(f"Bulk request {result['request_id']} changes nothing; no files were written.")
    else:
        print(f"Applied bulk request {result['request_id']}: {len(result['operations'])} operations "
              f"in one publication (operation {result['operation_id']}).")
    if result['created_ids']:
        print('Created:', ', '.join(f'{ref} as {ident}' for ref, ident in result['created_ids'].items()))
    if result.get('stale_views'):
        print('Generated views are stale; run `queuetie sync`.')


def run_cli(root, args):
    from .api import Project
    from .bulk_requests import MAX_BYTES
    from .contract import success, write_json
    from .storage import decode_json
    from .text_input import acquire_text
    require(args.dry_run or args.expected_revision is not None,
            'apply requires --expected-revision: the --dry-run proposal revision or the `queuetie revision` token',
            code='invalid_arguments')
    require(not (args.dry_run and args.expected_revision is not None),
            '--expected-revision applies a reviewed proposal; omit it with --dry-run', code='invalid_arguments')
    # Read the whole request before capturing anything; stdin may be slow.
    request = decode_json(acquire_text(root, args.request_file, 'bulk request', max_utf8_bytes=MAX_BYTES).text,
                          'bulk request')
    project = Project(root, include_optional=args.include_optional)
    if args.dry_run:
        result = project.preview(request, detail=args.detail).data
    else:
        result = project.apply(request, expected_revision=args.expected_revision).data
    if args.json:
        write_json(success('apply', result))
    else:
        _human(result, dry_run=args.dry_run, request_file=args.request_file)
    return 0


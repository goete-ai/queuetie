"""Explicit standalone model interpretation, with no tracker discovery or writes.

The specification is one bounded UTF-8 capture, never shell/config syntax. Only
an explicit --root enables native project configuration and project-scoped trust.
This adapter shares task inspection's resolver and typed raw/derived structure;
--strict changes acceptance/exit status, not the provider selection or result.
"""
from __future__ import annotations

import json
import re
import sys

from .config import Config
from .contract import success, failure
from .errors import TaskError, require
from .model_inspection import _resolve_rows, human_model_resolutions
from .model_overrides import SPEC_MAX_UTF8_BYTES, validate_model_override
from .text_input import read_text_file

_CANDIDATE = re.compile(r'(bundled|file|entry_point):[0-9a-f]{64}\Z')


def _validate_args(args, parser):
    if args.include_optional:
        parser.error('--include-optional does not apply to standalone model description')
    if args.no_project and args.root is not None:
        parser.error('--no-project cannot be combined with --root')
    if args.no_user_config and args.user_config is not None:
        parser.error('--no-user-config cannot be combined with --user-config')
    if args.candidate is not None and _CANDIDATE.fullmatch(args.candidate) is None:
        parser.error('--candidate requires an exact listed candidate ID')
    # A malformed identifier never consumes a slow/unavailable input source.
    try:
        validate_model_override({'provider': args.provider, 'spec': 'opaque'})
    except TaskError as error:
        parser.error(str(error))


def describe(args) -> dict:
    """Interpret a captured argparse request; do not initialize/locate a tracker."""
    project = None if args.root is None else args.root.resolve()
    require(project is None or project.is_dir(), 'explicit project directory does not exist',
            code='invalid_arguments')
    spec = (read_text_file(args.spec_file, None, 'model specification',
                          max_utf8_bytes=SPEC_MAX_UTF8_BYTES)
            if args.spec_file is not None else args.spec)
    request = {'provider': args.provider, 'spec': spec}
    validate_model_override(request)
    # Loading native config is not opening a Tracker. A bare directory or a
    # config-only project is sufficient; TASKS/state/journals are never read.
    config = Config.load(project) if project is not None else None
    from .provider_configuration import capture_provider_configuration
    from .provider_trust import UserTrustStore
    discovery = {}
    if args.provider_directory is not None:
        discovery['directories'] = args.provider_directory
    if args.no_entry_points:
        discovery['include_entry_points'] = False
    if args.no_user_directory:
        discovery['include_user'] = False
    invocation = {'discovery': discovery}
    if args.candidate is not None:
        invocation['bindings'] = {args.provider: args.candidate}
    report = {'model_override': request}
    _resolve_rows([report],
        capture_configuration=lambda: capture_provider_configuration(project=config,
            user_config_path=args.user_config, load_user=not args.no_user_config, invocation=invocation),
        capture_trust=lambda: (UserTrustStore(args.trust_store, project) if args.trust_store is not None
            else UserTrustStore.from_user_environment(project_root=project)))
    return report


def run_cli(args, parser):
    _validate_args(args, parser)
    try:
        result = describe(args)
        if args.strict and result['model_resolution']['status'] != 'valid':
            raise TaskError('Required standalone model resolution was unsuccessful.',
                code='model_validation_failed', details={**result, 'required_status': 'valid'})
        if args.json:
            print(json.dumps(success('model', result), ensure_ascii=True, allow_nan=False, indent=2))
        else:
            for line in human_model_resolutions(result):
                print(line)
        return 0
    except KeyboardInterrupt:
        error, code = TaskError('Standalone model description interrupted.', code='interrupted'), 130
    except BrokenPipeError:
        return 0
    except TaskError as caught:
        error, code = caught, 2
    except (OSError, UnicodeError):
        error, code = TaskError('Standalone model input or output failed.', code='io_error'), 2
    if args.json:
        print(json.dumps(failure('model', error, exit_code=code), ensure_ascii=True,
                         allow_nan=False, indent=2), file=sys.stderr)
    else:
        print('queuetie: ' + json.dumps(str(error), ensure_ascii=True), file=sys.stderr)
        if error.details.get('model_resolution'):
            for line in human_model_resolutions(error.details):
                print(line, file=sys.stderr)
        elif error.details:
            print(json.dumps(error.details, ensure_ascii=True, allow_nan=False, indent=2), file=sys.stderr)
    return code

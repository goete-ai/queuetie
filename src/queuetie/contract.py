"""Version 1 CLI serialization. Success: stdout. Expected errors: stderr.

This is an output contract, not a second dispatcher or compatibility interface.
Command data remains independently useful to Python callers.
"""
from __future__ import annotations
import argparse
import json
import os
import sys
from .errors import TaskError
from .model_presentation import diagnostic_text

SCHEMA_VERSION = 1


def write_json(value, *, stream=None):
    print(json.dumps(value, indent=2, ensure_ascii=True, allow_nan=False),
          file=sys.stdout if stream is None else stream)


def success(command, data, *, exit_code=0):
    return {'schema_version': SCHEMA_VERSION, 'command': command, 'ok': True,
            'exit_code': exit_code, 'data': data}


def failure(command, error, *, exit_code=2):
    if isinstance(error, TaskError):
        code, details = error.code, error.details
    elif isinstance(error, KeyboardInterrupt):
        code, details = 'interrupted', {}
    elif isinstance(error, UnicodeError):
        code, details = 'invalid_data', {}
    else:
        code, details = 'io_error', getattr(error, 'details', {})
    return {'schema_version': SCHEMA_VERSION, 'command': command, 'ok': False,
            'exit_code': exit_code, 'error': {'code': code, 'message': str(error), 'details': details}}


def error_exit_code(error):
    """A typed interruption is a host interruption on every command path.

    A worker's cancellation/timeout is resolution data, not a host signal. Never
    derive either exit status or category from human/English exception text.
    """
    return 130 if isinstance(error, KeyboardInterrupt) or (
        isinstance(error, TaskError) and error.code == 'interrupted') else 2


def report_error(command, error, *, json_mode=False, exit_code=2):
    if json_mode:
        write_json(failure(command, error, exit_code=exit_code), stream=sys.stderr)
    else:
        print('queuetie: ' + diagnostic_text(str(error)), file=sys.stderr)


class JSONArgumentParser(argparse.ArgumentParser):
    """Keep argparse's vocabulary/validation; only its error presentation varies."""
    json_mode = False
    command = None

    def parse_known_args(self, args=None, namespace=None):
        # Root parse_args reports leftover arguments only *after* subcommand
        # parsing returns. Retain the parser-selected canonical verb for those
        # errors too; do not scan raw tokens (which may be option values).
        parsed, extras = super().parse_known_args(args, namespace)
        selected = getattr(parsed, 'command', None)
        if selected is not None:
            self.command = selected
        return parsed, extras

    def error(self, message):
        if not self.json_mode:
            return super().error(diagnostic_text(message))
        report_error(self.command, TaskError(message, code='invalid_arguments'), json_mode=True)
        self.exit(2)


def wants_json(argv):
    # An exact option before the end-of-options marker only. Values such as
    # --title=--json or positional data after -- cannot switch the output mode.
    return '--json' in argv[:argv.index('--')] if '--' in argv else '--json' in argv


def flush_output():
    """Finish buffered writes before interpreter teardown can turn EPIPE into 120.

    Only a stream whose flush actually reports BrokenPipe is redirected. No
    process-wide SIGPIPE policy is changed, and redirected in-process text
    streams are not closed or replaced. Returning True requests a quiet pipe exit.
    """
    broken = False
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.flush()
        except BrokenPipeError:
            broken = True
            try:
                descriptor = stream.fileno()
            except (AttributeError, OSError, ValueError):
                continue
            sink = os.open(os.devnull, os.O_WRONLY)
            try:
                os.dup2(sink, descriptor)
            finally:
                os.close(sink)
    return broken

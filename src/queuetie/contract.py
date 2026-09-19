"""Version 1 CLI serialization. Success: stdout. Expected errors: stderr.

This is an output contract, not a second dispatcher or compatibility interface.
Command data remains independently useful to Python callers.
"""
from __future__ import annotations
import argparse
import json
import sys
from .errors import TaskError

SCHEMA_VERSION = 1


def write_json(value, *, stream=None):
    print(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False),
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


def report_error(command, error, *, json_mode=False, exit_code=2):
    if json_mode:
        write_json(failure(command, error, exit_code=exit_code), stream=sys.stderr)
    else:
        print(f'queuetie: {error}', file=sys.stderr)


class JSONArgumentParser(argparse.ArgumentParser):
    """Keep argparse's vocabulary/validation; only its error presentation varies."""
    json_mode = False
    command = None

    def error(self, message):
        if not self.json_mode:
            return super().error(message)
        report_error(self.command, TaskError(message, code='invalid_arguments'), json_mode=True)
        self.exit(2)


def wants_json(argv):
    # An exact option before the end-of-options marker only. Values such as
    # --title=--json or positional data after -- cannot switch the output mode.
    return '--json' in argv[:argv.index('--')] if '--' in argv else '--json' in argv

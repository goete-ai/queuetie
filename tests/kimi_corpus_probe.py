"""Replay the complete frozen Kimi corpus in the selected package interpreter.

This probe never adds a source-package path. Installed-wheel callers therefore
exercise the installed provider; independent test fixtures stay external inputs.
The scenario launches the selected guarded interpreter and records its package
origin; test_kimi_packaging.py separately qualifies a wheel-only ``-I -S`` import.
"""
from __future__ import annotations

from copy import deepcopy
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

from kimi_provider_support import CASES, FIXTURES, MESSAGES
from kimi_grammar_contract import validate_description
from kimi_cli_support import PLUGIN_EXAMPLES, same_json, strict_json


def run_probe():
    import queuetie
    from queuetie.provider_plugins import kimi
    from queuetie.provider_api import (
        Diagnostic, InvalidModelSpecError, InvalidProviderConfigError, ModelSpecResult,
    )
    from queuetie.provider_contract import validate_plugin_module
    from model_cli_workflow_support import require

    identity = validate_plugin_module(kimi, provider_id='kimi').identity
    package = Path(queuetie.__file__).resolve().parent
    folder = package / 'provider_plugins'
    files = ['__init__.py', 'kimi.py', 'kimi.provider.json',
             'kimi_data/capabilities.json', 'kimi_data/description-schema.json',
             'kimi_data/sources.json']
    data = {
        name: dict(sha256=hashlib.sha256((folder / name).read_bytes()).hexdigest(),
                   size=(folder / name).stat().st_size)
        for name in files
    }
    for name in ('capabilities.json', 'description-schema.json', 'sources.json'):
        require((folder / 'kimi_data' / name).read_bytes() == (FIXTURES / name).read_bytes(),
                'packaged data mismatch: ' + name)

    rows = []
    for case in CASES:
        raw, config = case['raw_spec'], deepcopy(case['config'])
        try:
            result = kimi.plugin.parse_model_spec(raw, config=config)
        except (InvalidModelSpecError, InvalidProviderConfigError) as error:
            diagnostics = error.diagnostics
            kind = 'model_spec' if type(error) is InvalidModelSpecError else 'provider_config'
            expected_type = (InvalidModelSpecError if kind == 'model_spec'
                             else InvalidProviderConfigError)
            require(type(error) is expected_type, 'wrong exception class: ' + case['id'])
            require(not case['accepted'] and kind == case['expected']['error_kind'],
                    'wrong failure kind: ' + case['id'])
            diagnostic, = diagnostics
            require(diagnostic.code == case['expected']['code'], 'wrong diagnostic: ' + case['id'])
            require(diagnostic.message == MESSAGES[diagnostic.code]
                    and str(error) == diagnostic.message and diagnostic.severity == 'error',
                    'wrong error details: ' + case['id'])
            require(not hasattr(error, 'description'), 'error returned a description: ' + case['id'])
            actual = dict(error_kind=kind, code=diagnostic.code, message=str(error),
                          diagnostic_message=diagnostic.message)
        else:
            require(case['accepted'], 'invalid fixture accepted: ' + case['id'])
            require(type(result) is ModelSpecResult, 'wrong result type: ' + case['id'])
            validate_description(result.description)
            diagnostics = result.diagnostics
            actual = dict(description=result.description,
                          diagnostic_codes=[diagnostic.code for diagnostic in diagnostics])
            require(same_json(actual, case['expected']), 'fixture value mismatch: ' + case['id'])
            require(all(diagnostic.severity == 'warning' for diagnostic in diagnostics),
                    'wrong warning severity: ' + case['id'])
        require(type(diagnostics) is tuple, 'wrong diagnostic container: ' + case['id'])
        require(all(type(diagnostic) is Diagnostic and diagnostic.start is diagnostic.end is None
                    and diagnostic.message == MESSAGES[diagnostic.code]
                    for diagnostic in diagnostics), 'wrong diagnostic values: ' + case['id'])
        require(same_json(config, case['config']), 'caller configuration mutated: ' + case['id'])
        # Direct-only cases include native transport-rejected values. Their
        # typed SDK failures are recorded without inventing worker execution.
        rows.append(dict(id=case['id'], passed=True, accepted=case['accepted'], actual=actual,
                         diagnostics=[dict(code=d.code, message=d.message, severity=d.severity)
                                      for d in diagnostics]))
    require(len({row['id'] for row in rows}) == len(CASES), 'duplicate cases')
    require(PLUGIN_EXAMPLES == kimi.plugin.examples, 'documented plugin examples drifted')
    report = dict(
        schema_version=1, passed=True, package=str(package), executable=sys.executable,
        prefix=sys.prefix, sys_path=sys.path,
        identity=dict(provider_id=identity.provider_id, api_version=identity.api_version,
                      plugin_version=identity.plugin_version, description_schema=identity.description_schema),
        package_data=data, cases=rows, examples=list(kimi.plugin.examples),
        vendor_sdk_present={name: importlib.util.find_spec(name) is not None
                            for name in ('kimi_cli', 'kimi_sdk', 'openai', 'anthropic', 'litellm')},
    )
    strict_json(report)
    return report


if __name__ == '__main__':
    print(json.dumps(run_probe(), ensure_ascii=True, allow_nan=False, sort_keys=True))

"""Replay the complete frozen DeepSeek corpus in the selected interpreter.

This probe never adds a source-package path. Installed-wheel callers exercise
the installed provider while the independent fixtures remain external inputs.
Each literal case is checked twice, including direct-only inputs that native
worker transport cannot represent. Only the 396 unique case rows are reported;
the separate public conformance suites record their actual worker attempts.
"""
from __future__ import annotations

from copy import deepcopy
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

from deepseek_provider_support import CASES, FIXTURES, MESSAGES
from deepseek_grammar_contract import validate_description
from deepseek_cli_support import PLUGIN_EXAMPLES, same_json, strict_json


def run_probe():
    import queuetie
    from queuetie.provider_plugins import deepseek
    from queuetie.provider_api import (
        Diagnostic, InvalidModelSpecError, InvalidProviderConfigError, ModelSpecResult,
    )
    from queuetie.provider_contract import validate_plugin_module
    from model_cli_workflow_support import require

    identity = validate_plugin_module(deepseek, provider_id='deepseek').identity
    package = Path(queuetie.__file__).resolve().parent
    folder = package / 'provider_plugins'
    files = ['__init__.py', 'deepseek.py', 'deepseek.provider.json',
             'deepseek_data/capabilities.json', 'deepseek_data/description-schema.json',
             'deepseek_data/sources.json']
    data = {
        name: dict(sha256=hashlib.sha256((folder / name).read_bytes()).hexdigest(),
                   size=(folder / name).stat().st_size)
        for name in files
    }
    for name in ('capabilities.json', 'description-schema.json', 'sources.json'):
        require((folder / 'deepseek_data' / name).read_bytes()
                == (FIXTURES / name).read_bytes(), 'packaged data mismatch: ' + name)

    def observe(case):
        raw, config = deepcopy(case['raw_spec']), deepcopy(case['config'])
        try:
            result = deepseek.plugin.parse_model_spec(raw, config=config)
        except (InvalidModelSpecError, InvalidProviderConfigError) as error:
            diagnostics = error.diagnostics
            kind = 'model_spec' if type(error) is InvalidModelSpecError else 'provider_config'
            expected_type = (InvalidModelSpecError if kind == 'model_spec'
                             else InvalidProviderConfigError)
            require(type(error) is expected_type, 'wrong exception class: ' + case['id'])
            require(not case['accepted'] and kind == case['expected']['error_kind'],
                    'wrong failure kind: ' + case['id'])
            diagnostic, = diagnostics
            require(diagnostic.code == case['expected']['code'],
                    'wrong diagnostic: ' + case['id'])
            require(diagnostic.message == MESSAGES[diagnostic.code]
                    and str(error) == diagnostic.message and diagnostic.severity == 'error',
                    'wrong error details: ' + case['id'])
            require(not hasattr(error, 'description'),
                    'error returned a description: ' + case['id'])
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
        # Rejected raw strings can deliberately contain lone surrogates. Compare
        # their ASCII-escaped input representations without emitting invalid
        # Unicode in the probe's strict-JSON result document.
        require(json.dumps(raw, ensure_ascii=True, allow_nan=False, sort_keys=True)
                == json.dumps(case['raw_spec'], ensure_ascii=True, allow_nan=False, sort_keys=True),
                'caller raw specification mutated: ' + case['id'])
        return dict(id=case['id'], passed=True, accepted=case['accepted'], actual=actual,
                    diagnostics=[dict(code=d.code, message=d.message, severity=d.severity)
                                 for d in diagnostics])

    rows = []
    for case in CASES:
        first = observe(case)
        # Freeze the observation before the next call, so a provider reusing and
        # mutating a previous description cannot make equality pass accidentally.
        before = strict_json(first)
        repeated = observe(case)
        require(strict_json(first) == before == strict_json(repeated),
                'non-deterministic direct result: ' + case['id'])
        rows.append(first)
    require(len({row['id'] for row in rows}) == len(CASES), 'duplicate cases')
    require(PLUGIN_EXAMPLES == deepseek.plugin.examples, 'documented plugin examples drifted')
    report = dict(
        schema_version=1, passed=True, package=str(package), executable=sys.executable,
        prefix=sys.prefix, sys_path=sys.path,
        identity=dict(provider_id=identity.provider_id, api_version=identity.api_version,
                      plugin_version=identity.plugin_version, description_schema=identity.description_schema),
        package_data=data, cases=rows, examples=list(deepseek.plugin.examples),
        vendor_sdk_present={name: importlib.util.find_spec(name) is not None
                            for name in ('deepseek', 'deepseek_sdk', 'openai', 'anthropic', 'litellm')},
    )
    strict_json(report)
    return report


if __name__ == '__main__':
    print(json.dumps(run_probe(), ensure_ascii=True, allow_nan=False, sort_keys=True))

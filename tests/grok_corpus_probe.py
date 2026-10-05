"""Execute all frozen SDK cases and inspect package data in the chosen interpreter.

No source PYTHONPATH is added here. Installed-wheel callers therefore exercise
that installed package, while test expectations remain external test inputs.
"""
from __future__ import annotations

from copy import deepcopy
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

from grok_provider_support import CASES, FIXTURES, MESSAGES
from grok_grammar_contract import validate_description
from grok_cli_support import PLUGIN_EXAMPLES, same_json, strict_json


def run_probe():
    import queuetie
    from queuetie.provider_plugins import grok
    from queuetie.provider_api import InvalidModelSpecError, InvalidProviderConfigError
    from queuetie.provider_contract import validate_plugin_module
    from model_cli_workflow_support import require
    identity=validate_plugin_module(grok,provider_id='grok').identity
    package=Path(queuetie.__file__).resolve().parent
    folder=package/'provider_plugins'
    files=['__init__.py','grok.py','grok.provider.json', 'grok_data/capabilities.json',
           'grok_data/description-schema.json', 'grok_data/sources.json']
    data={name:dict(sha256=hashlib.sha256((folder/name).read_bytes()).hexdigest(),size=(folder/name).stat().st_size)
          for name in files}
    for name in ('capabilities.json','description-schema.json','sources.json'):
        require((folder/'grok_data'/name).read_bytes()==(FIXTURES/name).read_bytes(), 'packaged data mismatch: '+name)
    rows=[]
    for case in CASES:
        raw,config=case['raw_spec'],deepcopy(case['config'])
        try:
            result=grok.plugin.parse_model_spec(raw,config=config)
        except (InvalidModelSpecError,InvalidProviderConfigError) as error:
            error_diagnostics = error.diagnostics
            kind='model_spec' if type(error) is InvalidModelSpecError else 'provider_config'
            require(not case['accepted'] and kind==case['expected']['error_kind'], 'wrong failure kind: '+case['id'])
            diagnostic,=error.diagnostics
            require(diagnostic.code==case['expected']['code'], 'wrong diagnostic: '+case['id'])
            require(diagnostic.message==MESSAGES[diagnostic.code] and diagnostic.severity=='error', 'wrong error details')
            require(diagnostic.start is diagnostic.end is None, 'unexpected error range')
            actual=dict(error_kind=kind,code=diagnostic.code,message=str(error),diagnostic_message=diagnostic.message)
        else:
            require(case['accepted'], 'invalid fixture accepted: '+case['id'])
            validate_description(result.description)
            actual=dict(description=result.description,diagnostic_codes=[d.code for d in result.diagnostics])
            require(same_json(actual,case['expected']), 'fixture value mismatch: '+case['id'])
            require(all(d.severity=='warning' and d.start is d.end is None for d in result.diagnostics), 'wrong warnings')
            require(all(d.message==MESSAGES[d.code] for d in result.diagnostics), 'wrong warning messages')
        # Invalid direct inputs include host-rejected types/code points. Record
        # their typed outcomes, not a fabricated successful worker transport.
        diagnostics = [dict(code=d.code,message=d.message,severity=d.severity)
                       for d in (result.diagnostics if case['accepted'] else error_diagnostics)]
        require(config==case['config'], 'caller configuration mutated')
        rows.append(dict(id=case['id'],passed=True,accepted=case['accepted'],actual=actual,diagnostics=diagnostics))
    require(len({r['id'] for r in rows})==len(CASES), 'duplicate cases')
    require(PLUGIN_EXAMPLES==grok.plugin.examples, 'documented plugin examples drifted')
    report = dict(schema_version=1,passed=True,package=str(package),executable=sys.executable,
                prefix=sys.prefix,sys_path=sys.path,identity=dict(provider_id=identity.provider_id,api_version=identity.api_version,
                plugin_version=identity.plugin_version,description_schema=identity.description_schema),
                package_data=data,cases=rows,examples=list(grok.plugin.examples),
                vendor_sdk_present={name:importlib.util.find_spec(name) is not None
                                    for name in ('xai_sdk','openai','anthropic','litellm')})
    strict_json(report)
    return report


if __name__=='__main__':
    print(json.dumps(run_probe(),ensure_ascii=True,allow_nan=False,sort_keys=True))

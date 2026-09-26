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

from codex_provider_support import CASES, FIXTURES, MESSAGES
from codex_grammar_contract import validate_description


def run_probe():
    import queuetie
    from queuetie.provider_plugins import codex
    from queuetie.provider_api import InvalidModelSpecError, InvalidProviderConfigError
    from queuetie.provider_contract import validate_plugin_module
    from model_cli_workflow_support import require
    identity=validate_plugin_module(codex,provider_id='codex').identity
    package=Path(queuetie.__file__).resolve().parent
    folder=package/'provider_plugins'
    files=['codex.py','codex.provider.json', 'codex_data/capabilities.json',
           'codex_data/description-schema.json', 'codex_data/sources.json']
    data={name:dict(sha256=hashlib.sha256((folder/name).read_bytes()).hexdigest(),size=(folder/name).stat().st_size)
          for name in files}
    for name in ('capabilities.json','description-schema.json','sources.json'):
        require((folder/'codex_data'/name).read_bytes()==(FIXTURES/name).read_bytes(), 'packaged data mismatch: '+name)
    rows=[]
    for case in CASES:
        raw,config=case['raw_spec'],deepcopy(case['config'])
        try:
            result=codex.plugin.parse_model_spec(raw,config=config)
        except (InvalidModelSpecError,InvalidProviderConfigError) as error:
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
            require(actual==case['expected'], 'fixture value mismatch: '+case['id'])
            require(all(d.severity=='warning' and d.start is d.end is None for d in result.diagnostics), 'wrong warnings')
        require(config==case['config'], 'caller configuration mutated')
        rows.append(dict(id=case['id'],passed=True,accepted=case['accepted'],actual=actual))
    require(len({r['id'] for r in rows})==len(CASES), 'duplicate cases')
    from codex_cli_support import EXAMPLES
    require(tuple(raw for _,raw in EXAMPLES[:4])==codex.plugin.examples, 'documented plugin examples drifted')
    return dict(schema_version=1,passed=True,package=str(package),executable=sys.executable,
                prefix=sys.prefix,sys_path=sys.path,identity=dict(provider_id=identity.provider_id,
                plugin_version=identity.plugin_version,description_schema=identity.description_schema),
                package_data=data,cases=rows,examples=list(codex.plugin.examples),
                vendor_sdk_present={name:importlib.util.find_spec(name) is not None for name in ('openai','anthropic','litellm')})


if __name__=='__main__':
    print(json.dumps(run_probe(),ensure_ascii=True,allow_nan=False,sort_keys=True))

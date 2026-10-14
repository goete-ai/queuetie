"""22.01 installed-package probe; invoked as isolated code, never as a dependency.

The test driver supplies an explicit source root only for checkout launch modes.
Wheel and editable probes resolve the application through their installed paths.
"""
from __future__ import annotations

import hashlib
import importlib
from importlib import resources, metadata, util
import json
from pathlib import Path
import sys
import shutil
import platform
import sysconfig


def main():
    source, specifications = sys.argv[1:]
    if source != '-' and source not in sys.path:
        sys.path.insert(0, source)

    import queuetie
    from queuetie.provider_contract import validate_plugin_module
    from queuetie.provider_results import result_from_plugin

    package = resources.files('queuetie.provider_plugins')
    contents = {}

    def visit(directory, prefix=''):
        for child in sorted(directory.iterdir(), key=lambda item: item.name):
            name = prefix + child.name
            if child.is_dir():
                if child.name != '__pycache__':
                    visit(child, name + '/')
            elif child.is_file():
                contents[name] = child.read_bytes()

    visit(resources.files('queuetie'))
    application_files = [
        {'path': name, 'size': len(data), 'sha256': hashlib.sha256(data).hexdigest()}
        for name, data in sorted(contents.items())
    ]
    contents.clear()
    visit(package)
    providers = {}
    for provider, raw_spec in json.loads(specifications).items():
        module = importlib.import_module('queuetie.provider_plugins.' + provider)
        checked = validate_plugin_module(module, provider_id=provider)
        parsed = checked.parse_model_spec(raw_spec, config={})
        result = result_from_plugin(
            {'provider': provider, 'spec': raw_spec}, checked.identity, parsed,
        ).to_dict()
        declaration = json.loads(contents[provider + '.provider.json'])
        loader_reads = {}
        for relative in declaration['files']:
            data = module.__loader__.get_data(str(Path(module.__file__).parent / relative))
            if data != contents[relative]:
                raise AssertionError('loader and package resource bytes differ: ' + relative)
            loader_reads[relative] = hashlib.sha256(data).hexdigest()
        providers[provider] = {
            'origin': module.__file__,
            'identity': {
                'provider_id': checked.identity.provider_id,
                'api_version': checked.identity.api_version,
                'plugin_version': checked.identity.plugin_version,
                'description_schema': checked.identity.description_schema,
            },
            'capability_revision': module.CAPABILITY_REVISION,
            'capability_sha256': module.CAPABILITY_SHA256,
            'loader_resources': loader_reads,
            'result': result,
        }

    # Query the actual environment, not source-tree egg-info. In particular an
    # extracted sdist exposes its own metadata on sys.path without installing it.
    installed_paths = sorted({sysconfig.get_path(key) for key in ('purelib', 'platlib')})
    print(json.dumps({
        'package': str(Path(queuetie.__file__).parent),
        'python_version': platform.python_version(),
        'package_directories': installed_paths,
        'packages': sorted([{'name': item.metadata['Name'], 'version': item.version,
                             'location': str(item.locate_file(''))}
                            for item in metadata.distributions(path=installed_paths)],
                           key=lambda item: item['name']),
        'vendor_sdk_present': {name: util.find_spec(name) is not None for name in (
            'openai', 'anthropic', 'xai_sdk', 'codex', 'claude', 'grok',
            'kimi_cli', 'kimi_sdk', 'deepseek', 'deepseek_sdk', 'litellm')},
        'vendor_commands': {name: shutil.which(name) for name in (
            'codex', 'claude', 'grok', 'kimi', 'deepseek', 'openai')},
        'provider_entry_points': [entry.name for entry in metadata.entry_points(group='queuetie.providers')],
        'application_files': application_files,
        'executable': sys.executable,
        'prefix': sys.prefix,
        'sys_path': sys.path,
        'providers': providers,
        'files': [
            {'path': name, 'size': len(data), 'sha256': hashlib.sha256(data).hexdigest()}
            for name, data in sorted(contents.items())
        ],
        'test_modules': [name for name in sys.modules
                         if name == 'tests' or name.startswith('tests.')
                         or name.endswith('_grammar_contract')],
        'vendor_modules': [name for name in sys.modules
                           if name.split('.')[0] in (
                               'openai', 'anthropic', 'xai_sdk', 'kimi_cli',
                               'kimi_sdk', 'deepseek_sdk', 'litellm',
                           )],
    }, ensure_ascii=True, allow_nan=False, sort_keys=True))


if __name__ == '__main__':
    main()

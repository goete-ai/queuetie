"""21.02 test-only DeepSeek literal corpus and positive worker guards.

This module never imports the runtime provider or the 21.01 reference parser.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / 'tests/fixtures/provider_deepseek'
CASES = json.loads((FIXTURES / 'cases.json').read_text(encoding='utf-8'))['cases']
MESSAGES = json.loads((FIXTURES / 'diagnostics-v1.json').read_text(encoding='utf-8'))
SUITES = tuple(sorted(FIXTURES.glob('conformance-[0-9]*.json')))


def spec(model='deepseek-flash', **options):
    return json.dumps(dict(model=model, **options), ensure_ascii=True)


# Test-only worker bootstrap instrumentation, installed before importing the
# captured production provider. Positive controls verify that denial guards
# are active. The bootstrap emits the receipt; the provider stays silent.
# This is a finite offline check, not a claim of a product security sandbox.
WORKER_GUARD = r'''
import importlib as _gi, socket as _gs, pathlib as _gp, os as _go
_guard_active = False
_capture_root = None
_original_import_module = _gi.import_module
_environment_type = type(_go.environ)
_original_env_getitem = _environment_type.__getitem__
_original_env_iter = _environment_type.__iter__
_original_env_contains = _environment_type.__contains__

def _guard_env_getitem(self, key):
    if _guard_active:
        raise AssertionError('deepseek-offline-environment')
    return _original_env_getitem(self, key)

def _guard_env_iter(self):
    if _guard_active:
        raise AssertionError('deepseek-offline-environment')
    return _original_env_iter(self)

def _guard_env_contains(self, key):
    if _guard_active:
        raise AssertionError('deepseek-offline-environment')
    return _original_env_contains(self, key)

_environment_type.__getitem__ = _guard_env_getitem
_environment_type.__iter__ = _guard_env_iter
_environment_type.__contains__ = _guard_env_contains

def _deepseek_audit(event, args):
    if not _guard_active:
        return
    if event.startswith('socket.'):
        raise AssertionError('deepseek-offline-network')
    if event in ('subprocess.Popen', 'os.system', 'os.posix_spawn', 'os.exec'):
        raise AssertionError('deepseek-offline-process')
    if event == 'open' and isinstance(args[0], (str, bytes, _go.PathLike)):
        p = _gp.Path(_go.fsdecode(args[0]))
        captured = p.is_absolute() and _capture_root in p.parents
        runtime = p.is_absolute() and any(_gp.Path(root) in p.parents
            for root in (sys.base_prefix, sys.prefix, str(_gp.Path(main.__code__.co_filename).parents[1])))
        source = p.suffix in ('.py', '.pyc', '.so') and (captured or runtime)
        data = captured and p.parent == _capture_root / 'deepseek_data' and p.name == 'capabilities.json'
        if not (source or data):
            raise AssertionError('deepseek-offline-file')

sys.addaudithook(_deepseek_audit)

def _guarded_import(name, package=None):
    global _guard_active, _capture_root
    if name == 'deepseek':
        _capture_root = _gp.Path(_gi.util.find_spec(name).origin).parent
        _guard_active = True
        checks = (
            ('environment', lambda: _go.getenv('DEEPSEEK_MODEL')),
            ('environment', lambda: dict(_go.environ)),
            ('environment', lambda: 'DEEPSEEK_API_KEY' in _go.environ),
            ('network', lambda: _gs.getaddrinfo('deepseek-guard.invalid', 443)),
            ('file', lambda: open('/deepseek-guard-forbidden-client-config', 'rb')),
            ('process', lambda: sys.audit('subprocess.Popen', 'deepseek')),
        )
        for category, operation in checks:
            try:
                operation()
            except AssertionError as error:
                assert str(error) == 'deepseek-offline-' + category
            else:
                raise AssertionError('guard control did not reject ' + category)
        _go.write(2, b'deepseek-offline-controls:environment,network,file,process\n')
    return _original_import_module(name, package)

_gi.import_module = _guarded_import
'''
GUARD_RECEIPT = b'deepseek-offline-controls:environment,network,file,process\n'

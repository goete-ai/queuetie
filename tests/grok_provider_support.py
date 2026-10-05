"""19.02 test-only Grok corpus and worker guards; no runtime provider imports."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / 'tests/fixtures/provider_grok'
CASES = json.loads((FIXTURES / 'cases.json').read_text(encoding='utf-8'))['cases']
MESSAGES = json.loads((FIXTURES / 'diagnostics-v1.json').read_text(encoding='utf-8'))
SUITES = tuple(sorted(FIXTURES.glob('conformance-[0-9]*.json')))


def spec(model='grok-4.7', **options):
    return json.dumps(dict(model=model, **options), ensure_ascii=True)


# Test-only worker bootstrap instrumentation. It runs before importing the
# captured production provider without modifying its source or resources.
# Positive controls prove each denial guard is active. The receipt is emitted
# by this bootstrap only, not by the provider, and is not a product sandbox.
WORKER_GUARD = r'''
import importlib as _gi, socket as _gs, pathlib as _gp, os as _go
_guard_active = False
_capture_root = None
_original_import_module = _gi.import_module
_original_env_getitem = type(_go.environ).__getitem__

def _guard_env(self, key):
    if _guard_active:
        raise AssertionError('grok-offline-environment')
    return _original_env_getitem(self, key)

type(_go.environ).__getitem__ = _guard_env

def _grok_audit(event, args):
    if not _guard_active:
        return
    if event.startswith('socket.'):
        raise AssertionError('grok-offline-network')
    if event in ('subprocess.Popen', 'os.system', 'os.posix_spawn', 'os.exec'):
        raise AssertionError('grok-offline-process')
    if event == 'open' and isinstance(args[0], (str, bytes, _go.PathLike)):
        p = _gp.Path(_go.fsdecode(args[0]))
        captured = p.is_absolute() and _capture_root in p.parents
        runtime = p.is_absolute() and any(_gp.Path(root) in p.parents
            for root in (sys.base_prefix, sys.prefix, str(_gp.Path(main.__code__.co_filename).parents[1])))
        source = p.suffix in ('.py', '.pyc', '.so') and (captured or runtime)
        data = captured and p.parent == _capture_root / 'grok_data' and p.name == 'capabilities.json'
        if not (source or data):
            raise AssertionError('grok-offline-file')

sys.addaudithook(_grok_audit)

def _guarded_import(name, package=None):
    global _guard_active, _capture_root
    if name == 'grok':
        _capture_root = _gp.Path(_gi.util.find_spec(name).origin).parent
        _guard_active = True
        checks = (
            ('environment', lambda: _go.getenv('XAI_MODEL')),
            ('network', lambda: _gs.getaddrinfo('grok-guard.invalid', 443)),
            ('file', lambda: open('/grok-guard-forbidden-client-config', 'rb')),
            ('process', lambda: sys.audit('subprocess.Popen', 'grok')),
        )
        for category, operation in checks:
            try:
                operation()
            except AssertionError as error:
                assert str(error) == 'grok-offline-' + category
            else:
                raise AssertionError('guard control did not reject ' + category)
        _go.write(2, b'grok-offline-controls:environment,network,file,process\n')
    return _original_import_module(name, package)

_gi.import_module = _guarded_import
'''
GUARD_RECEIPT = b'grok-offline-controls:environment,network,file,process\n'

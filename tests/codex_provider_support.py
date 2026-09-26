"""Test-only frozen Codex expectations; no provider implementation imports."""
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / 'tests/fixtures/provider_codex'
CASES = json.loads((FIXTURES / 'cases.json').read_text(encoding='utf-8'))['cases']
MESSAGES = json.loads((FIXTURES / 'diagnostics-v1.json').read_text(encoding='utf-8'))
SUITES = tuple(FIXTURES / f'conformance-{index}.json' for index in range(1, 5))


def spec(model='gpt-5.2-codex', **options):
    return json.dumps(dict(model=model, **options), ensure_ascii=True)

# Test-only bootstrap instrumentation. It runs before importing the captured
# production provider; neither its source nor its data is modified. Positive
# controls prove guards are active; this is evidence, not a product sandbox.
WORKER_GUARD = r'''
import importlib as _gi, socket as _gs, pathlib as _gp, os as _go
_guard_active = False
_capture_root = None
_original_import_module = _gi.import_module
_original_env_getitem = type(_go.environ).__getitem__

def _guard_env(self, key):
    if _guard_active:
        raise AssertionError('codex-offline-environment')
    return _original_env_getitem(self, key)

type(_go.environ).__getitem__ = _guard_env

def _codex_audit(event, args):
    if not _guard_active:
        return
    if event.startswith('socket.'):
        raise AssertionError('codex-offline-network')
    if event in ('subprocess.Popen', 'os.system', 'os.posix_spawn', 'os.exec'):
        raise AssertionError('codex-offline-process')
    if event == 'open' and isinstance(args[0], (str, bytes, _go.PathLike)):
        p = _gp.Path(_go.fsdecode(args[0]))
        captured = p.is_absolute() and _capture_root in p.parents
        runtime = p.is_absolute() and any(_gp.Path(root) in p.parents
            for root in (sys.base_prefix, sys.prefix, str(_gp.Path(main.__code__.co_filename).parents[1])))
        source = p.suffix in ('.py', '.pyc', '.so') and (captured or runtime)
        data = captured and p.parent == _capture_root / 'codex_data' and p.name == 'capabilities.json'
        if not (source or data):
            raise AssertionError('codex-offline-file')

sys.addaudithook(_codex_audit)

def _guarded_import(name, package=None):
    global _guard_active, _capture_root
    if name == 'codex':
        _capture_root = _gp.Path(_gi.util.find_spec(name).origin).parent
        _guard_active = True
        checks = (
            ('environment', lambda: _go.getenv('CODEX_MODEL')),
            ('network', lambda: _gs.getaddrinfo('codex-guard.invalid', 443)),
            ('file', lambda: open('/codex-guard-forbidden-client-config', 'rb')),
            ('process', lambda: sys.audit('subprocess.Popen', 'codex')),
        )
        for category, operation in checks:
            try:
                operation()
            except AssertionError as error:
                assert str(error) == 'codex-offline-' + category
            else:
                raise AssertionError('guard control did not reject ' + category)
        _go.write(2, b'codex-offline-controls:environment,network,file,process\n')
    return _original_import_module(name, package)

_gi.import_module = _guarded_import
'''
GUARD_RECEIPT = b'codex-offline-controls:environment,network,file,process\n'

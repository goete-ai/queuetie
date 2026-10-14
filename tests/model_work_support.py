"""Load the maintained model-work probe without changing runtime import paths."""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location('qt_model_work_probe', ROOT / 'scripts' / 'benchmark_model_work.py')
probe = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(probe)

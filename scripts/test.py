#!/usr/bin/env python3
"""Run every bundled unittest using the local sources, with no pip dependencies."""
from pathlib import Path
import os
import sys
import unittest

root = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(root / 'src'), str(root / 'tests')]
os.environ['PYTHONPATH'] = str(root / 'src') + os.pathsep + str(root / 'tests')
suite = unittest.defaultTestLoader.discover(str(root / 'tests'))
result = unittest.TextTestRunner(verbosity=2).run(suite)
raise SystemExit(0 if result.wasSuccessful() else 1)

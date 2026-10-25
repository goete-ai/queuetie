"""Module fixture for installation tests: allow for macOS's first-run scan (44.09).

`from first_execution import setUpModule` makes every `subprocess.run` in the
importing module's tests, including those of its scenario runners, grant
`release_support.FIRST_EXECUTION_TIMEOUT` to each first execution of a new
executable (see docs/TESTING.md). Repeated runs keep their own bounds.
"""
from pathlib import Path
import sys
import unittest

SCRIPTS = str(Path(__file__).resolve().parents[1] / 'scripts')
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)
from release_support import first_execution_allowance


def setUpModule():
    unittest.enterModuleContext(first_execution_allowance())

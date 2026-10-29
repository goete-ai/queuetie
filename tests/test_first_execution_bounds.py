"""First executions of new executables get macOS's scan allowance (44.09)."""
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import release_support
from release_support import FIRST_EXECUTION_TIMEOUT, first_execution_allowance, first_execution_bound

# Modules that create executables: they copy sources (a launcher) or create venvs.
CREATES_EXECUTABLES = re.compile(r"copy_sources|'-m', *'venv'|\"-m\", *\"venv\"|venv\.create|EnvBuilder|'venv',|ensurepip")
FIXTURE = 'from first_execution import setUpModule'
EXEMPT = {
    # Tests copy_sources itself; its one first execution (the selected-shell
    # scripts) has an explicit first_executions_timeout(2).
    'test_release_tools',
    # Replaces copy_sources with a mock; it runs no copied executable.
    'test_five_provider_qualification',
    # Runs the qualification runner on small synthetic test trees with the current
    # interpreter; it creates no executable and has its own module fixture.
    'test_test_scopes',
}


class FirstExecutionBoundTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory(prefix='qt first execution ')
        self.root = Path(self.folder.name)
        self.enterContext(mock.patch.object(release_support, '_EXECUTED', set()))

    def tearDown(self):
        self.folder.cleanup()

    def executable(self, name):
        path = self.root / name
        path.write_text('#!/bin/sh\nexit 0\n')
        path.chmod(0o755)
        return path

    def test_a_new_executable_gets_one_allowance_once(self):
        tool = self.executable('tool')
        self.assertEqual(first_execution_bound([tool, '--version'], 120), FIRST_EXECUTION_TIMEOUT)
        self.assertEqual(first_execution_bound([tool, '--version'], 120), 120)
        # A larger bound is never lowered, and an unbounded run stays unbounded.
        self.assertEqual(first_execution_bound([self.executable('other')], 900), 900)
        self.assertIsNone(first_execution_bound([self.executable('third')], None))

    def test_bare_names_resolve_through_path_not_the_current_directory(self):
        previous = os.getcwd()
        self.addCleanup(os.chdir, previous)
        os.chdir(self.root)  # a temporary directory, as in a platform row
        self.executable('tool')
        self.assertEqual(first_execution_bound(['tool', '--version'], 60), 60)  # not on PATH
        self.assertEqual(first_execution_bound(['sh', '-c', 'true'], 60), 60)
        with mock.patch.dict(os.environ, PATH=str(self.root)):
            self.assertEqual(first_execution_bound(['tool'], 60), FIRST_EXECUTION_TIMEOUT)

    def test_existing_executables_keep_their_bounds(self):
        self.assertEqual(first_execution_bound([sys.executable, '-c', 'pass'], 60), 60)
        self.assertEqual(first_execution_bound(['/bin/sh', '-c', 'true'], 60), 60)

    def test_a_fresh_launcher_makes_three_first_executions(self):
        source = self.root / 'source'
        (source / 'scripts').mkdir(parents=True)
        (source / 'scripts/bootstrap.py').write_text('')
        launcher = source / 'queuetie'
        launcher.write_text('#!/bin/sh\n')
        self.assertEqual(first_execution_bound([launcher, '--version'], 120), 3 * FIRST_EXECUTION_TIMEOUT)
        # The bootstrap ran the venv's interpreters; later direct runs keep their bounds.
        self.assertEqual(first_execution_bound([source / '.venv/bin/python', '-c', 'pass'], 120), 120)
        self.assertEqual(first_execution_bound([launcher, '--version'], 120), 120)

    def test_creating_a_venv_allows_for_its_new_interpreter(self):
        target = self.root / 'env'
        self.assertEqual(first_execution_bound([sys.executable, '-m', 'venv', target], 120), FIRST_EXECUTION_TIMEOUT)
        # The link pip and entry points run through is assessed separately.
        self.assertEqual(first_execution_bound([target / 'bin/python', '-m', 'pip'], 120), FIRST_EXECUTION_TIMEOUT)
        self.assertEqual(first_execution_bound([target / 'bin/queuetie', '--version'], 120), FIRST_EXECUTION_TIMEOUT)
        self.assertEqual(first_execution_bound([target / 'bin/queuetie', 'check'], 120), 120)

    def test_the_allowance_context_bounds_every_subprocess_run(self):
        tool = self.executable('tool')
        seen = []
        def record(*args, timeout=None, **kwargs):
            seen.append(timeout)
            return subprocess.CompletedProcess(args[0], 0, b'', b'')
        with mock.patch.object(subprocess, 'run', side_effect=record):
            with first_execution_allowance():
                subprocess.run([str(tool)], timeout=90)
                subprocess.run([str(tool)], timeout=90)
                subprocess.run('echo shell', shell=True, timeout=5)
            subprocess.run([str(self.executable('after'))], timeout=90)
        self.assertEqual(seen, [FIRST_EXECUTION_TIMEOUT, 90, 5, 90])

    def test_the_allowance_context_bounds_popen_timeouts(self):
        tool = self.executable('tool')
        waits = []
        original = subprocess.Popen
        with first_execution_allowance():
            for _ in range(2):
                process = subprocess.Popen([str(tool)], stdout=subprocess.PIPE)
                with mock.patch.object(original, 'communicate', side_effect=lambda input=None, timeout=None:
                                       waits.append(timeout) or (b'', None)):
                    process.communicate(timeout=30)
                process.wait(timeout=30)
            self.assertIsNot(subprocess.Popen, original)
        self.assertIs(subprocess.Popen, original)
        self.assertEqual(waits, [FIRST_EXECUTION_TIMEOUT, 30])

    def test_every_installation_module_uses_the_allowance(self):
        # Scripts that create executables, directly or through another such script
        # (a test using verify_codex_provider reaches verify_model_cli's launchers; 07.01).
        scripts = {p.stem: p.read_text(encoding='utf-8') for p in (ROOT / 'scripts').glob('*.py')}
        creating = {name for name, text in scripts.items()
                    if name != 'release_support' and CREATES_EXECUTABLES.search(text)}
        # release_support is the shared helper library (its allowance code names venvs);
        # using it creates no executable.
        while True:
            more = {name for name, text in scripts.items() if name not in creating | {'release_support'} and any(
                re.search(rf'\b{re.escape(other)}\b', text) for other in creating)}
            if not more:
                break
            creating |= more
        uses_script = re.compile(r'\b(?:' + '|'.join(map(re.escape, sorted(creating))) + r')\b')
        missing = []
        for path in sorted((ROOT / 'tests').glob('test_*.py')):
            text = path.read_text(encoding='utf-8')
            creates = CREATES_EXECUTABLES.search(text) or uses_script.search(text)
            if path.stem not in EXEMPT and creates and FIXTURE not in text:
                missing.append(path.stem)
        self.assertEqual(missing, [], 'add `from first_execution import setUpModule` (see docs/TESTING.md)')
        for name in EXEMPT:
            self.assertTrue((ROOT / 'tests' / f'{name}.py').exists(), name)


if __name__ == '__main__':
    unittest.main()

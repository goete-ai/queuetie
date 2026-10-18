"""34.01: Codex client efforts agree across the public describe/authoring/inspection/check paths.

Runs the source CLI in a disposable project with an isolated HOME, so no user
provider configuration, installed Codex client, cache or credential can take part.
Nothing here invokes a model; valid results only describe a local request.
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SOURCE = Path(__file__).resolve().parents[1]
REVISION = 'codex-capabilities-2026-10-17.1'
ASTRA_ULTRA = '{"model":"gpt-6-astra","model_reasoning_effort":"ultra"}'
SOL_ULTRA = ' {"model":"gpt-6.1-sol", "model_reasoning_effort":"ultra"}\n'
LEGACY = '{"model":"gpt-6-astra","model_reasoning_effort":"xhigh"}'
API_ONLY_ULTRA = '{"model":"gpt-5.2-codex","model_reasoning_effort":"ultra"}'
LUNA_ULTRA = '{"model":"gpt-6-luna","model_reasoning_effort":"ultra"}'


class CodexEffortCliTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix='queuetie codex effort ')
        self.addCleanup(directory.cleanup)
        root = Path(directory.name).resolve()
        self.home = root / 'home'; self.home.mkdir()
        self.project = root / 'project'; self.project.mkdir()
        self.env = {key: value for key, value in os.environ.items() if key in ('PATH', 'LANG', 'LC_ALL', 'TZ')}
        self.env.update(PYTHONPATH=str(SOURCE / 'src'), HOME=str(self.home), XDG_CONFIG_HOME=str(self.home / 'config'),
                        PYTHONDONTWRITEBYTECODE='1', PYTHONNOUSERSITE='1')
        self.run_cli('init')

    def run_cli(self, *args, expected=0):
        process = subprocess.run([sys.executable, '-m', 'queuetie', '--root', str(self.project), *args, '--json'],
                                 capture_output=True, text=True, env=self.env, cwd=self.project, timeout=300)
        self.assertEqual(process.returncode, expected, process.stdout + process.stderr)
        # JSON error envelopes are written to stderr; successes to stdout.
        return json.loads(process.stdout if expected == 0 else process.stderr)

    def tracker_digest(self):
        return {name: hashlib.sha256((self.project / name).read_bytes()).hexdigest()
                for name in ('TASKS.md', 'task-state.json') if (self.project / name).exists()}

    def assert_documented(self, row, raw, model, effort):
        self.assertEqual(row['model_override'], {'provider': 'codex', 'spec': raw})
        resolution = row['model_resolution']
        self.assertEqual((resolution['status'], resolution['diagnostics']), ('valid', []))
        description = resolution['description']
        self.assertEqual(description['raw_spec'], raw)
        self.assertEqual(description['requested'], {'model': model, 'model_reasoning_effort': effort})
        self.assertEqual(description['capability_check']['revision'], REVISION)
        self.assertEqual(description['capability_check']['documented_options'], ['model_reasoning_effort'])
        self.assertIs(description['capability_check']['service_verified'], False)
        return description

    def test_supported_client_efforts_agree_across_public_paths(self):
        described = self.run_cli('model', 'describe', '--provider', 'codex', '--spec', ASTRA_ULTRA, '--strict')['data']
        expected = self.assert_documented(described, ASTRA_ULTRA, 'gpt-6-astra', 'ultra')

        added = self.run_cli('add', '--title', 'Astra ultra', '--description', 'Exact client effort.',
                             '--model-provider', 'codex', '--model-spec', ASTRA_ULTRA,
                             '--model-validation', 'required')['data']
        self.assertTrue(added['model_validation']['accepted'])
        self.assertEqual(self.assert_documented(added['model_validation']['results'][0], ASTRA_ULTRA,
                                                'gpt-6-astra', 'ultra'), expected)
        legacy = self.run_cli('add', '--title', 'Legacy xhigh', '--description', 'Existing request.',
                              '--model-provider', 'codex', '--model-spec', LEGACY,
                              '--model-validation', 'required')['data']['task']
        plain = self.run_cli('add', '--title', 'Sol ultra', '--description', 'Edited later.')['data']['task']
        edited = self.run_cli('edit', plain, '--model-provider', 'codex', '--model-spec', SOL_ULTRA,
                              '--model-validation', 'required')['data']
        self.assert_documented(edited['model_validation']['results'][0], SOL_ULTRA, 'gpt-6.1-sol', 'ultra')

        inspected = self.run_cli('status', added['task'], '--resolve-model')['data']
        self.assertEqual(self.assert_documented(inspected, ASTRA_ULTRA, 'gpt-6-astra', 'ultra'), expected)
        checked = self.run_cli('check', '--strict-models')['data']['model_check']
        self.assertEqual(checked['result'], 'ok')
        self.assertEqual(checked['counts']['resolutions']['valid'], 3)
        rows = {row['task']: row for row in checked['tasks']}
        self.assertEqual(self.assert_documented(rows[added['task']], ASTRA_ULTRA, 'gpt-6-astra', 'ultra'), expected)
        self.assert_documented(rows[plain], SOL_ULTRA, 'gpt-6.1-sol', 'ultra')
        self.assert_documented(rows[legacy], LEGACY, 'gpt-6-astra', 'xhigh')
        # Interpretation never rewrites the stored exact requests.
        before = self.tracker_digest()
        self.run_cli('check', '--strict-models')
        self.assertEqual(self.tracker_digest(), before)

    def test_unverified_and_unsupported_efforts_keep_distinct_outcomes(self):
        described = self.run_cli('model', 'describe', '--provider', 'codex', '--spec', API_ONLY_ULTRA, '--strict')['data']
        resolution = described['model_resolution']
        self.assertEqual(resolution['status'], 'valid')
        self.assertEqual([d['code'] for d in resolution['diagnostics']], ['codex.unverified_capabilities'])
        self.assertEqual(resolution['description']['requested']['model_reasoning_effort'], 'ultra')
        self.assertEqual(resolution['description']['capability_check']['unverified_options'], ['model_reasoning_effort'])

        rejected = self.run_cli('model', 'describe', '--provider', 'codex', '--spec', LUNA_ULTRA, '--strict', expected=2)
        resolution = rejected['error']['details']['model_resolution']
        self.assertEqual((resolution['status'], resolution['reason']), ('invalid', 'invalid_model_spec'))
        self.assertEqual([d['code'] for d in resolution['diagnostics']], ['invalid_model_spec', 'codex.unsupported_effort'])
        before = self.tracker_digest()
        self.run_cli('add', '--title', 'Luna ultra', '--description', 'Documented incompatibility.',
                     '--model-provider', 'codex', '--model-spec', LUNA_ULTRA, '--model-validation', 'required',
                     expected=2)
        self.assertEqual(self.tracker_digest(), before)


if __name__ == '__main__':
    unittest.main()

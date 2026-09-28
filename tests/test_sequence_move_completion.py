"""Parser-derived move completion is read-only and never a source of consent."""
import os
from pathlib import Path
import subprocess
import sys
from unittest import mock

from queuetie.cli import build_parser
from queuetie.operations import add_task, done_task, change_state
from queuetie.shell_completion import suggest
from sequence_move_support import MoveCase
from sequence_transfer_support import managed, forbid_providers

ROOT = Path(__file__).resolve().parents[1]
ASSET = ROOT/'src/queuetie/shell/queuetie.bash'


class MoveCompletionTests(MoveCase):
    def words(self, *words):
        before = managed(self.root)
        with forbid_providers():
            result = suggest(['--root', str(self.root), 'move', *words])
        self.assertEqual(before, managed(self.root))
        return result

    def bash(self, *words, line=None):
        env = dict(os.environ, QUEUETIE_COMPLETION_PYTHON=sys.executable)
        for name in ('BASH_ENV', 'ENV'):
            env.pop(name, None)
        if line is None:
            script = ('source "$1"; shift; COMP_WORDS=("$@"); COMP_CWORD=$((${#COMP_WORDS[@]}-1)); '
                      '_queuetie_complete; printf "%s\\0" "${COMPREPLY[@]}"')
            args = [str(ASSET), 'queuetie', '--root', str(self.root), 'move', *words]
        else:
            script = ('source "$1"; COMP_LINE=$2; COMP_POINT=${#COMP_LINE}; '
                      'COMP_WORDBREAKS=$\' \\t\\n"\\\'><=;|&(:\'; '
                      '_queuetie_complete; printf "%s\\0" "${COMPREPLY[@]}"')
            args = [str(ASSET), line]
        before = managed(self.root)
        result = subprocess.run(['bash', '--noprofile', '--norc', '-c', script, 'move-completion', *args],
                                cwd=self.root, env=env, capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        self.assertEqual(result.stderr, b'')
        self.assertEqual(before, managed(self.root))
        return [v.decode() for v in result.stdout.split(b'\0') if v]

    def test_static_vocabulary_is_available_without_project_or_provider_reads(self):
        with mock.patch('queuetie.shell_completion.Tracker', side_effect=AssertionError('tracker')), \
             mock.patch('queuetie.shell_completion.discover_root', side_effect=AssertionError('discovery')), \
             forbid_providers():
            self.assertEqual(suggest(['mo']), ['move', 'model'])
            options = suggest(['move', '--'])
            for name in ('--source', '--to', '--detach', '--position', '--request-file', '--expected-revision',
                         '--acknowledge-gates', '--reopen', '--clear-selection', '--cancel-deferrals'):
                self.assertIn(name, options)
            self.assertEqual(suggest(['move', '--position', '']), [])
            self.assertEqual(suggest(['move', '--expected-revision', '']), [])
            self.assertEqual(suggest(['move', '--request-file', '']), [])

    def test_targets_are_live_ordinary_ids_and_aliases_with_no_duplicate_recommendation(self):
        add_task(self.root, 'G01.1', title='Never a move target')
        candidates = self.words('')
        self.assertIn('01.02', candidates)
        self.assertIn('alias-01.02', candidates)
        self.assertNotIn('G01.1', candidates)
        next_values = self.words('alias-01.02', '')
        self.assertNotIn('01.02', next_values)
        self.assertNotIn('alias-01.02', next_values)
        self.assertIn('01.03', next_values)

    def test_explicit_source_completion_uses_original_positions_and_alias_spelling(self):
        self.assertEqual(self.words('alias-01.02', '--source', 'alias-01.02='), ['alias-01.02=alpha:1'])
        self.assertEqual(self.words('01.04', '--source', '01.04='), ['01.04=none'])
        self.assertEqual(self.words('01.02', '01.03', '--source', '01.02=alpha:1', '--source', ''), ['01.03=alpha:2'])
        self.assertEqual(self.words('alias-01.02', '--source', '01.02=alpha:1', '--source', ''), [])
        self.assertEqual(self.words('01.02', '--source=01.'), ['--source=01.02=alpha:1'])

    def test_destination_names_are_existing_containers_not_task_or_provider_names(self):
        self.assertEqual(self.words('01.02', '--to', ''), ['alpha', 'beta', 'empty'])
        self.assertEqual(self.words('01.02', '--to=b'), ['--to=beta'])
        self.assertEqual(self.words('01.02', '--detach', '--to', ''), [])

    def test_file_mode_does_not_open_input_or_suggest_ignored_semantic_flags(self):
        with mock.patch('queuetie.shell_completion.Tracker', side_effect=AssertionError('tracker')):
            self.assertEqual(self.words('--request-file', 'untrusted.json', ''), [])
            options = self.words('--request-file', 'untrusted.json', '--')
        self.assertIn('--expected-revision', options)
        self.assertIn('--dry-run', options)
        self.assertNotIn('--source', options)
        self.assertNotIn('--to', options)
        self.assertNotIn('--include-optional', options)
        self.assertNotIn('--request-file', self.words('01.02', '--'))
        self.assertNotIn('--position', self.words('01.02', '--detach', '--'))
        self.assertNotIn('--detach', self.words('01.02', '--to', 'alpha', '--'))

    def test_companion_values_are_advisory_identities_not_automatic_actions(self):
        add_task(self.root, 'G01.1', title='Gate')
        done_task(self.root, '09.01', no_message=True)
        change_state(self.root, 'select', ident='01.01', reason='Exercise explicit completion suggestions.')
        change_state(self.root, 'defer', ident='02.02', reason='Explicit wait')
        self.assertEqual(self.words('--acknowledge-gates', ''), ['G01.1'])
        self.assertEqual(self.words('--reopen', ''), ['09.01'])
        self.assertEqual(self.words('--clear-selection', ''), ['01.01'])
        self.assertEqual(self.words('--cancel-deferrals', ''), ['02.02'])
        self.assertEqual(self.words('--reopen', '09.01', ''), [])

    def test_missing_lock_stays_missing_for_dynamic_completion(self):
        (self.root/'.task-state.lock').unlink()
        self.assertIn('alpha', self.words('--to', ''))
        self.assertFalse((self.root/'.task-state.lock').exists())

    def test_real_bash_completes_sources_and_destinations(self):
        self.assertEqual(self.bash('alias-01.02', '--source', 'alias-01.02='), ['alias-01.02=alpha:1'])
        self.assertEqual(self.bash('01.02', '--to', 'b'), ['beta'])
        self.assertIn('01.03', self.bash('01.02', ''))

    def test_real_bash_request_file_paths_preserve_spaces_and_literal_shell_text(self):
        path = self.root/'request café ; $(touch sentinel).json'
        path.write_text('{}')
        self.assertEqual(self.bash('--request-file', 'request'), [path.name])
        self.assertEqual(self.bash('--request-file=request'), ['--request-file='+path.name])
        self.assertFalse((self.root/'sentinel').exists())

    def test_readline_equals_and_colon_reconstruction_preserves_source_locator(self):
        import shlex
        prefix = 'queuetie --root '+shlex.quote(str(self.root))+' move alias-01.02 --source '
        # Readline replaces only the word fragment after its last '=' / ':'.
        self.assertEqual(self.bash(line=prefix+'alias-01.02='), ['alpha:1'])
        self.assertEqual(self.bash(line=prefix+'alias-01.02=alpha:'), ['1'])

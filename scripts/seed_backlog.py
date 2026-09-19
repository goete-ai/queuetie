#!/usr/bin/env python3
"""Create the frozen initial backlog using public queuetie commands, never file templates.

For a NEW tracker only. Subsequent work must use the evolving root catalogue;
this script refuses existing tracker files rather than resetting or reconciling them.
"""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

SOURCE = Path(__file__).resolve().parents[1]
TRACKER_FILES = ('TASKS.md', 'TODO.md', 'DONE.md', 'task-state.json', 'task-policy.json', 'queuetie.toml')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--root', type=Path, required=True, help='new tracker directory, possibly containing source files')
    parser.add_argument('--log', type=Path, help='write the actual command/output transcript as JSON Lines')
    args = parser.parse_args(argv)
    root = args.root.resolve()
    try:
        existing = [name for name in TRACKER_FILES if os.path.lexists(root / name)]
        if existing:
            raise ValueError('refusing to replace an initialized or partial tracker: ' + ', '.join(existing))
        if args.log is not None and args.log.resolve() in {root / n for n in TRACKER_FILES}:
            raise ValueError('transcript path must be separate from tracker files')
        data = json.loads((SOURCE / 'scripts/backlog-seed.json').read_text(encoding='utf-8'))
        environment = dict(os.environ, PYTHONPATH=str(SOURCE / 'src'), PYTHONNOUSERSITE='1')
        records = []
        def run(*arguments):
            command = [sys.executable, '-P', '-m', 'queuetie', '--root', str(root), *arguments, '--json']
            result = subprocess.run(command, cwd=SOURCE, env=environment, text=True,
                                    encoding='utf-8', capture_output=True, timeout=120)
            records.append({'argv': command, 'exit': result.returncode,
                            'stdout': result.stdout, 'stderr': result.stderr})
            if args.log is not None:
                args.log.parent.mkdir(parents=True, exist_ok=True)
                args.log.write_text(''.join(json.dumps(row, ensure_ascii=False) + '\n' for row in records), encoding='utf-8')
            if result.returncode:
                raise ValueError('queuetie failed; partial progress is retained for inspection: ' + result.stderr.strip())
            return json.loads(result.stdout)['data']
        optional = [s['group'] for s in data['sequences'] if s['optional']]
        run('init', *(arg for group in optional for arg in ('--optional-group', group)))
        with tempfile.TemporaryDirectory(prefix='queuetie-seed-inputs-') as directory:
            inputs = Path(directory)
            for sequence in data['sequences']:
                description = inputs / (sequence['id'] + '.md')
                description.write_text(sequence['description'], encoding='utf-8')
                run('add', '--sequence', sequence['id'], '--title', sequence['title'],
                    '--description-file', str(description))
            for task in data['tasks']:
                description = inputs / (task['id'] + '.md')
                description.write_text(task['description'], encoding='utf-8')
                arguments = ['add', task['id'], '--title', task['title'], '--priority', str(task['priority']),
                             '--description-file', str(description), '--in-sequence', task['sequence']]
                for field in ('requires', 'after'):
                    if task[field]:
                        arguments.extend(['--' + field, *task[field]])
                run(*arguments)
        run('sync')
        run('check', '--generated')
        summary = run('status')
        print(json.dumps({'root': str(root), 'commands': len(records), 'sequences': len(data['sequences']),
                          'tasks': summary['tasks'], 'pending': summary['pending'],
                          'optional_excluded_pending': summary['optional_excluded_pending'],
                          'note': 'All items start pending. Mark only actually verified work done with a completion message.'}, indent=2))
        return 0
    except (OSError, UnicodeError, ValueError, subprocess.TimeoutExpired) as error:
        print(f'seed_backlog: {error}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())

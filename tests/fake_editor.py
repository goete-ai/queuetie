#!/usr/bin/env python3
"""Deterministic editor executable for authoring tests; never installed with queuetie."""
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import time


def main():
    config_path, draft_name = sys.argv[1:]
    case = json.loads(Path(config_path).read_text())
    draft = Path(draft_name)
    if case.get('capture'):
        Path(case['capture']).write_text(json.dumps({'seed': draft.read_text(), 'argv': sys.argv,
              'mode': stat.S_IMODE(draft.stat().st_mode),
              'directory_mode': stat.S_IMODE(draft.parent.stat().st_mode)}))
    if 'text' in case:
        draft.write_bytes(case['text'].encode('utf-8'))
    if 'hex' in case:
        draft.write_bytes(bytes.fromhex(case['hex']))
    if case.get('atomic'):
        replacement = draft.with_suffix('.swap')
        replacement.write_text(case['text'],encoding='utf-8')
        replacement.replace(draft)
    for argv in case.get('commands', []):
        result = subprocess.run(argv, text=True, capture_output=True, timeout=20)
        if result.returncode:
            print(result.stderr, file=sys.stderr)
            return 80
    if case.get('ready'):
        Path(case['ready']).write_text('ready')
        deadline = time.monotonic() + 30
        while not Path(case['release']).exists():
            if time.monotonic() > deadline:
                return 81
            time.sleep(0.01)
    if case.get('symlink'):
        draft.unlink()
        draft.symlink_to(case['symlink'])
    if case.get('fifo'):
        draft.unlink()
        os.mkfifo(draft)
    if case.get('delete'):
        draft.unlink()
    if case.get('stdout'):
        print(case['stdout'],flush=True)
    return case.get('exit',0)


if __name__ == '__main__':
    raise SystemExit(main())

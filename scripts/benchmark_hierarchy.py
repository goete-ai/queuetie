#!/usr/bin/env python3
"""Measure parent-related hotspots with identical fixtures across source versions.

Example: python scripts/benchmark_hierarchy.py --source-root /path/to/queuetie \
    --sizes 1000 3000 6000 --repeat 3 --output /tmp/parent-benchmark.json
Only disposable temporary projects are mutated. No network or third-party tools.
"""
from __future__ import annotations
import argparse
from contextlib import redirect_stdout
import hashlib
import io
import json
from pathlib import Path
import platform
import statistics
import sys
import tempfile
import time


def fixture(size, *, chain=False, completed_joint=False):
    blocks = ['# Parent benchmark\n\n']
    for n in range(size):
        ident = f'01.{n}'
        metadata = {'requires': [], 'after': [], 'priority': 100,
                    'unit': 'all-work' if completed_joint else None}
        if chain and n:
            metadata['parent'] = f'01.{n-1}'
        blocks.append(f'<a id="todo-01-{n}"></a>\n\n'
                      f'- [{"x" if completed_joint else " "}] **{ident} — Work {n}**\n\n'
                      '<!-- task: ' + json.dumps(metadata) + ' -->\n\n'
                      'Stable acceptance description.\n\n')
    return ''.join(blocks)


def measure(fn, repeats):
    fn()  # Warm imports/allocator; report every timed sample, not the best one.
    samples, output = [], None
    for _ in range(repeats):
        start = time.perf_counter()
        output = fn()
        samples.append(time.perf_counter() - start)
    result = {'seconds': samples, 'median_seconds': statistics.median(samples)}
    if isinstance(output, str):
        raw = output.encode('utf-8')
        result.update(output_bytes=len(raw), output_sha256=hashlib.sha256(raw).hexdigest())
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--source-root', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--sizes', type=int, nargs='+', default=[1000, 3000, 6000])
    parser.add_argument('--repeat', type=int, default=3)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(argv)
    if args.repeat < 1 or any(size < 2 for size in args.sizes):
        parser.error('repeat must be positive and every size at least two')
    if args.output.exists():
        parser.error('output exists; preserve previous measurements with a new path')
    source = args.source_root.resolve() / 'src'
    if not (source / 'queuetie/__init__.py').is_file():
        parser.error('--source-root must contain src/queuetie')
    sys.path.insert(0, str(source))
    import queuetie
    from queuetie.cli import _human_status
    from queuetie.operations import initialize, edit_task, _edited_catalogue
    from queuetie.tracker import Tracker, empty_state
    records = []
    for size in args.sizes:
        with tempfile.TemporaryDirectory(prefix='queuetie parent benchmark ') as temporary:
            root = Path(temporary)
            text = fixture(size)
            flat = Tracker(root, state=empty_state(), catalogue_text=text, _head=None)
            ids = list(flat.tasks)[1:]
            row = {'size': size, 'flat_catalogue_bytes': len(text.encode()),
                   'batch_parent_replacements': measure(
                       lambda: _edited_catalogue(flat, ids, {'parent': '01.0'}), args.repeat)}
            deep = Tracker(root, state=empty_state(), catalogue_text=fixture(size, chain=True), _head=None)
            row['deep_tree_todo'] = measure(deep.markdown, args.repeat)
            tree = deep.tree()
            def human():
                with redirect_stdout(io.StringIO()) as stream:
                    _human_status(tree)
                return stream.getvalue()
            row['deep_tree_human'] = measure(human, args.repeat)
            # Imported completed joint work deliberately has no explicit edges.
            # The old parent edit nevertheless walked all members for every done
            # item; full public edit timings include parsing, validation and I/O.
            (root / 'TASKS.md').write_text(fixture(size, completed_joint=True), encoding='utf-8')
            initialize(root)
            iteration = 0
            def edit():
                nonlocal iteration
                iteration += 1
                updated = edit_task(root, '01.1', changes={'parent': '01.0' if iteration % 2 else None})
                assert updated.parents['01.1'] == ('01.0' if iteration % 2 else None)
                assert not any(updated.edges.values())
            row['public_completed_joint_parent_edit'] = measure(edit, args.repeat)
            records.append(row)
    result = {'schema_version': 1, 'version': queuetie.__version__,
              'python': platform.python_version(), 'system': platform.system(),
              'machine': platform.machine(), 'repeat': args.repeat, 'records': records,
              'benchmark_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              'source_sha256': {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                                for p in sorted((source / 'queuetie').glob('*.py'))},
              'scope': 'Local isolated hotspot and public-edit measurements, not a general CLI speed claim.'}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('x', encoding='utf-8') as stream:
        json.dump(result, stream, indent=2)
        stream.write('\n')
    print(json.dumps({'version': result['version'], 'output': str(args.output), 'sizes': args.sizes}))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

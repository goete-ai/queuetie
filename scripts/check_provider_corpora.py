#!/usr/bin/env python3
"""Run the shared and provider-owned offline corpus/conformance checks for 22.02.

No provider catalogue updates, model calls, ledger writes, or release gates.
Build tools for the existing example installation tests are local prerequisites;
the project has no runtime dependency and this command never installs from PyPI.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys
import unittest

from test import run_suite, write_report

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'src'), str(ROOT/'tests')]
from provider_acceptance_support import FIRST_PARTY, load_corpus

MODULES = tuple(name for provider in FIRST_PARTY for name in (
    f'test_{provider}_grammar_contract', f'test_{provider}_provider',
    f'test_{provider}_provider_integration')) + (
    'test_provider_conformance', 'test_provider_conformance_integration',
    'test_provider_acceptance', 'test_provider_cross_isolation',
)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--json-report', type=Path, required=True)
    args = parser.parse_args(argv)
    output = args.json_report.resolve()
    if output.suffix != '.json' or output.exists():
        parser.error('--json-report must be a new JSON file')
    if ROOT in output.parents and output.relative_to(ROOT).parts[0] not in {'build', 'verification'}:
        parser.error('in-tree reports belong under build/ or verification/')
    os.environ['PYTHONPATH'] = str(ROOT/'src') + os.pathsep + str(ROOT/'tests')
    corpus = load_corpus()
    suite = unittest.defaultTestLoader.loadTestsFromNames(MODULES)
    report = run_suite(suite)
    report.update(task='22.02', modules=list(MODULES),
        scope='frozen-offline-provider-interpretation', live_service_verified=False,
        providers={provider: {'counts': row['counts'], 'corpus_sha256': row['fingerprint'],
                              'identity': row['entry']['identity']}
                   for provider, row in corpus.items()})
    write_report(output, report)
    print(json.dumps({'passed': report['passed'], 'complete': report['complete'],
                      'counts': report['counts'], 'report': str(output)}))
    # A skip is visible and never masquerades as full local acceptance. The
    # managed result can document a concrete environment exception separately.
    return 0 if report['complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())

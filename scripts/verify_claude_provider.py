#!/usr/bin/env python3
"""Qualify frozen offline Claude behavior in source, fresh wrapper and isolated wheel.

Use local requirements-dev build tools. This is finite local syntax/capability
qualification, never account/service verification or a cross-platform claim.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys
import tempfile
import traceback

from release_support import manifest, save_json
from verify_model_cli import MODES, qualify_mode, platform_rows
from verify_platform import preflight

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tests'))
from claude_cli_scenario import run_scenario, scenario_passed, PHASES, CHECKS


def verify(output: Path, *, mode: str='all', root: Path=ROOT) -> dict:
    root,output=Path(root).resolve(),Path(output).resolve()
    if mode not in (*MODES,'all'):raise ValueError('unknown launch mode')
    if output==root or root in output.parents and output.relative_to(root).parts[0] not in {'build','verification'}:
        raise ValueError('evidence belongs outside source inputs or under build/verification')
    output.mkdir(parents=True,exist_ok=False)
    before=manifest(root);save_json(output/'inputs.json',before)
    modes=MODES if mode=='all' else (mode,)
    report=dict(schema_version=1,task='18.03',passed=False,status='running',modes=list(modes),runs={},
        source=str(root),uid=os.geteuid(),started_at=datetime.now(timezone.utc).isoformat(),
        scope='frozen-offline-claude-provider',live_service_verified=False,full_suite=False,
        phases=list(PHASES),checks=list(CHECKS))
    save_json(output/'result.json',report)
    try:
        identity,problems=preflight(bash='/bin/bash')
        report.update(environment=identity,setup_errors=problems)
        if problems:
            report['status']='setup_error'
            return report
        with tempfile.TemporaryDirectory(prefix='queuetie Claude qualification ') as temporary:
            for selected in modes:
                result=qualify_mode(selected,Path(temporary)/selected,root=root,output=output/selected,
                    before=before,scenario_runner=run_scenario,scenario_validator=scenario_passed)
                scenario=json.loads((output/selected/'scenario.json').read_text())
                probe=scenario['probes'][0]['result']
                if selected in ('wrapper','wheel') and any(probe['vendor_sdk_present'].values()):
                    raise ValueError('isolated environment unexpectedly contains a vendor SDK')
                result.update(direct_cases=len(probe['cases']),worker_cases=sum(r['cases'] for r in scenario['corpus']),
                    worker_attempts=sum(r['attempts'] for r in scenario['corpus']),
                    vendor_sdk_present=probe['vendor_sdk_present'])
                save_json(output/selected/'result.json',result)
                report['runs'][selected]=result;save_json(output/'result.json',report)
        report['passed']=set(report['runs'])==set(modes) and all(r['passed'] for r in report['runs'].values())
        report['status']='passed' if report['passed'] else 'failed'
    except KeyboardInterrupt:
        report.update(passed=False,status='interrupted')
    except Exception as error:
        report.update(passed=False,status='failed',message=str(error),traceback=traceback.format_exc())
    finally:
        report['source_inputs_unchanged']=before==manifest(root)
        if not report['source_inputs_unchanged']:
            report.update(passed=False,status='failed',message='source inputs changed during qualification')
        if 'environment' in report:
            report['platform_rows']=platform_rows(root,report['environment'],local_passed=report['passed'])
        report['finished_at']=datetime.now(timezone.utc).isoformat()
        save_json(output/'result.json',report)
    return report


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--mode',choices=(*MODES,'all'),default='all')
    args=parser.parse_args(argv)
    try: report=verify(args.output,mode=args.mode)
    except (OSError,ValueError) as error:parser.error(str(error))
    print(json.dumps(dict(passed=report['passed'],status=report['status'],report=str(args.output/'result.json'))))
    return 0 if report['passed'] else 130 if report['status']=='interrupted' else 1


if __name__=='__main__':raise SystemExit(main())

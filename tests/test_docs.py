"""Maintained documentation links and the exact executable source examples."""
from __future__ import annotations

import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
from first_execution import setUpModule  # first executions get the scan allowance (44.09)


def run_examples(command, destination, *, env):
    destination=Path(destination)
    records=[]
    sys.path.insert(0,str(ROOT/'scripts'))
    from release_support import FIRST_LAUNCH_TIMEOUT
    for index,name in enumerate(('newcomer','maintainer')):
        project=destination/name;project.mkdir(parents=True)
        arguments=['bash',str(ROOT/'docs/examples'/f'{name}.sh')]
        # The first example bootstraps a fresh launcher's new venv; see FIRST_LAUNCH_TIMEOUT.
        result=subprocess.run(arguments,cwd=project,env=dict(env,QUEUETIE=str(command)),
                              text=True,encoding='utf-8',capture_output=True,
                              timeout=120+(FIRST_LAUNCH_TIMEOUT if index==0 else 0))
        records.append(dict(example=name,exit_code=result.returncode,stdout=result.stdout,stderr=result.stderr))
        if result.returncode:
            raise AssertionError(result.stdout+result.stderr)
    return records


def prose(text):
    lines=[];fence=None
    for line in text.splitlines():
        match=re.match(r'^\s{0,3}(`{3,}|~{3,})',line)
        if match:
            token=match[1]
            if fence is None:fence=token[0]
            elif fence==token[0]:fence=None
            continue
        if fence is None:lines.append(line)
    return '\n'.join(lines)


class DocumentationTests(unittest.TestCase):
    def test_maintained_local_documentation_links_resolve(self):
        paths=[ROOT/'README.md',ROOT/'CHANGELOG.md',*sorted((ROOT/'docs').rglob('*.md'))]
        count=0
        for path in paths:
            for target in re.findall(r'(?<!!)\[[^\]\n]+\]\(([^)\n]+)\)',prose(path.read_text(encoding='utf-8'))):
                parsed=urlsplit(target.strip('<>'))
                if parsed.scheme or not parsed.path:continue
                candidate=(path.parent/unquote(parsed.path)).resolve()
                relative=candidate.relative_to(ROOT)
                # Historical verification outputs intentionally need not be present
                # in an sdist or clean testing copy. The full ZIP retains these links.
                if relative.parts and relative.parts[0]=='verification':continue
                self.assertTrue(candidate.exists(),f'{path.name}: missing {target}')
                if candidate.name in {'TASKS.md','DONE.md'} and parsed.fragment.startswith('todo-'):
                    self.assertIn(f'id="{parsed.fragment}"',candidate.read_text(encoding='utf-8'),target)
                count+=1
        self.assertGreater(count,70)

    def test_documented_examples_run_through_fresh_source_wrapper(self):
        with tempfile.TemporaryDirectory(prefix='queuetie docs examples ') as directory:
            base=Path(directory);source=base/'source';source.mkdir()
            shutil.copytree(ROOT/'src',source/'src',ignore=shutil.ignore_patterns('__pycache__'))
            (source/'scripts').mkdir();shutil.copy2(ROOT/'scripts/bootstrap.py',source/'scripts/bootstrap.py')
            for name in ('queuetie','requirements.txt'):shutil.copy2(ROOT/name,source/name)
            env=dict(os.environ,QUEUETIE_PYTHON=sys.executable,PIP_NO_INDEX='1',PYTHONDONTWRITEBYTECODE='1')
            for key in ('QUEUETIE_VENV','BASH_ENV','ENV','PYTHONPATH'):env.pop(key,None)
            results=run_examples(source/'queuetie',base/'examples',env=env)
            self.assertEqual(len(results),2)
            self.assertTrue(all(row['exit_code']==0 for row in results))
            from queuetie.tracker import Tracker
            self.assertEqual(Tracker(base/'examples/newcomer').done,{'01.01'})
            maintained=Tracker(base/'examples/maintainer')
            self.assertEqual(maintained.done,{'01.01','01.02'})
            self.assertFalse(maintained.tasks['90.01'].done)
            self.assertIsNone(maintained.active())

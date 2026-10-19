"""Representative automation handoff; prints a recommendation, executes nothing.

python test_guidance.py /absolute/project/root 01.01
This is a consumer example, not Codette's implemented prompt router.
"""
import argparse
import json
from pathlib import Path

from queuetie.api import Project


def recommendation(project, ident, *, default_run_tests=True, default_new_tests=False):
    snapshot = project.capture()
    context = snapshot.status(ident, context=True).data
    rows = context['members']
    decisions = []
    for row in rows:
        guidance = row['test_guidance']
        run = default_run_tests if guidance['run_tests']=='inherit' else guidance['run_tests']=='required'
        new = default_new_tests if guidance['new_tests']=='inherit' else guidance['new_tests']=='required'
        # Requiring new tests cannot silently take the no-tests prompt branch.
        decisions.append(dict(task=row['task'], guidance=guidance, run_tests=run, new_tests=new,
                              conflicting_guidance=not run and new))
    requires_tests = any(row['run_tests'] or row['new_tests'] for row in decisions)
    return dict(task=context['task'], revision=snapshot.revision,
        prompt='initial' if requires_tests else 'initial_no_tests', members=decisions,
        acceptance_review_required=True, context=context,
        notice='Guidance is not test evidence or an acceptance exemption. Review each full definition before work.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root',type=Path)
    parser.add_argument('task')
    args=parser.parse_args()
    print(json.dumps(recommendation(Project(args.root),args.task),ensure_ascii=True))

"""40.02: the roadmap stays bounded and fast on a large catalogue (integration tier).

Authoring 40 milestones and 3 releases through the API takes about half a
minute, so this lives apart from the routine roadmap tests.
"""
import json
import time

from queuetie.milestone_ops import change_milestone
from queuetie.operations import change_state, initialize
from queuetie.release_ops import change_release
from queuetie.tracker import Tracker
from queuetie.validation import check_project
from test_product import ProductCase
from test_roadmap import cli, entries


class RoadmapScaleTests(ProductCase):
    def test_large_catalogue_stays_bounded(self):
        """1,290 tasks in long sequences, 40 milestones across 3 releases."""
        out = ['# Task catalogue', '']
        ids = []
        for s in range(6):
            group = f'{s + 10:02d}'
            chain = [f'{group}.{i + 1:03d}' for i in range(215)]
            ids += chain
            out += [f'## {group} — Tasks', '']
            for i, ident in enumerate(chain):
                meta = dict(requires=[], after=[], priority=100, unit=None, labels=[f'area-{i % 10}'])
                out += [f'<a id="todo-{group}-{i + 1:03d}"></a>', '', f'- [ ] **{ident} — Task {ident}**', '',
                        f'<!-- task: {json.dumps(meta)} -->', '']
            out += [f'## Sequence chain-{s} — Chain {s}', '', f'<!-- sequence: {json.dumps(dict(items=chain))} -->', '']
        gates = [f'G{50 + m}.1' for m in range(40)] + ['G91.1', 'G92.1', 'G93.1']
        for gate in gates:
            out += [f'## {gate[1:3]} — Tasks', '', f'<a id="todo-{gate.lower().replace(".", "-")}"></a>', '',
                    f'- [ ] **{gate} — Gate {gate}**', '',
                    f'<!-- task: {json.dumps(dict(requires=[], after=[], priority=100, unit=None))} -->', '']
        (self.root / 'TASKS.md').write_text('\n'.join(out), encoding='utf-8')
        initialize(self.root)
        for m in range(40):
            change_milestone(self.root, 'add', f'm{m:02d}', title=f'Milestone {m}', items=ids[m::40],
                             gate=f'G{50 + m}.1', convert_gate=True)
        for r in range(3):
            names = [f'm{m:02d}' for m in range(r * 13, min(40, r * 13 + 13))]
            change_release(self.root, 'add', f'r{r}', title=f'Release {r}', gate=f'G{91 + r}.1', convert_gate=True,
                           commitments=[{'milestone': n} for n in names],
                           requires=[f'G{50 + int(n[1:])}.1' for n in names])
        # Configure the view after authoring, so setup does not render it 43 times.
        with (self.root / 'queuetie.toml').open('a', encoding='utf-8') as stream:
            stream.write('\n[views]\nroadmap = "views/Roadmap.md"\n')
        started = time.monotonic()
        code, raw, err = cli(self.root, 'status', '--roadmap', '--json')
        elapsed = time.monotonic() - started
        self.assertEqual(code, 0, err)
        report = json.loads(raw)['data']
        self.assertTrue(all(len(e['members']) <= 50 for e in entries(report).values()))
        self.assertEqual(sum(e['members_matched'] for e in entries(report).values()), 1290)
        # Output scales with displayed rows (here all 1,290, since each milestone has
        # about 32 members, under the 50-row bound), never with paths or the graph.
        shown = sum(len(e['members']) for e in entries(report).values())
        self.assertEqual(shown, 1290)
        self.assertLess(len(raw) / shown, 1_200)
        self.assertLess(elapsed, 60)  # generous CI bound; about a second locally
        code, small, err = cli(self.root, 'status', '--roadmap', '--json', '--member-limit', '5')
        self.assertEqual(code, 0, err)
        self.assertLess(len(small), 300_000)
        code, one, err = cli(self.root, 'status', '--roadmap', '--json', '--only-release', 'r0', '--limit', '1')
        self.assertEqual(code, 0, err)
        self.assertLess(len(one), len(raw) / 2)
        started = time.monotonic()
        change_state(self.root, 'sync')
        self.assertLess(time.monotonic() - started, 60)  # rendered on every write; about 1.4 s locally
        view = (self.root / 'views/Roadmap.md').read_bytes()
        self.assertLess(len(view), 500_000)  # about 265 KB
        self.assertEqual(check_project(Tracker(self.root), generated=True)['warnings'], [])

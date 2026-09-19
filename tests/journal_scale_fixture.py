"""Synthetic journal workloads; no caller-supplied verification is invented."""
import hashlib
import json
from pathlib import Path
from queuetie.tracker import empty_state


def write_history(root, count=100, cycles=2):
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    state = dict(empty_state(), schema=5, removed={}, pending_removal=None,
                 completions={}, pending_completion=None, lifecycle=[], pending_lifecycle=None)
    catalogue, journal = ['# Synthetic task fixture\n\n'], ['# Synthetic journal fixture\n\n']
    for number in range(count):
        ident = f'01.{number + 1:02}'
        title = 'Synthetic completed task ' + ident
        anchor = 'todo-' + ident.replace('.', '-')
        catalogue.append(f'<a id="{anchor}"></a>\n\n- [x] **{ident} — {title}**\n\n'
                         '<!-- task: {"requires": [], "after": [], "priority": 100, "unit": null} -->\n\nFixture description.\n\n')
        journal.append(f'<a id="{anchor}"></a>\n## {ident} — {title}\n\n')
        history = []
        for cycle in range(cycles):
            cid = f'{number * cycles + cycle + 1:032x}'
            payload = f'Synthetic evidence fixture for {ident}.\n'
            digest = hashlib.sha256(payload.encode()).hexdigest()
            event = dict(cycle=cid, digest=digest, recorded_at='2026-01-01T00:00:00+00:00', head=None)
            history.append(event)
            journal.append(f'### Completion recorded {event["recorded_at"]}\n\nRecorded without Git history.\n\n'
                           f'<!-- task-completion: {ident} cycle={cid} {digest} -->\n'
                           + payload + f'<!-- /task-completion: {ident} cycle={cid} {digest} -->\n\n')
            if cycle + 1 < cycles:
                state['lifecycle'].append(dict(operation='reopen', operation_id=f'{(1 << 100) + number * cycles + cycle:032x}',
                    task=ident, tasks=[ident], reason='Synthetic reopening fixture', recorded_at=event['recorded_at'],
                    head=None, completion_counts={ident: cycle + 1}, archives={}, source='recorded'))
        state['completions'][ident] = history
    for name, text in [('TASKS.md', ''.join(catalogue)), ('DONE.md', ''.join(journal)),
                       ('task-state.json', json.dumps(state) + '\n')]:
        (root / name).write_text(text, encoding='utf-8')

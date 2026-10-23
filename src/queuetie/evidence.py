"""Append completion cycles while preserving every existing journal byte."""
from __future__ import annotations
import hashlib
from .errors import require
from .journal import parse_journal


def completion_evidence(done_text, task, payload, head, *, cycle, recorded_at,
                        catalogue_link='TASKS.md', done_name='DONE.md', acceptance=None):
    """Append one explicitly identified event, or verify an exact event retry."""
    journal = parse_journal(done_text, name=done_name)
    digest = hashlib.sha256(payload.encode('utf-8')).hexdigest()
    entry = journal.by_cycle.get(cycle)
    if entry is not None:
        require(entry.task == task.id and entry.digest == digest and entry.payload == payload and
                entry.head == head and entry.recorded_at == recorded_at and entry.acceptance == acceptance,
                f'{done_name}: recorded evidence for {task.id} was altered or conflicts with this cycle', code='conflict')
        return done_text, True
    require(not task.done, f'{task.id} is already complete with different or legacy evidence; '
            'review the existing record, or explicitly reopen the task before recording a new completion', code='conflict')
    opening = f'<!-- task-completion: {task.id} cycle={cycle} {digest} -->\n'
    closing = f'<!-- /task-completion: {task.id} cycle={cycle} {digest} -->'
    history = f'Recorded at HEAD `{head}`.' if head else 'Recorded without Git history.'
    frozen = ''
    if acceptance is not None:
        from .acceptance import canonical, fingerprint
        # Escape comment delimiters in authored contract text. The snapshot hash
        # binds decoded values; the evidence payload keeps its original digest.
        encoded = canonical(acceptance).replace('<', '\\u003c').replace('>', '\\u003e').replace('&', '\\u0026')
        frozen = f'<!-- task-acceptance: {fingerprint(acceptance)} {encoded} -->\n'
    record = (f'### Completion recorded {recorded_at}\n\n'
              f'Canonical task: [{task.id}]({catalogue_link}#{task.anchor}). {history}\n\n'
              + frozen + opening + payload + closing + '\n')
    section = journal.sections.get(task.id)
    if section is None:
        before = done_text if done_text else '# Completed work\n'
        separator = '\n' * max(0, 2 - (len(before) - len(before.rstrip('\n'))))
        result = (before + separator + f'<a id="{task.anchor}"></a>\n'
                  f'## {task.id} — {task.title}\n\n' + record)
    else:
        before, after = done_text[:section.end], done_text[section.end:]
        separator = '\n' * max(0, 2 - (len(before) - len(before.rstrip('\n'))))
        # A record ends the file with one newline (no blank line for `git diff
        # --check` to flag), but keeps a blank line before a following section.
        result = before + separator + record + ('\n' if after and not after.startswith('\n') else '') + after
    parse_journal(result, name=done_name)  # Reject unsafe payload/structure before publication.
    return result, False

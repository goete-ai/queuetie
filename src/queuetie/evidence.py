"""Append-only, retry-deduplicated completion messages in existing Markdown journals."""
from datetime import datetime, timezone
import hashlib
import re
from .catalogue import ID, structure_text
from .errors import require

def completion_evidence(done_text, task, payload, head, *, catalogue_link='TASKS.md', done_name='DONE.md'):
    """Append inside the task's existing section; exact retries keep its bytes."""
    digest = hashlib.sha256(payload.encode('utf-8')).hexdigest()
    opening = f'<!-- task-completion: {task.id} {digest} -->\n'
    closing = f'<!-- /task-completion: {task.id} {digest} -->'
    # Existing handwritten evidence uses the same canonical task anchor. A
    # heading-only section is also retained rather than duplicated or replaced.
    visible = structure_text(done_text)
    anchor = re.compile(r'^<a id="' + re.escape(task.anchor) + r'"></a>\s*$', re.M)
    anchors = list(anchor.finditer(visible))
    require(len(anchors) <= 1, f'{done_name}: duplicate anchor for {task.id}')
    headings = list(re.finditer(r'^## ' + re.escape(task.id) + r' — .*$', visible, re.M))
    require(len(headings) <= 1, f'{done_name}: duplicate task section for {task.id}')
    start = anchors[0].start() if anchors else headings[0].start() if headings else None
    end = len(done_text)
    if start is not None:
        # Find the next task, allowing ordinary subheadings within the evidence.
        boundary = re.search(r'^<a id="todo-(?:g)?\d{2}-\d+(?:-\d+)*"></a>|^## (' + ID + r') — ',
                             visible[start + 1:], re.M)
        if boundary:
            candidate = start + 1 + boundary.start()
            # The same task's heading follows its own anchor, not a new section.
            if anchors and headings and candidate == headings[0].start():
                boundary = re.search(r'^<a id="todo-(?:g)?\d{2}-\d+(?:-\d+)*"></a>|^## (' + ID + r') — ',
                                     visible[headings[0].end():], re.M)
                candidate = headings[0].end() + boundary.start() if boundary else len(done_text)
            end = candidate
    if opening in done_text:
        require(done_text.count(opening) == 1 and done_text.count(closing) == 1,
                f'{done_name}: duplicate completion record for {task.id}')
        expected = opening + payload + closing
        require(start is not None and expected in done_text[start:end],
                f'{done_name}: recorded evidence for {task.id} was altered; reconcile it before retrying')
        return done_text, True
    require(not task.done, f'{task.id} is already complete with different or legacy evidence; '
            'review the existing record, or explicitly reopen the task before recording a new completion')
    date = datetime.now(timezone.utc).date().isoformat()
    history = f'Recorded at HEAD `{head}`.' if head else 'Recorded without Git history.'
    record = (f'### Completion recorded {date}\n\n'
              f'Canonical task: [{task.id}]({catalogue_link}#{task.anchor}). {history}\n\n'
              + opening + payload + closing + '\n\n')
    if start is None:
        prefix = done_text if done_text else '# Completed work\n'
        separator = '\n' * max(0, 2 - (len(prefix) - len(prefix.rstrip('\n'))))
        return (prefix + separator + f'<a id="{task.anchor}"></a>\n'
                f'## {task.id} — {task.title}\n\n' + record), False
    before, after = done_text[:end], done_text[end:]
    separator = '\n' * max(0, 2 - (len(before) - len(before.rstrip('\n'))))
    return before + separator + record + after, False



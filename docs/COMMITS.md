# Commit messages

Every commit, including one that records a task's completion, uses this form:

```text
[area] A succinct summary in the imperative, ending with a period.

What was wrong or missing, and what the change does about it, in plain
prose wrapped at about 72 columns. Explain the reason and the visible
effect, not the diff: what users or clients can now do, what was
refused or broken before, what stays unchanged.

A second paragraph for a separate point, such as compatibility,
a measurement, or a follow-up recorded as a backlog item.

Task: 45.03
```

- **Area:** one lowercase tag naming the part of queuetie changed. Examples:
  `tracker`, `planning`, `milestones`, `sequences`, `providers`, `models`,
  `api`, `cli`, `claims`, `state`, `journal`, `testing`, `backlog`, `docs`.
  Reuse an existing tag where one fits (`git log --format=%s` lists them).
- **Summary:** one sentence describing the outcome, not the task. Don't write
  `NN.NN: completed` or similar placeholders, even where a workflow prompt
  suggests one; the task belongs in the trailer.
- **Body:**
  - Use complete sentences, without bullet lists of files or test counts. The
    completion journal (DONE.md) holds the evidence.
  - Name commands, options and identifiers in backticks where that helps.
  - Mention a related backlog item when the commit records or depends on one.
- **Trailer:** `Task: NN.NN` for the task the commit implements or completes.
  Commits outside a task (a backlog edit, say) omit it.
- **Attribution:** commits are authored and committed by the repository owner,
  with no co-author trailers.

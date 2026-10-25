# Mutation cost at scale (46.03)

This records what small native mutations cost on a large tracker, what 46.03
removed, and the budget a test now enforces.

## Measurements

The benchmark is a copy of Plymux's tracker at 69f586c: 1,435 tasks, 105
milestones, 13 releases, 2 MB of task state and 1.8 MB of journal, with a
configured roadmap view. Each mutation runs in-process through the Python API
and is timed in CPU seconds. The before and after runs used the same host load
(average 5–7), and a capture took 2.1 s in both.

| Mutation | Before | After | After, in captures |
| --- | --- | --- | --- |
| note | 12.8 | 6.1 | 2.9 |
| edit (priority) | 11.8 | 8.5 | 4.1 |
| planned add (into a milestone) | 23.5 | 8.8 | 4.2 |
| done | 25.0 | 16.3 | 7.8 |
| off-plan add | 33.0 | 18.4 | 8.8 |
| bulk edit (preview and apply) | 53.8 | 33.2 | 15.9 |

Profiled seconds by phase after 46.03 (phases overlap: report building
contains graph analysis; profiling roughly doubles times):

| Phase | note | edit | add | done | off-plan add | bulk apply |
| --- | --- | --- | --- | --- | --- | --- |
| total | 15.6 | 17.5 | 20.6 | 38.9 | 46.0 | 73.4 |
| report building (bulk prepare) | – | – | – | – | – | 32.3 |
| graph analysis | – | – | – | – | – | 13.4 |
| state encoding | 3.5 | – | 3.6 | 10.6 | 10.3 | 10.4 |
| state validation | 1.8 | 1.7 | 1.8 | 4.1 | 11.0 | 9.1 |
| scope history | 1.8 | 2.8 | 6.4 | 7.1 | 7.0 | 6.6 |
| view rendering | 3.5 | 4.5 | 3.8 | 4.2 | 4.1 | 8.7 |
| completed-scope checks | – | 4.9 | 4.5 | 5.1 | – | – |
| state decoding | 1.6 | 1.5 | 0.8 | 4.1 | 3.4 | 5.2 |
| catalogue parsing | 0.6 | 0.9 | 0.9 | 1.2 | 2.0 | 2.8 |
| forecast planning | – | 0.1 | 0.1 | 0.3 | 0.3 | 0.5 |
| journal validation | 0.4 | 0.1 | 0.2 | 0.6 | 0.7 | 1.0 |
| file writes | – | – | – | – | – | – |

A dash is under 0.05 s: an edit changes no task state, and file writes are
always small. The bulk column includes its preview. The scripts are in
`build/46.03/`: `bench.py`, `phases.py` and `calibrate.py`.

## What was removed

Each item is work that ran again on unchanged inputs. Revision checks,
validation and recovery are unchanged.

- **Completed-scope checks** compared every acceptance gate's scope even when
  nothing a scope reads could have changed. They now skip when the catalogue,
  configuration, optional policy, completion records and archives are
  unchanged: a note, selection or deferral. When gates do change, only their
  identities are computed, not two fingerprints of each scope, because the
  check needs only which gates changed.
- **Sequence-transfer history validation** ran in full for every tracker
  built in a process. Events byte-identical to an already validated event,
  validated against a subset of today's identities, are no longer validated
  again (the existing rule for derived trackers, now kept per process).
- **Evidence-first publication** published its intent receipt, then rebuilt
  the generation it had just validated. Done, off-plan creation and bulk apply
  now reuse that generation in the immediate recovery when the receipt, inputs
  and digests are exactly what it was built from. An interrupted publication
  still rebuilds from the receipt.
- **Off-plan creation** re-prepared a candidate that `add` had just prepared
  from the same generation under the same lock.
- **Bulk apply** prepared the proposal again under the writer lock after
  verifying that the generation was byte-identical to the one it had just
  prepared from.
- **`Project.command`** built and validated a whole tracker before every
  command. Without a reviewed revision or a dry run, it now captures only the
  bytes it needs to report the outcome; the command validates its own
  generation as before.

46.01 had already made previews compact, stopped apply rebuilding its
explanation, and cached release coverage and scope fingerprints.

## Budget

`tests/test_mutation_budgets.py` (integration scope) builds a Plymux-shaped
fixture through native operations (`tests/mutation_scale_fixture.py`: about
530 tasks, 40 milestones with gates, 8 releases, typed references, completions
and notes). It requires each mutation's median CPU time to stay within a
multiple of a capture of the same generation.

| Mutation | Budget | Before 46.03 | After |
| --- | --- | --- | --- |
| note | 4 | 5.4 | 2.7 |
| edit | 5.5 | 5.7 | 4.7 |
| planned add | 7.5 | 9.6 | 5.0 |
| done | 10 | 11.7 | 8.1 |
| off-plan add | 10.5 | 12.8 | 8.7 |

The ratio holds on faster and slower machines and under load. Every budget
fails with the code before 46.03 and passes after it.

## What remains

Most of what remains is necessary work done more than once per publication:

- **State encoding:** each publication encodes the whole compact task state,
  once for the intent receipt, once for the final state, and again when scope
  history records an event. That is up to 11 profiled seconds for done.
- **View rendering:** the roadmap view is rendered on every publication.
- **Scope history:** it decodes and re-encodes the proposed state.

Making these incremental needs storage changes rather than redundancy removal,
and is tracked as backlog item 46.05.

# Scheduling policy: bands and balanced categories (44.02)

Hard constraints (`requires`, mandatory `after`, sequence order, container start
barriers) express the order a project requires. A scheduling policy expresses
the order it generally prefers among work that is already eligible:

- **bands** give coarse priority ranges strict precedence, for example urgent
  repairs before ordinary development;
- **categories**, assigned by label rules, are interleaved by weight within a
  band, for example two feature units for each performance unit.

Weights describe completed work units, not engineering time. There are no
effort estimates or benefit scores. Without a policy, planning is unchanged.

## Configure a policy

The policy lives in the `[planning]` table of `queuetie.toml`, beside
[`order`](RELEASE-ORDER.md):

```toml
[planning]
fallback = "other"   # category for work no rule matches; required with categories
window = 24          # optional; at least the total weight; default 4 × it, at most 1000

[[planning.bands]]
name = "urgent"
max_priority = 50

[[planning.bands]]
name = "normal"
max_priority = 139

[[planning.bands]]
name = "later"       # the last band takes every remaining priority

[[planning.categories]]
name = "performance"
weight = 1

[[planning.categories]]
name = "feature"
weight = 2

[[planning.categories]]
name = "other"
weight = 1

[[planning.rules]]
category = "performance"
any = ["performance"]

[[planning.rules]]
category = "feature"
all = ["feature"]
none = ["experimental"]
```

Bands and categories are independent: either may be used alone.

- **Bands:** names are lowercase kebab-case. Every band but the last has an
  integer `max_priority` greater than the previous band's. A unit's band is the
  first whose `max_priority` admits its priority (lowest member priority for a
  joint unit).
- **Categories:** names are lowercase kebab-case, with weights from 1 to 1000
  and a total weight of at most 1000, so every share fits one window.
- **Rules:** each names a category and has at least one nonempty label list:
  - `all`: every listed label is present;
  - `any`: at least one listed label is present;
  - `none`: no listed label is present.
- **Window:** from the total weight to 1000. A shorter window cannot hold every
  category's share. The default is 4 × the total weight, capped at 1000.
  `rules`, `fallback` and `window` need categories.

Unknown fields and invalid values are refused. queuetie versions before 44.01
refuse a `[planning]` table.

## Classification

Rules are tried in order, and the first match decides; this is the precedence
for overlapping labels. Work no rule matches belongs to the fallback category,
reported with no rule number. A joint unit is classified by the union of all its
members' labels, completed members included, so its category stays the same
while its members are completed one at a time, and that is the category its
completion counts for.

Labels have no scheduling effect unless a rule names them. They never add
dependencies or acceptance obligations. A correctness label is not urgent unless
the work's priority puts it in an urgent band; a severe performance failure can
be urgent too.

`check` warns about rules that can never match: rules whose own labels
contradict, and rules an earlier rule always matches first
(`unreachable-planning-rule`).

## Ranking

Eligibility is unchanged. Dispositions, optional groups, prerequisites,
sequence order, start barriers, deferrals and joint units decide what can be
recommended, exactly as without a policy. A policy never promotes unplanned
work, splits a joint unit or displaces valid active work. Among eligible units,
the forecast orders by:

1. the active unit (`continuity`);
2. band (`band`);
3. release, when [release order](RELEASE-ORDER.md) is on (`release`);
4. expired deferrals to reconsider now (`reconsider`);
5. category balance (`balance`);
6. numeric priority (`priority`);
7. catalogue position (`catalogue`).

Band precedes release so that urgent repairs in a later release still come
first. An expired deferral regains its normal place and then goes first among
work of its own band and release (44.06). Expiry prompts a decision about it;
it does not make the work urgent, so it never outranks more important or
earlier-release work. Priority therefore orders work only within a category of one band and
release: performance work at priority 98 no longer always precedes features at
100.

**Balance.** Within the best band and release, the forecast picks among the
categories that have eligible work there. It chooses the one with the fewest
completions in the window relative to its weight (lowest count ÷ weight). Ties
go to the category completed least recently, counting one never completed as
the oldest, then to declaration order, so every category with eligible work gets
a turn. It then takes that category's best unit by
priority and catalogue position. A category with no eligible work is skipped.
Because only the last N completions count, a category that was empty or blocked
for a while can catch up by at most the window, never by unlimited debt.

## The completion window

Balance uses actual execution history, so calling `plan --next 1` after each
completion continues the pattern instead of restarting it.

- **Completion:** `done` appends the unit once, when its last member completes.
  The entry holds its member IDs and its category at that moment. Only the last
  N entries are kept.
- **Overrides:** a reasoned override counts as what was actually completed.
- **Reopening:** a reopened unit's entry is removed.
- **Label edits:** later label edits don't change recorded entries.
- **Policy changes:** entries whose category is no longer declared are ignored
  until they leave the window. A smaller window counts only its most recent
  entries, and the next completion truncates the stored list.
- **Read-only commands:** selection, `plan`, previews, `check` and view
  regeneration never change the window.
- **No policy:** without categories nothing is recorded; a policy adopted later
  starts from an empty window.

**Missing or invalid window.** The window is advisory and never blocks the
tracker. A missing window (`status: "missing"`) means balancing starts from
empty, as on first adoption. An invalid one (`"invalid"`) is ignored:

- it is treated as empty;
- `plan` and `check` warn (`invalid-scheduling-window`);
- the next completion replaces it with a valid window.

See [FORMAT.md](FORMAT.md#scheduling-window-4402) for the stored shape.

## Explanations

With a policy, the JSON forecast adds `scheduling` with:

- `preview`, `bands`, `categories`, `fallback` and `warnings`;
- `window` (with categories): `status`, `limit`, `retained`, the per-category
  `counts` balancing starts from, and `policy_changed` when the window was
  recorded under a different policy.

Each forecast entry adds:

- `band` (with bands);
- `category`, and `rule` (the matching rule's number, or `null` for the
  fallback), with categories;
- `decided_by`: the first ranking step above that separated it from the best
  other eligible unit, or `null` when none was eligible. It is `balance`
  whenever another category had eligible work in the same band and release;
- `skipped` (with categories): every other category and why it was not chosen:
  - `ahead`: eligible here, but not the furthest behind its weighted share (or
    tied with it and completed more recently);
  - `outranked`: eligible only in a lower band or release, or behind active
    work or an expired deferral of the same band and release;
  - `deferred`: its ready work is deferred;
  - `blocked`: its pending work waits for prerequisites;
  - `none`: no pending work.

Blockers and deferrals are reported as before. Deferred alternatives shown to
fill the list keep their category and band, with `decided_by: null`.

Human `plan` output prints the policy and window, then annotates each row, for
example:

```text
2. 01.01 — Perf 1 [ready now; band normal; performance by rule 1; ranked by balance]
   Skipped: feature (ahead), other (ahead)
```

The generated TODO view adds the same annotation. The CLI, the Python API
(`Snapshot.plan(count, policy=None)`) and views share one implementation.

## Preview a policy

```bash
queuetie plan --next 25 --policy candidate.toml
```

`--policy` takes a TOML file containing only a `[planning]` table and shows the
forecast under it, marked `"preview": true`. It changes nothing: no
configuration, selection or window.

## Review soft `after` edges

`after` keeps its mandatory meaning, and no edge is rewritten automatically.
When adopting a policy, review the existing constraints:

- Keep genuine implementation order and deliberate release barriers as
  `requires` or `after`.
- An `after` that only means "usually do this later", such as placing a
  performance tranche after feature work, can become a category weight or a
  band instead. Review each one: some edges that look alike preserve shared
  implementation foundations.

## What it does not change

- Strict `next` still takes the first unfinished authorized work in sequence
  and catalogue order.
- `select ID` still refuses blocked or deferred work. Choosing a unit other than
  the forecast's first recommendation still needs a reason, and that
  recommendation follows the policy.
- Acceptance scopes, dependencies and labels are unchanged.

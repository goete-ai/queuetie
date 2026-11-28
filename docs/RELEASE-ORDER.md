# Release order for advisory planning (44.01)

By default, the forecast ranks eligible work by numeric priority, then by
catalogue position. A project with [declared releases](DELIVERY-REPORTS.md) can
instead rank by release first, so recommendations work through the earliest
open release without encoding release placement in priorities or in mandatory
`after` edges:

```toml
[planning]
order = "release"   # default "priority"
```

`order` is the only field. Unknown fields and other values are refused. queuetie
versions before 44.01 refuse a configuration with a `[planning]` table.

## Which release a unit belongs to

Releases rank in the order they are declared in the catalogue, so moving a
release block changes the forecast; `compare` reports such a move as
`release_order_changes` (47.01). `queuetie reorder NAME --release --before
OTHER` (or `--after`, `--first`, `--last`, `--order`; 47.06) moves a release
natively. Its preview shows each release's rank and, under `order = "release"`,
the head of the forecast before and after. With `--chain` (47.07) it also
rewires the release chain's links; see
[release chains](ENTITY-PREREQUISITES.md#release-chains-4707). A task belongs to
the earliest release that needs it. A release needs:

- its gate and its committed implementation, as in
  [release coverage](DELIVERY-REPORTS.md);
- everything those reach through joint units and planning edges (`requires`,
  `after`, sequence order), whichever milestone owns it.

So an unowned task, or one owned by a later release's milestone, that earlier
release work depends on ranks with the earlier release. A joint unit takes the
earliest release of any member. Work that no release needs ranks after every
release.

## Ranking

Eligibility is unchanged: dispositions, optional groups, prerequisites, sequence
order, start barriers, deferrals and joint units decide what can be recommended,
exactly as without the option. Among eligible units, the forecast orders by:

1. the active unit (`continuity`);
2. release (`release`);
3. expired deferrals to reconsider now (`reconsider`);
4. numeric priority (`priority`);
5. catalogue position (`catalogue`).

Priority therefore orders work only within a release. An expired deferral goes
first within its own release but never ahead of an earlier release (44.06). A
[scheduling policy](SCHEDULING-POLICY.md#ranking) adds bands before release and
category balance after expired deferrals. The order is fixed for a
snapshot, so `plan --next 25` agrees with completing one unit at a time and
asking `plan --next 1` each time.

## Explanations

With `order = "release"`, the JSON forecast adds `"order": "release"`, and each
entry adds:

- `release`: the unit's release ID, or `null` for work in no release;
- `decided_by`: the first ranking step above that separated it from the best
  other eligible unit at that point in the forecast, or `null` when there was no
  other eligible unit. Deferred alternatives shown to fill the list have
  `decided_by: null`.

Human `plan` output and the generated TODO view add the same facts to each row,
for example `release v0-3; ranked by priority` or `no release`. The CLI, the
Python API and generated views use the one forecast implementation. Reading a
plan writes nothing.

With the default `order = "priority"`, output is unchanged: none of these
fields appear.

## What it does not change

- Strict `next` still takes the first unfinished authorized work in sequence
  and catalogue order, ignoring priority and release order.
- `select ID` still refuses blocked or deferred work. As before, selecting a
  unit other than the forecast's first recommendation needs a reason; with
  release order, that recommendation is the release-ordered one.
- No state, history or labels are added, and acceptance obligations are
  unchanged.
- Projects that used priority to place work in later releases can reduce those
  priorities to real importance; that cleanup is a project decision and is not
  done automatically.

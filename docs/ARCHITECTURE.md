# Architecture and durability

## Responsibilities

`references.py` resolves explicit task/sequence/milestone/release boundaries into
the native graph, retains typed provenance and captures exact scope for previews,
correction impact and schema-3 acceptance evidence. `prerequisite_ops.py` stages
bounded prerequisite-only assignments through the native lossless metadata editor,
final graph validator, writer lock and publisher. Delivery proposals reuse the
same resolver through the transfer engine. See [typed prerequisites](ENTITY-PREREQUISITES.md).

`src/queuetie/catalogue.py` owns Markdown parsing, stable task identities,
metadata validation, and exact source spans for localized edits.
`config.py` owns project discovery, configurable paths, link construction, and
optional-group policy. `history.py` is the optional, read-only Git boundary.

`configuration_schema.py` is the structural, provider-free native configuration boundary.
`Config` captures its frozen project layer and preserves existing TOML bytes.
`provider_configuration.py` explicitly captures user configuration outside projects,
composes user/project/invocation precedence, enforces user execution ceilings and
returns provider-isolated settings and fingerprinted immutable receipts. Optional
metadata-discovery/registry adapters do not approve or execute providers. Ordinary
tracker operations never read user provider policy. See
[native provider configuration](PROVIDER-CONFIGURATION.md) for schemas, limits and
before/after execution rechecks. `provider_resolution.py` explicitly orchestrates
those checks with registry selection, artifact capture/authorization and workers.
It returns detached host-only provenance and typed failures without publishing
anything or choosing fallback candidates. Absent/inspection/skip requests do no
provider work. Model-policy adapters remain separate; invocation-local caching is explicit;
see [lazy resolver](PROVIDER-RESOLUTION.md).

`provider_admin.py` implements the explicit five-action public provider family.
The CLI parser/completion contain static declarations and lazily import this
adapter only on execution. Metadata views read discovery and recorded grants
without source capture, then label selection as an unverified preview. Explicit
review reads an artifact without executing it. Approval requires that reviewed
fingerprint; record-key revocation reads no provider/configuration files.
`ProviderResolver.prepare_provider()` freshly selects, captures and authorizes
an implementation without inventing a model specification. Approved interface
inspection has its own protocol/results (`provider_inspection.py`) and never
invokes a parser. Explicit conformance reuses the existing fresh-worker engine.
These operations hold no tracker locks and publish no task data; only approval
and revocation publish user authorization state. See
[provider administration](PROVIDER-ADMINISTRATION.md).

`sequences.py` parses named ordered lists in TASKS and validates membership and
completed prefixes. `sequence_ops.py` uses the existing writer/publication protocol
for add/edit/remove of sequence containers. Adjacent members contribute labeled
edges to the same graph; task appends update definition and membership in one
canonical publication. No sequence database or new state schema is introduced.

Task 25.02 adds `sequence_transfers.py` (shared ordinary proposal),
`sequence_transfer_operations.py` (review, writer and recovery), and
`sequence_transfer_state.py` (lazy schema-9 receipts and local invalidation).
All affected membership spans publish in one TASKS generation. Existing container
writers remain available and maintain local counters only when schema 9 is
already present. Pending intents defer derived views until finalization; explicit
sync reproduces the exact authorized proposal. See the
[internal engine boundary](SEQUENCE-TRANSFER-ENGINE.md), including the separate
ownership of gate/lifecycle composition and public command adapters.

`tracker.py` owns an in-memory validated task/state snapshot, dependency and
joint-unit graphs, prerequisites, deferrals, current work, and the advisory
forecast. `rendering.py` generates only TODO. `evidence.py` merges completion
messages into DONE while preserving existing handwritten notes and stable
sections.

`planning.py` owns a disposable per-call forecast frontier rather than repeatedly
scanning all pending work. It uses Tracker's blocker and deferral semantics once
per pending unit, retains their original explanatory rows, and decrements missing
prerequisite counts when hypothetical completion releases named task IDs. A heap
preserves the existing active/reconsideration/priority/catalogue rank. Deferred
alternatives never enter the completion frontier. Nothing is cached across calls
or written to project state; changed policy, source or snapshot clocks therefore
need no new invalidation protocol. Graph validation uses an explicit DFS stack,
not interpreter recursion; cycle errors retain concrete task/edge witnesses.

Catalogue Task records include the validated description boundary. Repeated
inspection slices that immutable body directly instead of rediscovering metadata.
Inventory filters/sorts lightweight task references and builds detailed detached
rows only for its final page, while totals describe the complete inventory.
Working-context group boundaries are found in the same offset-preserving fenced
code mask used by parsing, then rendered from the original Markdown bytes.
All returned context membership and edge-kind lists are detached from the
validated internal graph.

`journal.py` parses exact managed payloads and their recorded provenance;
`validation.py` owns evidence-aware project checks. `completion_state.py` validates
the cycle ledger and receipt shape. `completion.py` coordinates identified cycles
and deterministic completion recovery; `evidence.py` only prepares journal text.
`snapshots.py` captures coherent inputs for readers, and `comparison.py` compares
validated authoritative definitions and scheduling metadata.

`inventory.py` builds detached normal-status rows for every live/archived identity
and applies literal search, filters and deterministic slices. Archive Task objects
validated while loading state are reused; neither discovery nor row construction
reparses the entire catalogue or changes the plan. `dependencies.py` computes
conditional readiness using Tracker.blockers/unit_deferrals over a virtual done
set. `impact.py` supplies shared effective/reverse edges and shortest paths to
both dependency inspection and reopening-impact calculation. Graph topology,
readiness and the user’s mutation decision remain distinct responsibilities.

`operations.py` coordinates init/add/edit/completion and advisory state mutations.
`removal.py` owns explicit batch retirement, archive records, and removal recovery.
It validates a proposed generation before publishing any file, and never relies
on CLI validation alone. `storage.py` provides UTF-8 I/O, cooperative POSIX locks,
compare-before-publication checks, and durable per-file replacement.
`cli.py` translates verbs/flags to these operations and formats human/JSON output.

The Bash entrypoint resolves its own source location, preserving the caller's
working directory. Its small `scripts/bootstrap.py` helper owns venv creation,
bootstrap locking, requirement fingerprints, and process replacement. The wrapper
runs its bootstrap in Python isolated mode and invokes the local package with
unsafe current-directory imports disabled. Ambient `PYTHONPATH` is replaced by
the intended source path. The separately supported console script uses the same CLI
from a normal package installation. No application import depends on the parent
Plymux or Projector project.

## Canonical implementation entrypoints

The [28.01 supported API contract](PYTHON-API-CONTRACT.md) inventories these
delivered owners. [28.02's facade](PYTHON-API.md) wraps coherent queries and
individual operations with detached typed results and native model policy.
An internal context-local concrete revision guard rechecks reviewed inputs after
the existing writer acquires its lock; ordinary native callers have no guard.
Snapshot comparison shares the native semantic implementation over captured text.
[Heterogeneous previews](BULK-PREVIEWS.md) stage task/sequence fields once, reuse
the native numeric reservation pool, delivery staging/obligation review and
transfer graph/correction engine, then parse/render one final generation.
[Bulk publication](BULK-PUBLICATION.md) extends the native transfer event/intent
with bounded heterogeneous intent and retained allocation, and uses its existing
compound children and semantic recovery. Model work precedes the writer lock;
only captured host authority checks run at publication. The
[source/installed workflow](PYTHON-WORKFLOWS.md) exercises this supported boundary,
including retained retry when another writer finishes recovery first.

The CLI has no separate compatibility dispatcher. Its parser defines only the
current verbs and options. Unknown inputs receive ordinary argument errors,
before project discovery or file access.

Python callers use `initialize`, `add_task`, `edit_task`, `done_task`, and
`remove_tasks` for catalogue operations. `lifecycle.py` exports `reopen_task` and
`restore_task`; `impact.py` computes their effective-graph impact and
`lifecycle_state.py` validates event/receipt state. `task_history.py` assembles
read-only history through `Tracker.status(ID, history=True)`. Completion accepts keyword-only
`message`, `message_file`, or `no_message`; exactly one must be supplied.
`change_state` accepts only `sync`, `select`, `defer`, and `undefer`. Clearing the
selection is `change_state(root, 'select', clear=True)`; it cannot also name a task
or carry a selection reason. Clearing is not a separate operation name.

`milestone_ops.change_milestone` authors one scope. For a combined delivery change,
`milestone_reorganization.reorganize_milestones` uses the bounded native move
adapter and existing transfer proposal/writer. Delivery semantics extend that
proposal; native planning/lifecycle children and `pending_transfer` own recovery.
See [milestone reorganization](MILESTONE-REORGANIZATION.md).

`release_ops.change_release` authors explicit release commitments through the
same captured catalogue, validation, lock and publication path. `delivery_reports`
shares current milestone/release/project reports with native status and opt-in
generated views; filtering never rewrites graph scope. `releases.coverage` resolves
commitment ownership against that graph and native acceptance freezes the result.
See [delivery and release reports](DELIVERY-REPORTS.md).

`Tracker.status(ID)` inspects a live or archived item. Its `context=True` option
returns the live item's full joint-work-unit context, while archived items always
return their historical record. `Tracker.ready_units()` provides prerequisite-ready
units; `Tracker.plan()` computes the advisory forecast. Detail and context builders
are private implementation helpers, not additional public inspection interfaces.

## File ownership

TASKS is authoritative for definitions and checkboxes. State is authoritative for
explicit advisory selections, deferral history, retired-item archives, completion
cycle identities, and unfinished publication intents. TODO is derived and may be
regenerated. DONE is a retained journal, not a disposable generated mirror.
Config and policy are explicit inputs. The core never reads or writes a foreign
runner's checkpoint and does not execute commands found in task descriptions.

## Publication and recovery

All cooperating writers in one project take the same persistent
`.task-state.lock` using `fcntl.flock`. They reload inputs after acquiring it;
parallel edits to different fields therefore do not overwrite one another's
changes. The lock file is deliberately not removed after use, because queued
writers must keep using the same inode.

Writers prepare and validate a complete proposed generation. All managed input
bytes (including config/policy) are compared before each publication. A detected
editor change aborts rather than overwriting it. Replacement writes to a sibling
temporary file, fsyncs it, uses `os.replace`, and fsyncs the containing directory.
UTF-8 is explicit, CRLF is not implicitly translated, and an existing file's mode
is retained. Temporary files are removed on ordinary failures.

**This is not a multi-file database transaction.** Cooperating readers share the
existing writer lock, opened read-only, and capture config, policy, TASKS, state,
DONE, TODO and Git HEAD as one snapshot. A missing lock is not created by a read:
if a first writer creates it during capture, the reader retries under that inode.
Observable editor changes trigger bounded recapture (three attempts), then an
explicit conflict. Snapshot-based checks reuse captured journal/view bytes.
Explicit staged `Tracker` construction inside a writer uses already captured
inputs and does not reacquire a shared lock, preventing nested-lock deadlocks.

A noncooperating editor can still race final snapshot validation or the final
compare/replace window. Advisory locks and fsync semantics depend on the filesystem;
local POSIX filesystems and cooperating processes are the supported scope. Native
Windows and arbitrary network-filesystem durability are not claimed.

Completion publishes an explicit state receipt, then DONE, TASKS, finalized state,
and TODO. The receipt fixes one cycle identity and the intended payload/provenance,
with exact before/after file hashes, unchanged-input identities and path bindings.
Normal readers diagnose a pending receipt; only `sync` or an exact `done` retry
finishes it. Repeating a completed cycle is idempotent; after a deliberate reopen,
a later cycle has a new identity even with identical payload. The finalized ledger
lets `check` detect removed managed records as well as altered payload/provenance.
See [journal schema and publication boundaries](JOURNAL.md).

Edits and additions publish TASKS before TODO. If the canonical write succeeded
but the derived write failed, `sync` repairs TODO. Repeating the same
`edit` also converges. An interrupted `add` may already have created the ID; inspect
it and run `sync`, rather than adding a duplicate. `init` creates only missing
canonical/journal files and is rerunnable after each publication boundary.

Before changing imported data, retain a normal backup or Git commit. Queuetie does
not automatically commit changes, discard notes, rewrite history, or claim that a
user-supplied completion message proves the tests actually ran.


## Removal recovery

Removal does not write DONE. It validates the entire remaining dependency graph,
then publishes four steps while holding the ordinary writer lock:

1. State schema 5 or later, including removal event identity and retained history: the exact removed blocks, historical metadata/deferrals,
   preserved selections, and a pending-removal receipt. The receipt contains the
   exact requested live IDs and SHA-256 identities of the before/after catalogues.
2. TASKS: remove those definitions, retaining small non-task anchors for links.
3. State: clear the pending receipt after the catalogue generation is published.
4. TODO: regenerate the pending-work view.

If the first state write never happened, nothing has been retired: retry `remove`.
If a receipt is present, repeat the same removal request or run `sync` to roll
forward. A recovery operation accepts only the exact recorded before/after
catalogue hashes. In the before case it also matches each current block to the
archived bytes and verifies the computed after hash. Other generations fail
without overwriting them; restore/reconcile the pre-removal or post-removal
catalogue before retrying. The archive is ordinary inspectable JSON, not a
license to overwrite conflicting editor changes.

Normal readers refuse a pending receipt and never recover it as a side effect.
Unrelated writes, different removal requests, and removal previews likewise do
not finish someone else's interrupted request. After step 3, a stale TODO needs
only `sync`; repeating the already-recorded removal repairs it too. No artificial
atomic-all-files guarantee is claimed. Group text and completion journals remain
outside the removed span; archive definitions are retained exactly as UTF-8 text.

Retired IDs may occur in historical selections but not the current selection or
live deferrals. The archive retains any removed deferral with its renewal history.
Only current TASKS checkboxes determine live completion. The archive's historical
`complete` flag describes the removed version and does not count as current work.
Manually reintroducing a retired ID into TASKS fails validation; only the explicit
`restore` transition reconciles its retained identity and archive. Keeping the small anchor
also blocks accidental reuse after losing an unreferenced archive entry.


## Lifecycle correction

`status --impact` and correction preflight use the same graph as planning, with
joint-unit external requirements applied to every completed member. Reopen requires
an exact explicitly named affected set. Reopen and restore use the existing storage
lock/CAS/fsync publisher, with a localized schema-5 correction receipt, TASKS,
finalized event state, then derived TODO. No correction writes DONE.

The receipt binds original state semantics, configured paths and all unchanged
inputs. Recovery reconstructs before/after text, re-derives allowed edits and
validates the complete graph and journal. It permits temporary live/archive overlap
only for the exact pending restoration identity. Readers and unrelated mutations
refuse pending corrections. `sync` and matching retries alone finish them.

Removal snapshots survive subsequent restoration in lifecycle history, with old
selection/deferral data remaining historical. Current removal also records a real
operation identity; old archives remain explicitly unidentified. History ordering
uses captured completion positions rather than clocks. See [LIFECYCLE.md](LIFECYCLE.md).


## Capture and editor sessions

`allocation.py` computes a fresh numbered identity from the same snapshot locked
for insertion. It shares ordinary add validation/publication, returning the
assigned ID on the result snapshot without introducing persistent allocator state.
Retained anchors and descendants reserve numeric prefixes; no gaps are filled.

`text_input.py` reads file/stdin bytes once, outside writer locks, then validates
configuration and managed-output separation again after lock acquisition.
`authoring.py` runs only explicitly selected editor commands over private drafts.
Its in-memory revision token binds the addressed operation/definition, effective
relationships and target completion/correction history. No writer lock or ID
reservation survives across editor execution. All publication still flows through
add/edit/sequence/completion operations, with the existing receipt and conflict
rules. Editor failures retain private recovery text outside the project.

These features add no state schema, task execution engine, compatibility verbs,
or third-party runtime dependency. See [capture contracts](CAPTURE.md).


## Waiting publication

`deferrals.py` owns explicit indefinite/commit/UTC-date modes, validated retained records,
expiry ordering, labels shared by the human CLI and TODO renderer, and scheduling
history. A deferral change takes the existing writer lock and publishes one state
replacement containing both the current record and its history. It then regenerates
TODO. TASKS and DONE are never written by defer/undefer.

State schema 6 adds scheduling events without repurposing completion identities or
lifecycle receipts. Current renewal chains and cancelled records retain their
original reasons, including imported untagged commit records. Lifecycle upgrades
use a minimum schema rather than downgrading newer state and dropping its meaning.

A failure before state publication leaves the earlier wait in force; a failure
after it requires only `sync` to repair the derived view. Retrying an identical
`defer` at the same captured HEAD is also idempotent. `undefer` still rejects a
missing record, so after interrupted cancellation use status/history and sync,
not a second unrelated cancellation. Cooperating readers see coherent generations;
noncooperating changes detected by publication checks are not overwritten.

Indefinite evaluation does not walk Git ancestry. Numeric expiry follows the
existing captured first-parent identity. Ordering puts finite deferred alternatives
before indefinite ones; an indefinite member prevents a joint unit from acquiring
a fake numeric expiry. Filler never updates the virtual completed-task set.

## CLI polish boundary

`contract.py` formats versioned stdout success and stderr failure envelopes;
validation sites attach typed codes without matching message text. No alternate
command vocabulary or old-output mode exists. Python return values remain native.

`preview.py` explains the same in-memory generation the mutation would publish.
Dry runs capture coherent read-only inputs and skip exclusive locking, recovery
and publication. They never reserve task/event IDs. `config.py` validates the
three defaults; Tracker planning/rendering resolves forecast length uniformly,
including every recovery path. Existing configuration bytes are preserved.

`shell_completion.py` is an optional line-oriented lookup helper, not a mutation
dispatcher. Its Bash asset derives options from the normal parser and uses
read-only snapshots for identities. It bypasses wrapper bootstrap and executes
no task content. The helper and asset ship together in the Python package.


## Calendar snapshot boundary

`clock.py` is the only eligibility-calendar clock. Coherent readers capture its
UTC day with the project snapshot; locked writers capture it once on load.
`Tracker.today` and staged generations keep that day across forecast iterations,
read formatting and hypothetical edits. A lifecycle recovery's reconstructed
before-generation retains the recovery snapshot's current day, not the historical
event date. No clock override is read from the environment.

`deferrals.py` validates absolute ASCII dates and the fixed stored UTC timezone,
computes calendar eligibility, and owns shared current/historical labels. Date
modes reuse schema 6, the same atomic state/history publication, and existing
lifecycle recovery. No timer queue, notification process, new configuration key,
command verb, database or runtime dependency was introduced. Mixed clocks remain
separate conditions; their display order is not a duration conversion.


## Progress-note publication

`notes.py` owns append-only observations, project-wide optional request keys,
structural validation and history-position merging. Text acquisition and Markdown
validation are shared with completion; editor sessions use the existing captured
target revision. Notes publish one complete state generation under the existing
writer lock, with no TASKS/TODO/DONE write and no multi-file receipt. An uncertain
keyed retry returns the stored event, not a fresh event with matching content.

State schema 7 adds `notes` without changing existing record meanings. Completion
and lifecycle counts position each note in a task's history; wall-clock order is
not authoritative. The state retains observations through retirement/restoration.
Waiting mutations preserve higher schemas instead of downgrading to schema 6.
See [the notes contract](NOTES.md); these observations never certify completion.


## Explicit batch edits

`edit_task(..., also=[...])` resolves the complete target set under the ordinary
lock and computes localized replacements against one catalogue snapshot. It
constructs and validates the final graph once, preserving the single-task
entrypoint and publication machinery. Newly invalid completed claims, including
unedited joint peers, require explicit reopening. Only TASKS and derived TODO
are outputs, so a batch needs no separate multi-authority receipt or state schema.
A single catalogue replace contains every edit; `sync` repairs a stale view
without replaying fields over later edits. Existing pending receipts still block
batch mutation and preview. See [batch contract](BATCHES.md).

## Optional labels

`labels.py` owns normalization of scheduling-independent task label sets. The
optional metadata key remains in TASKS; the existing archive retains its exact
block. Catalogue parsing normalizes label sets in memory, inventory exposes
detached arrays, and comparison treats sets semantically. Label-only writes
use the existing edit publication; they never modify state or DONE or inject
planning edges. State schema remains 7. See [labels](LABELS.md).


## Input admission and indexed evidence (0.17)

`storage.open_lock` admits only regular non-symlink descriptors, using nonblocking
open flags so a FIFO cannot hang before flock. Readers still take shared locks
and retry changed generations; writers validate inode identity after waiting.
`optional_regular_bytes` gives configuration the same safe-open property before
Config can validate its contents and other configured paths. This does not make
noncooperating directory replacement atomic or change the publication contract.

`Journal.by_task` and `Journal.by_cycle` are read-only in-memory indexes over the
exact immutable records in a parsed input. They are not disk caches. Validation
and lifecycle/history consumers use indexed counts/order; all-task reopening
cutoffs are computed with one lifecycle traversal. Payload hashing, provenance,
source offsets and handwritten journal bytes are unchanged.

`capture_catalogue` is the narrow comparison snapshot: configuration plus the
requested canonical catalogue, under the existing coherent reader lock. It
never reads incoming selection/recovery state, journal, TODO, Git or policy bytes;
comparison validates definitions under the local policy and captured date. A
changed binding or repeatedly changing input is a conflict, not an implicit
switch to a different file. Invalid configured paths still fail safety checks.

`storage.decode_json` is the common UTF-8 and JSON admission boundary for files
and embedded metadata. It rejects duplicate fields, non-finite numbers and lone
surrogates, handles parser conversion/depth failures as invalid input, and does
not change global interpreter limits. Finite numbers and valid Unicode retain
meaning; strict metadata/state shape validation remains with their domain owners.


Descriptor ownership review additionally found that constructing a Python file
wrapper can fail before its context manager begins. Configuration and editor-draft
readers now validate first, keep OS descriptor ownership outside the wrapper, and
close it in `finally`, including directory and injected wrapper-construction
failures. The new regression failed before this repair and passes afterward.
The first candidate suite was deliberately cancelled rather than counted as final
evidence; complete verification was restarted on the repaired candidate.

CLI output is flushed at the canonical entrypoint, including argparse exits.
A consumer closing a pipe cannot leave a buffered failure for interpreter
shutdown. Only an output descriptor whose flush reports BrokenPipe is redirected;
no global SIGPIPE policy is installed. Accepted mutations are never replayed or
rolled back because a consumer stopped reading their response.

## Organizational parentage (0.20.0)

`hierarchy.py` validates and indexes optional `parent` pointers separately from
`Tracker.edges`. Iterative parent-chain walks take O(V) time/space and report
actual cycle witnesses, without recursion-limit modifications. The flat tree
response has detached child lists and numeric depth rather than recursive JSON.
Loaded catalogues and final proposed edits share validation. Existing writer
locking prevents concurrent opposite reparenting from committing a cycle.
Removal refuses live orphans; archived parent metadata is historical until
restoration revalidates it. No hierarchy index is persisted in state, used by
the scheduler, or used as a completion roll-up. See [parentage](HIERARCHY.md).

## Parent-edge audit in 0.20.1

Organizational edits still build a fully validated proposed Tracker under the
normal writer lock. `hierarchy.py` remains independent of dependency indexes;
there is no incremental or cross-call cache to invalidate. Batch authoring joins
ordered source spans once instead of repeatedly copying the complete catalogue.
Completed-prerequisite comparison is needed only for changes to `requires`,
`after` or `unit`; full graph validation is never skipped. Human hierarchy
rendering bounds indentation, not depth, and names exact parents/depths when
compacted. Editor revisions preserve the selected parent alias binding while
allowing unrelated parent prose changes. See `HIERARCHY.md` and the audit record.


## Native model authoring (13.03)

`model_authoring.py` checks the complete CLI option set and captures an immutable
whole-pair request before any editor or publication lock. It has no provider
imports/discovery and performs only the structural `model_overrides.py` contract.
`text_input.py` provides opt-in bounded UTF-8 acquisition; existing unbounded
Markdown-description/journal readers retain their behavior. Bounded binary reads
consume at most limit + 1 bytes, tolerate short reads, and never resample a source.
Regular-file descriptor checks refuse FIFOs/devices (stdin remains the pipe API).
Captured configuration and managed-file separation are rechecked by the writer.

`add_task(model_override=pair)` and `edit_task(changes={'model_override': pair})`
use the existing staged publisher. `changes={'model_override': None}` means clear,
not stored null. CLI captures use an internal immutable handoff; no sidecar,
provider cache or extra task-state schema is introduced. Edits deep-copy the pair,
replace only a changed metadata span, validate the final catalogue/graph, and
reuse the existing all-target publication and optimistic-editor checks. Preview
uses that same generation but publishes nothing. No new rollback guarantee is
made for an interrupted derived-file write; existing recovery rules still apply.

## Native model metadata in lifecycle snapshots (13.04)

Task blocks, coherent raw-file snapshots and editor body/archive signatures retain
all model metadata; no parallel request cache is introduced. Completion and correction
receipts include it through full catalogue hashes and, for restoration, the exact
insertion block. These are definition identities, not provider-validation receipts.

Removal recovery from the after catalogue must reconstruct and hash the before
catalogue using the captured archived blocks. The after hash alone authenticates
only retirement markers, not their archived definitions. A shared exact marker
resolver supplies both explicit restoration and recovery, using structurally validated
archived tasks without loading providers. See [model lifecycle](MODEL-LIFECYCLE.md).

## Raw model reports and projections (13.05)

`Task.model_override` returns a new pair dictionary or None, independent of the
stored metadata. Definition-output builders use it for status/inventory, context,
sequence members, trees, strict-next results, dependency/impact reports and archive
history. Reference-only lists and selection/evidence records are not expanded or
reinterpreted. Inventory filters use validated metadata directly before sorting,
pagination and expensive detail construction; no provider registry participates.
Comparison copies before/after raw values and does not normalize specifications
as prose. Preview uses the same detached optional-field representation.

`model_presentation.py` is display-only: ASCII-quoted strings, scalar/escape-safe
compact previews, safe Markdown code entities and safe human metadata dumps.
TODO retains full pending requests separately from compact indicators; roadmap
projections keep full definition requests and off-view closing-gate requests.
Existing publication, freshness and recovery code owns all writes. No resolution
result, provider configuration or second authoritative model store is introduced.
See [raw model inspection](MODEL-INSPECTION.md).

## Exact model-unit projection (13.06)

`model_units.py` summarizes already validated raw pairs, independent of provider
runtime and scheduling. `Tracker.unit_model(key)` uses complete live membership,
not pending/filtered rows. `planning.forecast` annotates final emitted rows after
frontier decisions; it does not feed request agreement into readiness or ranking.
Normal addressed status/context and selection expose the same detached report.
Full unit data is not repeated inside each context member or inventory row.
No aggregate cache, new persisted state or historical execution claim is added.
See [joint-unit model requests](MODEL-UNITS.md) for scope and response shape.

## Model authoring preflight (13.07)

`model_publication.py` owns frozen model proposals and optimistic target/field
revisions. `model_authoring.py` captures model edit revisions before slow input.
`operations.py` shares pure complete-generation preparation helpers between
preflight and locked publication. An internal model hook executes after a
coherent capture and before any writer lock; it receives only immutable model
inputs, not a mutable Tracker. Fresh locked preparation preserves independent
fields and rejects changed reviewed fields, reference bindings and lifecycle.

Structural authoring, planning and recovery never load provider code. Explicit CLI
model pairs use the 16.01 policy adapter; task 16.07 adds a host-only receipt and
final artifact/trust comparisons, not a plugin execution environment or persisted
validation record. Existing
per-file CAS, exact lifecycle receipts, no-op behavior and non-transactional
recovery claims remain unchanged. See [model publication](MODEL-PUBLICATION.md).


## Provider SDK boundary (14.01)

`provider_api.py` is the supported standard-library-only authoring surface for
Protocol, JSON/configuration aliases, result/diagnostic containers and distinct
invalid-specification/configuration exceptions. It is not imported by normal
tracker commands and is not re-exported through the package's ordinary facade.
The inline-typing marker is packaged with the runtime SDK.

`provider_contract.py` checks already-loaded trusted objects/modules explicitly:
primitive metadata, requested identity, supported API and actual synchronous call
shape. It captures metadata/callable once and does not instantiate, discover,
load or invoke providers. Interface failure codes do not imply a model-resolution
result. Attribute and signature inspection can itself execute Python code, so the
selected worker owns these checks after explicit approval, not a metadata-only listing.

Frozen SDK fields do not recursively validate/freeze JSON. The strict result
boundary and result-reply codec are implemented in 14.02; stream handling and
selected execution are implemented in 14.03; configurable ceilings and cleanup are supplied by 14.04. Existing
catalogue parsing and raw inspection remain provider-free. Task 16.01 uses the
unlocked publication hook for policy-controlled explicit model submissions. No tracker
handle, implicit configuration or secret-management path is introduced. See the
[public API contract](PROVIDER-API.md) for exact semantics and limitations.


## Strict result boundary (14.02)

`provider_json.py` validates and serializes bounded exact-built-in JSON; its decoder
checks wire depth/bytes before parsing and rejects duplicate decoded keys.
`provider_results.py` enforces outcome/reason/identity/diagnostic consistency and
retains the raw pair with immutable description bytes and detached reports. Invalid
plugin data cannot masquerade as an invalid specification. SDK failures are
classified without stringifying unexpected exceptions. Terminal display is
reversible ASCII; arbitrary diagnostic messages remain data in machine reports.

`provider_transport.py` only encodes/decodes one versioned result message. It binds
correlation, captured request and optional full SDK identity, rejects host-only
states and malformed fields, and returns typed protocol failure with the host pair.
It does not launch or read from a worker. Future runtime code must perform bounded
stream reads and lifecycle/trust handling before this data boundary; a byte budget
is not a memory sandbox. The result carries no fabricated discovery provenance.
See [strict results](PROVIDER-RESULTS.md) for budgets and API details.


## Selected provider worker boundary (14.03)

`provider_worker.py` accepts a strict selected locator, explicit caller approval,
native pair and JSON configuration, never a registry or tracker handle. It launches
one fresh isolated interpreter, suppressing site/ambient project imports and
credential environment inheritance. No ordinary CLI inspection path invokes it.
`provider_worker_protocol.py` owns strict request/control schemas and bounded
length framing. It adds hello and checked-identity/parse-ack states around the
existing terminal result codec; failed, extra or truncated messages cannot become
partial success.

`provider_worker_process.py` owns file-byte hash verification, selected module
loading, interface checks and one parser call. File plugins execute captured
reviewed bytes, not cached pyc; packaged registration values use an explicit import
root, never a name to rediscover. Both are caller-approved code, not sandboxed
code. Parent stdout/stderr never double as the result channel: four separate pipes
carry control, replies and incidental binary logs. Results are revalidated by the
host before acceptance and require complete protocol EOF plus zero child exit.

Initial guards bound request/reply/capture traffic and worker lifetime. User-
configurable policy and descendant/cancellation qualification are now implemented
in 14.04. Complete artifact provenance and stored trust remain later
registry work. See [worker contract](PROVIDER-WORKERS.md) for exact API, failure
mapping, environment restrictions, integration evidence and limitations.


## Provider resource policy and cleanup (14.04)

`provider_limits.py` owns immutable user ceilings, strict project-only tightening,
and a host-local one-way cancellation token. It does not read configuration or
select/approve providers. `provider_worker.py` enforces effective limits against
one monotonic deadline, bounded protocol frames, canonical reply bytes,
description depth and independently bounded incidental streams. It returns exact
raw requests even when a tightened execution budget prevents interpretation.

Cleanup closes pipes, sends TERM then KILL to the original POSIX group even when
the leader exited, and reaps the direct child with a separate bounded budget.
Reports distinguish attempted group signalling, confirmed direct-child reaping,
observed capture EOF and known dropped bytes. Repeated wait/poll interrupts are
deferred without global handler or subreaper changes. Other parents own orphan
reaping; escaped groups are not claimed as controlled. See
[resource policy](PROVIDER-LIMITS.md) for the tested limits and remaining registry
and CLI ownership. The prior publication/snapshot guarantees are unchanged.


## Mandatory bundled provider discovery (15.01)

`provider_discovery.py` is an explicit metadata-only boundary. Its private runtime
module anchor supplies the required `provider_plugins/` root unconditionally;
caller roots cannot remove it or declare themselves bundled. It does not import
the provider package/initializer, inspect provider source, discover entry points,
read provider configuration, grant approval, select candidates or invoke workers.
No existing tracker command imports or calls this service automatically.

Immutable root/candidate/issue records preserve disabled visibility, deterministic
location identities and detached JSON-ready views. POSIX directory descriptors,
no-follow stats and post-scan identity checks reject unsafe roots and observed
replacement. Failed/incomplete scans do not expose partial candidate lists.
Additional explicit absolute roots are untrusted low-level inputs; their complete
user/project location and deduplication policy belongs to 15.02. Bundled origin
assumes a trusted running installation and is neither a content fingerprint nor
permission to execute a candidate. See [discovery](PROVIDER-DISCOVERY.md) for the
callable contract, failure observations, supported layouts and test ownership.


## Captured external file locations (15.02)

`provider_discovery.capture_file_locations` captures the XDG/HOME/account fallback,
explicit absolute roots and project-relative settings against an explicitly
supplied absolute project root. No TOML is parsed and no tracker is held. The
immutable input is passed into the same mandatory-bundled discovery service;
commands without explicit provider work never call either function. External candidates remain
untrusted, and final-root/candidate links are never followed.

Parent aliases resolve once, with escaped project-relative requests rejected.
Canonical roots are deduplicated while their origin requests remain inspectable;
a rejected escape cannot suppress a valid independent location. Scans reopen all
canonical ancestors with no-follow directory descriptors before and after listing.
Changing an original alias cannot redirect an existing captured input; changing a
canonical ancestor produces an unsafe/changed observation. This is metadata-only
observation, not an execution artifact or filesystem snapshot.

See [file locations](PROVIDER-FILE-LOCATIONS.md) for input, result, fallback and
failure contracts. Entry-point enumeration, registry selection, approval and
native config/CLI adapters keep their existing 15.03–15.07 owners.


## Captured installed registrations (15.03)

`provider_entry_points.py` reads only conventional installation metadata on a
captured active-interpreter path. It never invokes provider imports, executable
metadata hooks, a worker or an installer. Fixed metadata files have bounded reads,
change checks and receipts; source and dependency declarations remain unverified.
The file/ZIP backend retains duplicate provider/distribution registrations across
locations rather than applying import-order precedence. Native file discovery
accepts the immutable capture as another explicit input and always includes the
running installation's bundled root. Ordinary tracker call paths do not capture
it. Environment/absence diagnostics distinguish this interpreter from guessed
other installations. Selection, trust and execution provenance are still later
boundaries. See [installed entry points](PROVIDER-ENTRY-POINTS.md).

## Provider registration selection (15.04)

`provider_registry.py` is a pure captured-input layer above file and installed
metadata discovery. It validates the running installation's mandatory bundled
origin, snapshots deterministic candidate rows and accepts explicit binding,
external host-authorization and disabling inputs. It does not read configuration,
scan, import provider code, approve artifacts or execute workers. Neither path
priority nor a trust change can silently replace a discovered bundled provider.

Its typed selection failures and detached reports are separate from model-outcome
and CLI adapters. Selection creates an exact worker locator only after the caller
supplies a reviewed file digest where required. The worker verifies registration
identity before parsing; a host check accepts only already-reported SDK identity
data. The authorization layer must still validate artifact/dependency freshness
before executing. See [registry contract](PROVIDER-REGISTRY.md); ordinary tracker
commands remain independent of all provider selection services.

## Provider artifact authority

`provider_artifacts.py` captures bounded immutable review bytes without importing.
`provider_trust.py` owns user-local grants, revocation and generation rechecks,
separate from registry selection. `provider_artifact_loader.py` runs only in the
worker and loads captured code/resources. See [Provider trust](PROVIDER-TRUST.md)
for declared dependency scope, publication guarantees and the non-sandbox boundary.

## Invocation-local provider reuse (14.06)

`provider_invocation.py` owns an explicit command scope above the same resolver
selection/capture/authorization path. It retains only bounded serialized reports,
fixed identity pins and snapshot digests, never live providers or reusable trust
capabilities. Direct resolver calls stay fresh. One scope lock coalesces concurrent
requests without acquiring tracker locks. Generation changes invalidate the scope;
new policy needs a new invocation rather than hidden retries. See
[invocation contract](PROVIDER-INVOCATIONS.md) for bytes/count limits, LRU behavior,
late-change checks, original-worker provenance and trusted-code determinism.

### Explicit provider-author checks (14.07)

`provider_conformance.py` consumes an immutable data-only corpus and an already
independently authorized artifact. It delegates execution to the existing worker
boundary, never to an in-process plugin or the invocation cache. Listing remains
metadata-only. The standalone author-tool module has no imports from ordinary
tracker dispatch and grants no authority. Its examples live under documentation,
are delivered in sdists/ZIPs, and install separately from queuetie. See the
[conformance contract](PROVIDER-CONFORMANCE.md).


## Bundled discovery installation qualification (15.08)

[Five-mode qualification](PROVIDER-DISCOVERY-QUALIFICATION.md) now exercises the
same native configuration, metadata-only inspection, registry and recorded-trust
workflow under source, relocated source, editable installation, sdist-built wheel
and the actual fresh/reused wrapper. Test-only broken bundled providers are
injected before packaging into disposable copies, never into the shipped runtime.

The maintained `scripts/verify_provider_discovery.py` records build and CLI
commands, code-origin and artifact checks, per-process guard receipts, six
positive controls, and complete phase accounting. The new
`test_provider_installation*.py` modules cover the shared workflow and reject
incomplete evidence. Existing focused path, entry-point, registry, trust,
configuration and administration tests remain required and unchanged.

This task adds qualification tooling, not automatic model validation, production
provider implementations or a sandbox. G15.1 and whole-product/platform gates
remain separate. See the linked guide for reproducible commands and limits.


## Integrated provider runtime qualification (14.08)

[Runtime fault qualification](PROVIDER-RUNTIME-QUALIFICATION.md) combines a
26-condition hostile corpus, actual resolver calls, public administration,
provider-free ordinary tracking, bounded invocation reuse and scoped process-tree
cleanup under source, fresh/reused wrapper and sdist-built wheel installations.

`python3 -B scripts/verify_provider_runtime.py --output /tmp/qt-runtime-evidence`
records exact outcomes, original raw pairs, worker/discovery counts, capture and
teardown observations, actual-PID audit receipts and six positive guard controls.
`python3 -B scripts/test.py --pattern 'test_provider_runtime*.py'` runs its focused
regression tests; all earlier worker/registry/conformance tests and the complete
suite remain required. No timing benchmark, live model call, security-sandbox
claim or unexecuted-platform acceptance is implied. Gates G14.1/G15.1 and task-model
validation policy integration remain separate work.


## Explicit model authoring policy (16.01)

`model_validation.py` is a command-only adapter over the immutable proposal hook.
The CLI attaches it only to explicitly supplied pairs, including no-op pairs.
Complete structural/graph validation precedes provider work outside tracker locks.
It groups identical requests, delegates trusted execution to the resolver, rejects
policy failures before publication, and exposes detached results without storing
them. Explicit/project skip uses a data-only unchecked outcome; ordinary task
reads, clears and unrelated edits never construct a resolver. See
[model validation](MODEL-VALIDATION.md). Existing task revision checks still run
before writes; `provider_publication.py` adds final provider/trust freshness checks.
It reuses the invocation observation fingerprint, recaptures declared artifacts,
compares authorization generations and rechecks path bindings/configuration before
ordinary publication. It performs no provider invocation, approval or callback
under the writer lock. See [stale publication](MODEL-STALE-PUBLICATION.md).

## Explicit model report decoration (16.02)

`model_inspection.py` decorates a detached captured report only after the tracker
has filtered, paginated, planned or selected. It walks existing typed report
records, not raw metadata copies, provider descriptions, or bare ID references.
Its lazy configuration/trust/resolver adapter opens one bounded invocation only
when a displayed request is non-null. Defaults and all-absent reports do not
import optional provider services. Non-uniform unit summaries remain no-choice
aggregates; members retain independent interpretations. Optional resolution
failures are data, not scheduling rules or publication vetoes. Configuration is
rechecked before output. The adapter never persists results, recaptures a changed
policy, grants trust, or rolls back a selection already committed before inspection.
See [resolved model reports](MODEL-RESOLVED-INSPECTION.md).

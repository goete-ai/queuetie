# Documentation

Start with the [project README](../README.md) for an overview and a first run.
This index routes readers to current guides; detailed implementation updates and
historical acceptance records live in [development notes](DEVELOPMENT-NOTES.md)
and the [changelog](../CHANGELOG.md).

## Using the tracker

| Topic | Guide |
| --- | --- |
| Runtime, source launcher, package installation, and project files | [Installation and project setup](INSTALLATION.md) |
| Complete command vocabulary and worked examples | [Command guide](USAGE.md) |
| Catalogue syntax, metadata, state, and scheduling | [File format](FORMAT.md) |
| Automatic IDs, Markdown input, and editors | [Capture](CAPTURE.md) |
| Search, filters, dependencies, and inventory | [Discovery](DISCOVERY.md) |
| Strict automation selection, aliases, and generated reading views | [Native workflows](NATIVE-WORKFLOW.md) |
| Structured results, errors, and exit codes | [CLI contract](CLI-CONTRACT.md) |
| Python snapshots, commands and heterogeneous updates | [Supported API](PYTHON-API.md), [bulk preview](BULK-PREVIEWS.md), [publication and recovery](BULK-PUBLICATION.md), [source/installed workflows](PYTHON-WORKFLOWS.md) |
| Group 28 API requirements, evidence reuse and acceptance limits | [API acceptance review](PYTHON-API-ACCEPTANCE.md) |
| Detect and itemize tracker changes from long-running clients | [Revision probes and change reports](CHANGE-REPORTS.md), [reviewed CLI revisions](REVIEWED-REVISIONS.md) |
| Previews and project preferences | [Safe previews](PREVIEWS.md), [defaults](DEFAULTS.md), [Bash completion](SHELL-COMPLETION.md) |
| Completion evidence, correction, and recovery | [Journal](JOURNAL.md), [lifecycle](LIFECYCLE.md) |
| Organizational parents and independent labels | [Hierarchy](HIERARCHY.md), [labels](LABELS.md) |
| Ordered work and acceptance gates | [Sequences](SEQUENCES.md), [atomic moves](SEQUENCE-MOVE-CLI.md) |
| Unordered delivery ownership and explicitly scoped gates | [Milestones and ownership policy](MILESTONES.md) |
| Frozen milestone acceptance evidence and corrections | [Scoped acceptance](MILESTONE-ACCEPTANCE.md) |
| Combined ownership, gate and planning changes | [Milestone reorganization](MILESTONE-REORGANIZATION.md) |
| Filtered delivery reports, declared releases and acceptance coverage | [Delivery and release reports](DELIVERY-REPORTS.md) |
| Planning commitment and delivery eligibility | [Dispositions](PLANNING-DISPOSITIONS.md), [inspections](PLANNING-INSPECTIONS.md), [scheduling](PLANNING-SCHEDULING.md), [release order](RELEASE-ORDER.md), [scheduling policy](SCHEDULING-POLICY.md) |
| Capture ideas and decide what to commit to | [Unplanned capture](UNPLANNED-CAPTURE.md), [commitment changes](UNPLANNED-COMMITMENTS.md), [review](UNPLANNED-REVIEW.md), [preserved history](UNPLANNED-LIFECYCLE.md) |
| Record explicit rejection decisions | [Rejection authoring](REJECTED-AUTHORING.md), [G27.1 acceptance](REJECTED-ACCEPTANCE.md) |
| Close work without success and coordinate local agents | [Typed resolutions](REJECTED-AUTHORING.md#typed-non-success-resolutions-3601), [claims and leases](CLAIMS.md), [Group 36 acceptance review](RESOLUTIONS-CLAIMS-ACCEPTANCE.md) |
| Block every member of a container until a prerequisite is met | [Container start barriers](ENTITY-PREREQUISITES.md#container-start-barriers-3701), [Group 37 acceptance review](START-BARRIERS-ACCEPTANCE.md) |
| Follow work through planned, unplanned and rejected states | [Lifecycle guide](PLANNING-LIFECYCLE.md), [qualification](PLANNING-LIFECYCLE-QUALIFICATION.md) |
| Postponement, progress observations, and shared edits | [Waiting](WAITING.md), [selection and deferral previews](STATE-PREVIEWS.md), [notes](NOTES.md), [batches](BATCHES.md) |
| Adopt the supplied historical tracker format | [Existing projects](EXISTING-PROJECTS.md) |

## Model requests and providers

The [native-model user and executor guide](NATIVE-MODELS.md) explains exact raw
requests, local interpretation, offline limits, and failure handling. Providers
describe specifications; an external executor owns any eventual model invocation.

| Topic | Guide |
| --- | --- |
| Set, replace, or clear a request | [Model authoring](MODEL-AUTHORING.md), [auto/required/skip validation](MODEL-VALIDATION.md) |
| Read raw or interpreted task requests | [Raw inspection](MODEL-INSPECTION.md), [resolved inspection](MODEL-RESOLVED-INSPECTION.md), [presentation and completion](MODEL-PRESENTATION.md) |
| Interpret without a tracker or check a catalogue | [Standalone description](MODEL-DESCRIBE.md), [model checks](MODEL-CHECKS.md) |
| Preserve requests through lifecycle changes and joint work | [Model lifecycle](MODEL-LIFECYCLE.md), [joint units](MODEL-UNITS.md) |
| Configure, discover, select, and approve providers | [Configuration](CONFIG.md), [discovery](PROVIDER-DISCOVERY.md), [administration](PROVIDER-ADMINISTRATION.md), [trust](PROVIDER-TRUST.md) |
| Implement a provider | [Author workflow and examples](PROVIDER-AUTHORING.md), [SDK](PROVIDER-API.md), [result contract](PROVIDER-RESULTS.md), [conformance](PROVIDER-CONFORMANCE.md) |
| Build an external executor | [Executor contract](MODEL-EXECUTOR-CONTRACT.md) |
| Understand concurrency, packaging, and verification | [Publication](MODEL-PUBLICATION.md), [stale publication](MODEL-STALE-PUBLICATION.md), [provider distributions](PROVIDER-DISTRIBUTIONS.md), [capability coverage](MODEL-COVERAGE.md) |

All five bundled providers use revisioned local data. The grammar documents
define the accepted inputs and their limits; the workflows retain reproducible
commands for source, wrapper, and installed-package verification.

| Provider | Grammar | Implementation and examples | Installation workflows |
| --- | --- | --- | --- |
| Codex | [Contract](PROVIDER-CODEX-GRAMMAR.md) | [Guide](PROVIDER-CODEX.md) | [Workflows](PROVIDER-CODEX-WORKFLOWS.md) |
| Claude | [Contract](PROVIDER-CLAUDE-GRAMMAR.md) | [Guide](PROVIDER-CLAUDE.md) | [Workflows](PROVIDER-CLAUDE-WORKFLOWS.md) |
| Grok | [Contract](PROVIDER-GROK-GRAMMAR.md) | [Guide](PROVIDER-GROK.md) | [Workflows](PROVIDER-GROK-WORKFLOWS.md) |
| Kimi | [Contract](PROVIDER-KIMI-GRAMMAR.md) | [Guide](PROVIDER-KIMI.md) | [Workflows](PROVIDER-KIMI-WORKFLOWS.md) |
| DeepSeek | [Contract](PROVIDER-DEEPSEEK-GRAMMAR.md) | [Examples](PROVIDER-DEEPSEEK.md#documented-examples) | [Qualification](PROVIDER-DEEPSEEK.md#reproduce-the-qualification) |

## Working on queuetie

Read the [contributor workflow](BACKLOG.md) before changing the project's own
tracker. [TASKS.md](../TASKS.md) is the live backlog, [TODO.md](../TODO.md) is its
generated forecast, and [DONE.md](../DONE.md) retains completion evidence.

| Topic | Guide |
| --- | --- |
| Product scope and executable introductory workflows | [Product contract](PRODUCT.md) |
| Accepted API, label, sequence-policy and delivery work; unplanned interface ideas | [Product evolution plan](PRODUCT-EVOLUTION-PLAN.md) |
| Planned milestones, scoped gates, typed prerequisites and release acceptance | [Milestone plan](MILESTONES-PLAN.md), [contract](MILESTONE-CONTRACT.md), [worked examples](MILESTONE-EXAMPLES.md) |
| Release, milestone, member and gate roadmaps | [Roadmap views](ROADMAP-VIEWS.md), [G40.1 acceptance](ROADMAP-ACCEPTANCE.md) |
| Scope history, review baselines and progress reports | [Scope history](SCOPE-HISTORY.md), [G38.1 acceptance review](SCOPE-HISTORY-ACCEPTANCE.md) |
| Source ownership, coherent reads, and recoverable writes | [Architecture](ARCHITECTURE.md) |
| Tests, focused checks, and evidence limits | [Testing](TESTING.md), [platform verification](PLATFORMS.md) |
| Mutation cost at scale and its budget | [Performance](PERFORMANCE.md) |
| Progress phases of long commands (`--progress`, API `progress=`) | [Progress](PROGRESS.md) |
| Commit message style | [Commit messages](COMMITS.md) |
| Source bundles, distributions, and release verification | [Releasing](RELEASING.md) |
| Historical implementation and acceptance updates | [Development notes](DEVELOPMENT-NOTES.md), [changelog](../CHANGELOG.md) |
| Original source, licensing status, and icon assets | [Provenance](PROVENANCE.md) |

Runtime code lives in [`src/queuetie/`](../src/queuetie/), regression tests and
fixtures in [`tests/`](../tests/), and build/verification tooling in
[`scripts/`](../scripts/). Runnable documentation examples are in
[`docs/examples/`](examples/). Feature-specific acceptance guides link to their
test owners and historical evidence; they do not replace the live backlog.

# First-party Claude provider acceptance review

G18.1 is the gate for **provider-claude**: the grammar and reviewed fixtures
(18.01), the bundled offline interpreter (18.02), and source/wrapper/installed
qualification (18.03). This crosswalk defines the evidence required for the gate;
it is not a second completion ledger. The catalogue, completion journal and
managing daemon remain authoritative. A passing provider workflow alone does
not establish a passing generated-view check or close this gate.

## Member crosswalk

| Member | Behavior and failure paths reviewed | Maintained evidence owners |
| --- | --- | --- |
| 18.01 | Bare and strict-JSON grammar; symbolic aliases; exact raw text; omission versus explicit defaults; independent effort/thinking modes; bounded Unicode, size, nesting and integer lexemes; duplicate/unknown keys and wrong types; explicit unknown-model policy and exact-identity capability restrictions. | [Grammar and dated source review](PROVIDER-CLAUDE-GRAMMAR.md), `tests/fixtures/provider_claude/`, `test_claude_grammar_contract.py`. |
| 18.02 | Real unconditional `src/queuetie/provider_plugins/claude.py` export through public API v1; separate implementation/description versions; declared configuration and resources; one parse; deterministic strict JSON and structured warnings; invalid spec versus invalid configuration/import failures; captured bundled discovery and actual workers without vendor software. | [Plugin contract](PROVIDER-CLAUDE.md), `test_claude_provider.py`, `test_claude_provider_integration.py`, public SDK/result/conformance tests. |
| 18.03 | Documented valid/invalid examples through describe, required authoring and raw/resolved inspection; exact inline/file/stdin text; failed-edit preservation; configuration failures; selected bundled/external identity, approval/revocation and no fallback; complete corpus and package-data checks from unrelated CWDs in all three launch modes. | [Workflow guide](PROVIDER-CLAUDE-WORKFLOWS.md), `test_claude_cli.py`, `scripts/verify_claude_provider.py`. |

Reuse the frozen source review under its recorded revision,
`claude-capabilities-2026-09-29.1`. The source URLs, observation dates, sections
and uncertainty are preserved in both the fixture and packaged `sources.json`.
This is dated local evidence, not a new upstream review, an exhaustive current
model catalogue or proof of an account's service access. No grammar, model row,
capability pin, expected corpus value or description schema needs to be changed
merely to accept its already implemented contract.

## Integrated evidence

The maintained verifier runs the same complete scenario from copied source,
a freshly bootstrapped and subsequently reused wrapper, and an isolated wheel
built from a verified source distribution. Each mode executes 176 public CLI
commands, all 366 direct SDK fixtures, and 348 worker-admissible cases twice in
fresh workers. The 18 direct-only cases are explicitly mapped in the frozen
conformance index; they are exercised directly, not silently skipped. Expected
negative commands must retain their exact exit, stream, typed reason, raw pair
and null description. Successful descriptions are compared in full to independent
expectations and the closed schema, not just to another execution's success flag.

Command receipts verify worker identity, provenance, package bytes, ordinary
provider-free operations and positive-controlled network/environment/file/process
guards. The verifier rejects partial or inconsistent evidence, missing controls,
wrong origins, duplicate or missing corpus cases, unexpected chatter, changed
source inputs and absent installation coverage. The CLI regression suite also
mutates detached real records to prove those rejection paths. Wrapper and wheel
runtime environments contain no optional vendor SDK; local build tools are
required only to build and qualify the distributions.

The delivery's `notes.md` and `result.json` should record actual argv, relative
working directories, exit statuses, outcomes, source identities, relevant
fixtures and diagnostics. Earlier focused results may be reused only at their
actual input identity and scope; do not relabel them as newly executed commands.
Preserve failed attempts and their later successful reruns. Unexecuted platform
rows in a qualification report are not current gate requirements or platform
passes. Do not import the other providers' corpora or downstream release suites
as additional G18.1 blockers.

## Reproduction and environment

Use Python 3.11 or newer, POSIX process support, Git and Bash. For the complete
Claude workflow, make the build tools in `requirements-dev.txt` available in the
selected interpreter. Use a credential-free environment, private HOME/XDG paths
and a safe temporary directory. A group-writable, non-sticky ancestor of the
trust store is deliberately rejected; provision safe test state rather than
loosening trust validation. Positive controls must prove the test startup guard
actually loaded; an unrelated preinstalled `sitecustomize` is not that evidence.

From the source root, with fresh output paths:

```sh
# Complete focused group suite, including all three installation launchers.
python3 -B scripts/test.py --pattern 'test_claude*.py' --json-report /tmp/qt-claude-tests.json
# The interpreter and grammar also work with site packages disabled.
python3 -B -S scripts/test.py --pattern test_claude_grammar_contract.py
python3 -B -S scripts/test.py --pattern 'test_claude_provider*.py'
# Persistent, per-command evidence for all promised launch modes.
python3 -B scripts/verify_claude_provider.py --output /tmp/qt-claude-three-modes
# Separate required read-only gate check, against the current delivered tracker.
PYTHONPATH=src python3 -B -m queuetie check --generated --json
```

Do not use `-S` for `test_claude*.py` or the installation verifier: disabling
site packages hides the optional build backend needed by their launcher tests.
The `-S` commands above deliberately select only standard-library checks.

## Generated views and completion boundary

`queuetie check --generated` must run against the supplied current project root.
If it reports a stale `TODO.md`, retain that failure and the read-only renderer
diff. Do not remove legitimate renderer output, weaken stale-view detection or
substitute a synchronized disposable tracker as evidence that the original root
passed. When the managing request protects tracker files, regeneration belongs
to the daemon: return a blocked gate report requesting refreshed protected views
and a new immutable input. Such staleness is an unresolved gate requirement, not
an environment-limited verification exception.

This gate covers local syntax, reviewed offline capabilities and delivered
packaging/workflows. It does not execute models, resolve live defaults or aliases,
use credentials, contact an API or certify other operating systems. It makes no
scheduling or version changes. Tasks 07.01/G07.1, the other provider gates and
whole-product integration/release work remain independent. Never edit or complete
protected tracker files as part of a managed implementation artifact.

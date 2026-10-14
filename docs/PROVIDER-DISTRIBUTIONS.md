# First-party provider distributions

The complete first-party set is part of every queuetie source ZIP, source
distribution, wheel and editable installation. No optional extra, provider SDK,
client executable or download supplies these implementations.

All five modules live in `src/queuetie/provider_plugins/`. The directory's
`__init__.py` is an import-free package marker. Each provider has a
`<provider>.provider.json` capture declaration and three revisioned resources:

| Provider ID | Module | Resource directory |
| --- | --- | --- |
| `codex` | `codex.py` | `codex_data/` |
| `claude` | `claude.py` | `claude_data/` |
| `grok` | `grok.py` | `grok_data/` |
| `kimi` | `kimi.py` | `kimi_data/` |
| `deepseek` | `deepseek.py` | `deepseek_data/` |

Each resource directory contains `capabilities.json`,
`description-schema.json` and `sources.json`. The implementation checks the
capability table's revision and content hash when loading it. The declaration
also binds the resources into the artifact captured for a worker. Resource
access therefore works both directly from the installed package and from the
selected worker's captured bytes.

## Packaging contract

`pyproject.toml` discovers ordinary `queuetie` packages beneath the relative
`src` directory. Resource directories are explicitly owned package data, rather
than implicit namespace packages. The package-data rules include every
first-party declaration and resource directory; `MANIFEST.in` explicitly
includes the provider modules, marker and JSON files in the sdist. No checkout
location is embedded into source or wheel configuration. A real editable
installation necessarily records the particular source tree it references.

The source ZIP builder requires all five implementations and their declarations
and resources. It rejects an incomplete tree or an invalid capture declaration
before publishing an archive. These checks read data and do not import providers.
Normal release ZIP integrity checks still compare each file's bytes and mode.

Discovery derives its mandatory bundled root from the running package. Moving a
checkout, changing the current directory, passing `--root`, or configuring extra
provider directories does not replace that root. External providers retain their
own origin and trust requirements, including when they use a first-party name.

## Reproduce the focused distribution checks

Use Python 3.11 or later with the locally available development build backend
from `requirements-dev.txt`. The checks call the PEP 517/660 setuptools hooks
directly and install their local wheels with `pip --no-index --no-deps`.
No build frontend or network access is needed once these development tools are
available. Do not use Python's `-S` flag for these build checks.

```bash
python3 -B scripts/test.py --pattern test_bundles.py
python3 -B scripts/test.py --pattern 'test_*packaging.py'
```

`test_first_party_packaging.py` builds from a clean source copy and compares
the same five-provider inventory across these paths:

| Path | Evidence checked |
| --- | --- |
| Clean source | Complete provider files, package resources and actual CLI resolution. |
| Extracted source ZIP | Verified source manifest, preserved provider bytes and working discovery. |
| Extracted sdist | Exact packaged inputs and working provider resources. |
| Wheel built from that sdist | Wheel member identities, isolated installation, provider inspection and resolution from outside the source tree. |
| Editable installation | A real editable wheel installation with its own interpreter and source origin. |
| Relocated checkout | Resolution after moving the source tree into a path containing spaces and Unicode. |
| Fresh and reused wrapper | Actual bootstrap and reuse, with the relocated package retaining bundled discovery. |

Configured extra roots include untrusted candidates with first-party names.
The test verifies that all five installation-owned candidates remain present
and selected. Every launch path resolves a known valid request for every
provider and compares the derived interpretation with the source result.

To retain the matrix's command and inventory observations, set
`QUEUETIE_PACKAGING_EVIDENCE` to a new JSON file outside the source tree before
running `test_first_party_packaging.py`. The ordinary unittest result remains
the pass/fail authority; the optional evidence records the actual child argv,
working directories, exit statuses and observed installation paths.

Portable comparisons use provider IDs, plugin/API/schema versions, relative
artifact file paths, sizes and SHA-256 values, resource revisions and parsed
results. Candidate IDs and full trust fingerprints include absolute origin
information and legitimately differ across installations; the test checks
those origins separately instead of treating their difference as corruption.

This is the distribution scope of task 22.01. Provider-specific corpus
qualification, whole-product integration, performance, and platform/release
gates retain their own acceptance scope. Offline interpretation is not evidence
that a model was invoked or that a live service is available.

## Offline installation qualification (22.04)

The same matrix now also runs with dependency-free application interpreters,
empty default user provider configuration, unrelated CWD and alternate project
roots. Active parent/worker network sentinels, import-free metadata checks,
complete wheel RECORD/application inventories and the inherited tracker smoke
workflow are described in [offline installation qualification](FIRST-PARTY-OFFLINE.md).
The additional guard/content regression command is:

```bash
python3 -B scripts/test.py --pattern test_first_party_offline.py
```

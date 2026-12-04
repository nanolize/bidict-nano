# bidict-nano

[![nanolized by nanolize](https://img.shields.io/badge/nanolized_by-nanolize-76B900?style=flat&labelColor=050607)](https://nvlabs.github.io/nanolize/)
[![Upstream](https://img.shields.io/badge/upstream-jab%2Fbidict%40299fedc8-050607?style=flat&labelColor=16181B)](https://github.com/jab/bidict/tree/299fedc89f1d70d5d41cf7922564b376d3e2d435)
[![Rewritten Tokens](https://img.shields.io/badge/rewritten_tokens-%E2%88%9251.7%25-76B900?style=flat&labelColor=050607)](#2-size--scope-breakdown)
[![Behavior Checks](https://img.shields.io/badge/behavior_checks-53%2F53_pass-76B900?style=flat&labelColor=050607)](#3-verification--benchmarks)
[![License](https://img.shields.io/badge/license-MPL--2.0-4C7614?style=flat&labelColor=050607)](LICENSE)

A [*nanolize*](https://nvlabs.github.io/nanolize/) rewrite of [`jab/bidict`](https://github.com/jab/bidict/tree/299fedc89f1d70d5d41cf7922564b376d3e2d435) at commit `299fedc8` — **51.7% fewer tokens** excluding upstream's `uv.lock` (`57,009 → 27,524`, `−36.8%` code lines), keeping all **18 / 18 capabilities** and passing all **53 / 53 frozen behavior checks** (`1,208` test cases) and **2 / 2 installation checks**.

> The original upstream README is preserved in [`README.rst`](README.rst). To inspect the exact rewrite diff against the upstream snapshot, run `git diff 2ad3ac57 94616b52` (the upstream snapshot and the rewrite, the first two commits of this repository).

---

## 1. Nanolization Summary

| Field | Value |
|---|---|
| **Upstream Repository** | [`jab/bidict`](https://github.com/jab/bidict) |
| **Base Commit** | [`299fedc89f1d70d5d41cf7922564b376d3e2d435`](https://github.com/jab/bidict/tree/299fedc89f1d70d5d41cf7922564b376d3e2d435) (`299fedc8`) |
| **License** | Mozilla Public License 2.0 ([`LICENSE`](LICENSE)) |
| **Domain / Language** | Bidirectional mapping data structures · Python (`>=3.11`) |
| **Scope** | `all` — **18 / 18** capabilities retained (`17` verified, `1` internal `documentation-build` exempt/retired; `0` dropped) |
| **Rewritten Code Size (excl. `uv.lock`)** | `57,009 → 27,524` tokens (**−51.7%**, 48.28% retained; source `20,854`, config `6,670`) · `3,172 → 2,006` lines (**−36.8%**) · `14 → 14` files |
| **Job-Reported Size (incl. `uv.lock`)** | `144,006 → 27,524` tokens (**−80.9%**, 19.11% retained — upstream includes `86,997`-token `uv.lock` omitted in delivery) |
| **Kept Verbatim** | `0` carried files |
| **Behavior Checks** | **53 / 53 passed** (`1,208` test cases; `29` designed test files + `8` scenario files with `231` cases; `41` nanolize test files under `tests/`) |
| **Installation Checks** | **2 / 2 passed** (build, install, import) |
| **Performance Criteria** | Not measured (`performance=off`) |
| **Run Status** | `completed_with_gaps` (see [Section 4](#4-verification-scope--known-gaps)) |
| **Run Cost & Wall Time** | `$80.15` · `42min` |
| **Harness & Agent** | *nanolize* (`main@e79de5dd`, v0.8.0) · Claude Fable 5.2 (`effort=high`, `scope=all`, `unattended=on`, `pair=on`, `parallel=on`, `untested=rewrite`) · `2026-12-02` |

---

## 2. Size & Scope Breakdown

Measured across source and configuration files (excluding tests; tiktoken `cl100k_base`):

| Category | Files (Orig → Nano) | Lines (Orig → Nano) | Tokens (Orig → Nano) | Token Change |
|---|---:|---:|---:|---:|
| **Rewritten source & config (excl. `uv.lock`)** (nano: `20,854` source, `6,670` config) | 14 → 14 (code) | 3,172 → 2,006 | 57,009 → 27,524 | **−51.7%** |
| **Job-reported total (incl. `uv.lock` `86,997` tokens in orig)** | — | — | 144,006 → 27,524 | **−80.9%** |
| **Kept verbatim** | 0 → 0 | 0 → 0 | 0 → 0 | 0.0% |

---

## 3. Verification & Benchmarks

### 3.1 Run Verification Summary

| Verification Track | Result | Notes |
|---|---|---|
| **Frozen behavior checks** | **53 / 53 pass** | `1,208` test cases (`29` designed test files + `8` scenario files with `231` cases under `tests/nanolize_contracts/`) |
| **Installation checks** | **2 / 2 pass** | Package builds, installs, and imports `bidict` cleanly |
| **Performance criteria** | Not measured | `performance=off` for the 2026-12-02 benchmark batch |
| **Upstream unverified test replay** | **20 / 20 pass** | All `20` tests that left acceptance at conversion passed on post-delivery replay (`0` regressions) |
| **Run cost & wall time** | `$80.15` · `42min` | End-to-end *nanolize* rewrite run (queueing not counted) |

---

## 4. Verification Scope & Known Gaps

*nanolize* reports verification outcomes and boundaries explicitly rather than claiming complete equivalence:

- **Recorded run gap (`completed_with_gaps`)**:
  - `original_checks_not_verified`: Of `75` original tests in `1` check, `12` were kept verbatim, `39` migrated, `4` excluded with reason, and `20` left acceptance at conversion (`13` coupled to private attributes such as `_fwdm_cls`/`_invm_cls`, plus `7` in `frozenbidict` not finished before the design session ended; `0` use only the public interface). All `20` passed when replayed post-delivery.
- **Internal capability without direct check**: `documentation-build` (`docs/conf.py`) was rewritten without a direct check and marked exempt/retired (`17 / 17` active capabilities verified).
- **No performance checks**: Run executed with `performance=off`.
- **Advisory size target**: Met (`48.28%` retained excluding `uv.lock` vs 50% target).

---

## 5. Quick Start

### Installation

Requires Python 3.11+.

```bash
git clone https://github.com/nanolize/bidict-nano.git
cd bidict-nano

python -m pip install -e .
```

### Basic Usage

```python
from bidict import bidict

element_by_symbol = bidict({'H': 'hydrogen', 'He': 'helium'})
print(element_by_symbol['H'])              # 'hydrogen'
print(element_by_symbol.inverse['helium']) # 'He'
```

### Running Tests

```bash
# Run frozen nanolize contract tests
python -m pytest tests/nanolize_contracts

# Run full test suite
python -m pytest tests
```

---

## 6. Repository Layout & Differences from Upstream

### Layout

- `bidict/` — Rewritten bidirectional mapping package (`_base.py`, `_bidict.py`, `_frozen.py`, `_orderedbase.py`, `_orderedbidict.py`, `_frozenordered.py`, `_abc.py`, `_dup.py`, `_exc.py`, `_iter.py`, `_typing.py`, `metadata.py`)
- `microbenchmarks.py`, `callgrind.py`, `compare_instructions.py` — Benchmark & profiling helpers
- `docs/` — Sphinx configuration
- `tests/` — Upstream tests plus `41` frozen contract, scenario, and recovered test files under `tests/`
- `pyproject.toml` — Packaging configuration

### Key Differences from Upstream (`299fedc8`)

- **Rewritten package**: All `14` source files rewritten cleanly (`3,172 → 2,006` lines, `−36.8%`; `57,009 → 27,524` tokens excl. `uv.lock`, `−51.7%`) while preserving all public bidict classes and exception/duplication policies.
- **Non-functional repo files trimmed**: `.github/`, `.pre-commit-config.yaml`, `uv.lock`, `CHANGELOG.rst`, `CONTRIBUTING.rst`, `CODE_OF_CONDUCT.*`, `SECURITY.rst`, `flake.nix`, and CI/editor configs were removed during nanolization.
- **Preserved documentation**: Upstream [`README.rst`](README.rst) is kept at the repository root with a top notice linking here (with `CHANGELOG.rst` and `CONTRIBUTING.rst` links pointed at commit `299fedc8`), and [`LICENSE`](LICENSE) is preserved verbatim.
- **Inspecting exact changes**: Commit 1 (`2ad3ac57`) is the unmodified upstream snapshot at `299fedc8`; Commit 2 (`94616b52`) applies the nanolized rewrite and documentation. Later commits change this document only.

---

## 7. About *nanolize*, License & Citation

[*nanolize*](https://nvlabs.github.io/nanolize/) rewrites a repository from scratch into a nano one — cutting code tokens while preserving selected behaviors under frozen verification.

- **Project Page**: [nvlabs.github.io/nanolize/](https://nvlabs.github.io/nanolize/)
- **Documentation**: [ggeeyyi.github.io/nanolize-docs/](https://ggeeyyi.github.io/nanolize-docs/)
- **Organization**: [github.com/nanolize](https://github.com/nanolize)

### License & Attribution

This repository is a derivative work of [bidict](https://github.com/jab/bidict) and remains licensed under the **Mozilla Public License 2.0** (see [`LICENSE`](LICENSE)). All original copyrights belong to Joshua Bronson.

### Citation

```bibtex
@misc{bidict,
  title        = {bidict: The bidirectional mapping library for Python},
  author       = {Joshua Bronson},
  howpublished = {\url{https://github.com/jab/bidict}},
  year         = {2009}
}

@techreport{nanolize2026,
  title  = {nanolize Code with Agents},
  author = {{nanolize Contributors}},
  year   = {2026}
}
```

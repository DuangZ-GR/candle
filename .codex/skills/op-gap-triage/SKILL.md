---
name: op-gap-triage
description: Use when triaging Candle `pytest` failures, operator parity gaps, missing schema/dispatch/kernel/autograd/device support, public API export problems, or backend environment issues. Applies when a traceback or failing test name needs to be classified into the likely ownership layer with suggested files, tests, and next commands.
---

# Op Gap Triage

## Overview

Use this skill to turn a Candle `pytest` failure into a structured triage report instead of jumping straight into implementation guesses.

The core rule is: classify the ownership layer first, then inspect the matching files and tests. In Candle, the wrong first guess wastes most of the debugging time.

## Workflow

### 1. Gather the minimal input

Start with:

- failing `pytest` node id if available
- full traceback or assertion text
- backend context if obvious (`cpu`, `cuda`, `mps`, `npu`)

If the failure text is long, focus on:

- exception class
- main error message
- first Candle-owned frame
- short test summary line

### 2. Classify before proposing fixes

Map the failure to one primary category:

| Category | Typical signals | Check first |
|---|---|---|
| `schema missing` | `schema must be registered before kernel registration`, unknown op registration, missing schema binding | `src/candle/_dispatch/schemas.py`, `tests/contract/` |
| `contract mismatch` | contract test assertion failure, shape/signature/error mismatch | `tests/contract/`, `src/candle/_dispatch/` |
| `dispatch registration gap` | op exists but dispatch key/kernel lookup fails | `src/candle/_dispatch/registration.py`, `src/candle/_dispatch/registry.py`, `src/candle/_dispatch/keys.py` |
| `backend kernel missing` | op unsupported on one backend, missing implementation, backend-specific `NotImplementedError` | matching backend under `src/candle/_backends/` |
| `autograd gap` | backward missing, saved tensor issue, generated autograd mismatch | `src/candle/autograd/`, `src/candle/_backends/autograd.py`, `tools/autograd/` |
| `dtype/device parity gap` | dtype mismatch, wrong device move, parity only fails on one backend | `src/candle/_tensor.py`, `src/candle/_creation.py`, backend `creation.py` / `ops.py` |
| `api export / surface gap` | `module 'candle' has no attribute ...`, import errors, public API missing | `src/candle/__init__.py`, `src/candle/ops.py`, `src/candle/_tensor.py`, `src/candle/_creation.py` |
| `environment / hardware precondition` | missing runtime library, unavailable backend, import-time toolkit failure | backend `runtime.py`, `state.py`, install docs |
| `test bug / stale expectation` | failure contradicts current contract or test targets removed surface | failing test file plus adjacent contract tests |

Choose one primary category and optionally one secondary category. Do not classify everything as `backend bug`.

### 3. Apply Candle-specific guardrails

Always respect these repo rules while triaging:

- Schema comes before kernel registration.
- Contract tests come before backend implementation work.
- GPU/NPU fixes must not recommend CPU fallback.
- Public API gaps may live in exports, not kernel code.
- Autograd failures may require checking generators under `tools/autograd/`, not only runtime code.

If the failure smells like schema or contract drift, point there first even if a backend test surfaced the issue.

### 4. Produce a standard report

Use this exact shape:

```markdown
**Failure**
- `tests/...::test_name`
- `<one-line summary>`

**Classification**
- Primary: `<category>`
- Confidence: `<high|medium|low>`
- Secondary: `<optional>`

**Why**
- `<reason 1>`
- `<reason 2>`

**Check First**
- `path/to/file.py`
- `path/to/other.py`

**Tests To Compare**
- `tests/...`
- `tests/...`

**Next Commands**
- `python -m pytest ...`
- `rg -n "..." src/candle tests`

**Guardrails**
- `<repo-specific constraint>`
```

### 5. Use the helper script for formatting

When you already have failure text, run:

```bash
python .codex/skills/op-gap-triage/scripts/triage_pytest_failure.py --test-name 'tests/...::test_name' < failure.txt
```

Or paste via stdin:

```bash
cat <<'__TRACE__' | python .codex/skills/op-gap-triage/scripts/triage_pytest_failure.py --test-name 'tests/...::test_name'
<pytest traceback here>
__TRACE__
```

The script is a deterministic formatter and heuristic classifier. Use its output as a starting point, not as unquestionable truth.

## Candle File Map

Read `references/candle-gap-map.md` when:

- the failure category is unclear
- you need the likely owner files for a category
- you need backend-specific file pointers for CUDA, MPS, or NPU

## Common Mistakes

- Jumping into `src/candle/_backends/...` before checking schema or contract failures.
- Treating all device-only failures as kernel bugs when they are really dtype or export issues.
- Suggesting CPU fallback for MPS, CUDA, or NPU issues.
- Ignoring `tools/autograd/` when generated autograd code may be the real source.
- Treating missing top-level `candle.foo` as a backend problem instead of an export problem.

## Quick Example

**Input signal**

```text
E   RuntimeError: schema must be registered before kernel registration for op aten.fake.default
FAILED tests/contract/test_fake_op.py::test_schema_first_registration
```

**Expected triage direction**

- classify as `schema missing`
- inspect `src/candle/_dispatch/schemas.py`
- compare against `tests/contract/`
- avoid suggesting backend work first

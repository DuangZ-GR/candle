# Candle `op-gap-triage` Skill Design

**Date:** 2026-04-10
**Status:** Approved for implementation

## Goal

Add a Candle-specific Codex skill that triages `pytest` failures into likely gap categories and points contributors at the right files, tests, and next commands.

## Background

Candle is in an active parity-building phase across CPU, CUDA, MPS, NPU, autograd, dispatch, and public API surface. Many failures are not hard to fix once the contributor knows which layer owns the issue, but the first diagnosis step is noisy and repetitive.

Current repo guidance already encodes several non-negotiable rules:

- Schema registration comes before kernel registration.
- Contract tests should be checked before backend implementation work.
- GPU/NPU backends must not fall back to CPU.
- PRs should stay mechanism-focused.

The missing piece is a lightweight triage workflow that turns a `pytest` traceback into a structured hypothesis instead of ad-hoc guesswork.

## Scope

This design covers a first release that supports:

- `pytest` failure text pasted directly into the skill.
- Optional failing test name / node id.
- Candle-specific classification into likely ownership layers.
- Standardized markdown output with candidate files, tests, and next commands.
- A helper script that formats the triage report from stdin or a file.

## Non-Goals

This first release does not include:

- Automatic test execution.
- Automatic code fixes.
- Multi-failure clustering.
- General PyTorch triage outside Candle.
- Statistical or ML-based ranking.

## Recommended Approach

Build the skill as a small, deterministic package under `.codex/skills/op-gap-triage/`:

1. `SKILL.md` defines the triage workflow and repo-specific guardrails.
2. `references/candle-gap-map.md` holds a concise map from symptoms to ownership layers.
3. `scripts/triage_pytest_failure.py` converts failure text into a standard markdown report.
4. `agents/openai.yaml` exposes the skill cleanly in the UI.

The skill should remain workflow-first. The script is only a helper; it should not replace reasoning or encourage blind classification.

## Classification Model

The first version classifies failures into these primary categories:

1. `schema missing`
2. `contract mismatch`
3. `dispatch registration gap`
4. `backend kernel missing`
5. `autograd gap`
6. `dtype/device parity gap`
7. `api export / surface gap`
8. `environment / hardware precondition`
9. `test bug / stale expectation`

Each category maps to:

- likely Candle ownership layer
- likely file set
- likely test set
- suggested verification commands
- Candle-specific guardrails

## Candle-Specific Rules Embedded in the Skill

- If the failure suggests missing schema registration, the skill must point to `src/candle/_dispatch/schemas.py` and the contract tests first.
- If the failure suggests a backend gap, the skill must point to the matching backend directory and must explicitly avoid CPU fallback recommendations.
- If the failure suggests an API export gap, the skill must point to public surface files such as `src/candle/__init__.py`, `src/candle/ops.py`, `src/candle/_tensor.py`, or `src/candle/_creation.py`.
- If the failure suggests autograd drift, the skill must point to both runtime autograd files and generator inputs under `tools/autograd/`.

## Helper Script Behavior

The helper script should:

- accept failure text from stdin or `--input`
- accept optional `--test-name`
- detect category using deterministic regex-driven heuristics
- infer backend hints from text when possible
- emit a markdown report with:
  - failure summary
  - primary category
  - confidence
  - rationale
  - candidate files
  - candidate tests
  - next commands
  - repo guardrails

The helper script should favor understandable output over completeness.

## Testing Strategy

Add targeted tests for the helper script under `tests/common/`.

Required first-pass checks:

- schema-registration failure is classified as `schema missing`
- missing top-level API attribute is classified as `api export / surface gap`
- backend-specific runtime text can be classified into backend or environment ownership

Tests should run the script as a CLI so that both parsing and output format are verified together.

## Success Criteria

The first release is successful when:

- a pasted `pytest` failure can be turned into a stable markdown triage report
- the report points to plausible Candle file paths
- the report includes at least one actionable next command
- the skill reflects Candle repo rules instead of generic debugging advice

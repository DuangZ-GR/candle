# Candle `op-gap-triage` Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Add a Candle-specific Codex skill plus helper script that triages `pytest` failures into likely schema, dispatch, backend, autograd, API-surface, or environment gaps.

**Architecture:** Store the skill under `.codex/skills/op-gap-triage/` with a concise `SKILL.md`, a Candle-specific reference map, and a deterministic Python helper script. Lock the helper behavior with targeted CLI tests under `tests/common/`.

**Tech Stack:** Markdown, Python 3, `argparse`, `re`, `subprocess`, `pytest`

---

### Task 1: Add failing CLI tests for triage output

**Files:**
- Create: `tests/common/test_op_gap_triage_script.py`

**Step 1: Write failing tests**

Cover at least these cases:

- a schema-registration traceback maps to `schema missing`
- a missing top-level Candle symbol maps to `api export / surface gap`

Each test should invoke the helper script as a subprocess and assert on the markdown output.

**Step 2: Run targeted tests to verify failure**

Run:

```bash
pytest tests/common/test_op_gap_triage_script.py -v --tb=short
```

Expected:
- failure because the helper script does not exist yet

### Task 2: Scaffold the new skill package

**Files:**
- Create: `.codex/skills/op-gap-triage/SKILL.md`
- Create: `.codex/skills/op-gap-triage/agents/openai.yaml`
- Create: `.codex/skills/op-gap-triage/scripts/triage_pytest_failure.py`
- Create: `.codex/skills/op-gap-triage/references/candle-gap-map.md`

**Step 1: Initialize the skill directory**

Use the skill-creator scaffold so metadata layout matches the local skill system.

**Step 2: Replace template content with Candle-specific guidance**

The skill must encode:

- Candle schema-first dispatch rules
- contract-before-backend triage order
- backend-specific no-CPU-fallback guardrail
- standard markdown triage output

### Task 3: Implement the helper script

**Files:**
- Modify: `.codex/skills/op-gap-triage/scripts/triage_pytest_failure.py`

**Step 1: Add minimal deterministic classifier**

Implement a rule table that maps regex patterns to categories, confidence, likely files, likely tests, and next commands.

**Step 2: Support stdin and `--input`**

The script should work with either pasted traceback text or a saved file.

**Step 3: Emit stable markdown**

Output should be easy for both humans and agents to scan.

### Task 4: Add the Candle gap reference map

**Files:**
- Modify: `.codex/skills/op-gap-triage/references/candle-gap-map.md`

**Step 1: Document common categories**

Add a compact map from symptom text to likely ownership layers and file paths.

**Step 2: Include Candle-only guardrails**

Explicitly mention schema-first registration and no CPU fallback for device backends.

### Task 5: Make tests pass and validate the skill package

**Files:**
- Test: `tests/common/test_op_gap_triage_script.py`

**Step 1: Re-run targeted tests**

Run:

```bash
pytest tests/common/test_op_gap_triage_script.py -v --tb=short
```

Expected:
- pass

**Step 2: Run the helper script manually on a sample traceback**

Run a simple stdin sample to confirm the markdown report looks correct.

**Step 3: Validate the skill metadata**

If the local validation helper is available, run it against `.codex/skills/op-gap-triage/`.


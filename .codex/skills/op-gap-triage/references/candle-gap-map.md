# Candle Gap Map

Use this reference after choosing a likely failure class.

## Schema Missing

**Signals**
- `schema must be registered before kernel registration`
- operator exists in tests but not in schema registration

**Check first**
- `src/candle/_dispatch/schemas.py`
- `src/candle/_dispatch/schema.py`
- `tests/contract/`

**Typical next commands**
- `rg -n "aten\\.|schema must be registered" src/candle tests/contract`
- `python -m pytest tests/contract/ -v --tb=short`

## Contract Mismatch

**Signals**
- contract test fails on signature, error class, or dispatch behavior

**Check first**
- `tests/contract/`
- `src/candle/_dispatch/dispatcher.py`
- `src/candle/_dispatch/pipeline.py`

## Dispatch Registration Gap

**Signals**
- schema exists but op does not route to the expected key or kernel
- missing kernel registration for one dispatch path

**Check first**
- `src/candle/_dispatch/registration.py`
- `src/candle/_dispatch/registry.py`
- `src/candle/_dispatch/keys.py`

## Backend Kernel Missing

**Signals**
- backend-only `NotImplementedError`
- op passes on CPU but fails on CUDA, MPS, or NPU

**Check first**
- CPU: `src/candle/_backends/cpu/ops.py`, `src/candle/_backends/cpu/creation.py`
- CUDA: `src/candle/_backends/cuda/ops.py`, `src/candle/_backends/cuda/creation.py`, `src/candle/_backends/cuda/runtime.py`
- MPS: `src/candle/_backends/mps/ops/`, `src/candle/_backends/mps/creation.py`, `src/candle/_backends/mps/runtime.py`
- NPU: `src/candle/_backends/npu/ops/`, `src/candle/_backends/npu/creation.py`, `src/candle/_backends/npu/runtime.py`

**Guardrail**
- Never recommend CPU fallback for device backends.

## Autograd Gap

**Signals**
- backward not implemented
- wrong gradient result
- generated autograd helper drift

**Check first**
- `src/candle/autograd/`
- `src/candle/_backends/autograd.py`
- `src/candle/_generated/`
- `tools/autograd/derivatives.yaml`
- `tools/autograd/gen_autograd.py`

## Dtype / Device Parity Gap

**Signals**
- one dtype fails while others pass
- `.to()` / creation / promotion behavior differs across devices

**Check first**
- `src/candle/_tensor.py`
- `src/candle/_creation.py`
- matching backend `creation.py`
- backend `storage.py` or `state.py` when transfer/setup is involved

## API Export / Surface Gap

**Signals**
- `module 'candle' has no attribute ...`
- import path exists internally but not publicly exposed

**Check first**
- `src/candle/__init__.py`
- `src/candle/ops.py`
- `src/candle/_tensor.py`
- `src/candle/_creation.py`
- feature package `__init__.py`

## Environment / Hardware Precondition

**Signals**
- missing shared library
- backend unavailable at import time
- toolkit/runtime discovery failure

**Check first**
- backend `runtime.py`
- backend `state.py`
- `docs/install-npu.md`
- `docs/support-matrix.md`

## Test Bug / Stale Expectation

**Signals**
- test expects old API name
- failure conflicts with adjacent contract tests or documented support

**Check first**
- failing test file
- neighboring tests in same directory
- latest design or plan under `docs/plans/`

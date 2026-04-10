import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / ".codex" / "skills" / "op-gap-triage" / "scripts" / "triage_pytest_failure.py"


def run_triage(sample_text: str, *extra_args: str) -> str:
    completed = subprocess.run(
        [sys.executable, str(SCRIPT), *extra_args],
        input=sample_text,
        capture_output=True,
        text=True,
        check=True,
        cwd=ROOT,
    )
    return completed.stdout


def test_schema_registration_failure_maps_to_schema_gap():
    output = run_triage(
        """
E   RuntimeError: schema must be registered before kernel registration for op aten.fake.default
=========================== short test summary info ============================
FAILED tests/contract/test_fake_op.py::test_schema_first_registration
""".strip(),
        "--test-name",
        "tests/contract/test_fake_op.py::test_schema_first_registration",
    )

    assert "schema missing" in output
    assert "src/candle/_dispatch/schemas.py" in output
    assert "tests/contract/" in output


def test_missing_candle_symbol_maps_to_api_surface_gap():
    output = run_triage(
        """
E   AttributeError: module 'candle' has no attribute 'rot90'
=========================== short test summary info ============================
FAILED tests/cpu/test_rot90.py::test_rot90_public_api
""".strip(),
        "--test-name",
        "tests/cpu/test_rot90.py::test_rot90_public_api",
    )

    assert "api export / surface gap" in output
    assert "src/candle/__init__.py" in output
    assert "src/candle/ops.py" in output

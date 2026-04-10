#!/usr/bin/env python3
import argparse
import re
import sys
from pathlib import Path


RULES = [
    {
        "category": "schema missing",
        "confidence": "high",
        "patterns": [
            r"schema must be registered before kernel registration",
            r"missing schema",
        ],
        "files": [
            "src/candle/_dispatch/schemas.py",
            "src/candle/_dispatch/schema.py",
        ],
        "tests": [
            "tests/contract/",
        ],
        "commands": [
            "python -m pytest tests/contract/ -v --tb=short",
            "rg -n \"schema must be registered|aten\\.\" src/candle tests/contract",
        ],
        "guardrails": [
            "Check schema and contract tests before touching backend kernels.",
        ],
        "why": [
            "The failure text matches Candle's schema-first registration invariant.",
        ],
    },
    {
        "category": "api export / surface gap",
        "confidence": "high",
        "patterns": [
            r"attributeerror: module 'candle' has no attribute",
            r"cannot import name .* from 'candle'",
        ],
        "files": [
            "src/candle/__init__.py",
            "src/candle/ops.py",
            "src/candle/_tensor.py",
            "src/candle/_creation.py",
        ],
        "tests": [
            "tests/cpu/",
            "tests/contract/",
        ],
        "commands": [
            "rg -n \"__all__|from candle|import candle\" src/candle tests",
            "python -m pytest <failing-test> -v --tb=short",
        ],
        "guardrails": [
            "Do not jump to backend code until public surface exports are checked.",
        ],
        "why": [
            "The failure shows a missing top-level Candle symbol rather than a kernel error.",
        ],
    },
    {
        "category": "autograd gap",
        "confidence": "medium",
        "patterns": [
            r"backward",
            r"autograd",
            r"saved tensor",
            r"grad",
        ],
        "files": [
            "src/candle/autograd/__init__.py",
            "src/candle/_backends/autograd.py",
            "tools/autograd/derivatives.yaml",
        ],
        "tests": [
            "tests/contract/",
            "tests/cpu/",
        ],
        "commands": [
            "rg -n \"backward|autograd|saved tensor|grad\" src/candle tools/autograd tests",
        ],
        "guardrails": [
            "Check generated autograd sources and generator inputs, not only runtime code.",
        ],
        "why": [
            "The traceback mentions autograd or backward-related behavior.",
        ],
    },
    {
        "category": "environment / hardware precondition",
        "confidence": "medium",
        "patterns": [
            r"libcudart",
            r"cannot open shared object file",
            r"no module named 'torch_npu'",
            r"backend is not available",
            r"cann",
            r"acl",
            r"metal",
        ],
        "files": [
            "src/candle/_backends/cuda/runtime.py",
            "src/candle/_backends/npu/runtime.py",
            "src/candle/_backends/mps/runtime.py",
            "docs/install-npu.md",
            "docs/support-matrix.md",
        ],
        "tests": [
            "tests/cuda/",
            "tests/mps/",
            "tests/npu/",
        ],
        "commands": [
            "python -m pytest <failing-test> -v --tb=short",
            "rg -n \"is_available|runtime|CANN|ACL|Metal|libcudart\" src/candle docs tests",
        ],
        "guardrails": [
            "Confirm runtime availability before treating the failure as a missing operator implementation.",
        ],
        "why": [
            "The failure text looks like a missing runtime, toolkit, or hardware precondition.",
        ],
    },
    {
        "category": "backend kernel missing",
        "confidence": "medium",
        "patterns": [
            r"notimplementederror",
            r"unsupported on device",
            r"not implemented for '?(cuda|mps|npu|cpu)'?",
            r"kernel",
        ],
        "files": [
            "src/candle/_backends/cpu/ops.py",
            "src/candle/_backends/cuda/ops.py",
            "src/candle/_backends/mps/ops/",
            "src/candle/_backends/npu/ops/",
        ],
        "tests": [
            "tests/cpu/",
            "tests/cuda/",
            "tests/mps/",
            "tests/npu/",
        ],
        "commands": [
            "python -m pytest <failing-test> -v --tb=short",
            "rg -n \"NotImplementedError|unsupported|kernel\" src/candle/_backends tests",
        ],
        "guardrails": [
            "Do not recommend CPU fallback for CUDA, MPS, or NPU paths.",
        ],
        "why": [
            "The failure text suggests a backend-specific implementation gap.",
        ],
    },
]

DEFAULT_RESULT = {
    "category": "contract mismatch",
    "confidence": "low",
    "files": [
        "tests/contract/",
        "src/candle/_dispatch/dispatcher.py",
        "src/candle/_dispatch/pipeline.py",
    ],
    "tests": [
        "tests/contract/",
    ],
    "commands": [
        "python -m pytest <failing-test> -v --tb=short",
        "rg -n \"assert|dispatch\" src/candle tests/contract",
    ],
    "guardrails": [
        "Check contract expectations before editing backend-specific code.",
    ],
    "why": [
        "No stronger heuristic matched, so start from Candle's contract and dispatch surface.",
    ],
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Triage a Candle pytest failure into a likely ownership layer.")
    parser.add_argument("--input", type=str, help="Path to a file containing pytest failure text.")
    parser.add_argument("--test-name", type=str, default="", help="Optional pytest node id.")
    return parser.parse_args()


def load_text(path: str | None) -> str:
    if path:
        return Path(path).read_text(encoding="utf-8")
    return sys.stdin.read()


def summarize_failure(text: str, test_name: str) -> str:
    if test_name:
        return test_name
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("FAILED "):
            return stripped.removeprefix("FAILED ").strip()
    return "<unknown failing test>"


def detect_category(text: str) -> dict:
    lowered = text.lower()
    for rule in RULES:
        if any(re.search(pattern, lowered, flags=re.IGNORECASE) for pattern in rule["patterns"]):
            return rule
    return DEFAULT_RESULT


def first_error_line(text: str) -> str:
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith(("E   ", "AssertionError", "RuntimeError", "AttributeError", "ImportError", "ModuleNotFoundError")):
            return stripped.removeprefix("E   ").strip()
    return text.strip().splitlines()[0] if text.strip() else "No failure text provided"


def render_report(text: str, test_name: str) -> str:
    result = detect_category(text)
    failure = summarize_failure(text, test_name)
    summary = first_error_line(text)
    commands = [cmd.replace("<failing-test>", failure) for cmd in result["commands"]]

    lines = [
        "**Failure**",
        f"- `{failure}`",
        f"- `{summary}`",
        "",
        "**Classification**",
        f"- Primary: `{result['category']}`",
        f"- Confidence: `{result['confidence']}`",
        "",
        "**Why**",
    ]
    lines.extend(f"- {item}" for item in result["why"])
    lines.extend([
        "",
        "**Check First**",
    ])
    lines.extend(f"- `{item}`" for item in result["files"])
    lines.extend([
        "",
        "**Tests To Compare**",
    ])
    lines.extend(f"- `{item}`" for item in result["tests"])
    lines.extend([
        "",
        "**Next Commands**",
    ])
    lines.extend(f"- `{item}`" for item in commands)
    lines.extend([
        "",
        "**Guardrails**",
    ])
    lines.extend(f"- {item}" for item in result["guardrails"])
    return "\n".join(lines) + "\n"


def main() -> int:
    args = parse_args()
    text = load_text(args.input)
    if not text.strip():
        print("No failure text provided.", file=sys.stderr)
        return 1
    sys.stdout.write(render_report(text, args.test_name))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Zone 2, step 1: load a raw trace (Zone 1 output) and validate it.

Usage (from ~/main-project):
    python3 zone2/src/reader.py zone2/mock/raw_trace_print_1_to_n_dowhile.json
"""
import json
import sys
from pathlib import Path

from jsonschema import Draft7Validator

SCHEMA_PATH = Path(__file__).resolve().parent.parent / "schema" / "raw_trace.schema.json"


class RawTraceError(Exception):
    """Raised when a raw trace file is missing, not JSON, or breaks the schema."""


def validate_raw_trace(data):
    """Return a list of readable error strings (empty list = valid)."""
    with open(SCHEMA_PATH, encoding="utf-8") as f:
        schema = json.load(f)
    validator = Draft7Validator(schema)
    errors = []
    for err in sorted(validator.iter_errors(data), key=lambda e: list(e.absolute_path)):
        where = "/".join(str(p) for p in err.absolute_path) or "(top level)"
        errors.append(f"{where}: {err.message}")
    return errors


def load_raw_trace(path):
    """Read a raw_trace.json file, validate it, and return it as a dict."""
    path = Path(path)
    if not path.exists():
        raise RawTraceError(f"File not found: {path}")
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        raise RawTraceError(f"{path.name} is not valid JSON: {e}") from e

    errors = validate_raw_trace(data)
    if errors:
        shown = "\n  ".join(errors[:10])
        more = f"\n  ... and {len(errors) - 10} more" if len(errors) > 10 else ""
        raise RawTraceError(f"{path.name} does not match the raw trace schema:\n  {shown}{more}")
    return data


def summarize(trace):
    """Print a short human-readable summary."""
    prog = trace["program"]
    steps = trace["steps"]
    print(f"Program   : {prog['name']}")
    print(f"Status    : {trace['status']}  (exit code {trace['exit_code']})")
    print(f"Steps     : {len(steps)}")
    print(f"Lines run : {[s['line'] for s in steps]}")
    print(f"Output    : {trace['stdout_final']!r}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python3 zone2/src/reader.py <raw_trace.json>")
        sys.exit(1)
    try:
        summarize(load_raw_trace(sys.argv[1]))
    except RawTraceError as e:
        print(f"ERROR: {e}")
        sys.exit(1)

"""Zone 2: one command that checks the whole part before it is shared.

Run from ~/main-project:
    python3 zone2/src/check_all.py

It checks, in this order:
  1. the schema files and the 6 expected samples are valid and follow the structured schema,
  2. every raw trace in zone2/mock and zone2/final_raw can be read and exported (schema, printed output, self-check),
  3. the traces that have an expected sample give exactly the same events as that sample.
Nothing is written into the project (the exporter output goes into a temporary folder).
The last line says  ALL CHECKS PASSED  or  CHECKS FAILED.
"""
import glob
import json
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ZONE2 = HERE.parent
sys.path.insert(0, str(HERE))

from compare import main as compare_main  # noqa: E402
from detector import schema_errors  # noqa: E402
from export import convert  # noqa: E402
from reader import RawTraceError, load_raw_trace  # noqa: E402

# raw trace name -> expected sample (only where both exist)
PAIRS = {"print_1_to_n_dowhile": "print_1_to_n_dowhile", "add_using_function": "add_using_function",
         "bubble_sort": "bubble_sort", "stack_push_pop": "stack", "queue_enqueue_dequeue": "queue"}
# programs that are allowed to be "unsupported" (outside version 1)
EXPECTED_UNSUPPORTED = {"recursion_factorial", "factorial_using_recursion", "matrix_addition", "matrix_multiplication",
                        "f4", "continue_loop", "pointer_swap", "switch_case"}

failed = []


def section(title):
    print(f"\n== {title}")


def fail(msg):
    failed.append(msg)
    print("   FAIL:", msg)


section("1. schema and expected samples")
for name in ("raw_trace.schema.json", "structured_trace.schema.json"):
    try:
        json.load(open(ZONE2 / "schema" / name))
        print("   ok  ", name)
    except Exception as ex:  # noqa: BLE001
        fail(f"{name}: {ex}")
for f in sorted(glob.glob(str(ZONE2 / "expected" / "sample_*.json"))):
    doc = json.load(open(f))
    errs = schema_errors(doc)
    if errs:
        fail(f"{os.path.basename(f)}: {errs[0]}")
    else:
        print("   ok  ", os.path.basename(f), f"({doc['meta']['total_events']} events)")

section("2. every raw trace: read, convert, validate")
raw_files = sorted(glob.glob(str(ZONE2 / "mock" / "*.json")) + glob.glob(str(ZONE2 / "final_raw" / "*.json")))
good = unsupported = 0
for f in raw_files:
    base = os.path.basename(f)
    try:
        trace = load_raw_trace(f)
    except RawTraceError as ex:
        fail(f"{base}: cannot be read: {ex}")
        continue
    structured, notes, problems = convert(trace)
    if problems:
        fail(f"{base}: {problems[0]}")
    elif structured["meta"]["status"] == "unsupported":
        unsupported += 1
        if trace["program"]["name"] not in EXPECTED_UNSUPPORTED:
            fail(f"{base}: stopped as unsupported, but this program is not on the expected list: "
                 f"{structured['meta']['error_message']}")
    else:
        good += 1
print(f"   {len(raw_files)} raw traces: {good} converted, {unsupported} unsupported (expected)")

section("3. traces that have an expected sample must give identical events")
tmp = tempfile.mkdtemp()
for raw_name, sample_name in PAIRS.items():
    raw = ZONE2 / "mock" / f"raw_trace_{raw_name}.json"
    sample = ZONE2 / "expected" / f"sample_{sample_name}.json"
    if not raw.exists() or not sample.exists():
        print(f"   skip  {raw_name} (file missing)")
        continue
    import io
    from contextlib import redirect_stdout
    buf = io.StringIO()
    try:
        with redirect_stdout(buf):
            compare_main(str(raw), str(sample))
        ok = "RESULT: MATCH" in buf.getvalue()
    except SystemExit as ex:
        ok = ex.code in (0, None) and "RESULT: MATCH" in buf.getvalue()
    print("   ok  " if ok else "   FAIL", raw_name, "->", sample_name)
    if not ok:
        failed.append(f"{raw_name} does not match {sample_name}")

print()
print("ALL CHECKS PASSED" if not failed else f"CHECKS FAILED ({len(failed)})")
sys.exit(1 if failed else 0)

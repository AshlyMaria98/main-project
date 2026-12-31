"""Zone 2: the exporter. Raw trace (Zone 1) in -> structured_trace.json (Zone 3 and Zone 4 input) out.

Usage (from ~/main-project):
    python3 zone2/src/export.py zone2/mock/raw_trace_bubble_sort.json
    python3 zone2/src/export.py zone2/mock/*.json -o zone2/output

Without -o the files go to zone2/output/. The output file is named  structured_<program_name>.json.

What it does for every raw trace:
  1. reads and validates the raw trace,
  2. runs the event detector,
  3. checks the result against structured_trace.schema.json,
  4. writes the file - ONLY when everything is fine.
A program the detector cannot handle yet is written in the "unsupported" shape (status "unsupported",
no events, a message that says why) - the same shape as sample_unsupported_matrix_addition.json.
The exit code is 0 when every file was written without problems, 1 otherwise.
"""
import argparse
import json
import re
import sys
from pathlib import Path

from detector import detect, schema_errors
from reader import RawTraceError, load_raw_trace


def title_of(name):
    return name.replace("_", " ").title()


def shell_without_events(trace, status, message):
    """Structured file with no events (unsupported program, compile error, ...)."""
    return {"schema_version": "1.0",
            "meta": {"program_name": trace["program"]["name"], "language": "C",
                     "source_lines": trace["program"]["source_lines"], "stdin": trace["stdin"],
                     "total_events": 0, "status": status, "error_message": message},
            "events": []}


def convert(trace):
    """Return (structured, notes, problems). `problems` empty = good file."""
    notes, problems = [], []
    if trace["status"] in ("compile_error", "unsupported"):
        msg = trace["error_message"] or f"The program has status {trace['status']}."
        return shell_without_events(trace, trace["status"], msg), [f"raw trace status is {trace['status']}: no events"], problems
    res = detect(trace)
    if res["unsupported"]:
        why = res["unsupported"]
        lead = re.match(r"^line (\d+): (.*)$", why)
        why = f"Unsupported construct on line {lead.group(1)}: {lead.group(2)}" if lead else f"Unsupported construct: {why}"
        msg = f"{why}. {title_of(trace['program']['name'])} cannot be visualized yet."
        notes.append("not supported yet -> written in the 'unsupported' shape")
        structured = shell_without_events(trace, "unsupported", msg)
    else:
        structured = res["structured"]
        out = "".join(e["details"]["text"] for e in structured["events"] if e["event_type"] == "output")
        if out != trace["stdout_final"]:
            problems.append("the printed output of the events is different from the real program output")
        for w in res["warnings"]:
            problems.append("self-check: " + w)
    for e in schema_errors(structured):
        problems.append("schema: " + e)
    return structured, notes, problems


def main(argv=None):
    ap = argparse.ArgumentParser(description="Raw trace -> structured_trace.json")
    ap.add_argument("raw", nargs="+", help="one or more raw_trace .json files")
    ap.add_argument("-o", "--out", default=None, help="output folder (default: zone2/output next to src)")
    args = ap.parse_args(argv)
    out_dir = Path(args.out) if args.out else Path(__file__).resolve().parent.parent / "output"
    out_dir.mkdir(parents=True, exist_ok=True)

    bad = 0
    print(f"{'file':<46} {'result':<12} events")
    for path in args.raw:
        try:
            trace = load_raw_trace(path)
        except RawTraceError as ex:
            print(f"{Path(path).name:<46} {'NOT READ':<12} {ex}")
            bad += 1
            continue
        structured, notes, problems = convert(trace)
        name = f"structured_{trace['program']['name']}.json"
        if problems:
            print(f"{name:<46} {'PROBLEM':<12} {len(structured['events'])}")
            for p in problems[:5]:
                print("    ", p)
            bad += 1
            continue
        (out_dir / name).write_text(json.dumps(structured, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        label = "unsupported" if structured["meta"]["status"] == "unsupported" else "written"
        print(f"{name:<46} {label:<12} {structured['meta']['total_events']}")
        for n in notes:
            print("     note:", n)
    print()
    print(f"output folder: {out_dir}")
    print("RESULT:", "all files written, no problems" if not bad else f"{bad} file(s) with problems (not written)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

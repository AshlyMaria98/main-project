"""Zone 2: compare what the detector produces with an expected structured sample.

Usage (from ~/main-project):
    python3 zone2/src/compare.py zone2/mock/raw_trace_print_1_to_n_dowhile.json zone2/expected/sample_print_1_to_n_dowhile.json
"""
import json
import sys

from detector import detect
from reader import load_raw_trace


def diffs(a, b, path=""):
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a:
                yield f"{path}/{k}: missing in ours (expected {json.dumps(b[k])[:80]})"
            elif k not in b:
                yield f"{path}/{k}: extra in ours ({json.dumps(a[k])[:80]})"
            else:
                yield from diffs(a[k], b[k], f"{path}/{k}")
    elif a != b:
        yield f"{path}: ours {json.dumps(a)[:80]}  expected {json.dumps(b)[:80]}"


def main(raw_path, expected_path):
    res = detect(load_raw_trace(raw_path))
    ours, exp = res["structured"], json.load(open(expected_path, encoding="utf-8"))
    problems = []
    for k in ("program_name", "language", "source_lines", "status", "error_message", "variables", "structures"):
        problems += [f"meta{d}" for d in diffs({k: ours["meta"].get(k)}, {k: exp["meta"].get(k)})]
    if ours["meta"]["stdin"].rstrip("\n") != exp["meta"]["stdin"].rstrip("\n"):
        problems.append("meta/stdin differs")
    n = min(len(ours["events"]), len(exp["events"]))
    same = 0
    for k in range(n):
        d = list(diffs(ours["events"][k], exp["events"][k]))
        if d:
            problems += [f"event {k + 1}{x}" for x in d]
        else:
            same += 1
    print(f"events identical to the expected sample: {same} of {len(exp['events'])}")
    if res["unsupported"]:
        print(f"detector stopped early (not yet supported): {res['unsupported']}")
    elif len(ours["events"]) != len(exp["events"]):
        problems.append(f"number of events: ours {len(ours['events'])}, expected {len(exp['events'])}")
    for p in problems[:15]:
        print("  DIFFERENT:", p)
    print("RESULT:", "MATCH" if not problems and not res["unsupported"] else "differences found")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python3 zone2/src/compare.py <raw_trace.json> <expected_sample.json>")
        sys.exit(1)
    main(sys.argv[1], sys.argv[2])

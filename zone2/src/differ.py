"""Zone 2, step 3a: state differencing.

GDB shows the state BEFORE a line runs. So the effect of the line at step k
only becomes visible at step k+1. This module compares each pair of
neighbouring steps and attaches the differences to the line that caused them.

Usage (from ~/main-project):
    python3 zone2/src/differ.py zone2/mock/raw_trace_print_1_to_n_dowhile.json
"""
import sys

from reader import load_raw_trace


def diff_variables(before, after):
    """Compare two 'variables' dicts. Return a list of change dicts.

    Scalar change : {"name": "i", "kind": "scalar", "old": "1", "new": "2"}
    Array element : {"name": "a", "kind": "element", "index": 0, "old": "0", "new": "3"}
    New variable  : {"name": "x", "kind": "appeared", "new": "5"}      (new stack frame)
    Gone variable : {"name": "x", "kind": "disappeared", "old": "5"}   (frame popped)
    """
    changes = []
    for name in after:
        if name not in before:
            changes.append({"name": name, "kind": "appeared", "new": after[name]})
            continue
        old, new = before[name], after[name]
        if old == new:
            continue
        if isinstance(old, list) and isinstance(new, list):
            for i in range(max(len(old), len(new))):
                o = old[i] if i < len(old) else None
                n = new[i] if i < len(new) else None
                if o != n:
                    changes.append({"name": name, "kind": "element", "index": i, "old": o, "new": n})
        else:
            changes.append({"name": name, "kind": "scalar", "old": old, "new": new})
    for name in before:
        if name not in after:
            changes.append({"name": name, "kind": "disappeared", "old": before[name]})
    return changes


def diff_trace(trace):
    """Turn the raw steps into 'executed line' records.

    Record k describes the line shown at step k and what that line DID
    (the differences between step k and step k+1).
    """
    steps = trace["steps"]
    records = []
    for k, step in enumerate(steps):
        nxt = steps[k + 1] if k + 1 < len(steps) else None
        if nxt is None:
            changes, printed = [], ""
        else:
            changes = diff_variables(step["variables"], nxt["variables"])
            printed = nxt["stdout"][len(step["stdout"]):]
        records.append({
            "step": step["step"],
            "line": step["line"],
            "function": step["function"],
            "call_stack": step["call_stack"],
            "next_line": nxt["line"] if nxt else None,
            "next_function": nxt["function"] if nxt else None,
            "changes": changes,
            "printed": printed,
            "returned": nxt.get("returned") if nxt else None,
        })
    return records


def show(trace):
    """Print a readable table of the differences."""
    src = trace["program"]["source_lines"]
    for r in diff_trace(trace):
        code = src[r["line"] - 1].strip()
        print(f"step {r['step']:>2} | line {r['line']:>2} | {code}")
        for c in r["changes"]:
            if c["kind"] == "scalar":
                print(f"           {c['name']}: {c['old']} -> {c['new']}")
            elif c["kind"] == "element":
                print(f"           {c['name']}[{c['index']}]: {c['old']} -> {c['new']}")
            else:
                print(f"           {c['name']}: {c['kind']}")
        if r["printed"]:
            print(f"           printed {r['printed']!r}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python3 zone2/src/differ.py <raw_trace.json>")
        sys.exit(1)
    show(load_raw_trace(sys.argv[1]))

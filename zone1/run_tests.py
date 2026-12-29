"""Run:  python3 run_tests.py     -> every line must say PASS.
Each case checks: did it finish the expected way, and did the program print the right output?"""
import os
from tracer import run_trace

HERE = os.path.dirname(os.path.abspath(__file__))
S = os.path.join(HERE, "samples")

# name, input, ok?, stopped-or-stage, expected program output (None = do not check)
CASES = [
    # --- the 10 test programs from the team guide
    ("sum",                 "3\n",            True,  "finished", "6"),
    ("sum_average",         "4\n10 20 30 45\n", True, "finished", "Sum = 105, Average = 26.25"),
    ("largest3",            "12 45 30\n",     True,  "finished", "Largest = 45"),
    ("even_odd",            "7\n",            True,  "finished", "Odd"),
    ("factorial",           "5\n",            True,  "finished", "5! = 120"),
    ("multiplication_table", "3\n",           True,  "finished", "3 x 1 = 3\n3 x 2 = 6\n3 x 3 = 9\n3 x 4 = 12\n3 x 5 = 15\n"),
    ("array_max",           "",               True,  "finished", "Max = 9"),
    ("linear_search",       "6\n",            True,  "finished", "Found at index 2"),
    ("bubble",              "",               True,  "finished", "1 2 3 4 "),
    ("function",            "",               True,  "finished", "Sum = 9\n"),
    ("string_length",       "hello\n",        True,  "finished", "Length = 5"),
    # --- extra constructs
    ("dowhile",             "",               True,  "finished", "6"),
    ("float_vars",          "",               True,  "finished", "14.75 A"),
    ("scope_func",          "",               True,  "finished", "14"),
    ("globals_define",      "z\n",            True,  "finished", "6 z 0.1"),
    ("array_param",         "",               True,  "finished", "15"),
    # --- things that must fail or stop politely
    ("crash",               "",               True,  "crashed", None),
    ("infinite",            "",               True,  "stuck_line", None),
    ("infinite_multiline",  "",               True,  "step_limit", None),
    ("compile_error",       "",               False, "compile", None),
    ("pointer",             "",               False, "unsupported", None),
    ("unsafe",              "",               False, "safety", None),
]
bad = 0
for name, inp, ok, expect, out in CASES:
    r = run_trace(os.path.join(S, name + ".c"), inp, max_steps=200, timeout=20)
    got = r["stopped"] if r["ok"] else r["stage"]
    passed = (r["ok"] == ok and got == expect)
    if passed and out is not None:
        passed = (r["final_output"] == out)
    bad += (not passed)
    extra = "" if passed else "   got %r, output %r" % (got, r.get("final_output"))
    print("%-22s %s%s" % (name, "PASS" if passed else "FAIL", extra))
print("\nALL PASS" if bad == 0 else "\n%d FAILED" % bad)

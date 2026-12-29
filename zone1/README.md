# Zone 1 - Tracer (Aamina)

**Input:** a C file + the text its `scanf` reads  
**Output:** `raw_trace.json` - one snapshot per executed line

## Setup (Ubuntu / WSL)
    sudo apt install gcc gdb python3-venv
    python3 -m venv venv && source venv/bin/activate
    pip install pycparser

## Try it
    python3 tracer.py samples/sum.c --input samples/sum.in --out raw_trace.json
    python3 run_tests.py

## Files
| File | What it does |
|---|---|
| `tracer.py` | The boss. Safety check -> AST -> compile -> run under GDB. Has `run_trace()` for other zones to import. |
| `gdb_driver.py` | Runs *inside* gdb. Steps line by line, saves variables/stack/output each step. |
| `viz_unbuf.h` | Makes `printf` print instantly, so we know which step produced which output. |
| `samples/` | Test programs: good ones, plus compile error, pointer, unsafe, crash, infinite loop. |

## What a result looks like
    {
      "ok": true,
      "stopped": "finished",          # finished | crashed | step_limit | stuck_line | timeout
      "message": "",                  # beginner-friendly note when it did not finish normally
      "source": "<the C code>",
      "ast_info": { "functions": [...], "variables": [...], "lines": {"5": ["for_loop","assignment"]} },
      "steps": [
        { "step": 5, "line": 6, "function": "main", "stack": ["main"],
          "depth": 1,
          "vars": { "sum": {"type": "int", "value": 1, "display": "1", "is_param": false, "is_global": false}, ... },
          "output": "" }
      ],
      "final_output": "6"
    }
    # failure:  {"ok": false, "stage": "compile"|"unsupported"|"safety", "errors": [{"line": 4, "message": "..."}]}

**Rule to remember:** a step shows the state **before** that line runs.
Compare step *k* and step *k+1* and you see what line *k* did (that is Ann Mary's "state differencing").

## Known things Ann Mary must handle
- Uninitialised variables hold garbage (e.g. `32767`). Show `?` until first assignment (the line after its declaration).
- Function calls: when a function returns, the next step is the NEXT line of the caller, and the caller's
  line (e.g. `z = add(x, y);`) shows its finished result in that step. You can tell a call/return by `depth`
  (it goes up on a call and down on a return).
- Array passed to a function: shown as `"is_pointer": true, "points_to": "a"` (it is the caller's array `a`).
- Every variable also has a ready-to-show `"display"` text: `'A'` for a char, `"hello"` for a string, `12.5`, `[8, 3, 6]`.
- Global variables are included (`"is_global": true`).

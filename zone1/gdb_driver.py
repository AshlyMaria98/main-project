"""
gdb_driver.py  -  runs INSIDE gdb (gdb's own Python). Do not run it with plain python.
tracer.py starts gdb and tells it to load this file.

Job: run the compiled program one source line at a time, and after every
step save a snapshot: line number, function, call stack, all variables, output so far.

Meaning of a snapshot: the state BEFORE that line runs.
(So when line 7 is recorded, sum still has its old value. You see the new value in the next step.)
"""
import gdb
import json
import os
import signal
import threading

INPUT_FILE = os.environ["VIZ_INPUT"]
OUTPUT_FILE = os.environ["VIZ_OUTPUT"]
TRACE_FILE = os.environ["VIZ_TRACE"]
MAX_STEPS = int(os.environ.get("VIZ_MAX_STEPS", "2000"))
USER_FILE = os.environ.get("VIZ_SRC", "")   # name of the student's .c file
STEP_SECONDS = float(os.environ.get("VIZ_STEP_SECONDS", "1.0"))   # one line may not take longer than this
MAX_ARRAY = 50          # show at most 50 array cells

steps = []
state = {"exited": False, "exit_code": None, "signal": None, "reason": "running"}


def on_exit(event):
    state["exited"] = True
    state["exit_code"] = getattr(event, "exit_code", None)


def on_stop(event):
    # a crash (SIGSEGV, SIGFPE ...) arrives as a SignalEvent
    if isinstance(event, gdb.SignalEvent):
        state["signal"] = event.stop_signal


def read_output():
    try:
        with open(OUTPUT_FILE, "r", errors="replace") as f:
            return f.read()
    except OSError:
        return ""


def convert(val):
    """gdb value -> plain Python (int, float, str, list)"""
    t = val.type.strip_typedefs()
    code = t.code
    try:
        if code == gdb.TYPE_CODE_ARRAY:
            low, high = t.range()
            n = high - low + 1
            elem = t.target().strip_typedefs()
            if elem.code == gdb.TYPE_CODE_INT and elem.sizeof == 1:     # char array = string
                raw = [int(val[i]) & 0xFF for i in range(min(n, 256))]
                if 0 in raw:
                    raw = raw[:raw.index(0)]
                return bytes(raw).decode("latin-1")
            return [convert(val[i]) for i in range(min(n, MAX_ARRAY))]
        if code == gdb.TYPE_CODE_INT:
            if t.sizeof == 1 and t.name == "char":
                return int(val)          # keep chars as numbers; Ann Mary can show 'a' if she wants
            return int(val)
        if code == gdb.TYPE_CODE_BOOL:
            return int(val)
        if code == gdb.TYPE_CODE_FLT:
            f = float(val)
            digits = 7 if t.sizeof == 4 else 15       # float ~7 digits, double ~15 digits
            return float("%.*g" % (digits, f))
        return str(val)                  # pointers, structs etc. (unsupported in our scope)
    except Exception:
        return "?"


def show_text(value, ctype):
    """The text a student would expect to see, e.g. 'A' for a char, "hello" for a string."""
    if isinstance(value, str) and value != "?":
        return '"%s"' % value
    if isinstance(value, list):
        return "[" + ", ".join(show_text(v, "") for v in value) + "]"
    if ctype.strip() in ("char", "signed char", "unsigned char") and isinstance(value, int):
        return repr(chr(value)) if 32 <= value < 127 else "'\\%d'" % value
    return str(value)


def collect_globals():
    """Global / static variables of the student's file (not inside any function)."""
    found = []
    try:
        symtab = gdb.selected_frame().find_sal().symtab
        blocks = [symtab.global_block(), symtab.static_block()]
    except Exception:
        return found
    for blk in blocks:
        for sym in blk:
            try:
                if not sym.is_variable or sym.type.strip_typedefs().code == gdb.TYPE_CODE_FUNC:
                    continue
                val = convert(sym.value())
                found.append((sym.line, sym.name, {"type": str(sym.type), "value": val,
                              "display": show_text(val, str(sym.type)), "is_param": False, "is_global": True}))
            except Exception:
                pass
    return found


def find_array_owner(frame, addr):
    """An array passed to a function arrives as an address. Find which array (in a caller) lives there."""
    f = frame.older()
    while f is not None:
        try:
            block = f.block()
        except RuntimeError:
            block = None
        while block is not None:
            for sym in block:
                try:
                    if sym.is_variable and sym.type.strip_typedefs().code == gdb.TYPE_CODE_ARRAY:
                        if int(sym.value(f).address) == addr:
                            return sym.name
                except Exception:
                    pass
            if block.function is not None:
                break
            block = block.superblock
        f = f.older()
    return None


def collect_vars(frame, line):
    """All variables visible in this frame, in declaration order."""
    found = []
    try:
        block = frame.block()
    except RuntimeError:
        return {}
    seen = set()
    while block is not None:
        for sym in block:
            if not (sym.is_variable or sym.is_argument):
                continue
            if sym.name in seen:
                continue
            # hide variables that are declared further down in the code
            if sym.is_variable and sym.line > line:
                continue
            try:
                val = sym.value(frame)
                cv = convert(val)
                info = {
                    "type": str(sym.type),
                    "value": cv,
                    "display": show_text(cv, str(sym.type)),
                    "is_param": bool(sym.is_argument),
                    "is_global": False,
                }
                if sym.type.strip_typedefs().code == gdb.TYPE_CODE_PTR:
                    info["is_pointer"] = True
                    info["display"] = str(cv)
                    try:
                        owner = find_array_owner(frame, int(val))
                    except Exception:
                        owner = None
                    if owner:
                        info["points_to"] = owner          # e.g. "a": this parameter IS the caller's array a
                        info["display"] = "-> " + owner
                found.append((sym.line, sym.name, info))
                seen.add(sym.name)
            except Exception:
                pass
        if block.function is not None:
            break
        block = block.superblock
    found = collect_globals() + sorted(found, key=lambda x: x[0])
    return {name: info for _, name, info in found}


def call_stack(frame):
    names = []
    f = frame
    while f is not None:
        if f.name():
            names.append(f.name())
        f = f.older()
    return names             # newest call first, e.g. ["add", "main"]


def in_user_code(sal):
    return sal.symtab is not None and os.path.basename(sal.symtab.filename) == USER_FILE


def leave_library_code():
    """Run 'finish' until we are back in the student's file. Returns False if we cannot."""
    for _ in range(60):
        try:
            gdb.execute("finish", to_string=True)
        except gdb.error:
            return False
        if state["exited"]:
            return True
        try:
            if in_user_code(gdb.selected_frame().find_sal()):
                return True
        except gdb.error:
            return False
    return False


def timed_step():
    """gdb 'step', but if ONE line never finishes (e.g. while(1){...} on a single line)
    we interrupt it. Without this, gdb would wait forever."""
    timer = threading.Timer(STEP_SECONDS, lambda: os.kill(os.getpid(), signal.SIGINT))
    timer.start()
    try:
        gdb.execute("step", to_string=True)
    finally:
        timer.cancel()


def snapshot(frame, sal):
    return {
        "step": len(steps) + 1,
        "line": sal.line,
        "function": frame.name(),
        "stack": call_stack(frame),
        "depth": len(call_stack(frame)),
        "vars": collect_vars(frame, sal.line),
        "output": read_output(),
    }


def main():
    gdb.execute("set pagination off")
    gdb.execute("set confirm off")
    gdb.execute("set disable-randomization on")
    gdb.events.exited.connect(on_exit)
    gdb.events.stop.connect(on_stop)
    try:
        gdb.execute("break main", to_string=True)
        gdb.execute("run < %s > %s" % (INPUT_FILE, OUTPUT_FILE), to_string=True)
        while True:
            if state["exited"]:
                state["reason"] = "finished"
                break
            if len(steps) >= MAX_STEPS:
                state["reason"] = "step_limit"
                break
            try:
                frame = gdb.selected_frame()
            except gdb.error:
                state["reason"] = "finished"
                break
            sal = frame.find_sal()
            if not in_user_code(sal):
                # we are inside the C library (scanf, printf ...) or main returned.
                # Come back out to the student's code; do NOT record these steps.
                if leave_library_code():
                    state["returned"] = True     # we are mid-line in user code again
                    continue
                gdb.execute("continue", to_string=True)   # nothing to return to -> let program end
                continue
            if state.pop("returned", False):
                # same line was already recorded before we entered the library: just move on
                try:
                    timed_step()
                except gdb.error:
                    state["reason"] = "finished"
                    break
                continue
            snap = snapshot(frame, sal)
            if state["signal"]:
                snap["signal"] = state["signal"]
                steps.append(snap)
                state["reason"] = "stuck_line" if state["signal"] == "SIGINT" else "crashed"
                break
            steps.append(snap)
            try:
                timed_step()
            except gdb.error:
                state["reason"] = "finished"
                break
    finally:
        try:
            gdb.execute("kill", to_string=True)
        except Exception:
            pass
        result = {
            "stopped": state["reason"],
            "signal": state["signal"],
            "exit_code": state["exit_code"],
            "steps": steps,
            "final_output": read_output(),
        }
        with open(TRACE_FILE, "w") as f:
            json.dump(result, f, indent=1)
        gdb.execute("quit")


main()

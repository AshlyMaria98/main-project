"""Zone 2, step 3b: the event detector.

Turns a raw trace (Zone 1) into structured events (Zone 3 and Zone 4 input).

How it works, for every executed line:
  1. look at the C text of the line to see what kind of statement it is,
  2. use the differ (what changed after the line, what was printed, which line comes next) for the values,
  3. emit events, each with the full state, explanation, ids and context,
  4. check our own picture of the variables against what the debugger shows.

Supported so far (groups 1 to 3): declarations (also arrays and array initializers), scanf (scalars and array
elements), printf, assignments and ++/--, array element updates, swaps (the temp pattern), if / else if / else,
for / while / do-while loops, break, return in main.
Anything else stops with a clear message (it is added in the next groups).

Usage (from ~/main-project):
    python3 zone2/src/detector.py zone2/mock/raw_trace_print_1_to_n_dowhile.json
"""
import json
import re
import sys
from pathlib import Path

from differ import diff_trace, diff_variables
from explain import explain
from reader import load_raw_trace
from structure import _block_end, _split_top, find_ifs, find_loops

SCHEMA_DIR = Path(__file__).resolve().parent.parent / "schema"

DECL = re.compile(r"^(?:(?:unsigned|signed|const|static|extern)\s+)*(?:int|float|double|char|long|short)\b(?:\s+(?:int|long|double))?\s*(.+);$")
DECLARATOR = re.compile(r"^(\w+)\s*(?:\[\s*(\w*)\s*\])?\s*(?:=\s*(.+))?$")
LITERAL = re.compile(r"^-?\d+(\.\d+)?$|^'.'$")
INCR_POST = re.compile(r"^(\w+)\s*(\+\+|--)\s*;?$")
INCR_PRE = re.compile(r"^(\+\+|--)\s*(\w+)\s*;?$")
ELEM = re.compile(r"^(\w+)\s*\[(.+)\]$")
ARR_ASSIGN = re.compile(r"^(\w+)\s*\[(.+?)\]\s*(=|\+=|-=|\*=|/=|%=)(?!=)\s*(.+?);?$")
ARR_INCR = re.compile(r"^(\w+)\s*\[(.+)\]\s*(\+\+|--)\s*;?$")
SWAP1 = re.compile(r"^(\w+)\s*=\s*(\w+)\s*\[(.+)\]\s*;$")
SWAP2 = re.compile(r"^(\w+)\s*\[(.+)\]\s*=\s*(\w+)\s*\[(.+)\]\s*;$")
SWAP3 = re.compile(r"^(\w+)\s*\[(.+)\]\s*=\s*(\w+)\s*;$")
ASSIGN = re.compile(r"^(\w+)\s*(=|\+=|-=|\*=|/=|%=)(?!=)\s*(.+?);?$")
SCANF = re.compile(r'^scanf\s*\(\s*"([^"]*)"\s*(?:,(.*))?\)\s*;$')
PRINTF = re.compile(r"^printf\s*\(.*\)\s*;$")
RETURN = re.compile(r"^return\b")
CALL_STMT = re.compile(r"^(\w+)\s*\(.*\)\s*;$")
BREAK = re.compile(r"^break\s*;$")
CONTINUE = re.compile(r"^continue\s*;$")
STEP_FORM = re.compile(r"^(?:(\w+)\s*(\+\+|--)|(\+\+|--)\s*(\w+)|(\w+)\s*(\+=|-=)\s*1|(\w+)\s*=\s*(\w+)\s*([+-])\s*1)\s*;$")
STORE = re.compile(r"^(\w+)\s*\[\s*(\w+)\s*\]\s*=\s*(.+?)\s*;$")
STORE_PRE = re.compile(r"^(\w+)\s*\[\s*\+\+\s*(\w+)\s*\]\s*=\s*(.+?)\s*;$")
LOAD = re.compile(r"^(?:(?:int|float|double|char|long|short)\s+)?(\w+)\s*=\s*(\w+)\s*\[\s*(\w+)\s*\]\s*;$")
ELSE_PREFIX = re.compile(r"^\}?\s*else\s+(?!if\b)")
OPS = re.compile(r"(==|!=|<=|>=|<|>)")


class NotYetSupported(Exception):
    """A C construct that a later group will handle."""


def norm_type(t):
    return re.sub(r"\s+\[", "[", t)


def variable_id(function, name):
    return f"{function or 'global'}::{name}"


def to_number(v):
    try:
        return CInt(int(v))
    except ValueError:
        return float(v)


# ---------- characters and strings ----------
ESCAPES = {"n": 10, "t": 9, "r": 13, "0": 0, "\\": 92, "'": 39, '"': 34}
CHAR_LIT = re.compile(r"'(\\.|[^\\'])'")
STRFUNC = re.compile(r"\b(strlen|strcspn|strcmp)\s*\(")
FGETS = re.compile(r"^fgets\s*\(\s*(\w+)\s*,\s*(.+?)\s*,\s*stdin\s*\)\s*;$")
STRCPY = re.compile(r"^strcpy\s*\(\s*(\w+)\s*,\s*(.+?)\s*\)\s*;$")
CHAR_TYPE = re.compile(r"^(?:unsigned\s+|signed\s+)?char\b(?!\s*\*)")
SHOWN = {0: "\\0", 10: "\\n", 9: "\\t", 13: "\\r", 92: "\\\\"}


def char_text(code):
    """One character as text: letters as they are; the end marker, newline, tab ... as C escapes (\\0, \\n, \\t)."""
    if code in SHOWN:
        return SHOWN[code]
    return chr(code) if 32 <= code <= 126 else "\\x%02x" % (code & 255)


def show_value(v):
    """A debugger character code ('104') as the character ('h'); anything else stays as it is."""
    if isinstance(v, str) and re.fullmatch(r"-?\d+", v):
        return char_text(int(v))
    return v


def unescape_codes(body):
    """The character codes of the inside of a C string literal, e.g. 'a\\n' -> [97, 10]."""
    out, i = [], 0
    while i < len(body):
        if body[i] == "\\" and i + 1 < len(body):
            out.append(ESCAPES.get(body[i + 1], ord(body[i + 1])))
            i += 2
        else:
            out.append(ord(body[i]))
            i += 1
    return out


def text_of(codes):
    return "".join(char_text(c) for c in codes)


def split_args(text):
    """Split call arguments on commas, ignoring commas inside (), [] and quotes."""
    parts, depth, cur, quote, i = [], 0, "", None, 0
    while i < len(text):
        ch = text[i]
        if quote:
            cur += ch
            if ch == "\\" and i + 1 < len(text):
                cur += text[i + 1]
                i += 1
            elif ch == quote:
                quote = None
        elif ch in "\"'":
            quote = ch
            cur += ch
        else:
            depth += ch in "([{"
            depth -= ch in ")]}"
            if ch == "," and depth == 0:
                parts.append(cur.strip())
                cur = ""
            else:
                cur += ch
        i += 1
    parts.append(cur.strip())
    return parts


def find_string_calls(text):
    """[(call text, function, [argument texts])] for every strlen / strcspn / strcmp call in text."""
    out = []
    for m in STRFUNC.finditer(text):
        j, depth, quote = m.end(), 1, None
        while j < len(text) and depth:
            c = text[j]
            if quote:
                if c == "\\":
                    j += 1
                elif c == quote:
                    quote = None
            elif c in "\"'":
                quote = c
            elif c == "(":
                depth += 1
            elif c == ")":
                depth -= 1
            j += 1
        if not depth:
            out.append((text[m.start():j], m.group(1), split_args(text[m.end():j - 1])))
    return out


class CInt(int):
    """An int that divides and takes remainders the way C does (rounding toward zero)."""
    def __floordiv__(self, o):
        q = abs(int(self)) // abs(int(o))
        return CInt(q if (self >= 0) == (o >= 0) else -q)
    def __rfloordiv__(self, o):
        return CInt(o).__floordiv__(self)
    def __mod__(self, o):
        return CInt(int(self) - int(CInt.__floordiv__(self, o)) * int(o))
    def __rmod__(self, o):
        return CInt(o).__mod__(self)


class Scoped:
    """The variables of the running program: globals plus one frame per active function call.
    A function sees its own locals and the globals (not the locals of its caller)."""

    def __init__(self):
        self.globals = {}
        self.frames = []

    def _home(self, name):
        if self.frames and name in self.frames[-1]["vars"]:
            return self.frames[-1]["vars"]
        if name in self.globals:
            return self.globals
        return None

    def __contains__(self, name):
        return self._home(name) is not None

    def __getitem__(self, name):
        home = self._home(name)
        if home is None:
            raise KeyError(name)
        return home[name]

    def __setitem__(self, name, value):
        home = self._home(name)
        if home is None:
            raise KeyError(name)
        home[name] = value

    def get(self, name, default=None):
        home = self._home(name)
        return default if home is None else home[name]

    def declare(self, name, value):
        (self.frames[-1]["vars"] if self.frames else self.globals)[name] = value

    def visible(self):
        """What the running code can use: the globals, then the locals of the current function on top."""
        out = dict(self.globals)
        if self.frames:
            out.update(self.frames[-1]["vars"])
        return out

    def items(self):
        """Everything that is alive, keyed by plain name; when two share a name, the one the code can see wins."""
        out = dict(self.globals)
        for fr in self.frames:
            out.update(fr["vars"])
        top = self.frames[-1]["vars"] if self.frames else {}
        for k, v in self.globals.items():
            if k not in top:
                out[k] = v
        return out.items()

    def by_id(self):
        out = {f"global::{k}": v for k, v in self.globals.items()}
        for fr in self.frames:
            for k, v in fr["vars"].items():
                out[f"{fr['function']}::{k}"] = v
        return out


class Detector:
    def __init__(self, trace):
        self.trace = trace
        self.src = trace["program"]["source_lines"]
        self.steps = trace["steps"]
        self.records = diff_trace(trace)
        self.loops = find_loops(self.src)
        self.by_header = {l["header_line"]: l for l in self.loops}
        self.ifs = find_ifs(self.src)
        self.defines = {m.group(1): int(m.group(2)) for l in self.src
                        if (m := re.match(r"#define\s+(\w+)\s+(-?\d+)", l.strip()))}
        self.stdin_tokens = trace["stdin"].split()
        self.stdin_pos = 0
        self.state = Scoped()
        self.events = []
        self.call_count = 0
        self.branch_override = None
        self.warnings = []
        self.unsupported = None
        self.ended = False
        self._decl_cache = {}
        self.symbols = self._read_symbols()
        self.swaps = self._find_swaps()
        self.containers, self.guards, self.kinds = self._find_containers()
        self.pending_swap = None
        self.snap = None                  # the variables as they were after the last event (for string operations)
        self.line_pos = 0                 # how much of the input fgets has already read
        self.known = {(v["name"], v["function"] if v["scope"] == "local" else None): v for v in self.symbols}
        self.func_types = {f["name"]: f["return_type"] for f in trace["symbol_table"]["functions"]}
        self.func_names = set(self.func_types)
        self.char_ids = {v["variable_id"] for v in self.symbols if CHAR_TYPE.match(v["data_type"])}

    # per call frame: loops we are inside, if/else bodies we are inside, declaration lines already done
    @property
    def active(self):
        return self.state.frames[-1]["active"]

    @property
    def regions(self):
        return self.state.frames[-1]["regions"]

    @regions.setter
    def regions(self, value):
        self.state.frames[-1]["regions"] = value

    @property
    def done_decl(self):
        return self.state.frames[-1]["done"]

    @staticmethod
    def new_frame(function, call_id=None, stmt=None, variables=None):
        return {"function": function, "vars": dict(variables or {}), "active": [], "regions": [], "done": set(),
                "returned": False, "call_id": call_id, "stmt": stmt}

    # ---------- symbols and ids ----------
    def _read_symbols(self):
        st = self.trace.get("symbol_table")
        if not st:
            raise ValueError("raw trace has no symbol_table (needed for data types and variable ids)")
        out = []
        for v in st["variables"]:
            line = self.src[v["declared_line"] - 1]
            col = re.search(r"\b" + re.escape(v["name"]) + r"\b", line)
            out.append({"name": v["name"], "data_type": norm_type(v["data_type"]), "scope": v["scope"],
                        "function": v["function"], "declared_line": v["declared_line"], "_param": bool(v.get("is_parameter")),
                        "variable_id": variable_id(v["function"] if v["scope"] == "local" else None, v["name"]),
                        "_col": col.start() if col else 0})
        out.sort(key=lambda v: (v["declared_line"], v["_col"]))
        return out

    def meta_variables(self):
        return [{k: v for k, v in s.items() if not k.startswith("_")} for s in self.symbols]

    def meta_structures(self):
        """Stack and queue structures found in the source (same shape as in the sample files)."""
        out = []
        for arr, kind in self.kinds.items():
            sym = next((v for v in self.symbols if v["name"] == arr), None)
            if sym is None:
                continue
            fn = sym["function"] if sym["scope"] == "local" else None
            item = {"name": arr, "kind": kind["kind"], "storage_array": arr,
                    "element_type": self.base_type(arr, fn), "capacity": self.array_size(arr, fn)}
            if kind["kind"] == "stack":
                item["top_variable"] = kind["top"]
            else:
                item["front_variable"] = kind["front"]
                item["rear_variable"] = kind["rear"]
            out.append(item)
        return out

    def resolve(self, name, call_stack):
        for fn in ((call_stack[-1] if call_stack else None), None):
            if (name, fn) in self.known:
                return self.known[(name, fn)]["variable_id"]
        raise KeyError(f"unknown variable {name!r}")

    def type_of(self, name, function):
        for fn in (function, None):
            if (name, fn) in self.known:
                return self.known[(name, fn)]["data_type"]
        raise KeyError(f"no data type for {name!r}")

    # ---------- arrays ----------
    def base_type(self, name, function):
        return re.sub(r"\[.*$", "", self.type_of(name, function)).strip()

    def _find_swaps(self):
        """Three consecutive lines  t = a[X];  a[X] = a[Y];  a[Y] = t;  are one 'swap' event (on the third line)."""
        code = [(i + 1, l.strip()) for i, l in enumerate(self.src) if l.strip() and l.strip() != "}"]
        out = {}
        for k in range(len(code) - 2):
            (l1, t1), (l2, t2), (l3, t3) = code[k], code[k + 1], code[k + 2]
            m1, m2, m3 = SWAP1.match(t1), SWAP2.match(t2), SWAP3.match(t3)
            if not (m1 and m2 and m3):
                continue
            tmp, arr, x = m1.group(1), m1.group(2), m1.group(3).strip()
            if (m2.group(1), m2.group(2).strip()) != (arr, x) or m2.group(3) != arr:
                continue
            y = m2.group(4).strip()
            if (m3.group(1), m3.group(2).strip(), m3.group(3)) != (arr, y, tmp):
                continue
            if l3 - l1 > 4 or any("{" in self.src[j - 1] or "}" in self.src[j - 1] for j in range(l1, l3 + 1)):
                continue
            info = {"tmp": tmp, "arr": arr, "x": x, "y": y}
            out[l1], out[l2], out[l3] = ("first", info), ("second", info), ("third", info)
        return out

    @staticmethod
    def step_of(text):
        """'top++;' -> ('top', '+'),  'top--;' -> ('top', '-'),  'x -= 1;' -> ('x', '-'); anything else -> None."""
        m = STEP_FORM.match(text)
        if not m:
            return None
        g = m.groups()
        if g[0]:
            return g[0], "+" if g[1] == "++" else "-"
        if g[3]:
            return g[3], "+" if g[2] == "++" else "-"
        if g[4]:
            return g[4], "+" if g[5] == "+=" else "-"
        return (g[6], g[8]) if g[6] == g[7] else None

    def _function_of(self, line):
        for f in self.trace["symbol_table"]["functions"]:
            if f["line"] <= line <= _block_end(self.src, f["line"] - 1) + 1:
                return f["name"]
        return None

    def _find_containers(self):
        """Recognise stack and queue operations written the usual way:
             top++;  stack[top] = v;     -> push / enqueue (two lines, ONE event on the second line)
             v = stack[top];  top--;     -> pop            (ONE event on the 'top--' line)
             v = queue[front];  front++; -> dequeue        (ONE event on the 'front++' line)
        A stack is an array whose index goes up when adding and down when removing; a queue is an array whose
        'rear' goes up when adding and a different 'front' goes up when removing."""
        code = [(i + 1, l.strip()) for i, l in enumerate(self.src) if l.strip()]
        adds, removes = [], []
        for k in range(len(code) - 1):
            (l1, t1), (l2, t2) = code[k], code[k + 1]
            st = self.step_of(t1)
            m2 = STORE.match(t2)
            if st and st[1] == "+" and m2 and m2.group(2) == st[0] and l2 - l1 <= 2:
                adds.append({"arr": m2.group(1), "idx": st[0], "value": m2.group(3), "lines": (l1, l2), "emit": l2})
            m1 = STORE_PRE.match(t1)
            if m1:
                adds.append({"arr": m1.group(1), "idx": m1.group(2), "value": m1.group(3), "lines": (l1,), "emit": l1})
            ld, st2 = LOAD.match(t1), self.step_of(t2)
            if ld and st2 and ld.group(3) == st2[0] and l2 - l1 <= 2:
                removes.append({"arr": ld.group(2), "idx": st2[0], "op": st2[1], "lines": (l1, l2), "emit": l2, "target": ld.group(1)})
        kinds, containers = {}, {}
        for a in adds:
            rem = next((r for r in removes if r["arr"] == a["arr"]), None)
            if rem and rem["op"] == "-" and rem["idx"] == a["idx"]:
                kinds[a["arr"]] = {"kind": "stack", "top": a["idx"]}
            elif rem and rem["op"] == "+" and rem["idx"] != a["idx"]:
                kinds[a["arr"]] = {"kind": "queue", "rear": a["idx"], "front": rem["idx"]}
            elif rem is None:
                low = (a["arr"] + a["idx"]).lower()
                if "stack" in low or "top" in low:
                    kinds[a["arr"]] = {"kind": "stack", "top": a["idx"]}
                elif "queue" in low or "rear" in low:
                    front = next((v["name"] for v in self.symbols if v["name"].lower() in ("front", "head")), None)
                    kinds[a["arr"]] = {"kind": "queue", "rear": a["idx"], "front": front}
        ops = []
        for a in adds:
            if a["arr"] in kinds:
                ops.append(dict(a, role="add"))
        for r in removes:
            if r["arr"] in kinds and ((kinds[r["arr"]]["kind"] == "stack" and r["op"] == "-" and r["idx"] == kinds[r["arr"]]["top"])
                                      or (kinds[r["arr"]]["kind"] == "queue" and r["op"] == "+" and r["idx"] == kinds[r["arr"]]["front"])):
                ops.append(dict(r, role="remove"))
        for op in ops:
            lines = op["lines"]
            if op["role"] == "add" and len(lines) == 2:
                containers[lines[0]] = ("add_first", op)
                containers[lines[1]] = ("add_second", op)
            elif op["role"] == "add":
                containers[lines[0]] = ("add_second", op)
            else:
                containers[lines[1]] = ("remove_second", op)
        # guards: 'if (full) { ...; return; }' just before an add, 'if (empty) { ...; return; }' just before a remove
        guards = {}
        for op in ops:
            fn = self._function_of(op["emit"])
            kind = kinds[op["arr"]]
            names = {op["idx"]} | ({kind["front"], kind["rear"]} if kind["kind"] == "queue" else set())
            for h, node in self.ifs.items():
                if "error" in node or self._function_of(h) != fn or node["end_line"] >= min(op["lines"]):
                    continue
                first, last = node["then"]
                has_return = any(RETURN.match(self.src[j - 1].strip()) for j in range(first, last + 1))
                if has_return and any(re.search(r"\b" + re.escape(n) + r"\b", node["condition"]) for n in names if n):
                    guards[h] = {"op": op, "kind": kind, "error": "overflow" if op["role"] == "add" else "underflow"}
        return containers, guards, kinds

    def array_size(self, arr, function):
        dims = re.findall(r"\[(\d+)\]", self.type_of(arr, function))
        return int(dims[0]) if dims else 0

    def container_details(self, arr, kind, function, value, success, error):
        """The numbers of a stack/queue event, worked out from the array and the index variables right now."""
        items = self.state[arr]
        cap = self.array_size(arr, function)
        if kind["kind"] == "stack":
            top = int(self.state[kind["top"]])
            return {"stack_name": arr, "value": value, "top_index": top, "capacity": cap,
                    "stack_state": list(items[:top + 1]) if top >= 0 else [], "success": success, "error": error}
        rear = int(self.state[kind["rear"]])
        front = int(self.state[kind["front"]]) if kind["front"] else 0
        size = max(0, rear - front + 1)
        return {"queue_name": arr, "value": value, "front_index": front, "rear_index": rear, "size": size, "capacity": cap,
                "queue_state": list(items[front:rear + 1]) if size else [], "success": success, "error": error}

    def container_line(self, rec, nxt):
        """One step of a stack/queue operation. The index changes silently; the event comes on the last line."""
        role, op = self.containers[rec["line"]]
        arr, kind, line = op["arr"], self.kinds[op["arr"]], rec["line"]
        if arr not in self.state or not isinstance(self.state[arr], list):
            raise NotYetSupported(f"line {line}: '{arr}' is not a plain array here")
        fn = rec["function"]
        if role == "add_first":
            self.state[op["idx"]] = nxt["variables"][op["idx"]]
            return
        if role == "add_second":
            if len(op["lines"]) == 1:                     # stack[++top] = v;
                self.state[op["idx"]] = nxt["variables"][op["idx"]]
            idx = int(self.state[op["idx"]])
            self.set_element(arr, idx, self.raw_element(nxt, arr, idx), line)
            value = self.state[arr][idx]
            etype = "stack_push" if kind["kind"] == "stack" else "queue_enqueue"
        else:
            before = int(self.state[op["idx"]])
            if before < 0 or before >= len(self.state[arr]):
                raise NotYetSupported(f"line {line}: removing from a position outside the array")
            value = self.state[arr][before]
            self.state[op["idx"]] = nxt["variables"][op["idx"]]
            etype = "stack_pop" if kind["kind"] == "stack" else "queue_dequeue"
        self.emit(line, etype, self.context(rec), arr, self.base_type(arr, fn), None, None,
                  self.container_details(arr, kind, fn, value, True, None), var_name=arr)

    def index_value(self, expr, line):
        try:
            idx = eval(self.prep(expr), {"__builtins__": {}}, self.env())
        except Exception as ex:
            raise NotYetSupported(f"line {line}: cannot work out the index '{expr}' ({ex.__class__.__name__})")
        if not isinstance(idx, int) or idx < 0:
            raise NotYetSupported(f"line {line}: index '{expr}' is not a valid array position")
        return idx

    def set_element(self, arr, idx, value, line):
        if arr not in self.state or not isinstance(self.state[arr], list):
            raise NotYetSupported(f"line {line}: '{arr}' is not a plain array here")
        lst = self.state[arr]
        while len(lst) <= idx:
            lst.append("?")
        prev = lst[idx]
        lst[idx] = value
        return prev

    def raw_element(self, nxt, arr, idx):
        return nxt["variables"][arr][idx]

    # ---------- building events ----------
    def current_branch(self, line):
        if self.branch_override is not None:
            return self.branch_override
        inside = [r for r in self.regions if r["first"] <= line <= r["last"]]
        if not inside:
            return None
        r = min(inside, key=lambda r: r["last"] - r["first"])
        return {"construct": r["construct"], "taken": r["taken"]}

    def context(self, rec, branch="auto"):
        loop = None
        if self.active:
            a = self.active[-1]
            l = a["loop"]
            loop = {"kind": l["kind"], "iteration": a["iteration"], "condition": l["condition"], "loop_id": l["loop_id"],
                    "parent_loop_id": l["parent_loop_id"], "nesting_level": l["nesting_level"]}
        stack = list(rec["call_stack"])
        return {"function": rec["function"], "scope": "local", "call_depth": max(len(stack) - 1, 0),
                "call_stack": stack, "loop": loop,
                "branch": self.current_branch(rec["line"]) if branch == "auto" else branch}

    def display_state(self, items, by_id, function):
        """The state as it is written in the structured file: characters as letters, everything else unchanged."""
        def conv(v):
            return [show_value(x) for x in v] if isinstance(v, list) else show_value(v)
        shown_ids = {k: (conv(v) if k in self.char_ids else (list(v) if isinstance(v, list) else v)) for k, v in by_id.items()}
        shown = {}
        for name, v in items.items():
            vid = f"{function}::{name}" if f"{function}::{name}" in by_id else (
                f"global::{name}" if f"global::{name}" in by_id else next((k for k in by_id if k.endswith("::" + name)), None))
            shown[name] = conv(v) if vid in self.char_ids else (list(v) if isinstance(v, list) else v)
        return shown, shown_ids

    def string_calls_of(self, etype, details, line):
        """The strlen / strcspn / strcmp calls that the statement behind this event runs."""
        if etype == "string_operation" or (etype == "loop_iteration" and details.get("loop_kind") == "do-while"
                                           and details.get("iteration") == 1):
            return []
        text = self.src[line - 1].strip()
        texts = [details[k] for k in ("expression", "condition") if isinstance(details.get(k), str)]
        if etype == "array_update":
            m = ARR_ASSIGN.match(text)
            if m:
                texts.append(m.group(2))
        if etype == "output":
            texts.append(text)
        seen, calls = set(), []
        for t in texts:
            for c in find_string_calls(t):
                if c[0] not in seen:
                    seen.add(c[0])
                    calls.append(c)
        return calls

    def string_arg(self, arg, view):
        """The characters of a string argument: a "literal" or the name of a char array (up to the end marker)."""
        if len(arg) >= 2 and arg[0] == '"' and arg[-1] == '"':
            return unescape_codes(arg[1:-1])
        val = view.get(arg)
        if not isinstance(val, list):
            raise NotYetSupported(f"cannot read the string '{arg}' here")
        out = []
        for x in val:
            if x == "?":
                break
            c = int(x)
            if c == 0:
                return out
            out.append(c)
        raise NotYetSupported(f"the string '{arg}' has no end marker yet")

    @staticmethod
    def string_result(func, args):
        if func == "strlen":
            return len(args[0])
        if func == "strcspn":
            return next((k for k, c in enumerate(args[0]) if c in args[1]), len(args[0]))
        a, b = args
        for x, y in zip(a + [0], b + [0]):
            if x != y:
                return -1 if x < y else 1
        return 0

    def replace_string_calls(self, text, view):
        for call, func, args in find_string_calls(text):
            text = text.replace(call, str(self.string_result(func, [self.string_arg(a, view) for a in args])))
        return text

    def prep(self, text):
        """Make an expression ready for evaluation: string calls become numbers, 'a' becomes its code."""
        text = self.replace_string_calls(text, self.state.visible())
        return CHAR_LIT.sub(lambda m: str(unescape_codes(m.group(1))[0]), text)

    def is_char_expr(self, text):
        t = text.strip()
        if CHAR_LIT.fullmatch(t):
            return True
        m = re.fullmatch(r"(\w+)\s*(\[.*\])?", t)
        if not m or m.group(1) not in self.state:
            return False
        try:
            vid = self.resolve(m.group(1), [self.state.frames[-1]["function"]])
        except KeyError:
            return False
        return vid in self.char_ids and (m.group(2) is not None) == isinstance(self.state[m.group(1)], list)

    def emit_string_op(self, line, ctx, call, func, args):
        """A strlen / strcspn / strcmp call: its own event, placed before the event that uses the result."""
        view = {}
        for k, v in self.snap["by_id"].items():
            fn, _, nm = k.partition("::")
            if fn == "global":
                view[nm] = v
        for k, v in self.snap["by_id"].items():
            fn, _, nm = k.partition("::")
            if fn == ctx["function"]:
                view[nm] = v
        parts = [self.string_arg(a, view) for a in args]
        result = self.string_result(func, parts)
        first = args[0] if args and not args[0].startswith('"') else None
        shown_after, shown_by_id = self.display_state(self.snap["items"], self.snap["by_id"], ctx["function"])
        e = {"step": len(self.events) + 1, "line": line, "source_text": self.src[line - 1].strip(),
             "event_type": "string_operation", "name": None, "data_type": None, "previous_value": None, "new_value": None,
             "context": ctx,
             "details": {"operation": func, "arguments": [text_of(p) for p in parts], "result": str(result), "call": call},
             "state_after": shown_after, "state_by_id": shown_by_id,
             "variable_id": self.resolve(first, ctx["call_stack"]) if first and first in view else None}
        e["explanation"] = explain(e)
        self.events.append(e)

    def emit(self, line, etype, ctx, name=None, dtype=None, prev=None, new=None, details=None, var_name=None, chars=True):
        details = details if details is not None else {}
        if self.snap is not None:
            for call, func, args in self.string_calls_of(etype, details, line):
                self.emit_string_op(line, ctx, call, func, args)
        items = {k: (list(v) if isinstance(v, list) else v) for k, v in self.state.items()}
        by_id = {k: (list(v) if isinstance(v, list) else v) for k, v in self.state.by_id().items()}
        shown_after, shown_by_id = self.display_state(items, by_id, ctx["function"])
        e = {"step": len(self.events) + 1, "line": line, "source_text": self.src[line - 1].strip(), "event_type": etype,
             "name": name, "data_type": dtype, "previous_value": prev, "new_value": new, "context": ctx,
             "details": details, "state_after": shown_after, "state_by_id": shown_by_id}
        stack = ctx["call_stack"]
        e["variable_id"] = self.resolve(var_name, stack) if var_name else None
        if e["variable_id"] in self.char_ids:
            if chars:
                e["previous_value"], e["new_value"] = show_value(prev), show_value(new)
                for key in ("value", "value_a", "value_b"):
                    if isinstance(details.get(key), str):
                        details[key] = show_value(details[key])
            for key in ("array_state", "stack_state", "queue_state"):
                if isinstance(details.get(key), list):
                    details[key] = [show_value(x) for x in details[key]]
        e["explanation"] = explain(e)
        self.events.append(e)
        self.snap = {"items": items, "by_id": by_id}
        return e

    # ---------- the main loop ----------
    def run(self):
        try:
            self.start()
            for i, rec in enumerate(self.records):
                if self.ended:
                    break
                if i == 0 and rec["line"] == self.main_line:
                    continue            # the debugger sometimes stops on main's opening line; program_start covers it
                self.process(i, rec)
            if not self.ended:
                self.finish()
        except NotYetSupported as ex:
            self.unsupported = str(ex)
        return self.result()

    def process(self, i, rec):
        line = rec["line"]
        nxt = self.steps[i + 1] if i + 1 < len(self.steps) else None
        if len(rec["call_stack"]) != len(self.state.frames):
            raise NotYetSupported(f"line {line}: unexpected function call structure")
        if self.state.frames[-1]["returned"]:
            # the closing brace of a function that has already returned: control goes back to the caller now
            if rec["line"] == self.func_end_line(rec["function"]):
                self.finish_call(i)
            return
        if len(self.state.frames) > 1 and line == self.func_line(rec["function"]):
            return                  # the debugger stopped on the function's opening line; nothing runs there
        self.regions = [r for r in self.regions if r["first"] <= line <= r["last"]]
        self.pending_declarations(rec)
        self.enter_loops(rec)
        if nxt is not None and len(nxt["call_stack"]) > len(rec["call_stack"]):
            self.begin_call(i + 1, i, rec)          # the statement on this line finishes after the function returns
        else:
            self.dispatch(i, rec, nxt)
        self.verify(rec, nxt)

    def dispatch(self, i, rec, nxt):
        line = rec["line"]
        text = self.src[line - 1].strip()
        lp = self.by_header.get(line)
        if lp and lp["kind"] != "do-while":
            self.loop_header(rec, lp, nxt)
        else:
            end_loop = [l for l in self.loops if l["kind"] == "do-while" and l["end_line"] == line]
            if end_loop:
                self.do_while_end(rec, end_loop[0])
            elif line in self.ifs:
                self.if_statement(rec, self.ifs[line], nxt, i)
            else:
                self.simple_statement(rec, text, nxt, i)

    # ---------- function calls ----------
    def func_end_line(self, fname):
        """The line of the closing brace of function fname (1-based)."""
        fn = next((f for f in self.trace["symbol_table"]["functions"] if f["name"] == fname), None)
        return _block_end(self.src, fn["line"] - 1) + 1 if fn else None

    def func_line(self, fname):
        fn = next((f for f in self.trace["symbol_table"]["functions"] if f["name"] == fname), None)
        return fn["line"] if fn else None

    def begin_call(self, k, stmt_i, stmt_rec):
        nxt = self.steps[k]
        callee = nxt["function"]
        # the debugger sometimes stops once on the function's opening line before the first statement;
        # the parameters are only certain to be set at the first real statement
        first = self.steps[k + 1] if nxt["line"] == self.func_line(callee) and k + 1 < len(self.steps) else nxt
        if any(f["function"] == callee for f in self.state.frames):
            raise NotYetSupported(f"line {stmt_rec['line']}: recursion ({callee} calls itself) is not supported in version 1")
        params = [p for p in self.symbols if p["function"] == callee and p["_param"]]
        for p in params:
            if "[" in p["data_type"] or "*" in p["data_type"]:
                raise NotYetSupported(f"line {stmt_rec['line']}: {callee} has an array or pointer parameter '{p['name']}' (added in a later group)")
        self.call_count += 1
        call_id = f"call_{self.call_count}"
        ctx = self.context(stmt_rec)              # the loop and branch the call happens in
        ctx.update(function=callee, call_stack=list(nxt["call_stack"]), call_depth=len(nxt["call_stack"]) - 1)
        args = [{"name": p["name"], "value": first["variables"][p["name"]]} for p in params]
        frame = self.new_frame(callee, call_id, (stmt_i, stmt_rec), {a["name"]: a["value"] for a in args})
        caller = self.state.frames[-1]["function"]
        self.state.frames.append(frame)
        self.emit(stmt_rec["line"], "function_call", ctx, callee, self.func_types.get(callee), None, None,
                  {"callee": callee, "caller": caller, "arguments": args, "call_id": call_id})

    def return_value(self, i, rec, expr):
        """The value that comes back. Worked out from the return expression with our own variables (reliable for
        whole numbers); the debugger's own record of the value is used when that is not possible (for example decimals)."""
        marker = None
        depth = len(rec["call_stack"])
        for j in range(i + 1, len(self.steps)):
            if len(self.steps[j]["call_stack"]) < depth:
                mk = self.steps[j].get("returned")
                if mk and mk["function"] == rec["function"]:
                    marker = mk["value"]
                break
        try:
            value = self.evaluate(expr)
        except NotYetSupported:
            if marker is None:
                raise
            return marker
        if isinstance(value, float) or isinstance(value, bool) is False and not isinstance(value, int):
            if marker is not None:
                return marker
        return str(int(value)) if isinstance(value, bool) else str(value)

    def leave_function(self, rec, value, nxt, i):
        frame = self.state.frames[-1]
        released = list(frame["vars"])
        frame["vars"].clear()
        frame["returned"] = True
        fn = frame["function"]
        self.emit(rec["line"], "function_return", self.context(rec), fn, self.func_types.get(fn), None, value,
                  {"callee": fn, "returned_to": self.state.frames[-2]["function"], "return_value": value,
                   "locals_released": released, "call_id": frame["call_id"]})
        end = self.func_end_line(fn)
        if rec["line"] == end or nxt is None or not (nxt["line"] == end and nxt["function"] == fn):
            self.finish_call(i)           # control is back in the caller right away
        # else: the debugger still stops once on the closing brace; finish_call runs there

    def synth_rec(self, stmt_i, k):
        """The caller's line as seen once the call is over: what it printed and where the program goes next."""
        base = dict(self.records[stmt_i])
        nxt, before = self.steps[k], self.steps[stmt_i]
        base.update(next_line=nxt["line"], next_function=nxt["function"], printed=nxt["stdout"][len(self.steps[k - 1]["stdout"]):],
                    changes=diff_variables(before["variables"], nxt["variables"]), returned=nxt.get("returned"))
        return base

    def finish_call(self, i):
        """The last step of a function is behind us: go back to the caller and finish the statement that made the call."""
        frame = self.state.frames.pop()
        k = i + 1
        if k >= len(self.steps):
            raise NotYetSupported("the trace ends inside a function call")
        nxt = self.steps[k]
        stmt_i, stmt_rec = frame["stmt"]
        if len(nxt["call_stack"]) > len(self.state.frames):
            self.begin_call(k, stmt_i, stmt_rec)    # a second call from the same statement
            return
        rec2 = self.synth_rec(stmt_i, k)
        self.dispatch(stmt_i, rec2, nxt)
        self.verify(rec2, nxt)

    def simple_statement(self, rec, text, nxt, i):
        """Statements that do not need to look at the lines around them."""
        line = rec["line"]
        text = ELSE_PREFIX.sub("", text)
        if RETURN.match(text):
            self.return_statement(rec, text, nxt, i)
        elif text == "}":
            if len(self.state.frames) == 1:
                if rec["next_line"] is None:
                    self.end_program(rec)
            elif line == self.func_end_line(rec["function"]):
                self.leave_function(rec, None, nxt, i)       # the function ends without a return statement
        elif BREAK.match(text):
            self.break_statement(rec)
        elif CONTINUE.match(text):
            raise NotYetSupported(f"line {line}: 'continue' is added in a later group")
        elif line in self.containers:
            self.container_line(rec, nxt)
        elif line in self.swaps:
            self.swap_line(rec, nxt)
        elif ARR_INCR.match(text):
            m = ARR_INCR.match(text)
            self.array_update(rec, m.group(1), m.group(2).strip(), f"{m.group(1)}[{m.group(2).strip()}]{m.group(3)}", nxt)
        elif ARR_ASSIGN.match(text):
            m = ARR_ASSIGN.match(text)
            arr, ix, op, rhs = m.group(1), m.group(2).strip(), m.group(3), m.group(4)
            expr = rhs if op == "=" else f"{arr}[{ix}] {op} {rhs}"
            self.array_update(rec, arr, ix, expr, nxt)
        elif DECL.match(text):
            self.done_decl.add(line)
            self.declaration(rec, DECL.match(text).group(1), nxt)
        elif SCANF.match(text):
            self.scanf(rec, SCANF.match(text), nxt)
        elif PRINTF.match(text):
            self.printf(rec, nxt)
        elif INCR_POST.match(text) or INCR_PRE.match(text):
            m = INCR_POST.match(text) or INCR_PRE.match(text)
            name = m.group(1) if INCR_POST.match(text) else m.group(2)
            self.assignment(rec, name, text.rstrip(";"), nxt)
        elif ASSIGN.match(text) and re.match(r"^\w+$", ASSIGN.match(text).group(1)):
            m = ASSIGN.match(text)
            if re.search(r"\+\+|--", m.group(3)):
                raise NotYetSupported(f"line {line}: '{text}' - ++ or -- inside an expression is added in a later group")
            expr = m.group(3) if m.group(2) == "=" else f"{m.group(1)} {m.group(2)} {m.group(3)}"
            self.assignment(rec, m.group(1), expr, nxt)
        elif FGETS.match(text):
            self.fgets(rec, FGETS.match(text), nxt)
        elif STRCPY.match(text):
            self.strcpy(rec, STRCPY.match(text), nxt)
        elif CALL_STMT.match(text):
            name = CALL_STMT.match(text).group(1)
            if name not in self.func_names:
                raise NotYetSupported(f"line {line}: '{name}(...)' is a library function that is added in a later group")
            # a call whose result is not used: function_call and function_return already tell the whole story
        else:
            raise NotYetSupported(f"line {line}: '{text}' - this kind of statement is added in a later group")

    # ---------- declarations the debugger never stops on ----------
    def decl_lines(self, fname):
        """(line, brace depth, has initializer) of every declaration statement inside function fname."""
        if fname not in self._decl_cache:
            fn = next((f for f in self.trace["symbol_table"]["functions"] if f["name"] == fname), None)
            out = []
            if fn:
                start = fn["line"] - 1
                end = _block_end(self.src, start)
                depth = 0
                for j in range(start, end + 1):
                    m = DECL.match(self.src[j].strip()) if j > start else None
                    if m:
                        out.append((j + 1, depth, "=" in m.group(1)))
                    depth += self.src[j].count("{") - self.src[j].count("}")
            self._decl_cache[fname] = out
        return self._decl_cache[fname]

    def pending_declarations(self, rec):
        """GDB does not stop on 'int x, y;' (no code runs), so those lines have no raw step.
        Before executing a later line of the same function, we create their declaration events ourselves."""
        for d, depth, has_init in self.decl_lines(rec["function"]):
            if d < rec["line"] and d not in self.done_decl:
                if depth != 1:
                    if has_init:
                        continue          # has code, so the debugger stops there when it runs
                    raise NotYetSupported(f"line {d}: declarations inside a block are added in a later group")
                self.done_decl.add(d)
                self.declaration(rec, DECL.match(self.src[d - 1].strip()).group(1), None, line=d)

    # ---------- statements ----------
    def start(self):
        """program_start sits on main's own line; then the global variables are declared (they exist before main runs)."""
        fn = next((f for f in self.trace["symbol_table"]["functions"] if f["name"] == "main"), None)
        self.main_line = fn["line"] if fn else self.records[0]["line"]
        self.state.frames.append(self.new_frame("main"))
        ctx = {"function": None, "scope": "global", "call_depth": 0, "call_stack": [], "loop": None, "branch": None}
        self.emit(self.main_line, "program_start", ctx)
        self.global_declarations(ctx)

    def global_declarations(self, ctx):
        first = self.steps[0]["variables"]
        for s in (v for v in self.symbols if v["scope"] == "global"):
            name, dtype, line = s["name"], s["data_type"], s["declared_line"]
            m = DECL.match(self.src[line - 1].strip())
            if not m:
                raise NotYetSupported(f"line {line}: cannot read the declaration of the global variable {name!r}")
            parts = {DECLARATOR.match(p.strip()).group(1): DECLARATOR.match(p.strip()).groups() for p in _split_top(m.group(1), ",")
                     if DECLARATOR.match(p.strip())}
            if name not in parts or name not in first:
                raise NotYetSupported(f"line {line}: cannot read the declaration of the global variable {name!r}")
            _, size, init = parts[name]
            if size is not None:
                dims = re.findall(r"\[(\d+)\]", dtype)
                if len(dims) != 1:
                    raise NotYetSupported(f"line {line}: arrays with more than one dimension are added in a later group")
                n = int(dims[0])
                values = list(first[name][:n])            # a global array starts as all zeros (or its initializer)
                self.state.globals[name] = values
                details = {"size": n, "array_state": list(values), "initialized_indices": list(range(n))}
                if init is not None:
                    details["expression"] = init.strip()
                self.emit(line, "array_declaration", ctx, name, dtype, None, None, details, var_name=name)
            else:
                value = first[name]
                self.state.globals[name] = value
                details = {"initialized": True}
                if init is not None and not LITERAL.match(init.strip()):
                    details["expression"] = init.strip()
                self.emit(line, "variable_declaration", ctx, name, dtype, None, value, details, var_name=name)

    def declaration(self, rec, rest, nxt, line=None):
        line = line or rec["line"]
        ctx = self.context(rec)
        for part in _split_top(rest, ","):
            if re.search(r"\]\s*\[", part):
                raise NotYetSupported(f"line {line}: two-dimensional array {part.strip().split('=')[0].strip()}")
            m = DECLARATOR.match(part.strip())
            if not m:
                raise NotYetSupported(f"line {line}: cannot read declaration '{part.strip()}'")
            name, size, init = m.group(1), m.group(2), m.group(3)
            dtype = self.type_of(name, rec["function"])
            if size is not None:
                dims = re.findall(r"\[(\d+)\]", dtype)
                if len(dims) != 1:
                    raise NotYetSupported(f"line {line}: arrays with more than one dimension are added in a later group")
                n = int(dims[0])
                if init is not None:
                    if not init.strip().startswith(("{", '"')) or nxt is None:
                        raise NotYetSupported(f"line {line}: this array initializer is added in the strings group")
                    values = list(nxt["variables"][name][:n])
                    self.state.declare(name, values)
                    self.emit(line, "array_declaration", ctx, name, dtype, None, None,
                              {"size": n, "array_state": list(values), "initialized_indices": list(range(n))}, var_name=name)
                    continue
                self.state.declare(name, [])
                self.emit(line, "array_declaration", ctx, name, dtype, None, None,
                          {"size": n, "array_state": [], "initialized_indices": []}, var_name=name)
            elif init is None:
                self.state.declare(name, "?")
                self.emit(line, "variable_declaration", ctx, name, dtype, None, "?", {"initialized": False}, var_name=name)
            else:
                if nxt is None:
                    raise NotYetSupported(f"line {line}: an initialized declaration was skipped by the debugger")
                value = nxt["variables"][name]
                self.state.declare(name, value)
                details = {"initialized": True}
                if not LITERAL.match(init.strip()):
                    details["expression"] = init.strip()
                self.emit(line, "variable_declaration", ctx, name, dtype, None, value, details, var_name=name)

    def scanf(self, rec, m, nxt):
        fmt, args = m.group(1), m.group(2) or ""
        targets = [a.strip() for a in _split_top(args, ",") if a.strip()]
        raw = " ".join(self.stdin_tokens[self.stdin_pos:self.stdin_pos + len(targets)])
        self.stdin_pos += len(targets)
        ctx = self.context(rec)
        for t in targets:
            em = ELEM.match(t[1:]) if t.startswith("&") else None
            if em and isinstance(self.state.get(em.group(1)), list):
                arr = em.group(1)
                idx = self.index_value(em.group(2).strip(), rec["line"])
                value = self.raw_element(nxt, arr, idx)
                prev = self.set_element(arr, idx, value, rec["line"])
                self.emit(rec["line"], "input_read", ctx, f"{arr}[{idx}]", self.base_type(arr, rec["function"]), prev, value,
                          {"function": "scanf", "format": fmt, "raw_input": raw.split()[targets.index(t)] if len(raw.split()) == len(targets) else raw,
                           "array_name": arr, "index": idx, "array_state": list(self.state[arr])}, var_name=arr)
                continue
            if re.match(r"^\w+$", t) and self.char_ids and isinstance(self.state.get(t), list):
                if self.line_pos:
                    raise NotYetSupported(f"line {rec['line']}: mixing scanf and fgets is not supported yet")
                word = self.stdin_tokens[self.stdin_pos - len(targets) + targets.index(t)]
                prev, new = self.store_string(t, nxt, len(word), rec["line"])
                self.emit(rec["line"], "input_read", ctx, t, self.type_of(t, rec["function"]), prev, text_of([ord(c) for c in word]),
                          {"function": "scanf", "format": fmt, "raw_input": word, "array_state": list(new)}, var_name=t, chars=False)
                continue
            if not (t.startswith("&") and re.match(r"^\w+$", t[1:])):
                raise NotYetSupported(f"line {rec['line']}: scanf into '{t}' is not supported yet")
            name = t[1:]
            value = nxt["variables"][name]
            prev = self.state.get(name, "?")
            self.state[name] = value
            self.emit(rec["line"], "input_read", ctx, name, self.type_of(name, rec["function"]), prev, value,
                      {"function": "scanf", "format": fmt, "raw_input": raw}, var_name=name)

    # ---------- strings: fgets, scanf("%s"), strcpy ----------
    def char_array(self, name, line):
        if name not in self.state or not isinstance(self.state[name], list):
            raise NotYetSupported(f"line {line}: '{name}' is not a plain array here")
        try:
            vid = self.resolve(name, [self.state.frames[-1]["function"]])
        except KeyError:
            vid = None
        if vid not in self.char_ids:
            raise NotYetSupported(f"line {line}: '{name}' is not a char array")
        return self.state[name]

    def store_string(self, name, nxt, length, line):
        """The debugger's copy of a string (length characters and the end marker) goes into our array; older
        elements after the end marker stay as they were. Returns (previous text or '?', new list)."""
        old = self.char_array(name, line)
        prev = "?" if not old else text_of(self.string_codes_of(old))
        raw = nxt["variables"][name]
        new = [raw[k] if k <= length or k >= len(old) else old[k] for k in range(max(len(old), length + 1))]
        old[:] = new
        return prev, new

    @staticmethod
    def string_codes_of(lst):
        out = []
        for x in lst:
            if x == "?" or int(x) == 0:
                break
            out.append(int(x))
        return out

    def fgets(self, rec, m, nxt):
        line, arr = rec["line"], m.group(1)
        self.char_array(arr, line)
        if nxt is None:
            raise NotYetSupported(f"line {line}: fgets is the last step of the trace")
        if self.stdin_pos:
            raise NotYetSupported(f"line {line}: mixing scanf and fgets is not supported yet")
        size_text = m.group(2).strip()
        sz = re.fullmatch(r"sizeof\s*\(\s*(\w+)\s*\)", size_text)
        if sz and sz.group(1) == arr:
            size = self.array_size(arr, rec["function"])
        elif re.fullmatch(r"\d+", size_text):
            size = int(size_text)
        else:
            raise NotYetSupported(f"line {line}: cannot read the size '{size_text}' of fgets")
        text = self.trace["stdin"][self.line_pos:]
        if not text:
            raise NotYetSupported(f"line {line}: fgets reached the end of the input")
        got = text[:text.index("\n") + 1] if "\n" in text[:size - 1] else text[:size - 1]
        self.line_pos += len(got)
        codes = [ord(c) for c in got]
        shown = self.string_codes_of(nxt["variables"][arr])
        if shown != codes:
            self.warnings.append(f"line {line}: fgets should have read {text_of(codes)!r} but the debugger shows {text_of(shown)!r}")
        prev, new = self.store_string(arr, nxt, len(codes), line)
        self.emit(line, "input_read", self.context(rec), arr, self.type_of(arr, rec["function"]), prev, text_of(codes),
                  {"function": "fgets", "format": "line", "raw_input": text_of(codes), "array_state": list(new)},
                  var_name=arr, chars=False)

    def strcpy(self, rec, m, nxt):
        line, dst = rec["line"], m.group(1)
        self.char_array(dst, line)
        src_codes = self.string_arg(m.group(2).strip(), self.state.visible())
        shown = self.string_codes_of(nxt["variables"][dst])
        if shown != src_codes:
            self.warnings.append(f"line {line}: strcpy should have copied {text_of(src_codes)!r} but the debugger shows {text_of(shown)!r}")
        prev, new = self.store_string(dst, nxt, len(src_codes), line)
        text = text_of(src_codes)
        self.emit(line, "string_operation", self.context(rec), dst, self.type_of(dst, rec["function"]), prev, text,
                  {"operation": "strcpy", "arguments": [text], "result": text, "call": self.src[line - 1].strip().rstrip(";"),
                   "array_state": list(new)}, var_name=dst, chars=False)

    def printf(self, rec, nxt):
        text = rec["printed"]
        total = nxt["stdout"] if nxt is not None else self.trace["stdout_final"]
        self.emit(rec["line"], "output", self.context(rec), details={"text": text, "stdout_total": total})

    def assignment(self, rec, name, expr, nxt):
        if name not in self.state:
            raise NotYetSupported(f"line {rec['line']}: assignment to unknown variable {name!r}")
        prev, new = self.state[name], nxt["variables"][name]
        self.state[name] = new
        self.emit(rec["line"], "variable_assignment", self.context(rec), name, self.type_of(name, rec["function"]),
                  prev, new, {"expression": expr}, var_name=name)

    def array_update(self, rec, arr, index_expr, expr, nxt):
        if not isinstance(self.state.get(arr), list):
            raise NotYetSupported(f"line {rec['line']}: '{arr}' is not a plain array here")
        idx = self.index_value(index_expr, rec["line"])
        value = self.raw_element(nxt, arr, idx)
        prev = self.set_element(arr, idx, value, rec["line"])
        self.emit(rec["line"], "array_update", self.context(rec), f"{arr}[{idx}]", self.base_type(arr, rec["function"]),
                  prev, value, {"array_name": arr, "index": idx, "array_state": list(self.state[arr]), "expression": expr},
                  var_name=arr)

    def swap_line(self, rec, nxt):
        """The 3 lines of  temp = a[x]; a[x] = a[y]; a[y] = temp;  change the state silently; the swap event comes on the last one."""
        role, info = self.swaps[rec["line"]]
        arr, tmp, line = info["arr"], info["tmp"], rec["line"]
        if not isinstance(self.state.get(arr), list) or tmp not in self.state:
            raise NotYetSupported(f"line {line}: swap on something that is not a plain array")
        if role == "first":
            ia = self.index_value(info["x"], line)
            self.pending_swap = {"ia": ia, "va": self.state[arr][ia] if ia < len(self.state[arr]) else "?"}
            self.state[tmp] = nxt["variables"][tmp]
        elif role == "second":
            if not self.pending_swap:
                raise NotYetSupported(f"line {line}: swap started in the middle")
            ib = self.index_value(info["y"], line)
            self.pending_swap["ib"] = ib
            self.pending_swap["vb"] = self.state[arr][ib] if ib < len(self.state[arr]) else "?"
            self.set_element(arr, self.pending_swap["ia"], self.raw_element(nxt, arr, self.pending_swap["ia"]), line)
        else:
            ps = self.pending_swap
            if not ps or "ib" not in ps:
                raise NotYetSupported(f"line {line}: swap started in the middle")
            self.set_element(arr, ps["ib"], self.raw_element(nxt, arr, ps["ib"]), line)
            self.pending_swap = None
            self.emit(line, "swap", self.context(rec), arr, self.base_type(arr, rec["function"]), None, None,
                      {"array_name": arr, "index_a": ps["ia"], "index_b": ps["ib"], "array_state": list(self.state[arr]),
                       "value_a": ps["va"], "value_b": ps["vb"]}, var_name=arr)

    # ---------- conditions (if / else if / else) ----------
    def env(self):
        env = dict(self.defines)
        for k, val in self.state.visible().items():
            if isinstance(val, list):
                conv = []
                for x in val:
                    if x == "?":
                        conv.append(None)
                    else:
                        try:
                            conv.append(to_number(x))
                        except ValueError:
                            conv.append(x)
                env[k] = conv
            elif val != "?":
                env[k] = to_number(val)
        return env

    def evaluate(self, expr):
        expr = self.prep(expr)
        tern = re.match(r"^(.+?)\?(.+?):(.+)$", expr.strip().rstrip(";"))
        if tern and "?" not in tern.group(3) and "?" not in tern.group(2):
            expr = f"(({tern.group(2)}) if ({tern.group(1)}) else ({tern.group(3)}))"
        py = expr.replace("&&", " and ").replace("||", " or ")
        py = re.sub(r"!(?!=)", " not ", py)
        if "." not in py:
            py = py.replace("/", "//")
        try:
            return eval(py, {"__builtins__": {}}, self.env())
        except Exception as ex:
            raise NotYetSupported(f"cannot evaluate '{expr}' here ({ex.__class__.__name__})")

    def comparison_details(self, cond, result):
        """left/right operand, operator, values and indexes - only for one single comparison like a[j] > a[j + 1]."""
        parts = OPS.split(cond, maxsplit=1)
        if len(parts) != 3 or "&&" in cond or "||" in cond:
            return {}
        left, op, right = parts[0].strip(), parts[1], parts[2].strip()
        try:
            env = self.env()
            lv = eval(self.prep(left).replace("/", "//"), {"__builtins__": {}}, env)
            rv = eval(self.prep(right).replace("/", "//"), {"__builtins__": {}}, env)

            def index(x):
                m = re.match(r"^\w+\[(.+)\]$", x)
                return eval(m.group(1), {"__builtins__": {}}, env) if m else None
            li, ri = index(left), index(right)
        except Exception:
            return {}
        if bool(eval(f"{lv} {op} {rv}")) != result:
            self.warnings.append(f"condition '{cond}': our values give a different answer than the debugger")
            return {}
        lshow = show_value(str(lv)) if self.is_char_expr(left) else str(lv)
        rshow = show_value(str(rv)) if self.is_char_expr(right) else str(rv)
        return {"left_operand": left, "right_operand": right, "operator": op, "left_value": lshow,
                "right_value": rshow, "left_index": li, "right_index": ri}

    def if_statement(self, rec, node, nxt, i):
        line = rec["line"]
        if "error" in node:
            raise NotYetSupported(f"line {line}: this if/else layout is not supported yet ({node['error']})")
        els, (t_first, t_last), nl = node["else"], node["then"], rec["next_line"]
        if node["inline_then"] is not None:
            result = bool(self.evaluate(node["condition"]))
            taken = "then" if result else ("else" if els else "none")
        elif nl is not None and t_first <= nl <= t_last:
            taken = "then"
        elif els and nl is not None and els["first"] <= nl <= els["last"]:
            taken = "else"
        elif els is None:
            taken = "none"
        else:
            raise NotYetSupported(f"line {line}: cannot tell which branch ran")
        result = taken == "then"
        branch = None if taken == "none" else {"construct": node["construct"], "taken": taken}
        details = {"condition": node["condition"], "result": result, "branch_taken": taken}
        details.update(self.comparison_details(node["condition"], result))
        ctx = self.context(rec, branch=branch)
        self.emit(line, "condition_check", ctx, details=details)
        g = self.guards.get(line)
        if g and taken == "then":          # the push/pop/enqueue/dequeue is refused: overflow or underflow
            arr, op = g["op"]["arr"], g["op"]
            etype = {("stack", "add"): "stack_push", ("stack", "remove"): "stack_pop",
                     ("queue", "add"): "queue_enqueue", ("queue", "remove"): "queue_dequeue"}[(g["kind"]["kind"], op["role"])]
            self.emit(line, etype, ctx, arr, self.base_type(arr, rec["function"]), None, None,
                      self.container_details(arr, g["kind"], rec["function"], None, False, g["error"]), var_name=arr)
        if taken == "then" and node["inline_then"] is None:
            self.regions.append({"construct": node["construct"], "taken": "then", "first": t_first, "last": t_last})
        elif taken == "else":
            self.regions.append({"construct": node["construct"], "taken": "else", "first": els["first"], "last": els["last"]})
        if taken == "then" and node["inline_then"] is not None:   # the statement is on the same line as the if
            self.branch_override = branch
            try:
                self.simple_statement(rec, node["inline_then"], nxt, i)
            finally:
                self.branch_override = None

    # ---------- loops ----------
    def loop_info(self, lp, iteration=None, total=None, reason=None):
        d = {"loop_kind": lp["kind"], "condition": lp["condition"], "loop_id": lp["loop_id"]}
        if iteration is not None:
            d.update({"iteration": iteration, "result": True})
        else:
            d.update({"total_iterations": total, "reason": reason})
        return d

    def enter_loops(self, rec):
        line = rec["line"]
        for lp in self.loops:
            active = any(a["loop"] is lp for a in self.active)
            inside = lp["header_line"] < line <= lp["end_line"]
            if lp["kind"] != "do-while" and line == lp["header_line"]:
                continue              # for/while: the header step itself is handled in loop_header
            if inside and not active:
                if lp["kind"] != "do-while":
                    raise NotYetSupported(f"line {line}: unexpected entry into a {lp['kind']} loop body")
                self.active.append({"loop": lp, "iteration": 1})
                self.emit(lp["header_line"], "loop_iteration", self.context(rec), details=self.loop_info(lp, iteration=1))
            elif active and not inside:
                raise NotYetSupported(f"line {line}: leaving a loop in an unusual way is added in a later group")

    def loop_header(self, rec, lp, nxt):
        """A for/while header line: (for) run the init or the update, then check the condition."""
        line = rec["line"]
        a = next((x for x in self.active if x["loop"] is lp), None)
        if a is not None and a is not self.active[-1]:
            raise NotYetSupported(f"line {line}: unexpected loop structure")
        if lp["kind"] == "for":
            clause = lp["update"] if a is not None else lp["init"]
            if clause:
                m = INCR_POST.match(clause) or INCR_PRE.match(clause)
                if m:
                    name = m.group(1) if INCR_POST.match(clause) else m.group(2)
                else:
                    m = ASSIGN.match(clause)
                    if not m or not re.match(r"^\w+$", m.group(1)):
                        raise NotYetSupported(f"line {line}: cannot read the for-loop clause '{clause}'")
                    name = m.group(1)
                self.assignment(rec, name, clause, nxt)
        nl = rec["next_line"]
        if nl is not None and lp["header_line"] < nl <= lp["end_line"]:
            if a is None:
                self.active.append({"loop": lp, "iteration": 1})
            else:
                a["iteration"] += 1
            self.emit(line, "loop_iteration", self.context(rec), details=self.loop_info(lp, iteration=self.active[-1]["iteration"]))
        else:
            total = 0
            if a is not None:
                total = a["iteration"]
                self.active.pop()
            self.emit(line, "loop_exit", self.context(rec), details=self.loop_info(lp, total=total, reason="condition_false"))

    def do_while_end(self, rec, lp):
        a = self.active[-1] if self.active else None
        if a is None or a["loop"] is not lp:
            raise NotYetSupported(f"line {rec['line']}: unexpected loop structure")
        nl = rec["next_line"]
        if nl is not None and lp["header_line"] < nl < lp["end_line"]:
            a["iteration"] += 1
            self.emit(rec["line"], "loop_iteration", self.context(rec), details=self.loop_info(lp, iteration=a["iteration"]))
        else:
            self.active.pop()
            self.emit(rec["line"], "loop_exit", self.context(rec),
                      details=self.loop_info(lp, total=a["iteration"], reason="condition_false"))

    def break_statement(self, rec):
        if not self.active:
            raise NotYetSupported(f"line {rec['line']}: break outside a loop")
        a = self.active.pop()
        self.emit(rec["line"], "loop_exit", self.context(rec), details=self.loop_info(a["loop"], total=a["iteration"], reason="break"))

    # ---------- end of program ----------
    def return_statement(self, rec, text, nxt, i):
        if len(self.state.frames) > 1:          # return from a function other than main
            while self.active:
                a = self.active.pop()
                self.emit(rec["line"], "loop_exit", self.context(rec),
                          details=self.loop_info(a["loop"], total=a["iteration"], reason="return"))
            expr = re.sub(r"^return\b\s*", "", text).rstrip(";").strip()
            value = self.return_value(i, rec, expr) if expr else None
            self.leave_function(rec, value, nxt, i)
            return
        if rec["function"] != "main":
            raise NotYetSupported(f"line {rec['line']}: unexpected return")
        if text.rstrip(";").strip() not in ("return", "return 0") and not re.match(r"^return\s+-?\d+\s*;$", text):
            raise NotYetSupported(f"line {rec['line']}: '{text}' - return with an expression is added in the functions group")
        while self.active:      # leaving main from inside loops
            a = self.active.pop()
            self.emit(rec["line"], "loop_exit", self.context(rec),
                      details=self.loop_info(a["loop"], total=a["iteration"], reason="return"))
        self.end_program(rec)

    def end_program(self, rec):
        self.emit(rec["line"], "program_end", self.context(rec), details={"exit_code": self.trace["exit_code"]})
        self.ended = True

    def finish(self):
        last = self.records[-1]
        if self.trace["status"] == "completed":
            self.end_program(last)
        else:
            self.emit(last["line"], "program_error", self.context(last), details={
                "error_kind": self.trace["status"], "message": self.trace["error_message"] or self.trace["status"]})
            self.ended = True

    # ---------- self-check against the debugger ----------
    def verify(self, rec, nxt):
        if nxt is None or (self.state.frames and self.state.frames[-1]["returned"]):
            return
        for name, val in self.state.visible().items():
            raw = nxt["variables"].get(name)
            if raw is None:
                continue
            if isinstance(val, list):
                for k, v in enumerate(val):
                    if v != "?" and k < len(raw) and raw[k] != v:
                        self.warnings.append(f"line {rec['line']}: we think {name}[{k}] = {v} but the debugger shows {raw[k]}")
            elif val != "?" and raw != val:
                self.warnings.append(f"line {rec['line']}: we think {name} = {val} but the debugger shows {raw}")

    def result(self):
        t = self.trace
        meta = {"program_name": t["program"]["name"], "language": "C", "source_lines": self.src, "stdin": t["stdin"],
                "total_events": len(self.events), "status": t["status"], "error_message": t["error_message"],
                "variables": self.meta_variables()}
        structures = self.meta_structures()
        if structures:
            meta["structures"] = structures
        return {"structured": {"schema_version": "1.0", "meta": meta, "events": self.events},
                "warnings": self.warnings, "unsupported": self.unsupported}


def detect(trace):
    """Run the detector. Returns {"structured": ..., "warnings": [...], "unsupported": None or message}."""
    return Detector(trace).run()


def schema_errors(structured):
    from jsonschema import Draft7Validator
    schema = json.loads((SCHEMA_DIR / "structured_trace.schema.json").read_text(encoding="utf-8"))
    return [f"{'/'.join(str(p) for p in e.absolute_path)}: {e.message[:120]}" for e in Draft7Validator(schema).iter_errors(structured)]


def show(res):
    for e in res["structured"]["events"]:
        print(f"{e['step']:>3} | line {e['line']:>2} | {e['event_type']:<20} | {e['explanation']}")
    print()
    print(f"events: {len(res['structured']['events'])}")
    if res["unsupported"]:
        print(f"STOPPED (not an error): {res['unsupported']}")
    else:
        errs = schema_errors(res["structured"])
        print("schema check:", "OK" if not errs else f"{len(errs)} problem(s)")
        for er in errs[:5]:
            print("   ", er)
    print("self-check against the debugger:", "OK" if not res["warnings"] else f"{len(res['warnings'])} warning(s)")
    for w in res["warnings"][:10]:
        print("   ", w)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python3 zone2/src/detector.py <raw_trace.json>")
        sys.exit(1)
    show(detect(load_raw_trace(sys.argv[1])))

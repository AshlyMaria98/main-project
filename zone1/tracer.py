#!/usr/bin/env python3
"""
tracer.py  -  ZONE 1 (Aamina)  Data Acquisition and Trace Logging

C file + input  ->  safety check -> parse (AST) -> compile (-g) -> run under GDB -> raw trace

Command line:
    python3 tracer.py samples/sum.c --input samples/sum.in --out raw_trace.json

From other code (Ann Mary / Farzana's Flask app):
    from tracer import run_trace
    result = run_trace("samples/sum.c", "3\n")
    if result["ok"]: ... result["steps"] ...
    else:            ... result["stage"], result["errors"] ...

Every result is a dict. result["ok"] is True/False. If False:
    result["stage"]  = "safety" | "unsupported" | "compile" | "internal"
    result["errors"] = [{"line": 5, "message": "simple words for a beginner"}]
"""
import argparse
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
MAX_SOURCE_BYTES = 10_000

# ---------------------------------------------------------------- 1. SAFETY
BANNED_CALLS = {
    "system": "runs other programs on the computer",
    "popen": "runs other programs on the computer",
    "fork": "creates new processes",
    "vfork": "creates new processes",
    "kill": "sends signals to processes",
    "fopen": "opens files",
    "freopen": "opens files",
    "remove": "deletes files",
    "rename": "renames files",
    "unlink": "deletes files",
    "rmdir": "deletes folders",
    "mkdir": "creates folders",
    "chmod": "changes file permissions",
    "socket": "uses the network",
    "connect": "uses the network",
    "dlopen": "loads outside code",
}
BANNED_PREFIXES = ("exec",)           # execl, execv, execvp ...
BANNED_INCLUDES = ("unistd.h", "sys/", "fcntl.h", "dirent.h", "signal.h", "netinet/", "arpa/", "dlfcn.h")


def blank_comments_and_strings(src):
    """Replace comments and string contents by spaces. Line numbers stay the same."""
    out = []
    i, n = 0, len(src)
    while i < n:
        c = src[i]
        nxt = src[i + 1] if i + 1 < n else ""
        if c == "/" and nxt == "/":                       # // comment
            while i < n and src[i] != "\n":
                out.append(" "); i += 1
        elif c == "/" and nxt == "*":                     # /* comment */
            out.append("  "); i += 2
            while i < n and not (src[i] == "*" and i + 1 < n and src[i + 1] == "/"):
                out.append("\n" if src[i] == "\n" else " "); i += 1
            out.append("  "); i += 2
        elif c in "\"'":                                  # "string" or 'c'
            q = c
            out.append(q); i += 1
            while i < n and src[i] != q:
                if src[i] == "\\":
                    out.append(" "); i += 1
                out.append("\n" if i < n and src[i] == "\n" else " "); i += 1
            out.append(q); i += 1
        else:
            out.append(c); i += 1
    return "".join(out)


def safety_check(src):
    errors = []
    if len(src.encode()) > MAX_SOURCE_BYTES:
        return [{"line": 1, "message": "The program is too long. Please keep it under 10,000 characters."}]
    clean = blank_comments_and_strings(src)
    for ln, line in enumerate(clean.split("\n"), 1):
        m = re.match(r"\s*#\s*include\s*[<\"]([^>\"]+)[>\"]", src.split("\n")[ln - 1])
        if m and any(m.group(1).startswith(b) for b in BANNED_INCLUDES):
            errors.append({"line": ln, "message": "Header <%s> is not allowed in this tool." % m.group(1)})
        for name in re.findall(r"\b([A-Za-z_]\w*)\s*\(", line):
            if name in BANNED_CALLS:
                errors.append({"line": ln, "message": "'%s' is not allowed: it %s." % (name, BANNED_CALLS[name])})
            elif name.startswith(BANNED_PREFIXES):
                errors.append({"line": ln, "message": "'%s' is not allowed: it runs other programs." % name})
        if re.search(r"\b(asm|__asm__)\b", line):
            errors.append({"line": ln, "message": "Inline assembly is not allowed."})
    return errors

# ---------------------------------------------------------------- 2. PARSE (AST)
def prepare_for_pycparser(src):
    """pycparser cannot read #include. Blank those lines (line numbers stay), then expand #define with gcc -E."""
    lines = [("" if re.match(r"\s*#\s*include", l) else l) for l in src.split("\n")]
    text = "\n".join(lines)
    try:
        p = subprocess.run(["gcc", "-E", "-x", "c", "-"], input=text, capture_output=True, text=True, timeout=10)
        if p.returncode == 0:
            return p.stdout
    except Exception:
        pass
    return text


def type_name(t):
    from pycparser import c_ast
    if isinstance(t, c_ast.TypeDecl):
        return type_name(t.type)
    if isinstance(t, c_ast.IdentifierType):
        return " ".join(t.names)
    if isinstance(t, c_ast.ArrayDecl):
        dim = getattr(t.dim, "value", "")
        return "%s[%s]" % (type_name(t.type), dim)
    if isinstance(t, c_ast.PtrDecl):
        return type_name(t.type) + " *"
    if isinstance(t, c_ast.Struct):
        return "struct " + str(t.name)
    return type(t).__name__


def analyse_ast(src):
    """Returns (ast_info, unsupported_errors). ast_info tells Zone 2 what each line is."""
    from pycparser import CParser, c_ast
    parser = CParser()
    try:
        tree = parser.parse(prepare_for_pycparser(src), filename="program.c")
    except Exception as e:                       # parser failed: not fatal, gcc is the judge of syntax
        return {"parsed": False, "note": str(e)[:200], "functions": [], "variables": [], "lines": {}}, []

    info = {"parsed": True, "functions": [], "variables": [], "lines": {}}
    unsupported = []

    def mark(line, kind):
        if line:
            info["lines"].setdefault(str(line), [])
            if kind not in info["lines"][str(line)]:
                info["lines"][str(line)].append(kind)

    def bad(node, what):
        unsupported.append({"line": node.coord.line if node.coord else 0,
                            "message": "%s are not supported yet in this tool." % what})

    class V(c_ast.NodeVisitor):
        func = None
        def visit_FuncDef(self, n):
            params = []
            if n.decl.type.args:
                params = [{"name": p.name, "type": type_name(p.type)} for p in n.decl.type.args.params if p.name]
            info["functions"].append({"name": n.decl.name, "line": n.decl.coord.line, "params": params})
            mark(n.decl.coord.line, "function_def")
            old, self.func = self.func, n.decl.name
            self.generic_visit(n)
            self.func = old
        def visit_Decl(self, n):
            if isinstance(n.type, c_ast.FuncDecl):
                return self.generic_visit(n)
            t = n.type
            if isinstance(t, c_ast.PtrDecl) or (isinstance(t, c_ast.ArrayDecl) and isinstance(t.type, c_ast.PtrDecl)):
                bad(n, "Pointers")
            if n.name and not isinstance(t, (c_ast.Struct, c_ast.Union)) and self.func:
                info["variables"].append({"name": n.name, "type": type_name(t), "line": n.coord.line,
                                          "function": self.func, "is_array": isinstance(t, c_ast.ArrayDecl)})
                mark(n.coord.line, "declaration")
            self.generic_visit(n)
        def visit_Struct(self, n):  bad(n, "Structures")
        def visit_Union(self, n):   bad(n, "Unions")
        def visit_For(self, n):     mark(n.coord.line, "for_loop");     self.generic_visit(n)
        def visit_While(self, n):   mark(n.coord.line, "while_loop");   self.generic_visit(n)
        def visit_DoWhile(self, n): mark(n.coord.line, "do_while_loop"); self.generic_visit(n)
        def visit_If(self, n):      mark(n.coord.line, "if_condition"); self.generic_visit(n)
        def visit_Return(self, n):  mark(n.coord.line, "return");       self.generic_visit(n)
        def visit_Assignment(self, n): mark(n.coord.line, "assignment"); self.generic_visit(n)
        def visit_FuncCall(self, n):
            name = getattr(n.name, "name", "?")
            mark(n.coord.line, "call:" + name)
            if name in ("malloc", "calloc", "realloc", "free"):
                bad(n, "Dynamic memory (malloc/free)")
            if name == self.func:
                bad(n, "Recursion (a function calling itself)")
            self.generic_visit(n)
    V().visit(tree)
    seen, uniq = set(), []
    for u in unsupported:
        k = (u["line"], u["message"])
        if k not in seen:
            seen.add(k); uniq.append(u)
    return info, uniq

# ---------------------------------------------------------------- 3. COMPILE
FRIENDLY = [
    (r"expected ';'|expected ',' or ';'", "A semicolon ';' is missing here (or at the end of the line just above)."),
    (r"'(\w+)' undeclared", "The variable '%s' is used but was never declared."),
    (r"expected declaration or statement at end of input", "A closing brace '}' is missing somewhere."),
    (r"expected '\)'", "A closing bracket ')' is missing."),
    (r"implicit declaration of function '(\w+)'", "The function '%s' is used without declaring it. Did you forget an #include?"),
    (r"too few arguments", "This function call has too few values."),
    (r"too many arguments", "This function call has too many values."),
]


def friendly(msg):
    for pat, text in FRIENDLY:
        m = re.search(pat, msg)
        if m:
            return text % m.groups() if "%s" in text else text
    return msg


def compile_c(src_path, exe_path):
    cmd = ["gcc", "-g", "-O0", "-std=gnu11", "-w", "-include", os.path.join(HERE, "viz_unbuf.h"),
           src_path, "-o", exe_path, "-lm"]
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=15,
                       env=dict(os.environ, LC_ALL="C", LANG="C"))
    if p.returncode == 0:
        return []
    errors = []
    for m in re.finditer(r"^.*?:(\d+):\d+: (?:fatal )?error: (.*)$", p.stderr, re.M):
        errors.append({"line": int(m.group(1)), "message": friendly(m.group(2)), "gcc": m.group(2)})
    return errors or [{"line": 0, "message": "The program could not be compiled.", "gcc": p.stderr[:300]}]

# ---------------------------------------------------------------- 4. RUN UNDER GDB
def run_gdb(exe, workdir, input_text, max_steps, timeout, src_name):
    inp = os.path.join(workdir, "input.txt")
    out = os.path.join(workdir, "program_output.txt")
    trace = os.path.join(workdir, "gdb_trace.json")
    with open(inp, "w") as f:
        f.write(input_text)
    open(out, "w").close()
    env = dict(os.environ, VIZ_INPUT=inp, VIZ_OUTPUT=out, VIZ_TRACE=trace, VIZ_MAX_STEPS=str(max_steps),
               VIZ_SRC=os.path.basename(src_name))
    cmd = ["gdb", "-q", "-batch", "-nx", "-ex", "source " + os.path.join(HERE, "gdb_driver.py"), exe]
    proc = subprocess.Popen(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            text=True, start_new_session=True)
    try:
        proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        os.killpg(proc.pid, signal.SIGKILL)          # kill gdb AND the student's program
        proc.communicate()
        partial = open(out, errors="replace").read() if os.path.exists(out) else ""
        return {"stopped": "timeout", "signal": None, "exit_code": None, "steps": [], "final_output": partial}
    if not os.path.exists(trace):
        raise RuntimeError("gdb produced no trace. Is gdb installed? (sudo apt install gdb)")
    with open(trace) as f:
        return json.load(f)

def drop_main_opening_step(res, src):
    """gdb often stops first on the line 'int main() {' before any code runs. Remove that useless step."""
    steps = res["steps"]
    lines = src.split("\n")
    if not steps or steps[0]["line"] > len(lines):
        return
    text = lines[steps[0]["line"] - 1].strip()
    if re.match(r"(int|void)\s+main\s*\(", text) or text == "{":
        steps.pop(0)
        for n, st in enumerate(steps, 1):
            st["step"] = n

# ---------------------------------------------------------------- MAIN FUNCTION
def run_trace(source_path, input_text="", max_steps=2000, timeout=20):
    with open(source_path) as f:
        src = f.read()

    errs = safety_check(src)
    if errs:
        return {"ok": False, "stage": "safety", "errors": errs}

    ast_info, unsupported = analyse_ast(src)
    if unsupported:
        return {"ok": False, "stage": "unsupported", "errors": unsupported}

    workdir = tempfile.mkdtemp(prefix="viz_")
    try:
        exe = os.path.join(workdir, "program")
        errs = compile_c(source_path, exe)
        if errs:
            return {"ok": False, "stage": "compile", "errors": errs}
        res = run_gdb(exe, workdir, input_text, max_steps, timeout, source_path)
        res.update({"ok": True, "source": src, "ast_info": ast_info})
        drop_main_opening_step(res, src)
        notes = {
            "step_limit": "Stopped after %d steps (maybe an infinite loop)." % max_steps,
            "timeout": "The program ran too long and was stopped.",
            "crashed": "The program crashed (%s). The trace up to the crash is kept." % res.get("signal"),
            "stuck_line": "One line of the program never finishes (infinite loop?). The trace up to that point is kept.",
        }
        res["message"] = notes.get(res["stopped"], "")
        return res
    except Exception as e:
        return {"ok": False, "stage": "internal", "errors": [{"line": 0, "message": str(e)}]}
    finally:
        shutil.rmtree(workdir, ignore_errors=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Trace a C program line by line (Zone 1)")
    ap.add_argument("source")
    ap.add_argument("--input", help="file with the program's input (what scanf reads)")
    ap.add_argument("--out", default="raw_trace.json")
    ap.add_argument("--max-steps", type=int, default=2000)
    ap.add_argument("--timeout", type=int, default=20)
    a = ap.parse_args()
    text = open(a.input).read() if a.input else ""
    r = run_trace(a.source, text, a.max_steps, a.timeout)
    with open(a.out, "w") as f:
        json.dump(r, f, indent=1)
    if r["ok"]:
        print("OK: %d steps, stopped: %s -> %s" % (len(r["steps"]), r["stopped"], a.out))
        print("Program output:", repr(r["final_output"]))
    else:
        print("FAILED at stage '%s':" % r["stage"])
        for e in r["errors"]:
            print("  line %s: %s" % (e["line"], e["message"]))

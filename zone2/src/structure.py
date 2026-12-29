"""Zone 2: find the loops in the C source (header line, last line, kind, condition, parent).

This is a light text-based finder (no AST needed). It understands for / while / do-while,
with or without braces. Zone 2 uses it to number loops (loop_<header line>) and to know
where a loop body starts and ends.
"""
import re

FOR = re.compile(r"^\s*for\s*\((.*)\)\s*\{?\s*$")
WHILE = re.compile(r"^\s*while\s*\((.*)\)\s*\{?\s*$")
DO = re.compile(r"^\s*do\s*\{?\s*$")
DO_END = re.compile(r"^\s*\}\s*while\s*\((.*)\)\s*;\s*$")


def _split_top(s, sep):
    """Split on sep, ignoring separators inside () [] {}."""
    parts, depth, cur = [], 0, ""
    for ch in s:
        if ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth -= 1
        if ch == sep and depth == 0:
            parts.append(cur)
            cur = ""
        else:
            cur += ch
    parts.append(cur)
    return parts


def _block_end(src, i, col=0):
    """The '{' that opens a block is on src[i] (at or after column col); return the index of the line holding the matching '}'.
    Braces inside "strings" and 'chars' are ignored; '} else {' closes one block and opens another."""
    depth, seen = 0, False
    for j in range(i, len(src)):
        text = src[j][col:] if j == i else src[j]
        quote = None
        for ch in text:
            if quote:
                if ch == quote:
                    quote = None
            elif ch in "\"'":
                quote = ch
            elif ch == "{":
                depth += 1
                seen = True
            elif ch == "}":
                depth -= 1
                if seen and depth == 0:
                    return j
    raise ValueError(f"unmatched brace starting at line {i + 1}")


def _next_code(src, i):
    j = i + 1
    while j < len(src) and not src[j].strip():
        j += 1
    return j


def _stmt_end(src, i):
    """Index of the last line of the statement that starts at src[i]."""
    text = src[i]
    if IF_START.match(text):
        return parse_if(src, i)["end_line"] - 1
    if FOR.match(text) or WHILE.match(text):
        return _loop_end(src, i)
    if DO.match(text) or text.rstrip().endswith("{"):
        return _block_end(src, i)
    return i


def _loop_end(src, i):
    if src[i].rstrip().endswith("{"):
        return _block_end(src, i)
    return _stmt_end(src, _next_code(src, i))


# ---------------------------------------------------------------- if / else if / else
IF_START = re.compile(r"^\s*(?P<close>\}\s*)?(?P<else>else\s+)?if\s*\(")
ELSE_AFTER_CLOSE = re.compile(r"^\}\s*else\b(.*)$")
ELSE_LINE = re.compile(r"^else\b(.*)$")


def _paren_close(text, open_idx):
    depth = 0
    for k in range(open_idx, len(text)):
        if text[k] == "(":
            depth += 1
        elif text[k] == ")":
            depth -= 1
            if depth == 0:
                return k
    raise ValueError("unbalanced parentheses")


def parse_if(src, i):
    """Describe the if (or else-if) clause whose header is on src[i]. Line numbers in the result are 1-based.

    keys: header_line, construct ('if'/'else-if'), condition,
          then=(first, last) body lines, inline_then (statement text if it is on the header line, else None),
          else=None or {"kind": 'else'/'else-if', "first", "last"}, end_line (last line of the whole if/else chain)
    """
    text = src[i]
    m = IF_START.match(text)
    open_idx = m.end() - 1
    close_idx = _paren_close(text, open_idx)
    if_col = text.rfind("if", 0, open_idx)
    node = {"header_line": i + 1, "construct": "else-if" if m.group("else") else "if",
            "condition": text[open_idx + 1:close_idx].strip(), "inline_then": None}
    rest = text[close_idx + 1:].strip()
    after, closing = i, None
    if rest == "{":
        end = _block_end(src, i, if_col)
        node["then"] = (i + 2, end)
        after, closing = end, src[end].strip()
    elif rest == "":
        j = _next_code(src, i)
        if src[j].strip() == "{":
            raise ValueError("a '{' on its own line is not supported yet")
        e = _stmt_end(src, j)
        node["then"] = (j + 1, e + 1)
        after = e
    elif rest.startswith("{"):
        raise ValueError("a whole block on one line is not supported yet")
    else:
        node["then"] = (i + 1, i + 1)
        node["inline_then"] = rest
    # is there an else part?
    else_idx, else_rest, else_col = None, None, 0
    m2 = ELSE_AFTER_CLOSE.match(closing) if closing else None
    if m2:
        else_idx, else_rest, else_col = after, m2.group(1).strip(), src[after].index("else")
    else:
        j2 = _next_code(src, after)
        if j2 < len(src) and ELSE_LINE.match(src[j2].strip()):
            else_idx, else_rest, else_col = j2, ELSE_LINE.match(src[j2].strip()).group(1).strip(), src[j2].index("else")
    if else_idx is None:
        node["else"], node["end_line"] = None, after + 1
    elif re.match(r"^if\s*\(", else_rest):
        sub = parse_if(src, else_idx)
        node["else"] = {"kind": "else-if", "first": sub["header_line"], "last": sub["end_line"]}
        node["end_line"] = sub["end_line"]
    elif else_rest == "{":
        e2 = _block_end(src, else_idx, else_col)
        node["else"] = {"kind": "else", "first": else_idx + 2, "last": e2}
        node["end_line"] = e2 + 1
    elif else_rest == "":
        j3 = _next_code(src, else_idx)
        if src[j3].strip() == "{":
            raise ValueError("a '{' on its own line is not supported yet")
        e3 = _stmt_end(src, j3)
        node["else"] = {"kind": "else", "first": j3 + 1, "last": e3 + 1}
        node["end_line"] = e3 + 1
    else:
        raise ValueError("an else statement on the same line as 'else' is not supported yet")
    return node


def find_ifs(source_lines):
    """Map header line -> if/else-if description (or {"error": message} when the layout is not supported yet)."""
    out = {}
    for i, text in enumerate(source_lines):
        if IF_START.match(text):
            try:
                out[i + 1] = parse_if(source_lines, i)
            except ValueError as ex:
                out[i + 1] = {"error": str(ex)}
    return out


def find_loops(source_lines):
    """Return a list of loop dicts, sorted by header line (outer loops first)."""
    src = source_lines
    loops = []
    for i, text in enumerate(src):
        m = FOR.match(text)
        if m:
            parts = _split_top(m.group(1), ";")
            if len(parts) != 3:
                continue
            loops.append({"kind": "for", "header_line": i + 1, "end_line": _loop_end(src, i) + 1,
                          "condition": parts[1].strip(), "init": parts[0].strip(), "update": parts[2].strip()})
            continue
        m = WHILE.match(text)
        if m:
            loops.append({"kind": "while", "header_line": i + 1, "end_line": _loop_end(src, i) + 1,
                          "condition": m.group(1).strip(), "init": None, "update": None})
            continue
        if DO.match(text):
            end = _block_end(src, i)
            m2 = DO_END.match(src[end])
            if not m2:
                continue
            loops.append({"kind": "do-while", "header_line": i + 1, "end_line": end + 1,
                          "condition": m2.group(1).strip(), "init": None, "update": None})
    for lp in loops:
        lp["loop_id"] = f"loop_{lp['header_line']}"
    for lp in loops:
        parents = [o for o in loops if o is not lp and o["header_line"] < lp["header_line"] <= o["end_line"]]
        lp["parent_loop_id"] = max(parents, key=lambda o: o["header_line"])["loop_id"] if parents else None
    by_id = {lp["loop_id"]: lp for lp in loops}
    for lp in loops:
        lvl, cur = 1, lp
        while cur["parent_loop_id"]:
            cur = by_id[cur["parent_loop_id"]]
            lvl += 1
        lp["nesting_level"] = lvl
    return sorted(loops, key=lambda l: l["header_line"])


if __name__ == "__main__":
    import json, sys
    from pathlib import Path
    for l in find_loops(Path(sys.argv[1]).read_text().split("\n")):
        print(json.dumps(l))

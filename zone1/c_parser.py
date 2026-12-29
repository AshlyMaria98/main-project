"""1.1 C Parser: reads the C code and records variables and where they get values."""
import re, subprocess
from pycparser import c_parser, c_ast

def parse(path):
    code = open(path).read()
    # pycparser cannot read system headers, so blank out #include lines
    # (blank, not deleted, so that line numbers stay the same)
    code = re.sub(r'^[ \t]*#[ \t]*include.*$', '', code, flags=re.M)
    # gcc -E removes comments and expands #define
    code = subprocess.run(['gcc', '-E', '-x', 'c', '-'], input=code,
                          capture_output=True, text=True, check=True).stdout
    ast = c_parser.CParser().parse(code)
    functions = {}
    for ext in ast.ext:
        if isinstance(ext, c_ast.FuncDef):
            info = {'line': ext.decl.coord.line, 'variables': [], 'assigned_on': {}}
            walk(ext.body, info)
            functions[ext.decl.name] = info
    return ast, functions

def walk(node, info):
    def assigned(target, line):
        while isinstance(target, (c_ast.ArrayRef, c_ast.UnaryOp, c_ast.StructRef)):
            target = target.expr if isinstance(target, c_ast.UnaryOp) else target.name
        if isinstance(target, c_ast.ID):
            info['assigned_on'].setdefault(target.name, []).append(line)

    if isinstance(node, c_ast.Decl) and node.name:
        vla = isinstance(node.type, c_ast.ArrayDecl) and not isinstance(node.type.dim, (c_ast.Constant, type(None)))
        info['variables'].append({'name': node.name, 'line': node.coord.line, 'vla': vla})
        if node.init is not None:
            info['assigned_on'].setdefault(node.name, []).append(node.coord.line)
    elif isinstance(node, c_ast.Assignment):
        assigned(node.lvalue, node.coord.line)
    elif isinstance(node, c_ast.FuncCall) and getattr(node.name, 'name', '') == 'scanf' and node.args:
        for arg in node.args.exprs[1:]:
            assigned(arg, node.coord.line)
    elif isinstance(node, c_ast.FuncCall) and getattr(node.name, 'name', '') == 'fgets' and node.args:
        assigned(node.args.exprs[0], node.coord.line)
    for _, child in node.children():
        walk(child, info)

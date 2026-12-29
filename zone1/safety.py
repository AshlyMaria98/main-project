"""Basic checks done before running code. This is NOT a full sandbox."""
import re
from pycparser import c_ast

HEADERS = {'stdio.h', 'stdlib.h', 'string.h', 'math.h'}
CALLS = {'printf', 'scanf', 'puts', 'putchar', 'getchar', 'strlen', 'strcpy', 'strcmp', 'fgets', 'strcspn'}

def bad_include(code):
    for line in code.splitlines():
        if re.match(r'\s*(#|%:)\s*include', line):
            m = re.match(r'\s*#\s*include\s*<([\w.]+)>\s*$', line)
            if not m or m.group(1) not in HEADERS:
                return 'This include is not allowed: ' + line.strip()

class Checker(c_ast.NodeVisitor):
    def __init__(self, own):
        self.allowed, self.problem = CALLS | own, None

    def visit_FuncCall(self, node):
        name = node.name.name if isinstance(node.name, c_ast.ID) else '(indirect call)'
        if name not in self.allowed:
            self.problem = ('safety', f'Line {node.coord.line}: {name}() is not allowed')
        self.generic_visit(node)

    def visit_PtrDecl(self, node):
        self.problem = self.problem or ('unsupported', f'Line {node.coord.line}: pointers are not supported yet')

    def visit_Struct(self, node):
        line = node.coord.line if node.coord else '?'
        self.problem = self.problem or ('unsupported', f'Line {line}: structures are not supported yet')

    def visit_Union(self, node):
        self.visit_Struct(node)

def check(ast, functions):
    checker = Checker(set(functions))
    checker.visit(ast)
    return checker.problem

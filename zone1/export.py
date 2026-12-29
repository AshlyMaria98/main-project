"""Writes the trace in the agreed Zone 1 -> Zone 2 format (raw_trace.schema.json)."""
import json, os, re
from pycparser import c_ast, c_generator
from c_parser import parse

STATUS = {'normal': 'completed', 'runtime_error': 'runtime_error', 'timeout': 'timeout',
          'stuck_line': 'timeout', 'step_limit': 'step_limit_reached', 'compile_error': 'compile_error',
          'safety': 'unsupported', 'unsupported': 'unsupported', 'parse_error': 'unsupported',
          'tracer_error': 'runtime_error',
          'needs_input': 'runtime_error', 'bad_input': 'runtime_error'}

def type_name(node):
    if isinstance(node, c_ast.ArrayDecl):
        dims = ''
        while isinstance(node, c_ast.ArrayDecl):
            dims += '[%s]' % (c_generator.CGenerator().visit(node.dim) if node.dim else '')
            node = node.type
        return type_name(node) + dims
    if isinstance(node, c_ast.PtrDecl):
        return type_name(node.type) + ' *'
    return ' '.join(node.type.names) if hasattr(node.type, 'names') else 'unknown'

def symbol_table(source):
    variables, functions = [], []

    def add(decl, function, is_parameter):
        variables.append({'name': decl.name, 'data_type': type_name(decl.type),
                          'scope': 'local' if function else 'global', 'function': function,
                          'declared_line': decl.coord.line, 'is_parameter': is_parameter})

    class Locals(c_ast.NodeVisitor):
        def __init__(self, function):
            self.function = function
        def visit_Decl(self, node):
            add(node, self.function, False)

    for ext in parse(source)[0].ext:
        if isinstance(ext, c_ast.FuncDef):
            name, ftype = ext.decl.name, ext.decl.type
            functions.append({'name': name, 'return_type': type_name(ftype.type), 'line': ext.decl.coord.line})
            for p in (ftype.args.params if ftype.args else []):
                if isinstance(p, c_ast.Decl) and p.name:
                    add(p, name, True)
            Locals(name).visit(ext.body)
        elif isinstance(ext, c_ast.Decl) and not isinstance(ext.type, c_ast.FuncDecl):
            add(ext, None, False)
    return {'variables': variables, 'functions': functions}

def save(result, source, folder, name=None):
    """Writes raw_trace_<name>.json (plus AST and symbol table) and returns its path."""
    # default name: 15_bubble_sort.c -> bubble_sort
    name = re.sub(r'\W+', '_', name or re.sub(r'^\d+_', '', os.path.splitext(os.path.basename(source))[0])).lower().strip('_')
    # names that differ from the Zone 2 plan
    name = {'factorial': 'factorial_using_loop'}.get(name, name)
    os.makedirs(folder, exist_ok=True)
    end = result['termination']
    status = STATUS[end['status']]
    steps = []
    for s in result['steps']:
        step = {'step': s['step'], 'line': s['line'], 'function': s['function'],
                'call_stack': s['call_stack'], 'variables': s['raw'], 'stdout': s['stdout_so_far']}
        for key in ('returned', 'shadowed_globals'):
            if key in s:
                step[key] = s[key]
        steps.append(step)
    data = {'schema_version': '1.0',
            'program': {'name': name, 'language': 'C', 'source_file': name + '.c',
                        'source_lines': result['program']['source_lines']},
            'stdin': result['program']['stdin'], 'ast_ref': None, 'symbol_table_ref': None,
            'compile': {'compiler': 'gcc', 'flags': '-g -O0 -fno-stack-protector',
                        'success': status != 'compile_error',
                        'messages': end['message'] if status == 'compile_error' else ''},
            'steps': steps,
            'stdout_final': result.get('stdout_final', ''),
            'exit_code': end['exit_code'], 'status': status,
            'error_message': None if status == 'completed' else end['message']}
    if status not in ('compile_error', 'unsupported'):
        table = symbol_table(source)
        data['symbol_table'] = table
        data['symbol_table_ref'] = name + '_symbols.json'
        with open(os.path.join(folder, data['symbol_table_ref']), 'w') as f:
            json.dump(table, f, indent=2)
        from trace import to_dict
        data['ast_ref'] = name + '_ast.json'
        with open(os.path.join(folder, data['ast_ref']), 'w') as f:
            json.dump(to_dict(parse(source)[0]), f, indent=2)
    path = os.path.join(folder, f'raw_trace_{name}.json')
    with open(path, 'w') as f:
        json.dump(data, f, indent=2)
    return path

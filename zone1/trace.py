"""Zone 1 entry point.   Usage: python3 trace.py program.c [input.txt]"""
import json, os, subprocess, sys, tempfile
from c_parser import parse
import safety

HERE = os.path.dirname(os.path.abspath(__file__))

def trace(source, stdin_file=None, max_steps=2000, timeout=30, interactive=False):
    source = os.path.abspath(source)
    base = os.path.splitext(os.path.basename(source))[0]
    stdin_text = open(stdin_file).read() if stdin_file else ''
    out = {'program': {'name': os.path.basename(source),
                       'source_lines': open(source).read().splitlines(),
                       'stdin': stdin_text,
                       'ast_ref': base + '_ast.json',
                       'symbols_ref': base + '_symbols.json'},
           'steps': [], 'termination': None}

    def stop(status, message):
        out['termination'] = {'status': status, 'exit_code': None, 'signal': None, 'message': message}
        return out

    with tempfile.TemporaryDirectory() as tmp:
        problem = safety.bad_include(open(source).read())
        if problem:
            return stop('safety', problem)

        # 1.2 Debug Compiler
        exe = os.path.join(tmp, 'prog')
        c = subprocess.run(['gcc', '-g', '-O0', '-fno-stack-protector',
                            '-include', os.path.join(HERE, 'wait_input.h'), source, '-o', exe], capture_output=True, text=True)
        if c.returncode != 0:
            return stop('compile_error', c.stderr)

        # 1.1 C Parser
        try:
            ast, functions = parse(source)
        except Exception as e:
            return stop('parse_error', str(e))
        problem = safety.check(ast, functions)
        if problem:              # refuse BEFORE running the program
            return stop(*problem)
        with open(base + '_ast.json', 'w') as f:
            json.dump(to_dict(ast), f, indent=2)
        with open(base + '_symbols.json', 'w') as f:
            json.dump(functions, f, indent=2)

        # 1.3 GDB Controller
        cfg = {'functions': functions, 'max_steps': max_steps, 'interactive': interactive,
               'stdin_file': os.path.join(tmp, 'in.txt'),
               'stdout_file': os.path.join(tmp, 'out.txt'),
               'result_file': os.path.join(tmp, 'result.json')}
        open(cfg['stdin_file'], 'w').write(stdin_text)
        open(cfg['stdout_file'], 'w').close()
        cfg_path = os.path.join(tmp, 'cfg.json')
        json.dump(cfg, open(cfg_path, 'w'))
        try:
            g = subprocess.run(['gdb', '-q', '-nx', '-batch', '-x', os.path.join(HERE, 'gdb_tracer.py'), exe],
                               env={**os.environ, 'TRACER_CONFIG': cfg_path},
                               capture_output=True, text=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            return stop('timeout', 'Program took too long (waiting for input or looping)')
        if not os.path.exists(cfg['result_file']):
            return stop('tracer_error', g.stderr)
        out.update(json.load(open(cfg['result_file'])))
        end = out['termination']
        if end['exit_code'] == 213:
            end.update(status='needs_input', message='Waiting for input')
        elif end['exit_code'] == 214:
            end.update(status='bad_input', message='That input is not the kind the program expects')
    return out

def to_dict(node):
    d = {'node': type(node).__name__}
    for a in node.attr_names:
        d[a] = getattr(node, a)
    if node.coord:
        d['line'] = node.coord.line
    d['children'] = [to_dict(c) for _, c in node.children()]
    return d

if __name__ == '__main__':
    result = trace(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
    with open('raw_trace.json', 'w') as f:
        json.dump(result, f, indent=2)
    print(len(result['steps']), 'steps,', result['termination']['status'], '-> raw_trace.json')

"""1.3 GDB Controller: this file runs INSIDE gdb, not with plain python."""
import gdb, json, os, subprocess

cfg = json.load(open(os.environ['TRACER_CONFIG']))
functions = cfg['functions']
steps = []
end = {'status': None, 'exit_code': None, 'signal': None, 'message': ''}

def on_exit(event):
    end['exit_code'] = getattr(event, 'exit_code', None)
    end['status'] = end['status'] or 'normal'

def on_stop(event):
    if isinstance(event, gdb.SignalEvent) and event.stop_signal == 'SIGINT':
        end.update(status='stuck_line', message='One line kept running (infinite loop?)')
    elif isinstance(event, gdb.SignalEvent):
        end.update(status='runtime_error', signal=event.stop_signal,
                   message='Program stopped by ' + event.stop_signal)

gdb.events.exited.connect(on_exit)
gdb.events.stop.connect(on_stop)

def run(cmd):
    return gdb.execute(cmd, to_string=True)

def alive():
    return gdb.selected_inferior().pid != 0

def inside_library_call():
    """True if we stepped into scanf/printf etc. (main is still below us)."""
    if gdb.selected_frame().name() in functions:
        return False
    f = gdb.selected_frame().older()
    while f is not None:
        if f.name() == 'main':
            return True
        f = f.older()
    return False

def waiting_for_input():
    """True once the program has tried to read more input than it was given."""
    try:
        return int(gdb.parse_and_eval('(int)feof(*(void **)&stdin)')) != 0
    except gdb.error:
        return False

def depth():
    n, f = 0, gdb.selected_frame()
    while f is not None:
        n += 1
        if f.name() == 'main':
            break
        f = f.older()
    return n

def fmt(value):
    if value.type.strip_typedefs().code == gdb.TYPE_CODE_ARRAY:
        lo, hi = value.type.strip_typedefs().range()
        return [fmt(value[i]) for i in range(lo, hi + 1)]
    return str(value)

def read_variables(line, done):
    """State Capture (1.3b). 'done' = lines already finished in this frame."""
    frame = gdb.selected_frame()
    block, result = frame.block(), {}
    assigned_on = functions[frame.name()]['assigned_on']
    while block is not None:
        for sym in block:
            if not (sym.is_variable or sym.is_argument) or sym.line > line or sym.name in result:
                continue
            ready = sym.is_argument or any(l in done for l in assigned_on.get(sym.name, []))
            try:
                value = fmt(sym.value(frame)) if ready else '?'
            except gdb.error:
                value = '<unreadable>'
            result[sym.name] = {'type': str(sym.type), 'value': value, 'initialized': ready}
        if block.function is not None:
            break
        block = block.superblock
    # global variables of the user's file (local names take priority)
    for sym in frame.find_sal().symtab.global_block():
        if sym.is_variable and sym.name not in result:
            result[sym.name] = {'type': str(sym.type), 'value': fmt(sym.value()), 'initialized': True}
    return result

def raw_value(value):
    """A value as Zone 2 expects it: strings, chars as numbers, arrays flattened."""
    t = value.type.strip_typedefs()
    if t.code == gdb.TYPE_CODE_ARRAY:
        lo, hi = t.range()
        items = []
        for i in range(lo, hi + 1):
            item = raw_value(value[i])
            items += item if isinstance(item, list) else [item]
        return items
    if t.code == gdb.TYPE_CODE_INT and t.sizeof == 1:
        return str(int(value))
    return str(value)

def raw_variables(line):
    """Every visible variable, globals first, exactly as the debugger shows it."""
    frame = gdb.selected_frame()
    info = functions[frame.name()]
    later = {v['name'] for v in info['variables'] if v.get('vla') and line <= v['line']}
    globals_, local = {}, {}
    for sym in frame.find_sal().symtab.global_block():
        if sym.is_variable:
            globals_[sym.name] = raw_value(sym.value())
    block = frame.block()
    while block is not None:
        for sym in block:
            if (sym.is_variable or sym.is_argument) and sym.name not in local and sym.name not in later:
                try:
                    local[sym.name] = raw_value(sym.value(frame))
                except gdb.error:
                    local[sym.name] = '<unreadable>'
        if block.function is not None:
            break
        block = block.superblock
    hidden = {k: v for k, v in globals_.items() if k in local}
    return {**globals_, **local}, hidden

def call_stack():
    names, f = [], gdb.selected_frame()
    while f is not None:
        names.append(f.name())
        if f.name() == 'main':
            break
        f = f.older()
    return names[::-1]

returned = []   # filled when a function returns, used by the next step

class ReturnWatch(gdb.FinishBreakpoint):
    def stop(self):
        value = self.return_value
        returned.append({'function': self.name, 'value': None if value is None else str(raw_value(value))})
        return False             # do not pause here

def output_so_far():
    try:
        run('call (int)fflush(0)')  # force printf output into the file
    except gdb.error:
        pass
    return open(cfg['stdout_file'], errors='replace').read()

def output_final():
    if alive():
        return output_so_far()
    return open(cfg['stdout_file'], errors='replace').read()

def record(line, variables, d):
    raw, hidden = raw_variables(line)
    extra = {'raw': raw, 'call_stack': call_stack()}
    if hidden:
        extra['shadowed_globals'] = hidden
    if returned:
        extra['returned'] = returned[-1]
        returned.clear()
    steps.append({**extra, 'step': len(steps) + 1, 'line': line,
                  'function': gdb.selected_frame().name(), 'frame_depth': d,
                  'variables': variables, 'stdout_so_far': output_so_far(),
                  'stdin_consumed': ''})

run('set pagination off')
run('set confirm off')
run('break main')
run('run < "%s" > "%s"' % (cfg['stdin_file'], cfg['stdout_file']))

frames = {}   # depth -> {'last': last line seen, 'done': finished lines}
old_depth = 0
try:
    while alive() and end['status'] is None:
        if cfg['interactive'] and waiting_for_input():
            # the last recorded step is the line that is reading input
            end.update(status='waiting_input', message='Waiting for input')
            break
        frame = gdb.selected_frame()
        if inside_library_call():
            run('finish')        # go back to the user's code
            if inside_library_call():
                continue
            here = gdb.selected_frame()
            if here.pc() != here.find_sal().pc:
                run('step')      # middle of a line: finish the rest of it
            continue
        sal = frame.find_sal()
        if sal.symtab is None or frame.name() not in functions:
            run('continue')      # we left the user's code (main has returned)
            break
        d, line = depth(), sal.line
        if d < old_depth and frame.pc() != sal.pc:
            # just returned into the middle of a line: finish that line first
            old_depth = d
            run('step')
            continue
        if d > old_depth:        # just entered a function
            frames[d] = {'last': None, 'done': set()}
            if d == 1:           # Zone 2 expects the opening line of main first
                record(functions['main']['line'], {}, d)
            else:
                watch = ReturnWatch(frame, internal=True)
                watch.name = frame.name()
        state = frames[d]
        if state['last'] not in (None, line):
            state['done'].add(state['last'])
        state['last'] = line
        record(line, read_variables(line, state['done']), d)
        old_depth = d
        if len(steps) >= cfg['max_steps']:
            end.update(status='step_limit', message='Too many steps (infinite loop?)')
            break
        # Watchdog: interrupt a one-line loop that never reaches a new line
        dog = subprocess.Popen('sleep 3; kill -INT %d' % gdb.selected_inferior().pid, shell=True,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            run('step')          # Program Execution (1.3a)
        finally:
            dog.kill()
except gdb.error as e:
    end.update(status='tracer_error', message=str(e))

json.dump({'steps': steps, 'termination': end, 'stdout_final': output_final()}, open(cfg['result_file'], 'w'))
if alive():
    run('kill')

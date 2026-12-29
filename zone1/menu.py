"""Choose a sample program OR paste your own code, then give your own input."""
import glob, json, os, re
from trace import trace
from export import save

programs = sorted(glob.glob('samples/*.c'))
print('0 Type or paste my own code')
for i, p in enumerate(programs, 1):
    print(i, os.path.basename(p))

choice = int(input('Choose a number: '))
if choice == 0:
    print('Paste the code, then type END on a new line:')
    lines = []
    while (line := input()) != 'END':
        lines.append(line)
    source = 'user_code.c'
    open(source, 'w').write('\n'.join(lines) + '\n')
else:
    source = programs[choice - 1]

code = open(source).read()
input_file = None
if 'scanf' in code or 'getchar' in code or 'fgets' in code:
    # ask the same "Enter ..." questions that the C program prints
    questions = re.findall(r'printf\("(Enter[^"%\\]*)(?:\\n)?"\)', code)
    answers = [input(q) for q in questions or ['Enter all input values: ']]
    input_file = 'user_input.txt'
    open(input_file, 'w').write('\n'.join(answers) + '\n')

result = trace(source, input_file)
with open('raw_trace.json', 'w') as f:
    json.dump(result, f, indent=2)
print(json.dumps(result, indent=2))
if result['steps']:
    print('\nPROGRAM OUTPUT:', result['steps'][-1]['stdout_so_far'])
if result['termination']['status'] in ('needs_input', 'bad_input'):
    print(result['termination']['message'], '- run again with all the values')
else:
    print('FOR ZONE 2:', save(result, source, '.'))
print('STATUS:', result['termination']['status'])

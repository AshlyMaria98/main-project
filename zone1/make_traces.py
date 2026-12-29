"""Makes the Zone 2 trace files from the website's programs.   Run: python3 make_traces.py"""
import json, os, re, shutil, tempfile
from trace import trace
from export import save

HERE = os.path.dirname(os.path.abspath(__file__))
LIBRARY = os.path.join(HERE, '..', 'frontend', 'src', 'pages', 'ProgramsLibrary.jsx')
OUT = os.path.join(HERE, 'zone2_files')

# program name on the website: (test input, text the output must end with)
PROGRAMS = {
    'Hello World': ('', 'Hello World'),
    'Addition of Two Numbers': ('4 5', '9'),
    'Even or Odd': ('7', 'Odd'),
    'Largest of Three Numbers': ('12 45 30', '45'),
    'Factorial': ('5', '120'),
    'Fibonacci Series': ('5', '0 1 1 2 3 '),
    'Multiplication Table': ('3', '30\n'),
    'Prime Number': ('7', 'Prime'),
    'Reverse a Number': ('123', '321'),
    'Palindrome Number': ('121', 'Palindrome'),
    'Array Sum and Average': ('3 10 20 30', '20.00'),
    'Largest Element in Array': ('4 3 9 2 7', '9'),
    'Linear Search': ('4 8 3 6 1 6', '3'),
    'Binary Search': ('5 1 3 5 7 9 7', '4'),
    'Bubble Sort': ('4 4 2 3 1', '1 2 3 4 '),
    'Selection Sort': ('4 4 2 3 1', '1 2 3 4 '),
    'String Reversal': ('hello', 'olleh'),
    'Print 1 to N (Do-While)': ('5', '5 '),
    'Addition Using a Function': ('4 5', '9'),
    'Maximum of Two Using a Function': ('4 9', '9'),
    'Sum of Squares Using Nested Function Calls': ('3 4', '25'),
    'Global and Local Variables': ('3', '6'),
    'String Length': ('hello', '5'),
    'String Copy and Compare': ('apple apple', 'Same'),
    'Stack': ('3 10 20 30', '30 20 10 '),
    'Queue': ('3 10 20 30', '10 20 30 '),
}   # the matrix and recursion programs are not in the Zone 2 plan

with open(LIBRARY, encoding='utf-8') as f:
    codes = dict(re.findall(r'name: "(.*?)".*?code: `(.*?)`', f.read(), re.S))

shutil.rmtree(OUT, ignore_errors=True)
passed = 0
with tempfile.TemporaryDirectory() as tmp:
    source, typed_file = os.path.join(tmp, 'program.c'), os.path.join(tmp, 'input.txt')
    for name, (typed, expected) in PROGRAMS.items():
        if name not in codes:
            print('MISSING from the library:', name)
            continue
        with open(source, 'w') as f:
            f.write(codes[name].replace('\\\\', '\\'))
        with open(typed_file, 'w') as f:
            f.write(typed + '\n')
        path = save(trace(source, typed_file), source, OUT, name)
        with open(path) as f:
            data = json.load(f)
        ok = data['status'] == 'completed' and data['stdout_final'].endswith(expected)
        passed += ok
        print('OK  ' if ok else 'FAIL', os.path.basename(path))

shutil.make_archive(os.path.join(HERE, 'zone2_traces'), 'zip', OUT)
print(f'{passed} of {len(PROGRAMS)} OK -> zone2_traces.zip')

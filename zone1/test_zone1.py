"""Run:  python3 test_zone1.py"""
import os, tempfile, unittest
from trace import trace

def run(code, stdin=None, **kw):
    old = os.getcwd()
    with tempfile.TemporaryDirectory() as tmp:
        os.chdir(tmp)
        try:
            open('t.c', 'w').write(code)
            if stdin is not None:
                open('in.txt', 'w').write(stdin)
            return trace('t.c', 'in.txt' if stdin is not None else None, **kw)
        finally:
            os.chdir(old)

class Zone1Test(unittest.TestCase):
    def test_function_call(self):
        t = run('int add(int a,int b){\n return a+b;\n}\nint main(){\n int r = add(4,9);\n return 0;\n}\n')
        self.assertIn(2, [s['frame_depth'] for s in t['steps']])
        self.assertEqual(t['steps'][-1]['variables']['r']['value'], '13')

    def test_scanf_and_printf(self):
        t = run('#include <stdio.h>\nint main(){\n int x;\n scanf("%d",&x);\n printf("%d",x*2);\n return 0;\n}\n', '21\n')
        self.assertEqual(t['steps'][-1]['stdout_so_far'], '42')
        self.assertEqual([s['line'] for s in t['steps']], [2, 4, 5, 6, 7])

    def test_compile_error(self):
        self.assertEqual(run('int main(){ x = 1; }')['termination']['status'], 'compile_error')

    def test_crash(self):
        t = run('int main(){\n int z = 0;\n z = 10 / z;\n return 0;\n}\n')
        self.assertEqual(t['termination']['signal'], 'SIGFPE')

    def test_infinite_loop(self):
        t = run('int main(){\n int i = 0;\n while(1){\n  i++;\n  i--;\n }\n}\n', max_steps=20)
        self.assertEqual(t['termination']['status'], 'step_limit')

if __name__ == '__main__':
    unittest.main(warnings='ignore')

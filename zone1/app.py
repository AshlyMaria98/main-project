"""Backend between the website and Zone 1.   Run: python3 app.py"""
import os, shutil, tempfile, threading
from flask import Flask, jsonify, request
from trace import trace
from export import save

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 50_000      # refuse very large requests
FRONTEND = 'http://localhost:5173'             # the Vite address
lock = threading.Lock()                        # trace one program at a time
# the latest trace is saved here, as the input for Zone 2
OUTPUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'output')

@app.after_request
def allow_frontend(response):
    """Without these headers the browser blocks the frontend (CORS)."""
    response.headers['Access-Control-Allow-Origin'] = FRONTEND
    response.headers['Access-Control-Allow-Headers'] = 'Content-Type'
    return response

@app.post('/api/trace')
def trace_route():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error='Send JSON with "code" and "input"'), 400
    code, typed = data.get('code'), data.get('input', '')
    if not isinstance(code, str) or not code.strip() or not isinstance(typed, str):
        return jsonify(error='"code" must be a C program and "input" must be text'), 400

    with lock, tempfile.TemporaryDirectory() as tmp:
        old = os.getcwd()
        os.chdir(tmp)
        try:
            with open('user_code.c', 'w') as f:
                f.write(code)
            with open('input.txt', 'w') as f:
                f.write(typed if typed.endswith('\n') or not typed else typed + '\n')
            result = trace('user_code.c', 'input.txt')
            shutil.rmtree(OUTPUT, ignore_errors=True)   # remove the last run's files
            # a half-finished run is not sent to Zone 2
            if result['termination']['status'] not in ('needs_input', 'bad_input'):
                save(result, 'user_code.c', OUTPUT, data.get('name'))
            return jsonify(result)
        finally:
            os.chdir(old)

if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000)       # this laptop only

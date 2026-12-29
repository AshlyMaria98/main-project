"""Checks your Zone 2 file against the schema.   Run: python3 check_trace.py"""
import glob, json
from jsonschema import Draft7Validator

validator = Draft7Validator(json.load(open('raw_trace.schema.json')))
files = glob.glob('output/raw_trace_*.json')
if not files:
    print('No trace yet. Click Run & Visualize on the website first.')
for path in files:
    errors = list(validator.iter_errors(json.load(open(path))))
    print(path, '->', 'VALID' if not errors else 'NOT VALID')
    for e in errors[:10]:
        print('  ', '/'.join(str(p) for p in e.absolute_path), e.message[:150])

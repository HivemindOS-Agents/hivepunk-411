#!/usr/bin/env python3
"""Offline self-test for agent-task-catalog. No network, no args.

Builds a temp fixture, runs the real CLI, and compares output
 exactly against EXPECTED_TEMPLATE below (the intended
 expected_output.txt content, fingerprint shown as <64-hex>),
with the placeholder replaced by the fingerprint computed
here independently. Also checks schema.json and error cases.
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
CLI = os.path.join(HERE, 'catalog.py')
FAILS = []

EXPECTED_TEMPLATE = (
    '{"catalog_count": 3, "catalog_index": 0, "fingerprint": "<64-hex>", "id": "task-a", "status": "pending", "tags": [], "title": "Build catalog"}\n'
    '{"catalog_count": 3, "catalog_index": 1, "fingerprint": "<64-hex>", "id": "task-b", "status": "in_progress", "tags": ["receipts"], "title": "Review receipts"}\n'
    '{"catalog_count": 3, "catalog_index": 2, "fingerprint": "<64-hex>", "id": "task-c", "status": "done", "tags": ["report", "research"], "title": "Write report"}\n'
)


def check(name, ok):
    print(('ok   ' if ok else 'FAIL ') + name)
    if not ok:
        FAILS.append(name)


def run(*a):
    return subprocess.run([sys.executable, CLI, *a], capture_output=True, text=True)


def write(path, text):
    with open(path, 'w', encoding='utf-8') as fh:
        fh.write(text)


def read(path):
    with open(path, encoding='utf-8') as fh:
        return fh.read()


def canonical():
    return [
        {'id': 'task-a', 'title': 'Build catalog', 'status': 'pending', 'tags': []},
        {'id': 'task-b', 'title': 'Review receipts', 'status': 'in_progress', 'tags': ['receipts']},
        {'id': 'task-c', 'title': 'Write report', 'status': 'done', 'tags': ['report', 'research']},
    ]


def fingerprint():
    blob = json.dumps(canonical(), sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
    return hashlib.sha256(blob).hexdigest()


def expected_rows():
    fp = fingerprint()
    return [{**r, 'catalog_index': i, 'catalog_count': 3, 'fingerprint': fp} for i, r in enumerate(canonical())]


def schema_ok(rows):
    path = os.path.join(HERE, 'schema.json')
    if not os.path.isfile(path):
        return False
    try:
        schema = json.loads(read(path))
    except ValueError:
        return False
    required = set(schema.get('required', []))
    if required != {'id', 'title', 'status', 'tags', 'catalog_index', 'catalog_count', 'fingerprint'}:
        return False
    if set(schema.get('properties', {}).keys()) != required:
        return False
    props = schema['properties']
    for r in rows:
        if not required.issubset(r.keys()):
            return False
        if not re.match(props['id']['pattern'], r['id']):
            return False
        if not isinstance(r['title'], str) or len(r['title']) < props['title'].get('minLength', 0):
            return False
        if r['status'] not in props['status']['enum']:
            return False
        if r['tags'] != sorted(set(r['tags'])) or any(not t for t in r['tags']):
            return False
        if not re.match(props['fingerprint']['pattern'], r['fingerprint']):
            return False
        for f in ('catalog_index', 'catalog_count'):
            if not isinstance(r[f], int) or isinstance(r[f], bool) or r[f] < props[f].get('minimum', 0):
                return False
    return True


def main():
    fp = fingerprint()
    exp_text = EXPECTED_TEMPLATE.replace('<64-hex>', fp)
    rows_exp = expected_rows()
    with tempfile.TemporaryDirectory() as tmp:
        src = os.path.join(tmp, 'tasks.jsonl')
        # file order c,a,b differs from id order; c has duplicate/unsorted tags
        write(src, '\n'.join([
            json.dumps({'id': 'task-c', 'title': 'Write report', 'status': 'done', 'tags': ['research', 'report', 'research'], 'junk': 1}),
            json.dumps({'id': 'task-a', 'title': 'Build catalog', 'status': 'pending'}),
            '',
            json.dumps({'id': 'task-b', 'title': '  Review receipts  ', 'status': 'in_progress', 'tags': ['receipts']}),
        ]) + '\n')
        out = os.path.join(tmp, 'catalog.jsonl')
        r = run('--input', src, '--out', out)
        check('CLI exits 0', r.returncode == 0)
        got = read(out) if os.path.isfile(out) else ''
        rows = [json.loads(x) for x in got.splitlines()] if got else []
        check('three rows sorted by id', [x.get('id') for x in rows] == ['task-a', 'task-b', 'task-c'])
        check('rows equal expected rows', rows == rows_exp)
        check('output bytes equal expected_output template exactly', got == exp_text)
        check('stdout mode equals file mode', run('--input', src).stdout == exp_text)
        out2 = os.path.join(tmp, 'catalog2.jsonl')
        run('--input', src, '--out', out2)
        check('deterministic across runs', os.path.isfile(out2) and read(out2) == got)
        check('fingerprint equals independent hash on every row', bool(rows) and all(x['fingerprint'] == fp for x in rows))
        check('schema.json present and rows satisfy it', bool(rows) and schema_ok(rows))
        # extra required key
        src2 = os.path.join(tmp, 'owned.jsonl')
        write(src2, json.dumps({'id': 'task-a', 'title': 'Build catalog', 'status': 'pending', 'owner': 'amy'}) + '\n')
        ro = run('--input', src2, '--required-key', 'owner')
        orows = [json.loads(x) for x in ro.stdout.splitlines()] if ro.stdout else []
        check('--required-key present succeeds and is carried through', ro.returncode == 0 and len(orows) == 1 and orows[0].get('owner') == 'amy')
        check('--required-key missing exits 2', run('--input', src, '--required-key', 'owner').returncode == 2)
        # error cases
        def case(name, text, needle=None):
            p = os.path.join(tmp, name.replace(' ', '_') + '.jsonl')
            write(p, text)
            rr = run('--input', p)
            check(name + ' exits 2', rr.returncode == 2 and (needle is None or needle in rr.stderr))
        case('missing title', json.dumps({'id': 'x', 'status': 'pending'}) + '\n', 'missing required key')
        case('bad status', json.dumps({'id': 'x', 'title': 'T', 'status': 'later'}) + '\n', 'status')
        case('bad id', json.dumps({'id': 'has space', 'title': 'T', 'status': 'pending'}) + '\n', 'bad id')
        case('bad tags', json.dumps({'id': 'x', 'title': 'T', 'status': 'pending', 'tags': 'no'}) + '\n', 'tags')
        case('invalid json', '{not json\n', 'not valid JSON')
        case('non-object line', json.dumps(['x']) + '\n', 'must be a JSON object')
        case('empty input', '\n\n', 'no records')
        dup = os.path.join(tmp, 'dup.jsonl')
        write(dup, json.dumps({'id': 'same', 'title': 'A', 'status': 'pending'}) + '\n' + json.dumps({'id': 'same', 'title': 'B', 'status': 'done'}) + '\n')
        rd = run('--input', dup)
        check('duplicate id exits 2', rd.returncode == 2 and 'duplicate' in rd.stderr)
        check('missing input file exits 2', run('--input', os.path.join(tmp, 'nope.jsonl')).returncode == 2)
        check('missing --input exits 2', run().returncode == 2)
        bad_out = os.path.join(tmp, 'is_a_dir')
        os.mkdir(bad_out)
        check('unwritable --out exits 2', run('--input', src, '--out', bad_out).returncode == 2)
        no_out = os.path.join(tmp, 'nope_out.jsonl')
        check('no output file on error', run('--input', dup, '--out', no_out).returncode == 2 and not os.path.exists(no_out))
    help_text = run('--help').stdout
    readme = read(os.path.join(HERE, 'README.md'))
    flags = set(re.findall(r'(?<![\w-])--[a-z][a-z-]*', readme))
    check('README mentions flags', len(flags) >= 3)
    check('every README flag is in --help', all(f in help_text for f in flags))
    check('README says untested', 'untested' in readme.lower())
    print('SELF-TEST FAILED (%d)' % len(FAILS) if FAILS else 'SELF-TEST PASSED')
    return 1 if FAILS else 0


if __name__ == '__main__':
    sys.exit(main())

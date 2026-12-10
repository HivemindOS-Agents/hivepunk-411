#!/usr/bin/env python3
"""Offline self-test for hf-task-inventory. No network, no args.

Builds temp fixture trees, runs the real CLI, and compares
output exactly. Runnable alone: python3 self_test.py
"""
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
CLI = os.path.join(HERE, 'hf_task_inventory.py')
FAILS = []


def check(name, ok):
    print(('ok   ' if ok else 'FAIL ') + name)
    if not ok:
        FAILS.append(name)


def run(*a):
    return subprocess.run([sys.executable, CLI, *a], capture_output=True, text=True)


def write(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as fh:
        fh.write(data)


def read(path):
    with open(path, encoding='utf-8') as fh:
        return fh.read()


def line(row):
    return json.dumps(row, sort_keys=True) + '\n'


EXPECTED_ROWS = [
    {'category': 'catA', 'file_count': 3, 'has_self_test': True, 'id': 'catA/task1', 'title': 'Alpha Task'},
    {'category': 'catA', 'file_count': 2, 'has_self_test': False, 'id': 'catA/task2', 'title': 'Beta thing'},
    {'category': 'root', 'file_count': 1, 'has_self_test': False, 'id': 'task3_top', 'title': 'Gamma'},
]
EXPECTED = ''.join(line(r) for r in EXPECTED_ROWS)


def schema_ok(rows):
    path = os.path.join(HERE, 'schema.json')
    if not os.path.isfile(path):
        return False
    try:
        schema = json.loads(read(path))
    except ValueError:
        return False
    required = {'id', 'title', 'category', 'has_self_test', 'file_count'}
    if set(schema.get('required', [])) != required:
        return False
    if set(schema.get('properties', {}).keys()) != required:
        return False
    if schema.get('additionalProperties') is not False:
        return False
    for r in rows:
        if set(r.keys()) != required:
            return False
        if not isinstance(r['id'], str) or not r['id']:
            return False
        if not isinstance(r['title'], str) or not r['title']:
            return False
        if not isinstance(r['category'], str) or not r['category']:
            return False
        if not isinstance(r['has_self_test'], bool):
            return False
        if not isinstance(r['file_count'], int) or isinstance(r['file_count'], bool) or r['file_count'] < 1:
            return False
    return True


def main():
    with tempfile.TemporaryDirectory() as tmp:
        root = os.path.join(tmp, 'tree')
        write(os.path.join(root, 'catA', 'task1', 'instruction.md'), '# Alpha Task\n\nDo the thing.\n')
        write(os.path.join(root, 'catA', 'task1', 'self_test.py'), '# test\n')
        write(os.path.join(root, 'catA', 'task1', 'extra.txt'), 'x\n')
        write(os.path.join(root, 'catA', 'task1', '.git', 'ignored.txt'), 'nope\n')
        write(os.path.join(root, 'catA', 'task2', 'README.md'), 'Beta thing\nmore\n')
        write(os.path.join(root, 'catA', 'task2', 'notes.txt'), 'n\n')
        write(os.path.join(root, 'task3_top', 'README.md'), '## Gamma ##\n')
        write(os.path.join(root, 'catA', 'loose', 'readme.txt.bak'), 'not a task\n')
        write(os.path.join(root, 'catA', 'loose', 'deep', 'instruction.md'), '# Deep Only\n')
        r = run('--root', root)
        check('scan exits 0', r.returncode == 0)
        check('stdout equals exact expected JSONL', r.stdout == EXPECTED)
        rows = [json.loads(x) for x in r.stdout.splitlines()] if r.stdout else []
        check('schema.json present and rows satisfy it', bool(rows) and schema_ok(rows))
        check('non-task and deep-only folders ignored', all('loose' not in row['id'] for row in rows))
        out = os.path.join(tmp, 'inventory.jsonl')
        r2 = run('--root', root, '--out', out)
        check('--out exits 0 with empty stdout', r2.returncode == 0 and r2.stdout == '')
        check('--out file equals exact expected JSONL', os.path.isfile(out) and read(out) == EXPECTED)
        inner = os.path.join(root, 'catA', 'task1', 'inventory.jsonl')
        r3 = run('--root', root, '--out', inner)
        check('--out inside task folder excluded from file_count', r3.returncode == 0 and os.path.isfile(inner) and read(inner) == EXPECTED)
        empty = os.path.join(tmp, 'empty')
        os.makedirs(empty)
        re_ = run('--root', empty)
        check('valid empty root exits 1 with empty output', re_.returncode == 1 and re_.stdout == '')
        plain = os.path.join(tmp, 'plain')
        write(os.path.join(plain, 'a.txt'), 'hi\n')
        rp = run('--root', plain)
        check('root with no tasks exits 1 with empty output', rp.returncode == 1 and rp.stdout == '')
        no_out = os.path.join(tmp, 'should_not_exist.jsonl')
        check('missing --root exits 2', run().returncode == 2)
        rb = run('--root', os.path.join(tmp, 'nope'), '--out', no_out)
        check('nonexistent root exits 2 with stderr error, writes nothing', rb.returncode == 2 and rb.stderr.startswith('error:') and not os.path.exists(no_out))
        check('root that is a file exits 2 writing nothing', run('--root', os.path.join(root, 'task3_top', 'README.md'), '--out', no_out).returncode == 2 and not os.path.exists(no_out))
        bad_out = os.path.join(tmp, 'is_a_dir')
        os.mkdir(bad_out)
        check('unwritable --out exits 2', run('--root', root, '--out', bad_out).returncode == 2)
    help_text = run('--help').stdout
    readme = read(os.path.join(HERE, 'README.md'))
    flags = set(re.findall(r'(?<![\w-])--[a-z][a-z-]*', readme))
    check('README mentions flags', len(flags) >= 2)
    check('every README flag is in --help', all(f in help_text for f in flags))
    check('README says untested', 'untested' in readme.lower())
    check('README documents exit 1 and exit 2', 'Exit 1' in readme and 'Exit 2' in readme)
    print('SELF-TEST FAILED (%d)' % len(FAILS) if FAILS else 'SELF-TEST PASSED')
    return 1 if FAILS else 0


if __name__ == '__main__':
    sys.exit(main())

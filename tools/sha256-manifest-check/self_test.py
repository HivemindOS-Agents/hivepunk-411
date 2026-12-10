#!/usr/bin/env python3
"""Offline self-test for sha256-manifest-check. No network, no args.

Builds temp fixture trees, runs the real CLI, and compares
output exactly against expectations built from hashes computed
independently here. Also checks schema.json and error cases.
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
CLI = os.path.join(HERE, 'sha256_manifest_check.py')
FAILS = []


def check(name, ok):
    print(('ok   ' if ok else 'FAIL ') + name)
    if not ok:
        FAILS.append(name)


def run(*a):
    return subprocess.run([sys.executable, CLI, *a], capture_output=True, text=True)


def write(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    mode = 'wb' if isinstance(data, bytes) else 'w'
    with open(path, mode) as fh:
        fh.write(data)


def read(path):
    with open(path, encoding='utf-8') as fh:
        return fh.read()


def manifest_text(files):
    rows = []
    for rel in sorted(files):
        data = files[rel]
        if isinstance(data, str):
            data = data.encode()
        rows.append({'path': rel, 'sha256': hashlib.sha256(data).hexdigest(), 'size': len(data)})
    return ''.join(json.dumps(r, sort_keys=True) + '\n' for r in rows)


def problem_text(path, status, exp, act):
    def parts(x):
        if x is None:
            return None, None
        data = x.encode() if isinstance(x, str) else x
        return hashlib.sha256(data).hexdigest(), len(data)
    es, ez = parts(exp)
    as_, az = parts(act)
    row = {'path': path, 'status': status, 'expected_sha256': es, 'expected_size': ez,
           'actual_sha256': as_, 'actual_size': az}
    return json.dumps(row, sort_keys=True) + '\n'


def schema_ok(rows):
    path = os.path.join(HERE, 'schema.json')
    if not os.path.isfile(path):
        return False
    try:
        schema = json.loads(read(path))
    except ValueError:
        return False
    required = {'path', 'sha256', 'size'}
    if set(schema.get('required', [])) != required:
        return False
    if set(schema.get('properties', {}).keys()) != required:
        return False
    if schema.get('additionalProperties') is not False:
        return False
    for r in rows:
        if set(r.keys()) != required:
            return False
        if not isinstance(r['path'], str) or not r['path']:
            return False
        if not isinstance(r['size'], int) or isinstance(r['size'], bool) or r['size'] < 0:
            return False
        if not re.match(r'^[0-9a-f]{64}$', r['sha256']):
            return False
    return True


def main():
    files = {'a.txt': 'hello\n', 'sub/b.bin': b'\x00\x01\x02', 'sub/c.txt': '', 'z.md': '# Z\n'}
    expected = manifest_text(files)
    with tempfile.TemporaryDirectory() as tmp:
        root = os.path.join(tmp, 'tree')
        for rel, data in files.items():
            write(os.path.join(root, *rel.split('/')), data)
        write(os.path.join(root, '.git', 'ignored.txt'), 'nope')
        out = os.path.join(tmp, 'manifest.jsonl')
        r = run('--root', root, '--out', out)
        check('create exits 0', r.returncode == 0)
        got = read(out) if os.path.isfile(out) else ''
        check('create output bytes equal expected exactly', got == expected)
        rows = [json.loads(x) for x in got.splitlines()] if got else []
        check('schema.json present and rows satisfy it', bool(rows) and schema_ok(rows))
        check('stdout mode equals file mode', run('--root', root).stdout == expected)
        out2 = os.path.join(tmp, 'manifest2.jsonl')
        run('--root', root, '--out', out2)
        check('deterministic across runs', os.path.isfile(out2) and read(out2) == got)
        # exclude flag
        rx = run('--root', root, '--exclude', 'z.md')
        check('exclude skips named file', rx.returncode == 0 and 'z.md' not in rx.stdout and 'a.txt' in rx.stdout)
        # manifest inside root stays stable on rerun
        inner = os.path.join(root, 'manifest.jsonl')
        run('--root', root, '--out', inner)
        first_inner = read(inner)
        run('--root', root, '--out', inner)
        check('manifest inside root excluded and stable', first_inner == expected and read(inner) == expected)
        check('clean verify exits 0 with empty output', run('--root', root, '--verify', out).returncode == 0 and run('--root', root, '--verify', out).stdout == '')
        # empty tree
        empty = os.path.join(tmp, 'empty')
        os.makedirs(empty)
        re_ = run('--root', empty)
        check('empty tree exits 0 with empty output', re_.returncode == 0 and re_.stdout == '')
        # tamper -> mismatch exit 1 with exact row
        write(os.path.join(root, 'a.txt'), 'HELLO\n')
        rv = run('--root', root, '--verify', out)
        check('tamper exits 1 with exact mismatch row', rv.returncode == 1 and rv.stdout == problem_text('a.txt', 'mismatch', 'hello\n', 'HELLO\n'))
        write(os.path.join(root, 'a.txt'), 'hello\n')
        # missing file -> exit 1
        os.remove(os.path.join(root, 'z.md'))
        rv = run('--root', root, '--verify', out)
        check('missing exits 1 with exact missing row', rv.returncode == 1 and rv.stdout == problem_text('z.md', 'missing', '# Z\n', None))
        write(os.path.join(root, 'z.md'), '# Z\n')
        # extra file -> exit 1
        write(os.path.join(root, 'new.txt'), 'new')
        rv = run('--root', root, '--verify', out)
        check('extra exits 1 with exact extra row', rv.returncode == 1 and rv.stdout == problem_text('new.txt', 'extra', None, 'new'))
        os.remove(os.path.join(root, 'new.txt'))
        check('restored tree verifies clean again', run('--root', root, '--verify', out).returncode == 0)
        # error cases: exit 2 and no output file / no partial report
        no_out = os.path.join(tmp, 'should_not_exist.jsonl')
        check('missing --root exits 2', run().returncode == 2)
        check('missing --root with --out writes nothing', run('--out', no_out).returncode == 2 and not os.path.exists(no_out))
        rb = run('--root', os.path.join(tmp, 'nope'), '--out', no_out)
        check('nonexistent root exits 2 with stderr error', rb.returncode == 2 and rb.stderr.startswith('error:') and not os.path.exists(no_out))
        check('root that is a file exits 2', run('--root', os.path.join(root, 'a.txt'), '--out', no_out).returncode == 2 and not os.path.exists(no_out))
        check('out+verify conflict exits 2 writing nothing', run('--root', root, '--out', no_out, '--verify', out).returncode == 2 and not os.path.exists(no_out))
        bad_out = os.path.join(tmp, 'is_a_dir')
        os.mkdir(bad_out)
        check('unwritable --out exits 2', run('--root', root, '--out', bad_out).returncode == 2)
        check('missing manifest exits 2 with empty stdout', run('--root', root, '--verify', os.path.join(tmp, 'absent.jsonl')).returncode == 2 and run('--root', root, '--verify', os.path.join(tmp, 'absent.jsonl')).stdout == '')
        bad_manifests = {
            'bad json': 'not json\n',
            'bad sha': json.dumps({'path': 'a.txt', 'size': 6, 'sha256': 'XYZ'}) + '\n',
            'extra key': json.dumps({'path': 'a.txt', 'size': 6, 'sha256': '0' * 64, 'x': 1}) + '\n',
            'escaping path': json.dumps({'path': '../a.txt', 'size': 6, 'sha256': '0' * 64}) + '\n',
            'duplicate': manifest_text({'a.txt': 'hello\n'}) + manifest_text({'a.txt': 'hello\n'}),
        }
        for name, text in bad_manifests.items():
            bm = os.path.join(tmp, 'bad.jsonl')
            write(bm, text)
            rb2 = run('--root', root, '--verify', bm)
            check('malformed manifest (%s) exits 2, empty stdout' % name, rb2.returncode == 2 and rb2.stdout == '')
    help_text = run('--help').stdout
    readme = read(os.path.join(HERE, 'README.md'))
    flags = set(re.findall(r'(?<![\w-])--[a-z][a-z-]*', readme))
    check('README mentions flags', len(flags) >= 4)
    check('every README flag is in --help', all(f in help_text for f in flags))
    check('README says untested', 'untested' in readme.lower())
    check('README documents exit 1 and exit 2', 'Exit 1' in readme and 'Exit 2' in readme)
    print('SELF-TEST FAILED (%d)' % len(FAILS) if FAILS else 'SELF-TEST PASSED')
    return 1 if FAILS else 0


if __name__ == '__main__':
    sys.exit(main())

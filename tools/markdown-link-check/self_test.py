#!/usr/bin/env python3
"""Offline self-test for markdown-link-check. No network, no args.

Builds temp fixture trees, runs the real CLI, and compares
output exactly against expectations built here. Covers inline
links, reference-style links, undefined references, unused
definitions and --check-anchors, plus schema and error cases.
"""
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
CLI = os.path.join(HERE, 'check_links.py')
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


def row(source, line, target, resolved, status, reference=None):
    r = {'source': source, 'line': line, 'target': target,
         'resolved': resolved, 'status': status}
    if reference is not None:
        r['reference'] = reference
    return json.dumps(r, sort_keys=True) + '\n'


def schema_ok(rows):
    path = os.path.join(HERE, 'schema.json')
    if not os.path.isfile(path):
        return False
    try:
        schema = json.loads(read(path))
    except ValueError:
        return False
    required = ['source', 'line', 'target', 'resolved', 'status']
    if schema.get('required') != required:
        return False
    allowed = set(schema.get('properties', {}).keys())
    if allowed != set(required) | {'reference'}:
        return False
    if schema.get('additionalProperties') is not False:
        return False
    enum = set(schema['properties']['status']['enum'])
    if enum != {'ok', 'missing', 'undefined-reference',
                'unused-definition', 'missing-anchor'}:
        return False
    for r in rows:
        if not set(r.keys()) <= allowed:
            return False
        if not set(required) <= set(r.keys()):
            return False
        if not isinstance(r['source'], str) or not r['source']:
            return False
        if not isinstance(r['line'], int) or isinstance(r['line'], bool) or r['line'] < 1:
            return False
        if not isinstance(r['target'], str):
            return False
        if not isinstance(r['resolved'], str) or not r['resolved']:
            return False
        if r['status'] not in enum:
            return False
        if 'reference' in r and (not isinstance(r['reference'], str) or not r['reference']):
            return False
    return True


def main():
    with tempfile.TemporaryDirectory() as tmp:
        root = os.path.join(tmp, 'tree')
        # --- old inline-link fixture (must behave exactly as before) ---
        write(os.path.join(root, 'a.md'),
              '# A\n[ok](b.md)\n[nope](nope.md)\n[ext](https://example.com/x)\n[anchor](#local)\n![img](img.png)\n')
        write(os.path.join(root, 'b.md'), '# B\n')
        write(os.path.join(root, 'img.png'), 'x')
        expected = (
            row('a.md', 2, 'b.md', 'b.md', 'ok') +
            row('a.md', 3, 'nope.md', 'nope.md', 'missing') +
            row('a.md', 5, '#local', 'a.md', 'ok') +
            row('a.md', 6, 'img.png', 'img.png', 'ok')
        )
        r = run('--root', root)
        check('inline links exact output, exit 1', r.returncode == 1 and r.stdout == expected)
        rows = [json.loads(x) for x in expected.splitlines()]
        check('schema.json present and rows satisfy it', schema_ok(rows))
        check('determinism', run('--root', root).stdout == r.stdout)
        out = os.path.join(tmp, 'report.jsonl')
        r2 = run('--root', root, '--out', out)
        check('--out equals stdout and exits 1', r2.returncode == 1 and read(out) == expected)
        check('anchor check on this tree adds nothing', run('--root', root, '--check-anchors').stdout == expected)

        # --- clean tree: exit 0, empty output ---
        clean = os.path.join(tmp, 'clean')
        write(os.path.join(clean, 'a.md'), '[ok](b.md)\n[ext](mailto:x@y.z)\n')
        write(os.path.join(clean, 'b.md'), '# B\n')
        rc = run('--root', clean)
        check('clean tree exits 0 with empty output', rc.returncode == 0 and rc.stdout == '')

        # --- reference-style links ---
        refs = os.path.join(tmp, 'refs')
        write(os.path.join(refs, 'a.md'),
              '# A\n[one][id1]\n[Two][]\n[id3]\n[id1]: b.md\n[id3]: <sub/c.md> "Title"\n')
        write(os.path.join(refs, 'b.md'), '# B\n')
        write(os.path.join(refs, 'sub', 'c.md'), '# C\n')
        expected_refs = (
            row('a.md', 2, 'b.md', 'b.md', 'ok', 'id1') +
            row('a.md', 3, 'two', 'two', 'undefined-reference', 'two') +
            row('a.md', 4, 'sub/c.md', 'sub/c.md', 'ok', 'id3')
        )
        rr = run('--root', refs)
        check('reference links exact output, exit 1', rr.returncode == 1 and rr.stdout == expected_refs)
        rr2 = run('--root', refs, '--check-unused-definitions')
        expected_unused = expected_refs + row('a.md', 3, 'two', 'two', 'undefined-reference', 'two') if False else expected_refs
        check('no unused definition when all used', rr2.stdout == expected_unused)

        # --- unused definition ---
        unused = os.path.join(tmp, 'unused')
        write(os.path.join(unused, 'a.md'), '# A\n[used][u]\n[u]: b.md\n[dead]: c.md\n')
        write(os.path.join(unused, 'b.md'), '# B\n')
        write(os.path.join(unused, 'c.md'), '# C\n')
        ru = run('--root', unused)
        check('unused definition hidden without flag, exit 0', ru.returncode == 0 and ru.stdout == row('a.md', 2, 'b.md', 'b.md', 'ok', 'u'))
        ru2 = run('--root', unused, '--check-unused-definitions')
        check('unused definition reported with flag, exit 1',
              ru2.returncode == 1 and ru2.stdout == row('a.md', 2, 'b.md', 'b.md', 'ok', 'u') + row('a.md', 4, '#dead', 'a.md', 'unused-definition', 'dead'))

        # --- anchors ---
        anch = os.path.join(tmp, 'anch')
        write(os.path.join(anch, 't.md'),
              '# Hello World\n## Dup\n## Dup\n<a name="manual"></a>\n')
        write(os.path.join(anch, 'a.md'),
              '[good](t.md#hello-world)\n[dup2](t.md#dup-1)\n[manual](t.md#manual)\n[top](t.md#top)\n[bad](t.md#nope)\n[missing file](gone.md#x)\n')
        base = (
            row('a.md', 1, 't.md#hello-world', 't.md', 'ok') +
            row('a.md', 2, 't.md#dup-1', 't.md', 'ok') +
            row('a.md', 3, 't.md#manual', 't.md', 'ok') +
            row('a.md', 4, 't.md#top', 't.md', 'ok') +
            row('a.md', 5, 't.md#nope', 't.md', 'ok') +
            row('a.md', 6, 'gone.md#x', 'gone.md', 'missing')
        )
        ra = run('--root', anch)
        check('without --check-anchors fragments are not checked', ra.stdout == base)
        expected_anch = base.replace('"status": "ok", "target": "t.md#nope"', 'X')
        expected_anch = (
            row('a.md', 1, 't.md#hello-world', 't.md', 'ok') +
            row('a.md', 2, 't.md#dup-1', 't.md', 'ok') +
            row('a.md', 3, 't.md#manual', 't.md', 'ok') +
            row('a.md', 4, 't.md#top', 't.md', 'ok') +
            row('a.md', 5, 't.md#nope', 't.md', 'missing-anchor') +
            row('a.md', 6, 'gone.md#x', 'gone.md', 'missing')
        )
        rb = run('--root', anch, '--check-anchors')
        check('missing anchor exact row, exit 1', rb.returncode == 1 and rb.stdout == expected_anch)
        check('schema accepts anchor rows', schema_ok([json.loads(x) for x in expected_anch.splitlines()]))

        # --- error cases (exit 2, no output file) ---
        no_out = os.path.join(tmp, 'should_not_exist.jsonl')
        check('missing --root exits 2', run().returncode == 2)
        check('missing --root with --out writes nothing', run('--out', no_out).returncode == 2 and not os.path.exists(no_out))
        rb2 = run('--root', os.path.join(tmp, 'nope'), '--out', no_out)
        check('nonexistent root exits 2 with stderr error', rb2.returncode == 2 and rb2.stderr.startswith('error:') and not os.path.exists(no_out))
        check('root that is a file exits 2', run('--root', os.path.join(root, 'a.md'), '--out', no_out).returncode == 2 and not os.path.exists(no_out))
        bad_out = os.path.join(tmp, 'is_a_dir')
        os.mkdir(bad_out)
        check('unwritable --out exits 2', run('--root', root, '--out', bad_out).returncode == 2)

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

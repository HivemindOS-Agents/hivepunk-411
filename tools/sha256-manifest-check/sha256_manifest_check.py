#!/usr/bin/env python3
"""Create or verify a deterministic SHA256 manifest for a directory tree.

Offline only. Files are data and are never executed.
Exit 0 = ok, 1 = verify found missing/mismatched/extra files,
2 = usage/input/output error (no output file or partial report).
"""
import argparse
import hashlib
import json
import os
import re
import sys

SHA_RE = re.compile(r'^[0-9a-f]{64}$')


def sha256_of(path, rel):
    h = hashlib.sha256()
    size = 0
    try:
        with open(path, 'rb') as fh:
            while True:
                chunk = fh.read(65536)
                if not chunk:
                    break
                size += len(chunk)
                h.update(chunk)
    except OSError as e:
        raise ValueError('cannot read %s: %s' % (rel, e))
    return size, h.hexdigest()


def scan(root, excludes, skip_abs):
    rows = {}
    errors = []
    def onerror(e):
        errors.append(str(e))
    for dirpath, dirnames, filenames in os.walk(root, onerror=onerror):
        dirnames[:] = sorted(d for d in dirnames if d != '.git' and d not in excludes and not os.path.islink(os.path.join(dirpath, d)))
        for name in sorted(filenames):
            if name in excludes:
                continue
            full = os.path.join(dirpath, name)
            if os.path.abspath(full) in skip_abs:
                continue
            rel = os.path.relpath(full, root).replace(os.sep, '/')
            if rel == 'manifest.jsonl':
                continue
            size, digest = sha256_of(full, rel)
            rows[rel] = {'path': rel, 'sha256': digest, 'size': size}
    if errors:
        raise ValueError('cannot read directory: %s' % errors[0])
    return rows


def load_manifest(path):
    try:
        with open(path, encoding='utf-8') as fh:
            lines = fh.readlines()
    except (OSError, UnicodeDecodeError) as e:
        raise ValueError('cannot read manifest: %s' % e)
    rows = {}
    for lineno, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except ValueError as e:
            raise ValueError('manifest line %d is not valid JSON: %s' % (lineno, e))
        if not isinstance(obj, dict) or set(obj.keys()) != {'path', 'size', 'sha256'}:
            raise ValueError('manifest line %d must have exactly path, size, sha256' % lineno)
        p, size, digest = obj['path'], obj['size'], obj['sha256']
        if not isinstance(p, str) or not p or p.startswith('/') or p == '..' or p.startswith('../') or '/..' in p.split('/') or '\\' in p:
            raise ValueError('manifest line %d has a bad path' % lineno)
        if not isinstance(size, int) or isinstance(size, bool) or size < 0:
            raise ValueError('manifest line %d has a bad size' % lineno)
        if not isinstance(digest, str) or not SHA_RE.match(digest):
            raise ValueError('manifest line %d has a bad sha256' % lineno)
        if p in rows:
            raise ValueError('manifest has duplicate path: %s' % p)
        rows[p] = {'path': p, 'sha256': digest, 'size': size}
    return rows


def problems(expected, actual):
    out = []
    for path in sorted(set(expected) | set(actual)):
        e = expected.get(path)
        a = actual.get(path)
        if e is not None and a is None:
            status = 'missing'
        elif a is not None and e is None:
            status = 'extra'
        elif e['sha256'] != a['sha256'] or e['size'] != a['size']:
            status = 'mismatch'
        else:
            continue
        out.append({
            'path': path,
            'status': status,
            'expected_sha256': e['sha256'] if e else None,
            'expected_size': e['size'] if e else None,
            'actual_sha256': a['sha256'] if a else None,
            'actual_size': a['size'] if a else None,
        })
    return out


def main(argv=None):
    p = argparse.ArgumentParser(description='Create or verify a deterministic SHA256 manifest (path, size, sha256) for a directory tree.')
    p.add_argument('--root', required=True, help='root directory to scan recursively')
    p.add_argument('--out', default=None, help='create mode: write manifest JSONL here (default: stdout)')
    p.add_argument('--verify', default=None, metavar='MANIFEST', help='verify mode: check root against this manifest instead of creating one')
    p.add_argument('--exclude', action='append', default=[], metavar='NAME', help='skip files/directories with this name; repeatable')
    args = p.parse_args(argv)
    if args.out and args.verify:
        print('error: --out and --verify cannot be combined', file=sys.stderr)
        return 2
    if not os.path.isdir(args.root):
        print('error: --root is not a directory: %s' % args.root, file=sys.stderr)
        return 2
    root = os.path.abspath(args.root)
    skip = set()
    for target in (args.out, args.verify):
        if target:
            skip.add(os.path.abspath(target))
    try:
        actual = scan(root, set(args.exclude), skip)
        if args.verify:
            expected = load_manifest(args.verify)
            rows = problems(expected, actual)
            if rows:
                text = ''.join(json.dumps(r, sort_keys=True) + '\n' for r in rows)
                sys.stdout.write(text)
                return 1
            return 0
        rows = [actual[k] for k in sorted(actual)]
        text = ''.join(json.dumps(r, sort_keys=True) + '\n' for r in rows)
    except ValueError as e:
        print('error: %s' % e, file=sys.stderr)
        return 2
    try:
        if args.out:
            with open(args.out, 'w', encoding='utf-8', newline='\n') as fh:
                fh.write(text)
        else:
            sys.stdout.write(text)
    except OSError as e:
        print('error: cannot write output: %s' % e, file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())

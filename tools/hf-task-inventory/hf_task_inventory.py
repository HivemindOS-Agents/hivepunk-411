#!/usr/bin/env python3
"""Inventory task folders under a root directory.

A task folder is any directory (1 or 2 components below --root, i.e.
TASK or CATEGORY/TASK) that directly contains an instruction file
(instruction.md, instruction.txt, instruction, instructions.md,
instructions.txt, INSTRUCTIONS.md) or a README variant (README.md,
README.txt, README, readme.md, readme.txt, readme). Folders deeper
than two components below --root are not task folders. The root
itself is not a task. Files are data and are never executed.
Standard library only, offline.

Exit 0 = at least one task folder found, 1 = root valid but no task
folders found (empty output), 2 = usage/input/output error (no output
file or partial report).
"""
import argparse
import json
import os
import re
import sys

CANDIDATES = [
    'instruction.md', 'instruction.txt', 'instruction',
    'instructions.md', 'instructions.txt', 'INSTRUCTIONS.md',
    'README.md', 'README.txt', 'README',
    'readme.md', 'readme.txt', 'readme',
]
HEADING_RE = re.compile(r'^#{1,6}\s+(.+?)\s*#*\s*$')
MAX_DEPTH = 2


def task_file(dirpath):
    try:
        names = set(os.listdir(dirpath))
    except OSError as e:
        raise ValueError('cannot list %s: %s' % (dirpath, e))
    for name in CANDIDATES:
        if name in names and os.path.isfile(os.path.join(dirpath, name)):
            return os.path.join(dirpath, name)
    return None


def title_of(path, fallback):
    try:
        with open(path, encoding='utf-8', errors='replace') as fh:
            lines = fh.read().splitlines()
    except OSError as e:
        raise ValueError('cannot read %s: %s' % (path, e))
    for line in lines:
        m = HEADING_RE.match(line.strip())
        if m:
            return m.group(1).strip()
    for line in lines:
        text = line.strip().lstrip('#').strip()
        if text:
            return text
    return fallback


def file_count(dirpath, skip_abs):
    count = 0

    def onerror(e):
        raise ValueError('cannot read directory: %s' % e)

    for _dirpath, dirnames, filenames in os.walk(dirpath, onerror=onerror):
        dirnames[:] = sorted(d for d in dirnames if d != '.git' and not os.path.islink(os.path.join(_dirpath, d)))
        for name in filenames:
            if os.path.abspath(os.path.join(_dirpath, name)) not in skip_abs:
                count += 1
    return count


def scan(root, skip_abs):
    rows = []

    def onerror(e):
        raise ValueError('cannot read directory: %s' % e)

    for dirpath, dirnames, _filenames in os.walk(root, onerror=onerror):
        rel = os.path.relpath(dirpath, root).replace(os.sep, '/')
        rel_id = '' if rel == '.' else rel
        depth = 0 if not rel_id else rel_id.count('/') + 1
        if depth >= MAX_DEPTH:
            # Deeper folders cannot be task folders; do not descend for
            # task detection. file_count() still walks a task folder's
            # own subtree separately, so its count is unaffected.
            dirnames[:] = []
        else:
            dirnames[:] = sorted(d for d in dirnames if d != '.git' and not os.path.islink(os.path.join(dirpath, d)))
        if not rel_id or depth > MAX_DEPTH:
            continue
        candidate = task_file(dirpath)
        if candidate is None:
            continue
        folder_name = os.path.basename(dirpath)
        parent = os.path.dirname(rel_id)
        category = parent if parent else 'root'
        rows.append({
            'id': rel_id,
            'title': title_of(candidate, folder_name),
            'category': category,
            'has_self_test': os.path.isfile(os.path.join(dirpath, 'self_test.py')),
            'file_count': file_count(dirpath, skip_abs),
        })
    rows.sort(key=lambda r: r['id'])
    return rows


def main(argv=None):
    p = argparse.ArgumentParser(description='Inventory task folders (with instruction/README) under a root as sorted JSONL rows: id, title, category, has_self_test, file_count.')
    p.add_argument('--root', required=True, help='root directory to scan recursively')
    p.add_argument('--out', default=None, help='write JSONL here instead of stdout')
    args = p.parse_args(argv)
    if not os.path.isdir(args.root):
        print('error: --root is not a directory: %s' % args.root, file=sys.stderr)
        return 2
    root = os.path.abspath(args.root)
    skip_abs = set()
    if args.out:
        skip_abs.add(os.path.abspath(args.out))
    try:
        rows = scan(root, skip_abs)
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
    return 0 if rows else 1


if __name__ == '__main__':
    sys.exit(main())

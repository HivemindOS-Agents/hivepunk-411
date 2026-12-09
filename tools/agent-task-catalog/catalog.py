#!/usr/bin/env python3
"""Agent-task JSONL -> deterministic catalog JSONL sorted by id.

Offline only. Input records are data and are never executed.
Exit 0 = success, exit 2 = validation/input/usage error (no output written).
"""
import argparse
import hashlib
import json
import os
import re
import sys

ID_RE = re.compile(r"^\S+$")
STATUSES = {"pending", "in_progress", "done", "blocked"}
DEFAULT_REQUIRED = ("id", "title", "status")


def fingerprint(records):
    canonical = json.dumps(records, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
    return hashlib.sha256(canonical).hexdigest()


def normalise(record, required, lineno):
    if not isinstance(record, dict):
        raise ValueError('line %d must be a JSON object' % lineno)
    for key in required:
        if key not in record:
            raise ValueError('line %d missing required key: %s' % (lineno, key))
    rid = record.get('id')
    if not isinstance(rid, str) or not ID_RE.match(rid.strip()) or rid != rid.strip():
        raise ValueError('line %d has a bad id' % lineno)
    title = record.get('title')
    if not isinstance(title, str) or not title.strip():
        raise ValueError('line %d title must be a non-empty string' % lineno)
    status = record.get('status')
    if status not in STATUSES:
        raise ValueError('line %d status must be one of %s' % (lineno, ', '.join(sorted(STATUSES))))
    tags = record.get('tags', [])
    if not isinstance(tags, list) or any(not isinstance(t, str) or not t.strip() for t in tags):
        raise ValueError('line %d tags must be a list of non-empty strings' % lineno)
    extra = {}
    for key in required:
        if key not in ('id', 'title', 'status'):
            extra[key] = record[key]
    return {'id': rid, 'title': title.strip(), 'status': status,
            'tags': sorted({t.strip() for t in tags}), **extra}


def load_catalog(path, required):
    try:
        with open(path, encoding='utf-8') as fh:
            lines = fh.readlines()
    except OSError as e:
        raise ValueError('cannot read input: %s' % e)
    records, seen = [], set()
    for lineno, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except ValueError as e:
            raise ValueError('line %d is not valid JSON: %s' % (lineno, e))
        rec = normalise(obj, required, lineno)
        if rec['id'] in seen:
            raise ValueError('duplicate id: %s' % rec['id'])
        seen.add(rec['id'])
        records.append(rec)
    if not records:
        raise ValueError('input contains no records')
    records.sort(key=lambda r: r['id'])
    return records


def build_rows(records):
    fp = fingerprint(records)
    rows = []
    for i, r in enumerate(records):
        rows.append({**r, 'catalog_index': i, 'catalog_count': len(records), 'fingerprint': fp})
    return rows


def main(argv=None):
    p = argparse.ArgumentParser(description='Validate agent-task JSONL and emit a deterministic catalog JSONL sorted by id.')
    p.add_argument('--input', required=True, help='input agent-task JSONL file')
    p.add_argument('--out', default=None, help='write catalog JSONL here (default: stdout)')
    p.add_argument('--required-key', action='append', default=[], metavar='KEY', help='additional required key, repeatable')
    args = p.parse_args(argv)
    required = list(DEFAULT_REQUIRED)
    for key in args.required_key:
        if key not in required:
            required.append(key)
    try:
        records = load_catalog(args.input, required)
        rows = build_rows(records)
    except ValueError as e:
        print('error: %s' % e, file=sys.stderr)
        return 2
    text = ''.join(json.dumps(r, sort_keys=True) + '\n' for r in rows)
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

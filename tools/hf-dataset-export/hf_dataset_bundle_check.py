#!/usr/bin/env python3
"""Verify a dataset bundle dir and emit a JSON manifest.

A bundle is a directory containing README.md (a dataset card made
by hf-dataset-export, with a 'Rows: N' line) and exactly one
top-level *.jsonl data file whose rows match the
inventory-to-hf-rows schema exactly:
  id, title, category, has_self_test, file_count, prompt, instruction

On success, emits a sorted-key JSON manifest:
  {"files": [{"path": "...", "sha256": "...", "size": N}, ...], "rows": N}
'files' lists every regular file recursively under --bundle
(sorted by relative path, '/' separators, symlinked dirs not
followed), excluding the --out file when it lies inside the bundle.

Exit 0 = ok (manifest written), 1 = valid but empty (0 rows and
'Rows: 0'; nothing written), 2 = malformed row / Rows mismatch /
missing or extra data file / IO error (error on stderr, no
manifest file, no stdout). Offline, standard library only.
Input is data and is never executed.
"""
import argparse
import hashlib
import json
import os
import re
import sys

REQUIRED = {"id", "title", "category", "has_self_test", "file_count", "prompt", "instruction"}
STR_FIELDS = ("id", "title", "category", "prompt", "instruction")
ROWS_RE = re.compile(r"^Rows: (\d+)$")


def fail(message):
    print("error: %s" % message, file=sys.stderr)
    return 2


def validate_row(obj, source, lineno):
    if not isinstance(obj, dict):
        raise ValueError("%s line %d is not a JSON object" % (source, lineno))
    if set(obj.keys()) != REQUIRED:
        missing = sorted(REQUIRED - set(obj.keys()))
        extra = sorted(set(obj.keys()) - REQUIRED)
        detail = []
        if missing:
            detail.append("missing fields: %s" % ",".join(missing))
        if extra:
            detail.append("extra fields: %s" % ",".join(extra))
        raise ValueError("%s line %d: %s" % (source, lineno, "; ".join(detail)))
    for field in STR_FIELDS:
        if not isinstance(obj[field], str) or not obj[field]:
            raise ValueError("%s line %d: %s must be a non-empty string" % (source, lineno, field))
    if not isinstance(obj["has_self_test"], bool):
        raise ValueError("%s line %d: has_self_test must be a boolean" % (source, lineno))
    if not isinstance(obj["file_count"], int) or isinstance(obj["file_count"], bool) or obj["file_count"] < 0:
        raise ValueError("%s line %d: file_count must be an integer >= 0" % (source, lineno))


def parse_rows(text, source):
    rows = []
    seen = set()
    for lineno, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except ValueError as e:
            raise ValueError("%s line %d is not valid JSON: %s" % (source, lineno, e))
        validate_row(obj, source, lineno)
        if obj["id"] in seen:
            raise ValueError("%s line %d: duplicate id: %s" % (source, lineno, obj["id"]))
        seen.add(obj["id"])
        rows.append(obj)
    return rows


def card_rows(text, path):
    found = []
    for line in text.splitlines():
        m = ROWS_RE.match(line)
        if m:
            found.append(int(m.group(1)))
    if len(found) != 1:
        raise ValueError("%s must contain exactly one 'Rows: N' line, found %d" % (path, len(found)))
    return found[0]


def file_entry(bundle, full):
    h = hashlib.sha256()
    size = 0
    with open(full, "rb") as fh:
        while True:
            chunk = fh.read(65536)
            if not chunk:
                break
            size += len(chunk)
            h.update(chunk)
    rel = os.path.relpath(full, bundle).replace(os.sep, "/")
    return {"path": rel, "sha256": h.hexdigest(), "size": size}


def collect_files(bundle, exclude_abs):
    entries = []
    for dirpath, dirnames, filenames in os.walk(bundle):
        dirnames[:] = sorted(d for d in dirnames if not os.path.islink(os.path.join(dirpath, d)))
        for name in sorted(filenames):
            full = os.path.join(dirpath, name)
            if exclude_abs and os.path.abspath(full) == exclude_abs:
                continue
            if not os.path.isfile(full) or os.path.islink(full):
                continue
            entries.append(file_entry(bundle, full))
    entries.sort(key=lambda e: e["path"])
    return entries


def main(argv=None):
    p = argparse.ArgumentParser(description="Verify a dataset bundle dir (README.md card + one *.jsonl data file matching the inventory-to-hf-rows schema, Rows count checked) and emit a sorted-key JSON manifest {path,sha256,size} per bundle file.")
    p.add_argument("--bundle", required=True, metavar="DIR", help="bundle directory containing README.md and exactly one top-level *.jsonl data file")
    p.add_argument("--out", default=None, metavar="FILE", help="write the manifest here instead of stdout")
    args = p.parse_args(argv)
    bundle = args.bundle
    exclude_abs = os.path.abspath(args.out) if args.out else None
    if not os.path.exists(bundle):
        return fail("bundle does not exist: %s" % bundle)
    if not os.path.isdir(bundle):
        return fail("bundle is not a directory: %s" % bundle)
    card_path = os.path.join(bundle, "README.md")
    if not os.path.isfile(card_path):
        return fail("bundle missing README.md: %s" % card_path)
    try:
        names = sorted(os.listdir(bundle))
    except OSError as e:
        return fail("cannot list bundle: %s" % e)
    data_names = [n for n in names if n.endswith(".jsonl") and os.path.isfile(os.path.join(bundle, n))]
    if len(data_names) != 1:
        return fail("bundle must contain exactly one top-level *.jsonl data file, found %d" % len(data_names))
    data_path = os.path.join(bundle, data_names[0])
    try:
        with open(card_path, encoding="utf-8") as fh:
            card_text = fh.read()
        with open(data_path, encoding="utf-8") as fh:
            data_text = fh.read()
    except (OSError, UnicodeDecodeError) as e:
        return fail("cannot read bundle file: %s" % e)
    try:
        rows = parse_rows(data_text, data_path)
        declared = card_rows(card_text, card_path)
    except ValueError as e:
        return fail(str(e))
    if declared != len(rows):
        return fail("Rows mismatch: %s says Rows: %d but %s has %d rows" % (card_path, declared, data_path, len(rows)))
    if not rows:
        return 1
    try:
        manifest = {"files": collect_files(bundle, exclude_abs), "rows": len(rows)}
    except OSError as e:
        return fail("cannot read bundle file: %s" % e)
    out_text = json.dumps(manifest, sort_keys=True, indent=2) + "\n"
    try:
        if args.out:
            with open(args.out, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(out_text)
        else:
            sys.stdout.write(out_text)
    except OSError as e:
        return fail("cannot write output: %s" % e)
    return 0


if __name__ == "__main__":
    sys.exit(main())

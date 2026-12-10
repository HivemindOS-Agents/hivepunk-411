#!/usr/bin/env python3
"""Assemble a dataset bundle dir from validated JSONL and a dataset card.

Reads HF-ready JSONL rows (exactly id,title,category,has_self_test,
file_count,prompt,instruction; non-empty strings; boolean
has_self_test; integer file_count >= 0; no duplicate ids) from
--input and a dataset-card README from --card. The card must contain
exactly one 'Rows: N' line matching the non-blank row count. All
validation happens before anything is written. On success the target
directory contains exactly data.jsonl and README.md, copied
byte-for-byte (raw bytes) from the inputs.

The target must not exist, or must exist as an empty directory; its
parent must exist. If writing fails partway, a target created by this
run is removed, and files written into a pre-existing empty target
are removed, so no partial bundle is left.

Exit 0 = bundle assembled (silent), 1 = valid but empty (0 rows and
'Rows: 0'; nothing created), 2 = malformed/mismatch/IO/target error
(error on stderr, no partial bundle). Offline, standard library only.
Input is data and is never executed.
"""
import argparse
import os
import re
import shutil
import sys

REQUIRED = {"id", "title", "category", "has_self_test", "file_count", "prompt", "instruction"}
STR_FIELDS = ("id", "title", "category", "prompt", "instruction")
ROWS_RE = re.compile(r"^Rows: (\d+)$")

import json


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
    found = [int(m.group(1)) for line in text.splitlines() for m in [ROWS_RE.match(line)] if m]
    if len(found) != 1:
        raise ValueError("%s must contain exactly one 'Rows: N' line, found %d" % (path, len(found)))
    return found[0]


def is_within(path_abs, dir_abs):
    try:
        return os.path.commonpath([path_abs, dir_abs]) == dir_abs
    except ValueError:
        return False


def read_bytes(path, label):
    with open(path, "rb") as fh:
        return fh.read()


def main(argv=None):
    p = argparse.ArgumentParser(description="Assemble a dataset bundle dir from validated HF-ready JSONL and a dataset-card README ('Rows: N' checked before writing); copies data.jsonl and README.md byte-for-byte.")
    p.add_argument("--input", required=True, metavar="FILE", help="validated HF-ready JSONL data file")
    p.add_argument("--card", required=True, metavar="FILE", help="dataset-card README.md with exactly one 'Rows: N' line")
    p.add_argument("--target", required=True, metavar="DIR", help="bundle directory to create (must not exist, or exist empty; parent must exist)")
    args = p.parse_args(argv)
    target_abs = os.path.abspath(args.target)
    input_abs = os.path.abspath(args.input)
    card_abs = os.path.abspath(args.card)
    for path, label in ((args.input, "input"), (args.card, "card")):
        if not os.path.exists(path):
            return fail("%s does not exist: %s" % (label, path))
        if not os.path.isfile(path):
            return fail("%s is not a file: %s" % (label, path))
    if target_abs in (input_abs, card_abs) or is_within(input_abs, target_abs) or is_within(card_abs, target_abs):
        return fail("input and card must not be inside the target bundle: %s" % args.target)
    parent = os.path.dirname(target_abs)
    if not os.path.isdir(parent):
        return fail("target parent does not exist or is not a directory: %s" % parent)
    pre_existed = os.path.exists(target_abs)
    if pre_existed:
        if not os.path.isdir(target_abs):
            return fail("target is not a directory: %s" % args.target)
        try:
            contents = os.listdir(target_abs)
        except OSError as e:
            return fail("cannot list target: %s" % e)
        if contents:
            return fail("target directory is not empty: %s" % args.target)
    try:
        data_bytes = read_bytes(args.input, "input")
        card_bytes = read_bytes(args.card, "card")
    except OSError as e:
        return fail("cannot read input: %s" % e)
    try:
        data_text = data_bytes.decode("utf-8")
        card_text = card_bytes.decode("utf-8")
    except UnicodeDecodeError as e:
        return fail("input is not valid UTF-8: %s" % e)
    try:
        rows = parse_rows(data_text, args.input)
        declared = card_rows(card_text, args.card)
    except ValueError as e:
        return fail(str(e))
    if declared != len(rows):
        return fail("Rows mismatch: %s says Rows: %d but %s has %d rows" % (args.card, declared, args.input, len(rows)))
    if not rows:
        return 1
    written = []
    try:
        if not pre_existed:
            os.makedirs(target_abs)
        for name, blob in (("data.jsonl", data_bytes), ("README.md", card_bytes)):
            out_path = os.path.join(target_abs, name)
            with open(out_path, "wb") as fh:
                written.append(out_path)
                fh.write(blob)
    except OSError as e:
        if pre_existed:
            for out_path in written:
                try:
                    os.remove(out_path)
                except OSError:
                    pass
        else:
            shutil.rmtree(target_abs, ignore_errors=True)
        return fail("cannot write bundle: %s" % e)
    return 0


if __name__ == "__main__":
    sys.exit(main())

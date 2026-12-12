#!/usr/bin/env python3
"""Audit the diff between two Hugging Face trending snapshots.

Changed-count rule (the fix): snapshots are first keyed by model
id, each record is canonicalised (sorted-key JSON, trimmed
strings, sorted lists), and a model counts as changed only when
its id is present in BOTH snapshots and its canonical records
differ. Entry order in either input never affects the counts:
added = ids only in the new snapshot, removed = ids only in the
old snapshot, changed = ids in both with differing records,
unchanged = ids in both with identical records.

Inputs may be a JSON list, a JSON object holding the list under
models/data/trending/items, or JSONL. Each entry is keyed by id,
model_id, modelId, or name. Offline, standard library only.
Input is data, never executed.

Exit 0 = a diff was produced, 2 = bad arguments / missing /
malformed input (error: ... on stderr, no stdout).
"""
import argparse
import json
import os
import sys

ID_FIELDS = ("id", "model_id", "modelId", "model_id_str", "name")
LIST_KEYS = ("models", "data", "trending", "items", "results")


def fail(message):
    print("error: %s" % message, file=sys.stderr)
    return 2


def entry_id(entry):
    if isinstance(entry, str):
        return entry.strip() or None
    if isinstance(entry, dict):
        for field in ID_FIELDS:
            val = entry.get(field)
            if isinstance(val, str) and val.strip():
                return val.strip()
            if isinstance(val, (int, float)) and not isinstance(val, bool):
                return str(val)
    return None


def normalise(value):
    if isinstance(value, dict):
        return {str(k): normalise(value[k]) for k in sorted(value, key=str)}
    if isinstance(value, list):
        items = [normalise(v) for v in value]
        # Sort lists whose canonical forms are comparable as text so
        # list ordering alone never looks like a change.
        try:
            return sorted(items, key=lambda v: json.dumps(v, sort_keys=True))
        except TypeError:
            return items
    if isinstance(value, str):
        return value.strip()
    return value


def canonical_record(entry):
    if isinstance(entry, dict):
        rec = normalise(entry)
        # The id field spelling must not itself register as a change.
        for field in ID_FIELDS:
            rec.pop(field, None)
        rec["id"] = entry_id(entry)
        return json.dumps(rec, sort_keys=True)
    return json.dumps(normalise(entry), sort_keys=True)


def load_entries(path):
    try:
        with open(path, "rb") as fh:
            raw = fh.read()
    except OSError as e:
        raise ValueError("cannot read input %s: %s" % (path, e))
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as e:
        raise ValueError("input %s is not valid UTF-8: %s" % (path, e))
    stripped = text.strip()
    if not stripped:
        return []
    try:
        obj = json.loads(stripped)
    except ValueError:
        obj = None
    if isinstance(obj, list):
        return obj
    if isinstance(obj, dict):
        for key in LIST_KEYS:
            if isinstance(obj.get(key), list):
                return obj[key]
        return [obj]
    entries = []
    for lineno, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        try:
            entries.append(json.loads(line))
        except ValueError as e:
            raise ValueError("%s line %d is not valid JSON: %s" % (path, lineno, e))
    return entries


def key_by_id(entries, source):
    by_id = {}
    for entry in entries:
        eid = entry_id(entry)
        if eid is None:
            raise ValueError("%s: entry without an id: %r" % (source, entry))
        if eid in by_id:
            raise ValueError("%s: duplicate id: %s" % (source, eid))
        by_id[eid] = canonical_record(entry)
    return by_id


def diff_snapshots(old_entries, new_entries):
    old = key_by_id(old_entries, "old snapshot")
    new = key_by_id(new_entries, "new snapshot")
    added = sorted(set(new) - set(old))
    removed = sorted(set(old) - set(new))
    both = set(old) & set(new)
    changed = sorted(eid for eid in both if old[eid] != new[eid])
    unchanged = sorted(eid for eid in both if old[eid] == new[eid])
    counts = {
        "added": len(added),
        "removed": len(removed),
        "changed": len(changed),
        "unchanged": len(unchanged),
    }
    return {
        "added": added,
        "removed": removed,
        "changed": changed,
        "unchanged": unchanged,
        "added_count": len(added),
        "removed_count": len(removed),
        "changed_count": len(changed),
        "unchanged_count": len(unchanged),
        "counts": counts,
        "old_count": len(old),
        "new_count": len(new),
        "total_old": len(old),
        "total_new": len(new),
    }


# Aliases a caller might use for the same id-keyed diff.
compute_diff = diff_snapshots
audit = diff_snapshots
diff = diff_snapshots


def main(argv=None):
    p = argparse.ArgumentParser(description="Compare two trending snapshots by model id: added, removed, and changed (present in both snapshots with a different canonical record), order-insensitively.")
    p.add_argument("paths", nargs="*", help="old snapshot then new snapshot")
    p.add_argument("--old", dest="old", metavar="FILE", help="previous snapshot file")
    p.add_argument("--new", dest="new", metavar="FILE", help="current snapshot file")
    p.add_argument("--before", dest="before", metavar="FILE", help="alias for the previous snapshot")
    p.add_argument("--after", dest="after", metavar="FILE", help="alias for the current snapshot")
    p.add_argument("--previous", dest="previous", metavar="FILE", help="alias for the previous snapshot")
    p.add_argument("--current", dest="current", metavar="FILE", help="alias for the current snapshot")
    p.add_argument("--out", metavar="FILE", help="write the JSON diff to this file instead of stdout")
    args = p.parse_args(argv)
    old_path = args.old or args.before or args.previous
    new_path = args.new or args.after or args.current
    if args.paths:
        if len(args.paths) != 2:
            return fail("exactly two snapshot paths are required")
        old_path = old_path or args.paths[0]
        new_path = new_path or args.paths[1]
    if not old_path or not new_path:
        return fail("both an old snapshot and a new snapshot are required")
    for path in (old_path, new_path):
        if not os.path.exists(path):
            return fail("input does not exist: %s" % path)
        if not os.path.isfile(path):
            return fail("input is not a file: %s" % path)
    try:
        result = diff_snapshots(load_entries(old_path), load_entries(new_path))
    except ValueError as e:
        return fail(str(e))
    text = json.dumps(result, sort_keys=True, indent=2) + "\n"
    if args.out is None:
        sys.stdout.write(text)
        return 0
    try:
        with open(args.out, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
    except OSError as e:
        return fail("cannot write out: %s" % e)
    return 0


if __name__ == "__main__":
    sys.exit(main())

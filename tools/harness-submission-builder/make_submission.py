#!/usr/bin/env python3
"""Generate/validate Harness Leaderboard submission entries (offline, stdlib only).

UNCONFIRMED SCHEMA: DO NOT SUBMIT. Maintainers have not published a
submission schema (discussion 32 only requests Zed, not ACP). All
fields below are a local set, marked schema_confirmed:false.
Ask maintainers to publish required fields before any submission.
  name, repo_url, entry_command, version, description, source_url,
  schema_confirmed (must be false until a schema is published)

Usage:
  python3 make_submission.py --list
  python3 make_submission.py --agent zed --out-dir submissions
  python3 make_submission.py --agent swival --out-dir submissions
  python3 make_submission.py --validate submissions/zed.json
Exit 0 ok, 2 on error. Input files are data, never executed. No network.
"""
import argparse
import json
import os
import re
import sys

REQUIRED_FIELDS = ["name", "repo_url", "entry_command", "version", "description", "source_url", "schema_confirmed"]
URL_RE = re.compile(r"^https://[^\s/$.?#].[^\s]*$")

# Public project details as known at authoring time; ALL fields are
# unconfirmed until maintainers publish a schema. Do not submit.
AGENTS = {
    "zed": {
        "name": "Zed",
        "repo_url": "https://github.com/zed-industries/zed",
        "entry_command": "zed-agent",
        "version": "unconfirmed",
        "description": "Zed agent entry for Harness Leaderboard evaluation.",
        "source_url": "https://zed.dev",
        "schema_confirmed": False,
    },
    "swival": {
        "name": "Swival",
        "repo_url": "https://github.com/swival/swival",
        "entry_command": "swival",
        "version": "unconfirmed",
        "description": "Swival agent entry for Harness Leaderboard evaluation.",
        "source_url": "https://huggingface.co/spaces/harness-hub/harness-leaderboard/discussions/32",
        "schema_confirmed": False,
    },
}


def build_entry(agent):
    key = agent.strip().lower()
    if key not in AGENTS:
        raise ValueError("unknown agent %r; known: %s" % (agent, ", ".join(sorted(AGENTS))))
    entry = dict(AGENTS[key])
    errors = validate_entry(entry)
    if errors:
        raise ValueError("; ".join(errors))
    return entry


def validate_entry(entry):
    errors = []
    if not isinstance(entry, dict):
        return ["entry must be a JSON object"]
    for f in REQUIRED_FIELDS:
        if f not in entry:
            errors.append("missing required field: %s" % f)
    for f in REQUIRED_FIELDS:
        if f == "schema_confirmed":
            continue
        if f in entry and (not isinstance(entry[f], str) or not entry[f].strip()):
            errors.append("field %s must be a non-empty string" % f)
    if "schema_confirmed" in entry and entry["schema_confirmed"] is not False:
        errors.append("schema_confirmed must be false until maintainers publish a schema (do not submit)")
    extra = sorted(set(entry.keys()) - set(REQUIRED_FIELDS))
    if extra:
        errors.append("unexpected fields: %s" % ", ".join(extra))
    for f in ("repo_url", "source_url"):
        if f in entry and isinstance(entry[f], str) and not URL_RE.match(entry[f]):
            errors.append("field %s must be an https URL" % f)
    return errors


def validate_file(path):
    try:
        with open(path, encoding="utf-8") as fh:
            entry = json.load(fh)
    except OSError as exc:
        raise ValueError("cannot read %r: %s" % (path, exc))
    except json.JSONDecodeError as exc:
        raise ValueError("invalid JSON in %r: %s" % (path, exc))
    errors = validate_entry(entry)
    if errors:
        raise ValueError("; ".join(errors))
    return entry


def write_entry(entry, out_dir):
    if not os.path.isdir(out_dir):
        raise ValueError("out-dir does not exist or is not a directory: %s" % out_dir)
    slug = re.sub(r"[^a-z0-9-]+", "-", entry["name"].lower()).strip("-")
    path = os.path.join(out_dir, slug + ".json")
    text = json.dumps(entry, sort_keys=True, indent=2) + "\n"
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    return path


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--agent", default=None)
    p.add_argument("--out-dir", default=None)
    p.add_argument("--validate", default=None, metavar="PATH")
    p.add_argument("--list", action="store_true")
    args = p.parse_args(argv)
    try:
        if args.list:
            for k in sorted(AGENTS):
                print(k)
            return 0
        if args.validate:
            validate_file(args.validate)
            print("ok: %s is valid (schema unconfirmed, do not submit)" % args.validate)
            return 0
        if not args.agent or not args.out_dir:
            raise ValueError("--agent and --out-dir are required (or use --validate PATH / --list)")
        entry = build_entry(args.agent)
        path = write_entry(entry, args.out_dir)
        validate_file(path)
        print("WARNING: schema unconfirmed, do not submit; name=%s wrote %s" % (entry["name"], path))
    except ValueError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())

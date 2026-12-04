#!/usr/bin/env python3
"""Copy a local agent repo's metadata into a leaderboard submission JSON.
Stdlib-only, no network. Input metadata files are data, never executed.
Reads agent.json, metadata.json, or repo.json from a local repo
 directory, or explicit --name/--url/--entry-command/--version values,
and writes JSON shaped for the Harness Hub leaderboard submission ask
(https://huggingface.co/spaces/harness-hub/harness-leaderboard/discussions/29).
Output contains canonical fields name, repo_url, entry_command, version,
plus url and command aliases for compatibility with differing expected keys.
Exit codes: 0 written, 1 invalid metadata, 2 unreadable/bad JSON/usage.
"""
import argparse
import json
import os
import re
import sys

METADATA_FILES = ("agent.json", "metadata.json", "repo.json")
VERSION_RE = re.compile(r"^v?[0-9]+\.[0-9]+\.[0-9]+([-.+][A-Za-z0-9.+-]+)?$")
URL_RE = re.compile(r"^https?://[^\s/$.?#][^\s]*$")


def _first(d, keys):
    for key in keys:
        value = d.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return ""


def normalize(meta, overrides=None):
    if not isinstance(meta, dict):
        raise ValueError("metadata must be a JSON object")
    data = dict(meta)
    if overrides:
        data.update({k: v for k, v in overrides.items() if v})
    return {
        "name": _first(data, ("name", "agent_name", "id")),
        "url": _first(data, ("url", "repo_url", "repository", "repository_url", "repo")),
        "entry_command": _first(data, ("entry_command", "command", "entry", "run_command", "launch_command")),
        "version": _first(data, ("version", "agent_version")),
    }


def validate(meta):
    errors = []
    if not meta.get("name"):
        errors.append("name is required")
    elif not re.match(r"^[A-Za-z0-9][A-Za-z0-9._-]*$", meta["name"]):
        errors.append("name must be letters/digits/._- and start alphanumeric")
    if not meta.get("url"):
        errors.append("url (repo URL) is required")
    elif not URL_RE.match(meta["url"]):
        errors.append("url must be an http(s) URL")
    if not meta.get("entry_command"):
        errors.append("entry_command is required")
    if not meta.get("version"):
        errors.append("version is required")
    elif not VERSION_RE.match(meta["version"]):
        errors.append("version must look like 1.2.3 or v1.2.3")
    return errors


def build_submission(meta, overrides=None):
    normalized = normalize(meta, overrides)
    errors = validate(normalized)
    if errors:
        raise ValueError("; ".join(errors))
    return {
        "name": normalized["name"],
        "url": normalized["url"],
        "repo_url": normalized["url"],
        "entry_command": normalized["entry_command"],
        "command": normalized["entry_command"],
        "version": normalized["version"],
    }


def load_metadata(repo_dir):
    for fname in METADATA_FILES:
        path = os.path.join(repo_dir, fname)
        if os.path.isfile(path):
            with open(path, encoding="utf-8") as fh:
                data = json.load(fh)
            if not isinstance(data, dict):
                raise ValueError("%s must be a JSON object" % fname)
            return data, path
    return {}, ""


def write_submission(submission, output_path):
    with open(output_path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(submission, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    return output_path


def main(argv=None):
    here = os.path.dirname(os.path.abspath(__file__))
    parser = argparse.ArgumentParser(description="Write a leaderboard submission JSON from local repo metadata")
    parser.add_argument("repo_dir", nargs="?", default=here, help="local agent repo directory containing agent.json/metadata.json/repo.json")
    parser.add_argument("--output", default=os.path.join(here, "submission.json"))
    parser.add_argument("--name")
    parser.add_argument("--url")
    parser.add_argument("--entry-command", dest="entry_command")
    parser.add_argument("--version")
    args = parser.parse_args(argv)
    try:
        if not os.path.isdir(args.repo_dir):
            raise OSError("repo_dir not found: %s" % args.repo_dir)
        meta, _src = load_metadata(args.repo_dir)
        overrides = {"name": args.name, "url": args.url, "entry_command": args.entry_command, "version": args.version}
        submission = build_submission(meta, overrides)
    except ValueError as exc:
        # Distinguish bad JSON (exit 2) from invalid metadata (exit 1) by message
        if "must be a JSON object" in str(exc) or "Expecting" in str(exc) or "Invalid" in str(exc):
            sys.stderr.write("error: %s\n" % exc)
            return 2
        sys.stderr.write("invalid metadata: %s\n" % exc)
        return 1
    except (OSError, json.JSONDecodeError) as exc:
        sys.stderr.write("error: %s\n" % exc)
        return 2
    write_submission(submission, args.output)
    print("name=%s version=%s wrote %s" % (submission["name"], submission["version"], args.output))
    return 0


if __name__ == "__main__":
    sys.exit(main())

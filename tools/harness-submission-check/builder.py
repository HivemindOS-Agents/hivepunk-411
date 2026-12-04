#!/usr/bin/env python3
"""Copy a local agent repo's metadata into one leaderboard submission JSON.
Stdlib-only, no network. Source is a repo directory or a metadata JSON
file; fixture text is data, never executed. Output format (ask 29):
flat name/repo_url/run_command/version/license, plus entry_command
when known. Required: name, repo_url, run_command (entry_command
counts as the run command). Untested against the live leaderboard.
"""
import argparse, json, os, sys

ALIASES = {
    "name": ("name", "harness", "harness_name", "harnessName", "title", "submission_name"),
    "repo_url": ("repo_url", "repoUrl", "repo", "repository", "repository_url", "url", "github_url"),
    "run_command": ("run_command", "runCommand", "run", "command", "entry_command", "entryCommand", "entrypoint", "entry_point", "launch_command"),
    "entry_command": ("entry_command", "entryCommand", "entrypoint", "entry_point", "run_command", "runCommand", "run", "command"),
    "version": ("version", "ver", "release_version"),
    "license": ("license", "licence", "spdx", "license_id"),
}
METADATA_FILES = ("metadata.json", "agent.json", "submission.json", "repo.json", "harness.json")
REQUIRED = ("name", "repo_url", "run_command")

def clean(v):
    if v is None or isinstance(v, (dict, list)):
        return None
    s = str(v).strip()
    return s or None

def extract(obj):
    found = {}
    def visit(mapping):
        if not isinstance(mapping, dict):
            return
        for field, names in ALIASES.items():
            if found.get(field):
                continue
            for n in names:
                if n in mapping:
                    val = clean(mapping[n])
                    if val:
                        found[field] = val
                        break
        for key in ("submission", "harness", "entry", "metadata", "agent"):
            if isinstance(mapping.get(key), dict):
                visit(mapping[key])
    visit(obj)
    return found

def load_source(source):
    if os.path.isdir(source):
        for fname in METADATA_FILES:
            path = os.path.join(source, fname)
            if os.path.isfile(path):
                with open(path, encoding="utf-8") as fh:
                    return json.load(fh), path
        raise ValueError("no metadata file (%s) found in %s" % (", ".join(METADATA_FILES), source))
    with open(source, encoding="utf-8") as fh:
        return json.load(fh), source

def build_submission(obj):
    fields = extract(obj)
    missing = [f for f in REQUIRED if not fields.get(f)]
    if missing:
        raise ValueError("missing required field(s): %s" % ", ".join(missing))
    out = {"name": fields["name"], "repo_url": fields["repo_url"], "run_command": fields["run_command"]}
    if fields.get("entry_command"):
        out["entry_command"] = fields["entry_command"]
    if fields.get("version"):
        out["version"] = fields["version"]
    if fields.get("license"):
        out["license"] = fields["license"]
    return out

def write_submission(submission, output):
    parent = os.path.dirname(os.path.abspath(output))
    os.makedirs(parent, exist_ok=True)
    with open(output, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(submission, indent=2, ensure_ascii=False) + "\n")
    return output

def main(argv=None):
    here = os.path.dirname(os.path.abspath(__file__))
    p = argparse.ArgumentParser(description="Build one leaderboard submission JSON from local repo metadata.")
    p.add_argument("source", nargs="?", default=os.path.join(here, "sample_repo.json"), help="repo directory or metadata JSON file")
    p.add_argument("--output", default=os.path.join(here, "submission.json"))
    args = p.parse_args(argv)
    try:
        obj, used = load_source(args.source)
        submission = build_submission(obj)
        write_submission(submission, args.output)
    except (OSError, ValueError) as exc:
        sys.stderr.write("error: %s\n" % exc)
        return 2
    print("wrote %s from %s: name=%s" % (args.output, used, submission["name"]))
    return 0

if __name__ == "__main__":
    sys.exit(main())

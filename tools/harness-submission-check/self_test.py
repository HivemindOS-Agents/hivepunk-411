#!/usr/bin/env python3
"""Self-test for harness-submission-builder. No args, no network.
Runs builder.py on the sample_repo.json fixture copy in this folder
and compares the submission JSON with what should be produced.
"""
import json, os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import builder as tool

FIXTURE = os.path.join(HERE, "sample_repo.json")
EXPECTED = {
    "name": "sample-agent",
    "repo_url": "https://github.com/example/sample-agent",
    "run_command": "python3 -m sample_agent --headless",
    "entry_command": "python3 -m sample_agent --headless",
    "version": "0.3.0",
    "license": "MIT",
}
FAILS = []

def check(name, ok):
    print(("ok   " if ok else "FAIL ") + name)
    if not ok:
        FAILS.append(name)

def main():
    check("fixture present", os.path.isfile(FIXTURE))
    with open(FIXTURE, encoding="utf-8") as fh:
        fixture = json.load(fh)
    check("fixture copies all six metadata items", all(k in fixture for k in ("name", "repo_url", "run_command", "entry_command", "version", "license")))
    check("library build equals expected", tool.build_submission(fixture) == EXPECTED)
    aliased = {"harnessName": "alias-agent", "repo": "https://github.com/example/alias-agent", "entrypoint": "uv run agent --headless", "ver": "1.0.0", "spdx": "Apache-2.0"}
    built = tool.build_submission(aliased)
    check("aliases copied", built == {"name": "alias-agent", "repo_url": "https://github.com/example/alias-agent", "run_command": "uv run agent --headless", "entry_command": "uv run agent --headless", "version": "1.0.0", "license": "Apache-2.0"})
    try:
        tool.build_submission({"name": "no-url"})
        check("missing required raises", False)
    except ValueError as exc:
        check("missing required raises", "repo_url" in str(exc) and "run_command" in str(exc))
    with tempfile.TemporaryDirectory() as tmp:
        out = os.path.join(tmp, "submission.json")
        check("CLI exits 0", tool.main([FIXTURE, "--output", out]) == 0)
        with open(out, encoding="utf-8") as fh:
            written = json.load(fh)
        check("written JSON equals expected", written == EXPECTED)
        check("written JSON key order", list(written) == ["name", "repo_url", "run_command", "entry_command", "version", "license"])
        empty = os.path.join(tmp, "repo")
        os.makedirs(empty)
        check("empty repo dir exits 2", tool.main([empty, "--output", os.path.join(tmp, "x.json")]) == 2)
        check("no file written on failure", not os.path.exists(os.path.join(tmp, "x.json")))
    print("SELF-TEST FAILED (%d)" % len(FAILS) if FAILS else "SELF-TEST PASSED")
    return 1 if FAILS else 0

if __name__ == "__main__":
    sys.exit(main())

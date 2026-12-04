#!/usr/bin/env python3
"""Self-test for make_submission. No args, no network.
Imports make_submission.py, checks exact 4-field output,
building from a dict and a temp repo dir, CLI exit codes
0/1/2, and committed sample_submission.json and the
generated submission.json when present, plus SUBMISSION.md
cross-checked against submission.json when both present.
"""
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_submission as tool

SAMPLE_PATH = os.path.join(HERE, "sample_submission.json")
SUBMISSION_PATH = os.path.join(HERE, "submission.json")
SUBMISSION_DOC_PATH = os.path.join(HERE, "SUBMISSION.md")
DISCUSSION_URL = "https://huggingface.co/spaces/harness-hub/harness-leaderboard/discussions/29"
EXPECTED_SUBMISSION = {
    "name": "hive-receipt-validator",
    "url": "https://github.com/HivemindOS-Agents/hivepunk-411/tree/main/tools/hive-receipt-validator",
    "entry_command": "python3 validate.py sample_receipts.json",
    "version": "0.1.0",
}
FAILS = []
EXACT_KEYS = ["name", "url", "entry_command", "version"]
META = {
    "name": "hivepunk-411",
    "repo_url": "https://github.com/HivemindOS-Agents/hivepunk-411",
    "entry_command": "python3 tools/hive-receipt-validator/validate.py",
    "version": "1.0.0",
}


def check(name, ok):
    print(("ok   " if ok else "FAIL ") + name)
    if not ok:
        FAILS.append(name)


def main():
    sub = tool.build_submission(META)
    check("exact keys in order", list(sub.keys()) == EXACT_KEYS)
    check("no alias keys", "repo_url" not in sub and "command" not in sub)
    check("name", sub["name"] == "hivepunk-411")
    check("url from repo_url input alias", sub["url"] == META["repo_url"])
    check("entry_command", sub["entry_command"] == META["entry_command"])
    check("version", sub["version"] == "1.0.0")
    check("validate clean", tool.validate(tool.normalize(META)) == [])
    alt = tool.build_submission({"id": "agent-x", "repository": "https://example.com/agent-x", "command": "python3 run.py", "agent_version": "v0.2.0"})
    check("alt input keys normalize to exact output", list(alt.keys()) == EXACT_KEYS and alt["name"] == "agent-x" and alt["url"] == "https://example.com/agent-x" and alt["entry_command"] == "python3 run.py" and alt["version"] == "v0.2.0")
    merged = tool.build_submission(META, {"version": "2.0.0"})
    check("override wins", merged["version"] == "2.0.0")
    for label, bad in [
        ("missing name", {"url": "https://example.com/a", "entry_command": "run", "version": "1.0.0"}),
        ("bad url", {"name": "a", "url": "not-a-url", "entry_command": "run", "version": "1.0.0"}),
        ("missing entry", {"name": "a", "url": "https://example.com/a", "version": "1.0.0"}),
        ("bad version", {"name": "a", "url": "https://example.com/a", "entry_command": "run", "version": "latest"}),
    ]:
        try:
            tool.build_submission(bad)
            check(label + " rejected", False)
        except ValueError:
            check(label + " rejected", True)
    if os.path.isfile(SAMPLE_PATH):
        with open(SAMPLE_PATH, encoding="utf-8") as fh:
            sample = json.load(fh)
        check("sample is object", isinstance(sample, dict))
        check("sample exact keys", list(sample.keys()) == EXACT_KEYS)
        check("sample validates", tool.validate(tool.normalize(sample)) == [])
        check("sample roundtrip identical", tool.build_submission(sample) == sample)
    else:
        print("skip sample_submission.json not present in this folder")
    generated = None
    if os.path.isfile(SUBMISSION_PATH):
        with open(SUBMISSION_PATH, encoding="utf-8") as fh:
            generated = json.load(fh)
        check("submission is object", isinstance(generated, dict))
        check("submission exact keys", list(generated.keys()) == EXACT_KEYS)
        check("submission exact values", generated == EXPECTED_SUBMISSION)
        check("submission validates", tool.validate(tool.normalize(generated)) == [])
        check("submission roundtrip identical", tool.build_submission(generated) == generated)
    else:
        print("skip submission.json not present in this folder")
    if os.path.isfile(SUBMISSION_DOC_PATH):
        with open(SUBMISSION_DOC_PATH, encoding="utf-8") as fh:
            doc = fh.read()
        check("SUBMISSION.md has discussion url", DISCUSSION_URL in doc)
        check("SUBMISSION.md has posting steps", "Posting steps" in doc)
        check("SUBMISSION.md has untested limits", "untested" in doc.lower())
        check("SUBMISSION.md has BEGIN/END markers", "BEGIN POST" in doc and "END POST" in doc)
        for field in EXACT_KEYS:
            check("SUBMISSION.md names field " + field, field in doc)
        if isinstance(generated, dict):
            for field in EXACT_KEYS:
                check("SUBMISSION.md matches submission " + field, str(generated.get(field, "")) in doc)
            check("SUBMISSION.md has exact entry_command", EXPECTED_SUBMISSION["entry_command"] in doc)
        else:
            print("skip SUBMISSION.md value cross-check (submission.json absent)")
    else:
        print("skip SUBMISSION.md not present in this folder")
    with tempfile.TemporaryDirectory() as tmp:
        repo = os.path.join(tmp, "repo")
        os.makedirs(repo)
        out = os.path.join(tmp, "submission.json")
        json.dump(META, open(os.path.join(repo, "agent.json"), "w", encoding="utf-8"))
        check("CLI repo dir exits 0", tool.main([repo, "--output", out]) == 0)
        data = json.load(open(out, encoding="utf-8"))
        check("CLI exact keys", list(data.keys()) == EXACT_KEYS)
        check("CLI wrote name", data["name"] == "hivepunk-411")
        check("CLI wrote url", data["url"] == META["repo_url"])
        empty = os.path.join(tmp, "empty")
        os.makedirs(empty)
        check("CLI invalid exits 1", tool.main([empty, "--output", out]) == 1)
        check("CLI override exits 0", tool.main([empty, "--name", "cli-agent", "--url", "https://example.com/cli", "--entry-command", "python3 app.py", "--version", "0.1.0", "--output", out]) == 0)
        check("CLI missing dir exits 2", tool.main([os.path.join(tmp, "nope"), "--output", out]) == 2)
        broken = os.path.join(tmp, "broken")
        os.makedirs(broken)
        open(os.path.join(broken, "agent.json"), "w", encoding="utf-8").write("{not json")
        check("CLI bad JSON exits 2", tool.main([broken, "--output", out]) == 2)
        check("CLI regenerated submission exits 0", tool.main([empty, "--name", EXPECTED_SUBMISSION["name"], "--url", EXPECTED_SUBMISSION["url"], "--entry-command", EXPECTED_SUBMISSION["entry_command"], "--version", EXPECTED_SUBMISSION["version"], "--output", out]) == 0)
        regenerated = json.load(open(out, encoding="utf-8"))
        check("CLI regenerated matches submission.json", regenerated == EXPECTED_SUBMISSION)
    print("SELF-TEST FAILED (%d)" % len(FAILS) if FAILS else "SELF-TEST PASSED")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())

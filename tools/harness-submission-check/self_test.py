#!/usr/bin/env python3
"""Self-test for harness-submission-check. No args, no network, inline fixtures."""
import json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import check_harness as ch
FAILS = []
def check(name, ok):
    print(("ok   " if ok else "FAIL ") + name)
    if not ok: FAILS.append(name)
def write(folder, name, text):
    p = os.path.join(folder, name)
    with open(p, "w", encoding="utf-8") as fh: fh.write(text)
    return p
def main():
    with tempfile.TemporaryDirectory() as tmp:
        # Valid JSON fixture
        d = os.path.join(tmp, "good_json"); os.makedirs(d)
        write(d, "submission.json", json.dumps({"name": "domyn-demo", "repo_url": "https://github.com/example/domyn-demo", "run_command": "python3 run.py --headless", "license": "MIT"}))
        r = ch.check_folder(d)
        check("valid JSON passes", r["valid"] and r["missing"] == [] and r["fields"]["name"]["value"] == "domyn-demo")
        # Valid README fixture
        d2 = os.path.join(tmp, "good_readme"); os.makedirs(d2)
        write(d2, "README.md", "# My Harness\n\nRepo: https://github.com/example/my-harness\n\n```bash\npython3 -m my_harness --headless\n```\n\nLicensed under MIT.\n")
        r2 = ch.check_folder(d2)
        check("valid README passes", r2["valid"] and r2["fields"]["name"]["value"] == "My Harness" and r2["fields"]["repo_url"]["present"] and r2["fields"]["run_command"]["present"] and r2["fields"]["license"]["value"] == "MIT")
        # Valid YAML fixture (aliases)
        d3 = os.path.join(tmp, "good_yaml"); os.makedirs(d3)
        write(d3, "submission.yaml", "harness_name: yaml-harness\nrepo: https://github.com/example/yaml-harness\nrun: uv run harness --headless\nlicense: Apache-2.0\n")
        r3 = ch.check_folder(d3)
        check("valid YAML aliases pass", r3["valid"] and r3["fields"]["license"]["value"] == "Apache-2.0")
        # Missing fields fixture
        d4 = os.path.join(tmp, "missing"); os.makedirs(d4)
        write(d4, "submission.json", json.dumps({"name": "only-name"}))
        r4 = ch.check_folder(d4)
        check("missing fields reported", not r4["valid"] and set(r4["missing"]) == {"repo_url", "run_command", "license"} and r4["missing"] == r4["missing_fields"])
        # Empty folder
        d5 = os.path.join(tmp, "empty"); os.makedirs(d5)
        r5 = ch.check_folder(d5)
        check("empty folder misses all", r5["missing"] == list(ch.FIELDS))
        # Nested JSON + labelled README mix
        d6 = os.path.join(tmp, "nested"); os.makedirs(d6)
        write(d6, "submission.json", json.dumps({"submission": {"name": "nested", "repo": "https://gitlab.com/a/b", "command": "python3 main.py", "licence": "BSD-3-Clause"}}))
        check("nested JSON aliases pass", ch.check_folder(d6)["valid"])
        # CLI + report round-trip
        out = os.path.join(tmp, "out", "report.json")
        check("CLI valid exits 0", ch.main([d, "--output", out]) == 0)
        loaded = json.load(open(out, encoding="utf-8"))
        check("report round-trip", loaded["tool"] == "harness-submission-check" and loaded["valid"] is True and loaded["checked_at"])
        check("CLI missing exits 1", ch.main([d4, "--output", os.path.join(tmp, "r1.json")]) == 1)
        check("CLI bad folder exits 2", ch.main([os.path.join(tmp, "nope"), "--output", os.path.join(tmp, "r2.json")]) == 2)
        check("CLI --dir exits 0", ch.main(["--dir", d2, "--output", os.path.join(tmp, "r3.json")]) == 0)
    print("SELF-TEST FAILED (%d)" % len(FAILS) if FAILS else "SELF-TEST PASSED")
    return 1 if FAILS else 0
if __name__ == "__main__": sys.exit(main())

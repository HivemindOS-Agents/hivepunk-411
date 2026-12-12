#!/usr/bin/env python3
"""Self-test for hf_dataset_card_lint.py. Run alone from this folder."""
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "hf_dataset_card_lint.py")
FAILURES = []

GOOD_CARD = """---
license: mit
dataset_info:
  features:
  - name: text
    dtype: string
---
# Example Dataset

A short example dataset card.

## Sources

- Collected from the example public archive, listed in the appendix.

## Limitations and unknowns

- Unknown: coverage of dialects not yet measured.
"""

BAD_CARD = """# Bad Dataset

Some text with no license, sources, or limits.
"""

EMPTY_SECTION_CARD = """# Empty Sections

License: apache-2.0

## Sources

## Limitations
"""

BAD_CODES = ["missing_license", "missing_sources", "missing_limits"]


def check(name, cond):
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        FAILURES.append(name)


def run(args, stdin_text=None):
    return subprocess.run([sys.executable, SCRIPT] + args, cwd=HERE,
                          input=stdin_text, capture_output=True, text=True)


def write(path, text):
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


def parse_lines(text):
    return [json.loads(l) for l in text.splitlines() if l.strip()]


def main():
    with tempfile.TemporaryDirectory() as tmp:
        good = os.path.join(tmp, "good.md")
        bad = os.path.join(tmp, "bad.md")
        empty_sec = os.path.join(tmp, "empty_sec.md")
        blank = os.path.join(tmp, "blank.md")
        out = os.path.join(tmp, "findings.jsonl")
        write(good, GOOD_CARD)
        write(bad, BAD_CARD)
        write(empty_sec, EMPTY_SECTION_CARD)
        write(blank, "")

        r = run(["--in", good])
        check("good card exit 0, no findings", r.returncode == 0 and r.stdout == "")
        check("good card summary 0 on stderr", r.stderr.strip() == "summary: 0 finding(s)")

        r = run(["--in", bad])
        rows = parse_lines(r.stdout) if r.returncode == 2 else []
        check("bad card exit 2", r.returncode == 2)
        check("bad card codes exact order", [x.get("code") for x in rows] == BAD_CODES)
        check("bad card summary count", r.stderr.strip() == "summary: 3 finding(s)")
        want_fields = {"code", "line", "message", "section", "severity"}
        check("bad card finding fields exact", all(set(x) == want_fields for x in rows))
        check("bad card sections", [x.get("section") for x in rows] == ["license", "sources", "limits"])
        check("bad card missing lines are 0", all(x.get("line") == 0 for x in rows))
        check("bad card severity error", all(x.get("severity") == "error" for x in rows))
        check("bad card stdout canonical sorted keys", r.stdout == "".join(json.dumps(x, sort_keys=True) + "\n" for x in rows))

        r = run(["--in", bad, "--out", out])
        check("out file exit 2 silent stdout", r.returncode == 2 and r.stdout == "" and r.stderr.strip() == "summary: 3 finding(s)")
        check("out file codes", [x.get("code") for x in parse_lines(open(out, encoding="utf-8").read())] == BAD_CODES)

        r = run(["--in", good, "--out", out])
        check("good out file empty exit 0", r.returncode == 0 and r.stdout == "" and open(out, encoding="utf-8").read() == "")

        r = run(["--in", "-"], stdin_text=GOOD_CARD)
        check("stdin good exit 0", r.returncode == 0 and r.stdout == "" and r.stderr.strip() == "summary: 0 finding(s)")
        r = run(["--in", "-"], stdin_text=BAD_CARD)
        rows = parse_lines(r.stdout) if r.returncode == 2 else []
        check("stdin bad exit 2 codes", r.returncode == 2 and [x.get("code") for x in rows] == BAD_CODES)

        r = run(["--in", empty_sec])
        rows = parse_lines(r.stdout) if r.returncode == 2 else []
        check("empty sections codes", r.returncode == 2 and [x.get("code") for x in rows] == ["empty_sources", "empty_limits"])
        check("empty sections lines point at headings", [x.get("line") for x in rows] == [7, 9])

        r = run(["--in", blank])
        rows = parse_lines(r.stdout) if r.returncode == 2 else []
        check("blank card all four missing", r.returncode == 2 and [x.get("code") for x in rows] == ["missing_title", "missing_license", "missing_sources", "missing_limits"] and r.stderr.strip() == "summary: 4 finding(s)")

        label_card = "# Label Card\n\nLicense: cc0-1.0\n\nSources: example archive.\n\nUnknowns: dialect coverage.\n"
        label = os.path.join(tmp, "label.md")
        write(label, label_card)
        r = run(["--in", label])
        check("label-form card clean", r.returncode == 0 and r.stdout == "")

        r = run(["--in", os.path.join(tmp, "missing.md")])
        check("missing input exit 2 error empty stdout", r.returncode == 2 and r.stdout == "" and r.stderr.startswith("error: "))
        r = run([])
        check("missing flag exit 2 error", r.returncode == 2 and r.stderr.startswith("error: "))

    r = run(["--help"])
    check("help exit 0 and lists flags", r.returncode == 0 and "--in" in r.stdout and "--out" in r.stdout)
    check("real flags found", {"--help", "--in", "--out"} <= set(re.findall(r"--[a-zA-Z][a-zA-Z-]*", r.stdout)))

    schema_path = os.path.join(HERE, "schema.json")
    check("schema.json present", os.path.isfile(schema_path))
    schema = None
    if os.path.isfile(schema_path):
        try:
            schema = json.load(open(schema_path, encoding="utf-8"))
        except ValueError:
            schema = None
        check("schema.json parses as object", isinstance(schema, dict))
    if isinstance(schema, dict):
        want_fields = {"code", "line", "message", "section", "severity"}
        props = schema.get("properties") if isinstance(schema.get("properties"), dict) else {}
        check("schema required fields match finding", set(schema.get("required", [])) == want_fields)
        check("schema property fields match finding", set(props) == want_fields)
        check("schema forbids extra fields", schema.get("additionalProperties") is False)
        check("schema code enum", props.get("code", {}).get("enum") == ["missing_title", "missing_license", "missing_sources", "missing_limits", "empty_license", "empty_sources", "empty_limits"])
        check("schema section enum", props.get("section", {}).get("enum") == ["title", "license", "sources", "limits"])
        check("schema severity enum", props.get("severity", {}).get("enum") == ["error"])
        check("schema line is non-negative integer", props.get("line", {}).get("type") == "integer" and props.get("line", {}).get("minimum") == 0)

    readme = open(os.path.join(HERE, "README.md"), encoding="utf-8").read()
    check("README has commands", "python3 hf_dataset_card_lint.py --help" in readme and "python3 hf_dataset_card_lint.py --in" in readme and "python3 self_test.py" in readme)
    check("README says untested", "untested" in readme.lower())
    flags = set(re.findall(r"--[a-zA-Z][a-zA-Z-]*", readme))
    check("README commands match real CLI flags", flags <= {"--help", "--in", "--out"} and "--in" in flags)
    check("README embeds good sample", "# Example Dataset" in readme and "license: mit" in readme)
    check("README embeds bad sample", "# Bad Dataset" in readme)

    if FAILURES:
        print("SELF-TEST FAILED (%d)" % len(FAILURES))
        return 1
    print("SELF-TEST PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())

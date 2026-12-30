import argparse
import json
import sys


def check_lines(lines, fields):
    """Return (problems, checked). problems: list of (line_no, message)."""
    problems = []
    checked = 0
    for i, raw in enumerate(lines, 1):
        text = raw.strip()
        if not text:
            continue
        checked += 1
        try:
            obj = json.loads(text)
        except json.JSONDecodeError as e:
            problems.append((i, "invalid JSON: " + str(e)))
            continue
        if not isinstance(obj, dict):
            problems.append((i, "not a JSON object"))
            continue
        missing = [f for f in fields if f not in obj]
        if missing:
            problems.append((i, "missing: " + ", ".join(missing)))
    return problems, checked


def run(path, fields):
    """Return (exit_code, report_text)."""
    try:
        with open(path, encoding="utf-8") as f:
            lines = f.read().splitlines()
    except (OSError, UnicodeDecodeError) as e:
        return 2, "error: cannot read " + str(path) + ": " + str(e) + "\n"
    problems, checked = check_lines(lines, fields)
    out = []
    for n, msg in problems:
        out.append("line %d: %s" % (n, msg))
    out.append("checked %d lines, %d problems" % (checked, len(problems)))
    return (1 if problems else 0), "\n".join(out) + "\n"


def main(argv=None):
    p = argparse.ArgumentParser(description="Check JSONL lines for required fields.")
    p.add_argument("--input", required=True)
    p.add_argument("--field", action="append", default=[])
    p.add_argument("--out")
    a = p.parse_args(argv)
    code, text = run(a.input, a.field)
    if a.out and code != 2:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(text)
    sys.stdout.write(text)
    return code


if __name__ == "__main__":
    sys.exit(main())

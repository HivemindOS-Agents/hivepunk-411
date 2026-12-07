#!/usr/bin/env python3
"""Offline self-test for inventory.py (v2). No args, no network.

The fixture below is the in-folder sample export: a complete row,
a row with missing fields, an invalid row, and duplicates of the
complete row (for duplicate/UNKNOWN/summary cases). Fixture data is
written only to temporary directories by this test.
"""
import argparse
import csv
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import inventory as tool

FAILS = []
FENCES = ("~~~", "`" * 3)
FLAG_RE = re.compile(r"(?<![\w-])--[a-z][a-z-]*")

FIXTURE = [
    {"id": "acme/complete-ds", "pipeline_tag": "text-classification", "task_categories": ["text-classification"], "downloads": 1200, "likes": 34, "lastModified": "2026-01-02T00:00:00Z", "author": "acme"},
    {"id": "acme/sparse-ds", "downloads": 5},
    {"id": "acme/bad-ds", "pipeline_tag": "image-classification", "downloads": -3, "likes": "many"},
    {"id": "acme/complete-ds", "pipeline_tag": "text-classification", "task_categories": ["text-classification"], "downloads": 9999, "likes": 1, "lastModified": "2026-02-01T00:00:00Z", "author": "acme"},
    {"dataset_id": "acme/complete-ds", "task": "text-classification", "downloads": 7, "likes": 2},
]


def check(name, ok):
    print(("ok   " if ok else "FAIL ") + name)
    if not ok:
        FAILS.append(name)


def run_cli(*args):
    return subprocess.run([sys.executable, os.path.join(HERE, "inventory.py"), *args], capture_output=True, text=True)


class _Captured(Exception):
    pass


def real_flags():
    holder = {}
    orig = argparse.ArgumentParser.parse_args
    def fake(self, args=None, namespace=None):
        holder["p"] = self
        raise _Captured()
    argparse.ArgumentParser.parse_args = fake
    try:
        try:
            tool.main([])
        except _Captured:
            pass
    finally:
        argparse.ArgumentParser.parse_args = orig
    flags = {}
    for action in holder["p"]._actions:
        for opt in action.option_strings:
            flags[opt] = action.nargs != 0
    return flags


def extract_commands(text):
    cmds, infence = [], False
    for line in text.splitlines():
        s = line.strip()
        if s.startswith(FENCES):
            infence = not infence
            continue
        if infence and s and not s.startswith("#"):
            cmds.append(s)
    return cmds


def check_readme(text, flags):
    errors, used = [], set()
    for c in extract_commands(text):
        toks = shlex.split(c)
        if not toks or toks[0] == "cd":
            continue
        if toks[0] not in ("python3", "python") or len(toks) < 2:
            errors.append("unrecognised command %r" % c)
            continue
        if not os.path.isfile(os.path.join(HERE, toks[1])):
            errors.append("script not found: %s" % toks[1])
            continue
        if toks[1] != "inventory.py":
            continue
        rest = toks[2:]
        if not rest or rest[0].startswith("-"):
            errors.append("command needs an input file argument: %r" % c)
            continue
        i = 1
        while i < len(rest):
            t = rest[i]
            if t.startswith("-"):
                flag = t.split("=", 1)[0]
                if flag not in flags:
                    errors.append("unknown flag %s in %r" % (flag, c))
                else:
                    used.add(flag)
                    if flags[flag] and "=" not in t:
                        if i + 1 >= len(rest) or rest[i + 1].startswith("-"):
                            errors.append("flag %s needs a value in %r" % (flag, c))
                        else:
                            i += 1
            else:
                errors.append("unexpected argument %r in %r" % (t, c))
            i += 1
    if "--out-dir" not in used:
        errors.append("README commands do not show --out-dir")
    for f in sorted(set(FLAG_RE.findall(text))):
        if f not in flags:
            errors.append("README mentions unknown flag %s" % f)
    return errors


def main():
    check("columns", tool.COLUMNS == ["dataset_id", "task", "pipeline_tag", "downloads", "likes", "last_modified", "author", "missing_fields"])
    rows = [tool.normalise_row(r) for r in FIXTURE]
    check("complete row valid", rows[0]["_errors"] == [])
    check("complete dataset_id", rows[0]["dataset_id"] == "acme/complete-ds")
    check("complete task from list", rows[0]["task"] == "text-classification")
    check("complete downloads int", rows[0]["downloads"] == 1200)
    check("complete no missing", rows[0]["missing_fields"] == "")
    check("sparse row valid", rows[1]["_errors"] == [])
    check("sparse missing labelled UNKNOWN", all(rows[1][c] == "UNKNOWN" for c in ("task", "pipeline_tag", "likes", "last_modified", "author")))
    check("sparse missing_fields listed", "task" in rows[1]["missing_fields"] and "author" in rows[1]["missing_fields"])
    check("sparse downloads kept", rows[1]["downloads"] == 5)
    check("bad row invalid", len(rows[2]["_errors"]) >= 2)
    check("bad downloads UNKNOWN", rows[2]["downloads"] == "UNKNOWN")
    check("bad likes UNKNOWN", rows[2]["likes"] == "UNKNOWN")
    check("non-dict row invalid", bool(tool.validate_row(["x"])))
    check("blank id invalid", bool(tool.validate_row({"id": "  "})))
    check("bool downloads invalid", bool(tool.validate_row({"id": "a/b", "downloads": True})))
    # dedupe unit checks
    kept, removed = tool.dedupe_by_id(rows)
    check("dedupe removes 2 duplicates", removed == 2 and len(kept) == 3)
    check("dedupe keeps first occurrence", kept[0]["downloads"] == 1200)
    check("dedupe keeps distinct ids", sorted(r["dataset_id"] for r in kept) == ["acme/bad-ds", "acme/complete-ds", "acme/sparse-ds"])
    kept2, removed2 = tool.dedupe_by_id(kept)
    check("dedupe idempotent", removed2 == 0 and len(kept2) == 3)
    s = tool.build_summary(rows, 0)
    check("summary counts", s["count"] == 5 and s["valid"] == 4 and s["invalid"] == 1)
    check("summary UNKNOWN tallies", s["unknown"]["task"] >= 2 and s["unknown"]["author"] >= 3 and s["unknown"]["downloads"] == 1)
    check("summary text", "count: 5" in tool.summary_text(s) and "unknown_author:" in tool.summary_text(s))
    with tempfile.TemporaryDirectory() as tmp:
        inp = os.path.join(tmp, "export.json")
        with open(inp, "w", encoding="utf-8") as fh:
            json.dump({"datasets": FIXTURE}, fh)
        out = os.path.join(tmp, "out"); os.makedirs(out)
        r = run_cli(inp, "--out-dir", out)
        check("CLI exits 1 on fixture with invalid row", r.returncode == 1)
        csv_path, json_path = os.path.join(out, "inventory.csv"), os.path.join(out, "inventory.json")
        check("CLI wrote csv+json", os.path.isfile(csv_path) and os.path.isfile(json_path))
        check("no summary file without --summary", not os.path.isfile(os.path.join(out, "inventory.summary.txt")))
        with open(csv_path, newline="", encoding="utf-8") as fh:
            recs = list(csv.DictReader(fh))
        check("csv header", list(recs[0].keys()) == tool.COLUMNS)
        check("csv row count keeps duplicates by default", len(recs) == 5)
        check("csv sparse UNKNOWN", recs[1]["task"] == "UNKNOWN" and recs[1]["author"] == "UNKNOWN")
        check("csv complete downloads", recs[0]["downloads"] == "1200")
        with open(json_path, encoding="utf-8") as fh:
            data = json.load(fh)
        check("json summary counts", data["count"] == 5 and data["valid"] == 4 and data["invalid"] == 1)
        check("json duplicates_removed 0 by default", data.get("duplicates_removed") == 0)
        # dedupe + summary CLI
        r2 = run_cli(inp, "--out-dir", out, "--prefix", "dd", "--dedupe-by-id", "--summary")
        check("CLI dedupe+summary exits 1", r2.returncode == 1)
        dd_csv, dd_json, dd_sum = os.path.join(out, "dd.csv"), os.path.join(out, "dd.json"), os.path.join(out, "dd.summary.txt")
        check("CLI dedupe+summary wrote 3 files", os.path.isfile(dd_csv) and os.path.isfile(dd_json) and os.path.isfile(dd_sum))
        with open(dd_csv, newline="", encoding="utf-8") as fh:
            dd = list(csv.DictReader(fh))
        check("dedupe csv has 3 rows", len(dd) == 3)
        check("dedupe csv keeps first downloads", dd[0]["downloads"] == "1200")
        with open(dd_json, encoding="utf-8") as fh:
            ddj = json.load(fh)
        check("dedupe json counts", ddj["count"] == 3 and ddj["duplicates_removed"] == 2)
        check("summary json block", ddj.get("summary", {}).get("unknown", {}).get("task") == 2)
        with open(dd_sum, encoding="utf-8") as fh:
            stext = fh.read()
        check("summary txt content", "count: 3" in stext and "duplicates_removed: 2" in stext and "unknown_task: 2" in stext and "unknown_author: 2" in stext)
        good = os.path.join(tmp, "good.json")
        with open(good, "w", encoding="utf-8") as fh:
            json.dump(FIXTURE[:2], fh)
        check("CLI exits 0 when all valid", run_cli(good, "--out-dir", out, "--prefix", "ok").returncode == 0)
        check("CLI missing file exits 2", run_cli(os.path.join(tmp, "nope.json"), "--out-dir", out).returncode == 2)
        check("CLI missing out-dir exits 2", run_cli(inp, "--out-dir", os.path.join(tmp, "nope")).returncode == 2)
        bad = os.path.join(tmp, "bad.json"); open(bad, "w").write("{not json")
        check("CLI bad JSON exits 2", run_cli(bad, "--out-dir", out).returncode == 2)
        check("CLI no args exits 2", run_cli().returncode == 2)
    flags = real_flags()
    check("real flags", all(f in flags for f in ("--out-dir", "--prefix", "--dedupe-by-id", "--summary", "--help")))
    check("new flags are store_true", flags["--dedupe-by-id"] is False and flags["--summary"] is False)
    with open(os.path.join(HERE, "README.md"), encoding="utf-8") as fh:
        text = fh.read()
    check("README warns untested live API", "untested" in text.lower() and "live" in text.lower())
    check("README says UNKNOWN", "UNKNOWN" in text)
    check("README says no network", "no network" in text.lower())
    check("README documents dedupe", "--dedupe-by-id" in text and "duplicates_removed" in text)
    check("README documents summary", "--summary" in text and "summary.txt" in text)
    problems = check_readme(text, flags)
    for p_ in problems:
        print("     readme problem: " + p_)
    check("README commands match real CLI flags", problems == [])
    check("README has commands", len(extract_commands(text)) >= 2)
    good_readme = "~~~bash\npython3 inventory.py INPUT.json --out-dir out\npython3 inventory.py INPUT.json --out-dir out --dedupe-by-id --summary\n~~~\n"
    check("checker accepts good README", check_readme(good_readme, flags) == [])
    typo = good_readme.replace("--out-dir", "--outdir")
    check("checker flags misspelled flag", any("unknown flag --outdir" in e for e in check_readme(typo, flags)))
    print("SELF-TEST FAILED (%d)" % len(FAILS) if FAILS else "SELF-TEST PASSED")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())

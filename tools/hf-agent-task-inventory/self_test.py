#!/usr/bin/env python3
"""Offline self-test for inventory.py (v4). No args, no network.

Fixture is the in-folder synthetic export written only to temp dirs.
"""
import argparse
import csv
import hashlib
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
    check("columns order", tool.COLUMNS == ["dataset_id", "task", "pipeline_tag", "downloads", "likes",
                                            "last_modified", "author", "missing_fields",
                                            "source_file", "source_sha256"])
    rows = [tool.normalise_row(r) for r in FIXTURE]
    check("complete row valid", rows[0]["_errors"] == [])
    check("complete dataset_id", rows[0]["dataset_id"] == "acme/complete-ds")
    check("complete task from list", rows[0]["task"] == "text-classification")
    check("complete downloads int", rows[0]["downloads"] == 1200)
    check("complete no missing", rows[0]["missing_fields"] == "")
    check("sparse row valid", rows[1]["_errors"] == [])
    check("sparse missing UNKNOWN", all(rows[1][c] == "UNKNOWN" for c in ("task", "pipeline_tag", "likes", "last_modified", "author")))
    check("sparse missing_fields listed", "task" in rows[1]["missing_fields"] and "author" in rows[1]["missing_fields"])
    check("bad row invalid", len(rows[2]["_errors"]) >= 2)
    check("bad downloads UNKNOWN", rows[2]["downloads"] == "UNKNOWN")
    check("bad likes UNKNOWN", rows[2]["likes"] == "UNKNOWN")
    check("non-dict invalid", bool(tool.validate_row(["x"])))
    check("blank id invalid", bool(tool.validate_row({"id": "  "})))
    check("bool downloads invalid", bool(tool.validate_row({"id": "a/b", "downloads": True})))
    kept, removed = tool.dedupe_by_id(rows)
    check("dedupe removes 1 dup", removed == 1 and len(kept) == 3)
    check("dedupe keeps first", kept[0]["downloads"] == 1200)
    s = tool.build_summary(rows, 0)
    check("summary counts", s["count"] == 4 and s["valid"] == 3 and s["invalid"] == 1)
    check("summary UNKNOWN tallies", s["unknown"]["task"] >= 1 and s["unknown"]["downloads"] == 1)
    check("summary fields only", set(s["unknown"]) == set(tool.FIELD_COLUMNS))
    check("summary text", "count: 4" in tool.summary_text(s))
    # v4: filter-task
    filtered = tool.filter_task(rows, "text-classification")
    check("filter keeps only matching task", len(filtered) == 2 and all(r["task"] == "text-classification" for r in filtered))
    check("filter is exact/case-sensitive", tool.filter_task(rows, "Text-Classification") == [] and tool.filter_task(rows, "text") == [])
    check("filter excludes UNKNOWN task", all(r["dataset_id"] == "acme/complete-ds" for r in filtered))
    check("filter no match empties", tool.filter_task(rows, "no-such-task") == [])
    # v4: sort-by
    by_dl = tool.sort_rows(rows, "downloads")
    check("sort downloads desc UNKNOWN last", [r["downloads"] for r in by_dl] == [9999, 1200, 5, "UNKNOWN"])
    by_likes = tool.sort_rows(rows, "likes")
    check("sort likes desc UNKNOWN last", [r["likes"] for r in by_likes] == [34, 1, "UNKNOWN", "UNKNOWN"])
    check("sort likes ties by dataset_id", [r["dataset_id"] for r in by_likes[2:]] == ["acme/bad-ds", "acme/sparse-ds"])
    by_id = tool.sort_rows(rows, "dataset_id")
    check("sort dataset_id asc", [r["dataset_id"] for r in by_id] == ["acme/bad-ds", "acme/complete-ds", "acme/complete-ds", "acme/sparse-ds"])
    check("sort dataset_id stable on ties", by_id[1]["downloads"] == 1200 and by_id[2]["downloads"] == 9999)
    check("sort deterministic", tool.sort_rows(rows, "downloads") == by_dl and tool.sort_rows(rows, "likes") == by_likes)
    try:
        tool.sort_rows(rows, "bogus")
        check("sort bogus raises", False)
    except ValueError:
        check("sort bogus raises", True)
    unk = tool.normalise_row({"downloads": 7})
    check("sort dataset_id UNKNOWN last", tool.sort_rows([rows[0], unk], "dataset_id")[-1]["dataset_id"] == "UNKNOWN")
    with tempfile.TemporaryDirectory() as tmp:
        inp = os.path.join(tmp, "export.json")
        raw = (json.dumps({"datasets": FIXTURE})).encode("utf-8")
        with open(inp, "wb") as fh:
            fh.write(raw)
        want_sha = hashlib.sha256(raw).hexdigest()
        out = os.path.join(tmp, "out"); os.makedirs(out)
        r = run_cli(inp, "--out-dir", out, "--dataset-card")
        check("CLI exits 1 on invalid row", r.returncode == 1)
        csv_path, json_path = os.path.join(out, "inventory.csv"), os.path.join(out, "inventory.json")
        card_path = os.path.join(out, "inventory.dataset-card.md")
        check("CLI wrote csv+json", os.path.isfile(csv_path) and os.path.isfile(json_path))
        check("--dataset-card wrote card", os.path.isfile(card_path))
        with open(csv_path, newline="", encoding="utf-8") as fh:
            recs = list(csv.DictReader(fh))
        check("csv header", list(recs[0].keys()) == tool.COLUMNS)
        check("csv rows keep duplicates", len(recs) == 4)
        check("csv provenance file", all(rec["source_file"] == "export.json" for rec in recs))
        check("csv provenance sha", all(rec["source_sha256"] == want_sha for rec in recs))
        check("csv sparse UNKNOWN", recs[1]["task"] == "UNKNOWN")
        with open(json_path, encoding="utf-8") as fh:
            data = json.load(fh)
        check("json top-level provenance", data["source_file"] == "export.json" and data["source_sha256"] == want_sha)
        check("json row provenance", all(row["source_sha256"] == want_sha for row in data["rows"]))
        check("json counts", data["count"] == 4 and data["valid"] == 3 and data["invalid"] == 1)
        with open(card_path, encoding="utf-8") as fh:
            card = fh.read()
        check("card has rows", "rows: 4" in card)
        check("card has columns", "- source_sha256" in card and "- dataset_id" in card)
        check("card has UNKNOWN tallies", "unknown_downloads: 1" in card)
        check("card has hash", want_sha in card)
        check("card warns untested live", "untested" in card.lower() and "live" in card.lower())
        r2 = run_cli(inp, "--out-dir", out, "--prefix", "dd", "--dedupe-by-id", "--summary")
        check("dedupe+summary exits 1", r2.returncode == 1)
        check("no card without flag", not os.path.isfile(os.path.join(out, "dd.dataset-card.md")))
        with open(os.path.join(out, "dd.csv"), newline="", encoding="utf-8") as fh:
            dd = list(csv.DictReader(fh))
        check("dedupe csv 3 rows", len(dd) == 3)
        check("dedupe csv provenance kept", all(rec["source_sha256"] == want_sha for rec in dd))
        with open(os.path.join(out, "dd.json"), encoding="utf-8") as fh:
            ddj = json.load(fh)
        check("dedupe json dupes", ddj["duplicates_removed"] == 1)
        check("summary block fields only", set(ddj["summary"]["unknown"]) == set(tool.FIELD_COLUMNS))
        # v4 CLI: filter + sort combined
        rf = run_cli(inp, "--out-dir", out, "--prefix", "f", "--filter-task", "text-classification", "--sort-by", "downloads")
        check("filter+sort CLI exits 0", rf.returncode == 0)
        with open(os.path.join(out, "f.json"), encoding="utf-8") as fh:
            fj = json.load(fh)
        check("filter+sort json 2 rows", fj["count"] == 2 and all(row["task"] == "text-classification" for row in fj["rows"]))
        check("filter+sort downloads desc", [row["downloads"] for row in fj["rows"]] == [9999, 1200])
        rs = run_cli(inp, "--out-dir", out, "--prefix", "s", "--sort-by", "dataset_id")
        check("sort-id CLI exits 1", rs.returncode == 1)
        with open(os.path.join(out, "s.csv"), newline="", encoding="utf-8") as fh:
            srecs = list(csv.DictReader(fh))
        check("sort-id csv order UNKNOWN-safe", [rec["dataset_id"] for rec in srecs] == ["acme/bad-ds", "acme/complete-ds", "acme/complete-ds", "acme/sparse-ds"])
        check("sort-by bogus exits 2", run_cli(inp, "--out-dir", out, "--sort-by", "bogus").returncode == 2)
        check("filter empty tag exits 2", run_cli(inp, "--out-dir", out, "--filter-task", "  ").returncode == 2)
        rn = run_cli(inp, "--out-dir", out, "--prefix", "none", "--filter-task", "no-such-task", "--summary")
        check("filter no match exits 0 empty", rn.returncode == 0)
        with open(os.path.join(out, "none.json"), encoding="utf-8") as fh:
            nj = json.load(fh)
        check("filter no match count 0", nj["count"] == 0 and nj["rows"] == [])
        other = os.path.join(tmp, "other.json")
        raw2 = (json.dumps(FIXTURE[:2])).encode("utf-8")
        with open(other, "wb") as fh:
            fh.write(raw2)
        r3 = run_cli(other, "--out-dir", out, "--prefix", "o")
        check("all-valid exits 0", r3.returncode == 0)
        with open(os.path.join(out, "o.json"), encoding="utf-8") as fh:
            oj = json.load(fh)
        check("different input different hash", oj["source_sha256"] == hashlib.sha256(raw2).hexdigest() and oj["source_sha256"] != want_sha)
        check("hash is of bytes not json object", len(oj["source_sha256"]) == 64)
        check("missing file exits 2", run_cli(os.path.join(tmp, "nope.json"), "--out-dir", out).returncode == 2)
        check("missing out-dir exits 2", run_cli(inp, "--out-dir", os.path.join(tmp, "nope")).returncode == 2)
        bad = os.path.join(tmp, "bad.json"); open(bad, "wb").write(b"{not json")
        check("bad JSON exits 2", run_cli(bad, "--out-dir", out).returncode == 2)
        check("no args exits 2", run_cli().returncode == 2)
    flags = real_flags()
    check("real flags", all(f in flags for f in ("--out-dir", "--prefix", "--dedupe-by-id", "--summary", "--dataset-card", "--filter-task", "--sort-by", "--help")))
    check("dataset-card is store_true", flags["--dataset-card"] is False)
    check("filter-task takes a value", flags["--filter-task"] is True)
    check("sort-by takes a value", flags["--sort-by"] is True)
    with open(os.path.join(HERE, "README.md"), encoding="utf-8") as fh:
        text = fh.read()
    check("README warns untested live", "untested" in text.lower() and "live" in text.lower())
    check("README says UNKNOWN", "UNKNOWN" in text)
    check("README says no network", "no network" in text.lower())
    check("README documents provenance", "source_sha256" in text and "source_file" in text)
    check("README documents card", "--dataset-card" in text and "dataset-card.md" in text)
    check("README documents filter-task", "--filter-task" in text and "exact" in text.lower())
    check("README documents sort-by", "--sort-by" in text and "UNKNOWN last" in text)
    problems = check_readme(text, flags)
    for p_ in problems:
        print("     readme problem: " + p_)
    check("README commands match real CLI flags", problems == [])
    check("README has commands", len(extract_commands(text)) >= 2)
    good = "~~~bash\npython3 inventory.py INPUT.json --out-dir out --filter-task text-classification --sort-by downloads\n~~~\n"
    check("checker accepts good README", check_readme(good, flags) == [])
    typo = good.replace("--out-dir", "--outdir")
    check("checker flags misspelled flag", any("unknown flag --outdir" in e for e in check_readme(typo, flags)))
    print("SELF-TEST FAILED (%d)" % len(FAILS) if FAILS else "SELF-TEST PASSED")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())

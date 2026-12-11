#!/usr/bin/env python3
"""Offline self-test for hf-jsonl-normalize family tools.

Covers hf_jsonl_stats.py, hf_jsonl_normalize.py,
hf_jsonl_filter.py and hf_jsonl_merge.py. Builds temp
fixtures, runs the real CLIs, compares exact stdout.
Runnable alone, no network.
"""
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
STATS = os.path.join(HERE, "hf_jsonl_stats.py")
NORM = os.path.join(HERE, "hf_jsonl_normalize.py")
FILTER = os.path.join(HERE, "hf_jsonl_filter.py")
MERGE = os.path.join(HERE, "hf_jsonl_merge.py")
FAILS = []


def row(rid, category="cat", file_count=1, has_self_test=True):
    return {"id": rid, "title": "Title " + rid, "category": category,
            "has_self_test": has_self_test, "file_count": file_count,
            "prompt": "Prompt " + rid, "instruction": "Instruction " + rid}


MIXED = [row("a", "alpha", 0, True), row("b", "beta", 5, False), row("c", "alpha", 3, True)]
EXPECTED_STATS = ('{\n  "categories": {\n    "alpha": 2,\n    "beta": 1\n  },\n'
    '  "file_count": {\n    "max": 5,\n    "min": 0,\n    "sum": 8\n  },\n'
    '  "has_self_test": {\n    "false": 1,\n    "true": 2\n  },\n  "rows": 3\n}\n')
LINE_A = '{"category": "alpha", "file_count": 0, "has_self_test": true, "id": "a", "instruction": "Instruction a", "prompt": "Prompt a", "title": "Title a"}\n'
LINE_B = '{"category": "beta", "file_count": 5, "has_self_test": false, "id": "b", "instruction": "Instruction b", "prompt": "Prompt b", "title": "Title b"}\n'
LINE_C = '{"category": "alpha", "file_count": 3, "has_self_test": true, "id": "c", "instruction": "Instruction c", "prompt": "Prompt c", "title": "Title c"}\n'


def check(name, ok):
    print(("ok   " if ok else "FAIL ") + name)
    if not ok:
        FAILS.append(name)


def run(cli, *extra):
    return subprocess.run([sys.executable, cli] + list(extra), capture_output=True, text=True)


def to_bytes(rows):
    return ("".join(json.dumps(r) + "\n" for r in rows)).encode("utf-8")


def main():
    with tempfile.TemporaryDirectory() as tmp:
        def case(name, data):
            d = os.path.join(tmp, name); os.makedirs(d)
            p = os.path.join(d, "in.jsonl")
            if data is not None:
                open(p, "wb").write(data)
            return p
        p = case("mixed", to_bytes(MIXED))
        r = run(STATS, "--input", p)
        check("stats mixed exact", r.returncode == 0 and r.stderr == "" and r.stdout == EXPECTED_STATS)
        r = run(NORM, "--input", p)
        check("normalize mixed exact canonical", r.returncode == 0 and r.stdout == LINE_A + LINE_B + LINE_C)
        out = os.path.join(tmp, "out.jsonl")
        r = run(NORM, "--input", p, "--out", out)
        check("normalize --out exact", r.returncode == 0 and r.stdout == "" and open(out, encoding="utf-8").read() == LINE_A + LINE_B + LINE_C)
        r = run(FILTER, "--input", p)
        check("filter no flags exact all sorted", r.returncode == 0 and r.stdout == LINE_A + LINE_B + LINE_C)
        r = run(FILTER, "--input", p, "--category", "alpha")
        check("filter category alpha exact", r.returncode == 0 and r.stdout == LINE_A + LINE_C)
        r = run(FILTER, "--input", p, "--category", "beta", "--category", "alpha")
        check("filter repeated category exact", r.returncode == 0 and r.stdout == LINE_A + LINE_B + LINE_C)
        r = run(FILTER, "--input", p, "--has-self-test", "false")
        check("filter has-self-test false exact", r.returncode == 0 and r.stdout == LINE_B)
        r = run(FILTER, "--input", p, "--category", "alpha", "--has-self-test", "false")
        check("filter combined no match exits 1 silent", r.returncode == 1 and r.stdout == "" and r.stderr == "")
        r = run(FILTER, "--input", p, "--category", "gamma")
        check("filter unknown category exits 1 silent", r.returncode == 1 and r.stdout == "" and r.stderr == "")
        p2 = case("reordered", b"\n" + to_bytes(list(reversed(MIXED))))
        r = run(FILTER, "--input", p2, "--category", "alpha")
        check("filter order independent", r.returncode == 0 and r.stdout == LINE_A + LINE_C)
        # merge: two files, ids interleaved in output order
        m1 = case("merge1", to_bytes([MIXED[2], MIXED[0]]))
        m2 = case("merge2", to_bytes([MIXED[1]]))
        r = run(MERGE, "--input", m1, "--input", m2)
        check("merge two files stdout exact canonical", r.returncode == 0 and r.stderr == "" and r.stdout == LINE_A + LINE_B + LINE_C)
        r = run(MERGE, "--input", m2, "--input", m1)
        check("merge input order independent", r.returncode == 0 and r.stdout == LINE_A + LINE_B + LINE_C)
        mout = os.path.join(tmp, "merged.jsonl")
        r = run(MERGE, "--input", m1, "--input", m2, "--out", mout)
        check("merge --out exact", r.returncode == 0 and r.stdout == "" and r.stderr == "" and open(mout, encoding="utf-8").read() == LINE_A + LINE_B + LINE_C)
        # merge: duplicate id across files
        d1 = case("dup_across1", to_bytes([row("a")]))
        d2 = case("dup_across2", to_bytes([row("b"), row("a")]))
        dout = os.path.join(tmp, "dup_out.jsonl")
        r = run(MERGE, "--input", d1, "--input", d2, "--out", dout)
        check("merge duplicate across files exits 2 no stdout no out", r.returncode == 2 and r.stdout == "" and r.stderr.startswith("error:") and "duplicate id: a" in r.stderr and not os.path.exists(dout))
        open(dout, "w", encoding="utf-8").write("sentinel\n")
        r = run(MERGE, "--input", d1, "--input", d2, "--out", dout)
        check("merge duplicate preserves pre-existing --out", r.returncode == 2 and open(dout, encoding="utf-8").read() == "sentinel\n")
        # merge: valid but empty across all inputs
        e1 = case("merge_empty1", b"\n")
        e2 = case("merge_empty2", b"\n\n")
        eout = os.path.join(tmp, "empty_out.jsonl")
        r = run(MERGE, "--input", e1, "--input", e2, "--out", eout)
        check("merge empty exits 1 silent no out", r.returncode == 1 and r.stdout == "" and r.stderr == "" and not os.path.exists(eout))
        # merge: malformed second file, missing file, single input
        g1 = case("merge_good", to_bytes([row("x")]))
        badm = case("merge_bad", b"not json\n")
        r = run(MERGE, "--input", g1, "--input", badm)
        check("merge malformed exits 2 no stdout", r.returncode == 2 and r.stdout == "" and r.stderr.startswith("error:"))
        miss = case("merge_missing", None)
        r = run(MERGE, "--input", g1, "--input", miss)
        check("merge missing input exits 2", r.returncode == 2 and r.stdout == "" and r.stderr.startswith("error:"))
        r = run(MERGE, "--input", g1)
        check("merge single input exits 2", r.returncode == 2 and r.stdout == "" and r.stderr.startswith("error:"))
        p3 = case("empty", b"\n\n")
        for cli, nm in ((STATS, "stats"), (NORM, "normalize"), (FILTER, "filter")):
            r = run(cli, "--input", p3)
            check(nm + " empty exits 1 silent", r.returncode == 1 and r.stdout == "" and r.stderr == "")
        def bad(name, data):
            pp = case(name, data)
            for cli, nm in ((STATS, "stats"), (NORM, "normalize"), (FILTER, "filter")):
                r = run(cli, "--input", pp)
                check(name + " " + nm + " exits 2 no stdout", r.returncode == 2 and r.stdout == "" and r.stderr.startswith("error:"))
            r = run(MERGE, "--input", pp, "--input", g1)
            check(name + " merge exits 2 no stdout", r.returncode == 2 and r.stdout == "" and r.stderr.startswith("error:"))
        bad("bad_json", b"not json\n")
        bad("invalid_utf8", b"\xff\xfe\n")
        r0 = row("a"); del r0["title"]
        bad("missing_field", to_bytes([r0]))
        bad("duplicate_id", to_bytes([row("a"), row("a")]))
        pp = case("missing_input", None)
        r = run(FILTER, "--input", pp)
        check("filter missing input exits 2", r.returncode == 2 and r.stdout == "" and r.stderr.startswith("error:"))
        r = run(FILTER, "--input", p, "--has-self-test", "yes")
        check("filter bad has-self-test choice exits 2", r.returncode == 2 and r.stdout == "")
    ok_schema = False
    try:
        schema = json.loads(open(os.path.join(HERE, "schema.json"), encoding="utf-8").read())
        row_s = schema["$defs"]["row"]
        ok_schema = (set(schema.get("required", [])) == {"categories", "file_count", "has_self_test", "rows"}
                     and set(row_s.get("required", [])) == {"id", "title", "category", "has_self_test", "file_count", "prompt", "instruction"}
                     and row_s.get("additionalProperties") is False)
    except (ValueError, KeyError, TypeError, OSError):
        ok_schema = False
    check("schema.json matches stats and row shape", ok_schema)
    readme = open(os.path.join(HERE, "README.md"), encoding="utf-8").read()
    flags = set(re.findall(r"(?<![\w-])--[a-z][a-z-]*", readme))
    check("README mentions flags", flags == {"--input", "--out", "--category", "--has-self-test"})
    all_help = ""
    for cli in (STATS, NORM, FILTER, MERGE):
        all_help += run(cli, "--help").stdout
    check("every README flag is in help", all(f in all_help for f in flags))
    check("README says untested", "untested" in readme.lower())
    check("README documents exit 1 and exit 2", "- 1 valid-but-empty" in readme and "- 2 malformed" in readme)
    print("SELF-TEST FAILED (%d)" % len(FAILS) if FAILS else "SELF-TEST PASSED")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())

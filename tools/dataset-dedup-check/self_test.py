#!/usr/bin/env python3
"""Self-test for dedup_check.py. Run alone from this folder."""
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "dedup_check.py")
FAILURES = []


def check(name, cond):
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        FAILURES.append(name)


def run(args):
    return subprocess.run([sys.executable, SCRIPT] + args, cwd=HERE, capture_output=True, text=True)


def write(path, text):
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


def parse_lines(r):
    if r.stdout.strip() == "":
        return []
    try:
        return [json.loads(x) for x in r.stdout.splitlines() if x.strip()]
    except ValueError:
        return None


def main():
    with tempfile.TemporaryDirectory() as tmp:
        def p(name):
            return os.path.join(tmp, name)

        # Clean CSV
        write(p("clean.csv"), "id,name\n1,alice\n2,bob\n")
        r = run(["--data", p("clean.csv")])
        check("clean csv exit 0 empty", r.returncode == 0 and r.stdout == "" and "summary: 0" in r.stderr)

        # Exact dupes CSV: lines 2,4,5 same; findings at 4,5 first_line 2
        write(p("dup.csv"), "id,name\n1,alice\n2,bob\n1,alice\n1,alice\n3,carol\n")
        r = run(["--data", p("dup.csv")])
        fs = parse_lines(r)
        check("csv dup exit 2", r.returncode == 2)
        check("csv dup findings lines", fs is not None and [(f["line"], f["first_line"]) for f in fs] == [(4, 2), (5, 2)])
        check("csv dup fields exact", fs is not None and all(set(f) == {"code","line","first_line","key","message","severity"} for f in fs))
        check("csv dup code/severity/key", fs is not None and all(f["code"] == "duplicate_row" and f["severity"] == "error" and f["key"] == ["1", "alice"] for f in fs))
        check("csv dup sorted", fs is not None and [f["line"] for f in fs] == sorted(f["line"] for f in fs))
        check("csv dup summary", "summary: 2" in r.stderr)

        # --key dupes: same id diff name counts; whole-row would not
        r = run(["--data", p("dup.csv"), "--key", "id"])
        fs = parse_lines(r)
        check("key id dup findings", r.returncode == 2 and fs is not None and [(f["line"], f["first_line"], f["key"]) for f in fs] == [(4, 2, ["1"]), (5, 2, ["1"])])
        write(p("key2.csv"), "id,tenant,name\n1,a,x\n1,b,y\n1,a,z\n")
        r = run(["--data", p("key2.csv"), "--key", "id,tenant"])
        fs = parse_lines(r)
        check("key multi dup", r.returncode == 2 and fs is not None and [(f["line"], f["first_line"], f["key"]) for f in fs] == [(4, 2, ["1", "a"])])
        r = run(["--data", p("key2.csv"), "--key", "id,tenant"])  # control clean whole-row distinct lines except key
        check("key multi repeatable exit2", r.returncode == 2)

        # Quoted commas are single cells; dup detection respects them
        write(p("quoted.csv"), 'id,text\n1,"hello, world"\n2,"a,b"\n1,"hello, world"\n1,hello\n')
        r = run(["--data", p("quoted.csv")])
        fs = parse_lines(r)
        check("quoted comma dup", r.returncode == 2 and fs is not None and [(f["line"], f["key"]) for f in fs] == [(4, ["1", "hello, world"])])

        # Header-only and empty JSONL clean; empty CSV is bad
        write(p("header.csv"), "id,name\n")
        r = run(["--data", p("header.csv")])
        check("header-only clean", r.returncode == 0 and r.stdout == "")
        write(p("empty.jsonl"), "\n\n")
        r = run(["--data", p("empty.jsonl")])
        check("empty jsonl clean", r.returncode == 0 and r.stdout == "")
        write(p("empty.csv"), "")
        r = run(["--data", p("empty.csv")])
        check("empty csv exit2", r.returncode == 2 and r.stdout == "" and r.stderr.startswith("error: "))

        # JSONL whole-row: key order irrelevant, values typed (1 vs "1" differ)
        # Fixture note: expected (3,1),(5,1) needs a distinct line 2; the
        # previous 4-line fixture could only yield (2,1),(4,1). Line 2 is
        # now a distinct row, line 3 is the reordered duplicate, line 4
        # is the string-typed non-duplicate, line 5 repeats line 1.
        write(p("d.jsonl"), '{"id": 1, "name": "alice"}\n{"id": 2, "name": "bob"}\n{"name": "alice", "id": 1}\n{"id": "1", "name": "alice"}\n{"id": 1, "name": "alice"}\n')
        r = run(["--data", p("d.jsonl")])
        fs = parse_lines(r)
        check("jsonl whole dup", r.returncode == 2 and fs is not None and [(f["line"], f["first_line"]) for f in fs] == [(3, 1), (5, 1)])
        check("jsonl whole key pairs", fs is not None and fs[0]["key"] == [["id", 1], ["name", "alice"]])
        # JSONL --key, blank line skipped but line numbers preserved
        write(p("k.jsonl"), '{"id": 1, "v": "a"}\n\n{"id": 2, "v": "b"}\n{"id": 1, "v": "c"}\n')
        r = run(["--data", p("k.jsonl"), "--key", "id"])
        fs = parse_lines(r)
        check("jsonl key dup line numbers", r.returncode == 2 and fs is not None and [(f["line"], f["first_line"], f["key"]) for f in fs] == [(4, 1, [1])])
        write(p("clean.jsonl"), '{"id": 1}\n{"id": 2}\n')
        r = run(["--data", p("clean.jsonl")])
        check("jsonl clean", r.returncode == 0 and r.stdout == "")

        # Explicit format overrides extension; auto by content
        write(p("x.txt"), '{"a": 1}\n{"a": 1}\n')
        r = run(["--data", p("x.txt"), "--format", "auto"])
        check("auto jsonl", r.returncode == 2 and parse_lines(r) is not None and len(parse_lines(r)) == 1)
        write(p("weird.jsonl"), "a,b\n1,2\n1,2\n")
        r = run(["--data", p("weird.jsonl"), "--format", "csv"])
        check("explicit csv overrides", r.returncode == 2 and parse_lines(r)[0]["line"] == 3)

        # --out
        out = p("findings.jsonl")
        r = run(["--data", p("dup.csv"), "--out", out])
        data = open(out, encoding="utf-8").read() if os.path.exists(out) else ""
        check("out file exit2 silent stdout", r.returncode == 2 and r.stdout == "" and data.count("duplicate_row") == 2)
        out2 = p("clean_out.jsonl")
        r = run(["--data", p("clean.csv"), "--out", out2])
        check("out clean file empty exit0", r.returncode == 0 and open(out2, encoding="utf-8").read() == "")

        # Bad inputs/args exit 2, empty stdout, error on stderr
        write(p("bad.jsonl"), '{"a": 1}\nnot json\n')
        r = run(["--data", p("bad.jsonl")])
        check("bad jsonl exit2", r.returncode == 2 and r.stdout == "" and r.stderr.startswith("error: "))
        write(p("nonobj.jsonl"), '[1,2]\n')
        r = run(["--data", p("nonobj.jsonl")])
        check("non-object jsonl exit2", r.returncode == 2 and r.stdout == "")
        write(p("wide.csv"), "a,b\n1,2,3\n")
        r = run(["--data", p("wide.csv")])
        check("wide csv exit2", r.returncode == 2 and r.stdout == "")
        r = run(["--data", p("missing.csv")])
        check("missing file exit2", r.returncode == 2 and r.stdout == "" and r.stderr.startswith("error: "))
        r = run([])
        check("missing data arg exit2", r.returncode == 2 and r.stderr.startswith("error: "))
        r = run(["--data", p("clean.csv"), "--format", "yaml"])
        check("bad format exit2", r.returncode == 2 and r.stdout == "")
        r = run(["--data", p("clean.csv"), "--key", "nope"])
        check("bad csv key exit2", r.returncode == 2 and r.stdout == "" and "nope" in r.stderr)
        r = run(["--data", p("clean.jsonl"), "--key", "nope"])
        check("bad jsonl key exit2", r.returncode == 2 and r.stdout == "")
        r = run(["--data", p("clean.csv"), "--key", ""])
        check("empty key exit2", r.returncode == 2 and r.stdout == "")
        r = run(["--data", p("clean.csv"), "--key", "id,id"])
        check("repeated key exit2", r.returncode == 2 and r.stdout == "")
        r = run(["--data", p("clean.csv"), "--bogus"])
        check("unknown flag exit2", r.returncode == 2)

    r = run(["--help"])
    check("help exit0 lists flags", r.returncode == 0 and "--data" in r.stdout and "--format" in r.stdout and "--key" in r.stdout and "--out" in r.stdout)
    real_flags = set(re.findall(r"--[a-zA-Z][a-zA-Z-]*", r.stdout))
    check("real flags found", {"--help", "--data", "--format", "--key", "--out"} <= real_flags)
    readme = open(os.path.join(HERE, "README.md"), encoding="utf-8").read()
    check("README has commands", "python3 dedup_check.py --data" in readme and "python3 dedup_check.py --help" in readme and "python3 self_test.py" in readme)
    check("README says untested", "untested" in readme.lower())
    flags = set(re.findall(r"--[a-zA-Z][a-zA-Z-]*", readme))
    check("README flags match real CLI", flags <= real_flags and "--data" in flags and "--key" in flags)

    if FAILURES:
        print("SELF-TEST FAILED (%d)" % len(FAILURES))
        return 1
    print("SELF-TEST PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())

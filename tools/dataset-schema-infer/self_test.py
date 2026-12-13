#!/usr/bin/env python3
"""Self-test for schema_infer.py. Run alone from this folder."""
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "schema_infer.py")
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


def parse(r):
    try:
        return json.loads(r.stdout)
    except ValueError:
        return None


def fields(obj):
    if not isinstance(obj, dict):
        return None
    return [(f.get("name"), f.get("required"), f.get("type")) for f in obj.get("fields", [])]


def main():
    with tempfile.TemporaryDirectory() as tmp:
        def p(name):
            return os.path.join(tmp, name)

        # Good CSV: int, bool, string, float; all present
        write(p("good.csv"), "id,active,name,score\n1,true,alice,1.5\n2,false,bob,2\n")
        r = run(["--data", p("good.csv")])
        o = parse(r)
        check("good csv exit 0", r.returncode == 0)
        check("good csv fields", fields(o) == [("id", True, "integer"), ("active", True, "boolean"), ("name", True, "string"), ("score", True, "number")])
        check("good csv row_count", isinstance(o, dict) and o.get("row_count") == 2)
        check("good csv top keys exact", isinstance(o, dict) and set(o) == {"fields", "row_count"})
        check("good csv field keys exact", isinstance(o, dict) and all(set(f) == {"name", "required", "type"} for f in o.get("fields", [])))

        # Empty/missing cells: not required, types from non-empty; all-empty column is null
        write(p("sparse.csv"), "id,note,blank\n1,hello,\n2,,\n,world,\n")
        r = run(["--data", p("sparse.csv")])
        o = parse(r)
        check("sparse csv exit 0", r.returncode == 0)
        check("sparse csv fields", fields(o) == [("id", False, "integer"), ("note", False, "string"), ("blank", False, "null")])
        check("sparse csv row_count", isinstance(o, dict) and o.get("row_count") == 3)

        # Quoted commas
        write(p("quoted.csv"), 'id,text\n1,"hello, world"\n2,"a,b,c"\n')
        r = run(["--data", p("quoted.csv")])
        o = parse(r)
        check("quoted csv exit 0 row_count 2", r.returncode == 0 and isinstance(o, dict) and o.get("row_count") == 2)
        check("quoted csv fields", fields(o) == [("id", True, "integer"), ("text", True, "string")])

        # Numeric/bool inference edges: int+float promotes, int+word is string, exponent is number
        write(p("types.csv"), "promote,mixed,exp,neg\n1,x,1e3,-5\n2.5,2,2.5,-6\n")
        r = run(["--data", p("types.csv")])
        check("type promotion", fields(parse(r)) == [("promote", True, "number"), ("mixed", True, "string"), ("exp", True, "number"), ("neg", True, "integer")])

        # Header-only CSV
        write(p("header.csv"), "id,name\n")
        r = run(["--data", p("header.csv")])
        o = parse(r)
        check("header-only exit 0", r.returncode == 0)
        check("header-only fields null not required", fields(o) == [("id", False, "null"), ("name", False, "null")])
        check("header-only row_count 0", isinstance(o, dict) and o.get("row_count") == 0)

        # Good JSONL: native types, missing/null/empty affect required, first-appearance order
        write(p("good.jsonl"), '{"id": 1, "flag": true, "label": "x", "score": 1.5, "maybe": null}\n{"id": 2, "flag": false, "label": "", "extra": 9}\n')
        r = run(["--data", p("good.jsonl")])
        o = parse(r)
        check("good jsonl exit 0", r.returncode == 0)
        check("good jsonl fields", fields(o) == [("id", True, "integer"), ("flag", True, "boolean"), ("label", False, "string"), ("score", False, "number"), ("maybe", False, "null"), ("extra", False, "integer")])
        check("good jsonl row_count", isinstance(o, dict) and o.get("row_count") == 2)

        # JSONL string that looks numeric stays string; zero is present
        write(p("strnum.jsonl"), '{"code": "42", "n": 0}\n{"code": "43", "n": 1}\n')
        r = run(["--data", p("strnum.jsonl")])
        check("jsonl numeric-string and zero", fields(parse(r)) == [("code", True, "string"), ("n", True, "integer")])

        # Empty JSONL
        write(p("empty.jsonl"), "\n\n")
        r = run(["--data", p("empty.jsonl")])
        o = parse(r)
        check("empty jsonl exit 0", r.returncode == 0)
        check("empty jsonl schema", o == {"fields": [], "row_count": 0})

        # Explicit format overrides extension; auto by content
        write(p("data.txt"), '{"a": 1}\n{"a": 2}\n')
        r = run(["--data", p("data.txt"), "--format", "auto"])
        check("auto detects jsonl content", r.returncode == 0 and fields(parse(r)) == [("a", True, "integer")])
        write(p("weird.jsonl"), "a,b\n1,2\n")
        r = run(["--data", p("weird.jsonl"), "--format", "csv"])
        check("explicit csv format overrides ext", r.returncode == 0 and fields(parse(r)) == [("a", True, "integer"), ("b", True, "integer")])

        # --out file
        out = p("schema.json")
        r = run(["--data", p("good.csv"), "--out", out])
        check("out file exit 0 silent stdout", r.returncode == 0 and r.stdout == "")
        check("out file content", json.load(open(out, encoding="utf-8")).get("row_count") == 2)

        # Bad inputs and args: exit 2, error on stderr, empty stdout
        write(p("bad.jsonl"), '{"a": 1}\nnot json\n')
        r = run(["--data", p("bad.jsonl")])
        check("bad jsonl exit 2", r.returncode == 2 and r.stdout == "" and r.stderr.startswith("error: "))
        write(p("nonobj.jsonl"), '[1, 2]\n')
        r = run(["--data", p("nonobj.jsonl")])
        check("non-object jsonl exit 2", r.returncode == 2 and r.stdout == "" and r.stderr.startswith("error: "))
        write(p("nochead.csv"), "")
        r = run(["--data", p("nochead.csv")])
        check("empty csv exit 2", r.returncode == 2 and r.stdout == "" and r.stderr.startswith("error: "))
        write(p("dup.csv"), "a,a\n1,2\n")
        r = run(["--data", p("dup.csv")])
        check("duplicate header exit 2", r.returncode == 2 and r.stdout == "")
        r = run(["--data", p("missing.csv")])
        check("missing file exit 2", r.returncode == 2 and r.stdout == "" and r.stderr.startswith("error: "))
        r = run([])
        check("missing data arg exit 2", r.returncode == 2 and r.stderr.startswith("error: "))
        r = run(["--data", p("good.csv"), "--format", "yaml"])
        check("bad format exit 2", r.returncode == 2 and r.stdout == "")

    r = run(["--help"])
    check("help exit 0 lists flags", r.returncode == 0 and "--data" in r.stdout and "--format" in r.stdout and "--out" in r.stdout)
    real_flags = set(re.findall(r"--[a-zA-Z][a-zA-Z-]*", r.stdout))
    check("real flags found", {"--help", "--data", "--format", "--out"} <= real_flags)

    readme_path = os.path.join(HERE, "README.md")
    readme = open(readme_path, encoding="utf-8").read()
    check("README has commands", "python3 schema_infer.py --data" in readme and "python3 schema_infer.py --help" in readme and "python3 self_test.py" in readme)
    check("README says untested", "untested" in readme.lower())
    flags = set(re.findall(r"--[a-zA-Z][a-zA-Z-]*", readme))
    check("README flags match real CLI", flags <= real_flags and "--data" in flags)

    if FAILURES:
        print("SELF-TEST FAILED (%d)" % len(FAILURES))
        return 1
    print("SELF-TEST PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())

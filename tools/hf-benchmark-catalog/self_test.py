#!/usr/bin/env python3
"""Self-test for hf_benchmark_catalog.py. Run alone from this folder."""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "hf_benchmark_catalog.py")
FAILURES = []


def check(name, cond):
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        FAILURES.append(name)


def run(args, cwd=None):
    return subprocess.run([sys.executable, SCRIPT] + args, cwd=cwd or HERE, capture_output=True, text=True)


def write(path, text):
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


def main():
    rows = [
        {"id": "b2", "title": "Beta", "category": "nlp", "license": "mit", "tasks": [" qa ", "qa", "summarize"], "url": "https://example.org/b2"},
        {"id": "a1", "title": "Alpha", "category": "vision", "license": "apache-2.0", "tasks": ["classify"], "url": "https://example.org/a1"},
        {"id": "b2", "title": "Beta", "category": "nlp", "license": "mit", "tasks": ["summarize", "qa"], "url": "https://example.org/b2"},
    ]
    expected_rows = sorted([
        {"id": "b2", "title": "Beta", "category": "nlp", "license": "mit", "tasks": ["qa", "summarize"], "url": "https://example.org/b2"},
        {"id": "a1", "title": "Alpha", "category": "vision", "license": "apache-2.0", "tasks": ["classify"], "url": "https://example.org/a1"},
    ], key=lambda r: (r["category"], r["id"]))
    expected_text = "".join(json.dumps(r, sort_keys=True) + "\n" for r in expected_rows)
    expected_summary = {"input_count": 3, "output_count": 2, "duplicates_removed": 1, "categories": {"nlp": 1, "vision": 1}, "licenses": {"apache-2.0": 1, "mit": 1}}
    with tempfile.TemporaryDirectory() as tmp:
        inp = os.path.join(tmp, "in.jsonl")
        out = os.path.join(tmp, "out.jsonl")
        summ = os.path.join(tmp, "summary.json")
        write(inp, "".join(json.dumps(r) + "\n" for r in rows))
        r = run(["--in", inp])
        check("jsonl stdout exit 0", r.returncode == 0)
        check("jsonl stdout exact sorted deduped", r.stdout == expected_text)
        check("jsonl stdout no stderr", r.stderr == "")
        r = run(["--in", inp, "--out", out, "--summary", summ])
        check("out and summary exit 0 silent", r.returncode == 0 and r.stdout == "" and r.stderr == "")
        check("out file exact", open(out, encoding="utf-8").read() == expected_text)
        check("summary file exact", json.load(open(summ, encoding="utf-8")) == expected_summary)
        arr = os.path.join(tmp, "in.json")
        write(arr, json.dumps(rows))
        r = run(["--in", arr])
        check("json array same output", r.returncode == 0 and r.stdout == expected_text)
        # Malformed cases: exit 2, error: on stderr, empty stdout, no out created.
        conflict = [rows[0], dict(rows[0], title="Different")]
        cases = {
            "bad json": "{not json\n",
            "missing field": json.dumps({k: v for k, v in rows[0].items() if k != "url"}) + "\n",
            "extra field": json.dumps(dict(rows[0], extra=1)) + "\n",
            "bad url": json.dumps(dict(rows[0], url="example.org")) + "\n",
            "bad tasks": json.dumps(dict(rows[0], tasks="qa")) + "\n",
            "empty task": json.dumps(dict(rows[0], tasks=["  "])) + "\n",
            "conflicting duplicate": "".join(json.dumps(x) + "\n" for x in conflict),
            "empty id": json.dumps(dict(rows[0], id=" " )) + "\n",
        }
        for name, content in cases.items():
            bad = os.path.join(tmp, "bad.jsonl")
            badout = os.path.join(tmp, "bad_out.jsonl")
            if os.path.exists(badout):
                os.remove(badout)
            write(bad, content)
            r = run(["--in", bad, "--out", badout])
            check("malformed %s exit 2 error empty stdout no out" % name, r.returncode == 2 and r.stdout == "" and r.stderr.startswith("error: ") and not os.path.exists(badout))
        r = run(["--in", os.path.join(tmp, "missing.jsonl")])
        check("missing input exit 2", r.returncode == 2 and r.stdout == "" and r.stderr.startswith("error: "))
        r = run([])
        check("missing flag exit 2 error", r.returncode == 2 and r.stderr.startswith("error: "))
        empty = os.path.join(tmp, "empty.jsonl")
        write(empty, "")
        r = run(["--in", empty, "--out", out, "--summary", summ])
        check("empty input valid", r.returncode == 0 and open(out, encoding="utf-8").read() == "" and json.load(open(summ, encoding="utf-8"))["output_count"] == 0)
    r = run(["--help"])
    check("help exit 0 and lists flags", r.returncode == 0 and "--in" in r.stdout and "--out" in r.stdout and "--summary" in r.stdout)
    readme = open(os.path.join(HERE, "README.md"), encoding="utf-8").read()
    check("README has commands", "python3 hf_benchmark_catalog.py --in" in readme and "python3 self_test.py" in readme)
    check("README says untested", "untested" in readme.lower())
    import re
    flags = set(re.findall(r"--[a-zA-Z][a-zA-Z-]*", readme))
    real = {"--help", "--in", "--out", "--summary"}
    check("README commands match real CLI flags", flags <= real and len(flags) >= 1)
    check("real flags found", real <= set(re.findall(r"--[a-zA-Z][a-zA-Z-]*", r.stdout)))
    # Sample file in folder must validate.
    sample = os.path.join(HERE, "sample_benchmarks.jsonl")
    check("sample file present", os.path.isfile(sample))
    sample_stdout = None
    if os.path.isfile(sample):
        r = run(["--in", sample])
        sample_stdout = r.stdout
        check("sample validates", r.returncode == 0 and r.stdout.count("\n") >= 1)
    # schema.json and expected_output.jsonl artifacts in this folder.
    want_fields = {"id", "title", "category", "license", "tasks", "url"}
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
        props = schema.get("properties") if isinstance(schema.get("properties"), dict) else {}
        check("schema required fields match record", set(schema.get("required", [])) == want_fields)
        check("schema property fields match record", set(props) == want_fields)
        check("schema forbids extra fields", schema.get("additionalProperties") is False)
        tasks_schema = props.get("tasks", {})
        url_schema = props.get("url", {})
        check("schema tasks is array of non-empty strings", tasks_schema.get("type") == "array" and isinstance(tasks_schema.get("items"), dict) and tasks_schema["items"].get("type") == "string")
        check("schema url is string with http pattern", url_schema.get("type") == "string" and "https?" in str(url_schema.get("pattern", "")))
        str_ok = all(props.get(f, {}).get("type") == "string" for f in ("id", "title", "category", "license", "url"))
        check("schema other fields are strings", str_ok)
    expected_path = os.path.join(HERE, "expected_output.jsonl")
    check("expected_output.jsonl present", os.path.isfile(expected_path))
    if os.path.isfile(expected_path):
        expected_file = open(expected_path, encoding="utf-8").read()
        check("expected_output matches CLI output for sample", sample_stdout is not None and expected_file == sample_stdout)
        exp_rows = []
        parse_ok = True
        for line in expected_file.splitlines():
            if not line.strip():
                continue
            try:
                exp_rows.append(json.loads(line))
            except ValueError:
                parse_ok = False
        check("expected_output rows parse as JSON", parse_ok and len(exp_rows) >= 1)
        if parse_ok:
            check("expected_output rows have exactly schema fields", all(set(x) == want_fields for x in exp_rows) and all(isinstance(x, dict) for x in exp_rows))
            check("expected_output rows canonical sorted keys", expected_file == "".join(json.dumps(x, sort_keys=True) + "\n" for x in exp_rows))
            check("expected_output rows sorted by category then id", exp_rows == sorted(exp_rows, key=lambda x: (x.get("category", ""), x.get("id", ""))))
            # Feeding expected output back through the CLI is a fixed point.
            with tempfile.TemporaryDirectory() as tmp2:
                exp_in = os.path.join(tmp2, "expected_in.jsonl")
                write(exp_in, expected_file)
                r2 = run(["--in", exp_in])
                check("expected_output revalidates unchanged", r2.returncode == 0 and r2.stdout == expected_file)
    if FAILURES:
        print("SELF-TEST FAILED (%d)" % len(FAILURES))
        return 1
    print("SELF-TEST PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())

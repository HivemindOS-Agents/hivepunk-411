#!/usr/bin/env python3
"""Offline self-test for inventory.py + schema.json + examples/. No args, no network."""
import argparse, csv, hashlib, io, json, os, re, shlex, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import inventory as tool
FAILS = []
FENCES = ("~~~", "`" * 3)
FLAG_RE = re.compile(r"(?<![\w-])--[a-z][a-z-]*")
PLACEHOLDER_SHA = "0" * 64
EXPECTED_CSV = (
    "dataset_id,task,pipeline_tag,downloads,likes,last_modified,author,missing_fields,source_file,source_sha256\n"
    "example-org/example-dataset,text-classification,sentiment-analysis,1234,56,2024-01-15T00:00:00.000Z,example-org,,fixture_input.json," + PLACEHOLDER_SHA + "\n"
    "example-org/partial-dataset,text-classification,UNKNOWN,99,UNKNOWN,UNKNOWN,UNKNOWN,pipeline_tag;last_modified;author;likes,fixture_input.json," + PLACEHOLDER_SHA + "\n"
    "example-org/empty-task,UNKNOWN,UNKNOWN,0,0,UNKNOWN,UNKNOWN,task;pipeline_tag;last_modified;author,fixture_input.json," + PLACEHOLDER_SHA + "\n"
)

def check(name, ok):
    print(("ok   " if ok else "FAIL ") + name)
    if not ok: FAILS.append(name)

def run_cli(*a):
    return subprocess.run([sys.executable, os.path.join(HERE, "inventory.py"), *a], capture_output=True, text=True)

class _Cap(Exception): pass

def real_flags():
    holder = {}
    orig = argparse.ArgumentParser.parse_args
    def fake(self, args=None, namespace=None):
        holder["p"] = self; raise _Cap()
    argparse.ArgumentParser.parse_args = fake
    try:
        try: tool.main([])
        except _Cap: pass
    finally: argparse.ArgumentParser.parse_args = orig
    return {o: a.nargs != 0 for a in holder["p"]._actions for o in a.option_strings}

def cmds(text):
    out, inside = [], False
    for line in text.splitlines():
        s = line.strip()
        if s.startswith(FENCES): inside = not inside; continue
        if inside and s and not s.startswith("#"): out.append(s)
    return out

def readme_problems(text, flags):
    errs, used = [], set()
    for c in cmds(text):
        t = shlex.split(c)
        if len(t) < 2 or t[0] not in ("python3", "python"):
            errs.append("unrecognised command %r" % c); continue
        if not os.path.isfile(os.path.join(HERE, t[1])):
            errs.append("script not found: %s" % t[1]); continue
        i, positional = 2, False
        while i < len(t):
            if t[i].startswith("-"):
                f = t[i].split("=", 1)[0]
                if f not in flags: errs.append("unknown flag %s in %r" % (f, c))
                else:
                    used.add(f)
                    if flags[f] and "=" not in t[i]:
                        if i + 1 >= len(t) or t[i+1].startswith("-"): errs.append("flag %s needs value in %r" % (f, c))
                        else: i += 1
            elif not positional:
                positional = True
            else: errs.append("unexpected argument %r in %r" % (t[i], c))
            i += 1
    for f in sorted(set(FLAG_RE.findall(text))):
        if f not in flags: errs.append("README mentions unknown flag %s" % f)
    for f in sorted(flags):
        if f not in ("-h", "--help") and f not in used: errs.append("real flag %s not shown in README command" % f)
    return errs

def valid_example(row):
    if set(row) != set(tool.COLUMNS): return False
    if not isinstance(row["dataset_id"], str) or not row["dataset_id"] or any(c.isspace() for c in row["dataset_id"]): return False
    for c in ("downloads", "likes"):
        if not (row[c] == "UNKNOWN" or (isinstance(row[c], int) and not isinstance(row[c], bool) and row[c] >= 0)): return False
    if not re.fullmatch(r"[0-9a-f]{64}", str(row["source_sha256"])): return False
    if not isinstance(row["missing_fields"], str): return False
    return all(isinstance(row[c], str) and row[c] for c in ("task", "pipeline_tag", "last_modified", "author", "source_file"))

def parse_csv_text(text):
    rows = list(csv.DictReader(io.StringIO(text)))
    for r in rows:
        for c in ("downloads", "likes"):
            if r[c] != "UNKNOWN":
                try: r[c] = int(r[c])
                except ValueError: pass
    return rows

def norm_rows(rows, sha):
    out = []
    for r in rows:
        d = dict(r); d["source_sha256"] = sha; out.append(d)
    return out

def main():
    spath = os.path.join(HERE, "schema.json")
    check("schema.json exists", os.path.isfile(spath))
    try:
        with open(spath, encoding="utf-8") as fh: schema = json.load(fh)
        check("schema parses as JSON object", isinstance(schema, dict))
    except Exception as e:
        print("FAIL schema parses: %s" % e); schema = {}
        check("schema parses", False)
    props = schema.get("properties", {})
    check("schema properties cover all COLUMNS", set(props) == set(tool.COLUMNS))
    check("schema required covers all COLUMNS", set(schema.get("required", [])) == set(tool.COLUMNS))
    check("schema additionalProperties false", schema.get("additionalProperties") is False)
    check("schema each column has description", all(isinstance(props.get(c, {}).get("description"), str) and props[c]["description"] for c in tool.COLUMNS))
    check("schema documents UNKNOWN per column", all("UNKNOWN" in props.get(c, {}).get("description", "") for c in tool.COLUMNS))
    dd = schema.get("data_dictionary", [])
    check("data_dictionary covers all COLUMNS", [d.get("column") for d in dd] == list(tool.COLUMNS))
    check("data_dictionary entries have unknown_code", all("unknown_code" in d and "meaning" in d for d in dd))
    check("schema unknown_codes lists UNKNOWN", any(u.get("code") == "UNKNOWN" for u in schema.get("unknown_codes", [])))
    ex = schema.get("example_row")
    check("example_row present and keys are COLUMNS", isinstance(ex, dict) and set(ex) == set(tool.COLUMNS))
    check("examples[0] equals example_row", schema.get("examples", [None])[0] == ex)
    check("example_row values valid", valid_example(ex) if isinstance(ex, dict) else False)
    check("downloads/likes allow UNKNOWN", all("UNKNOWN" in json.dumps(props.get(c, {})) for c in ("downloads", "likes")))
    check("source_sha256 pattern is 64-hex", "{64}" in props.get("source_sha256", {}).get("pattern", ""))
    row = tool.attach_provenance([tool.normalise_row({"id": "a/b", "task": ["text-classification"], "downloads": 10, "likes": 1, "lastModified": "2024-01-01", "author": "x"})], "export.json", "0"*64)[0]
    plain = {c: row[c] for c in tool.COLUMNS}
    check("normalised row keys are COLUMNS", set(plain) == set(tool.COLUMNS))
    check("normalised row values valid vs schema rules", valid_example(plain))
    check("normalised row missing_fields empty-chain", plain["missing_fields"] == "pipeline_tag")
    bad = tool.attach_provenance([tool.normalise_row({})], "e.json", "0"*64)[0]
    check("empty row missing_fields lists data fields", bad["missing_fields"] == "dataset_id;task;pipeline_tag;last_modified;author;downloads;likes")
    with open(os.path.join(HERE, "README.md"), encoding="utf-8") as fh: text = fh.read()
    check("README documents card", "--dataset-card" in text and "dataset-card.md" in text)
    check("README documents filter-task", "--filter-task" in text)
    check("README documents sort-by", "--sort-by downloads|likes|dataset_id" in text)
    check("README links schema.json", "schema.json" in text)
    check("README links examples/expected_outputs.csv", "examples/expected_outputs.csv" in text)
    check("README links examples/fixture_input.json", "examples/fixture_input.json" in text)
    flags = real_flags()
    check("real flags", all(f in flags for f in ("--filter-task", "--sort-by", "--dedupe-by-id", "--summary", "--dataset-card", "--out-dir", "--prefix")))
    probs = readme_problems(text, flags)
    for p in probs: print("     readme problem: " + p)
    check("README commands match real CLI flags", probs == [])
    check("README has commands", len(cmds(text)) >= 1)
    with tempfile.TemporaryDirectory() as tmp:
        src = os.path.join(tmp, "in.json")
        data = [{"id": "b/b", "task": "text-classification", "downloads": 5, "likes": 1}, {"id": "a/a", "task": "other", "downloads": 99, "likes": 9}, {"id": "c/c", "task": "text-classification"}]
        open(src, "w").write(json.dumps(data))
        r = run_cli(src, "--out-dir", tmp, "--filter-task", "text-classification", "--sort-by", "downloads")
        check("CLI filter+sort exits 0", r.returncode == 0)
        with open(os.path.join(tmp, "inventory.json")) as fh: payload = json.load(fh)
        check("CLI filtered rows", [x["dataset_id"] for x in payload["rows"]] == ["b/b", "c/c"])
        check("CLI rows cover COLUMNS", all(set(x) == set(tool.COLUMNS) for x in payload["rows"]))
        check("CLI provenance matches schema", payload["source_file"] == "in.json" and re.fullmatch(r"[0-9a-f]{64}", payload["source_sha256"]) is not None)
        check("CLI invalid sort-by exits 2", run_cli(src, "--out-dir", tmp, "--sort-by", "nope").returncode == 2)
    exdir = os.path.join(HERE, "examples")
    fixture = os.path.join(exdir, "fixture_input.json")
    exp_json_path = os.path.join(exdir, "expected_outputs.json")
    exp_csv_path = os.path.join(exdir, "expected_outputs.csv")
    check("examples/fixture_input.json exists", os.path.isfile(fixture))
    check("examples/expected_outputs.json exists", os.path.isfile(exp_json_path))
    check("examples/expected_outputs.csv exists", os.path.isfile(exp_csv_path))
    if os.path.isfile(exp_csv_path):
        with open(exp_csv_path, encoding="utf-8", newline="") as fh: committed_csv = fh.read()
        check("committed expected_outputs.csv matches embedded EXPECTED_CSV exactly", committed_csv == EXPECTED_CSV)
        check("committed expected_outputs.csv parses to 3 rows", len(parse_csv_text(committed_csv)) == 3)
    if os.path.isfile(fixture) and os.path.isfile(exp_json_path):
        with open(fixture, "rb") as fh: fixture_bytes = fh.read()
        real_sha = hashlib.sha256(fixture_bytes).hexdigest()
        try:
            fixture_data = json.loads(fixture_bytes.decode("utf-8"))
            check("fixture parses as 3-row list", isinstance(fixture_data, list) and len(fixture_data) == 3)
        except Exception as e:
            print("FAIL fixture parses: %s" % e); check("fixture parses", False)
        with open(exp_json_path, encoding="utf-8") as fh: exp = json.load(fh)
        check("expected json count 3 valid 3 invalid 0", exp.get("count") == 3 and exp.get("valid") == 3 and exp.get("invalid") == 0)
        check("expected json source_file", exp.get("source_file") == "fixture_input.json")
        check("expected json sha is 64-hex", re.fullmatch(r"[0-9a-f]{64}", str(exp.get("source_sha256", ""))) is not None)
        exp_rows = exp.get("rows", [])
        check("expected json rows cover COLUMNS", len(exp_rows) == 3 and all(set(x) == set(tool.COLUMNS) for x in exp_rows))
        check("expected csv (embedded) matches expected json rows", parse_csv_text(EXPECTED_CSV) == exp_rows)
        with tempfile.TemporaryDirectory() as tmp:
            r = run_cli(fixture, "--out-dir", tmp)
            check("fixture CLI run exits 0", r.returncode == 0)
            with open(os.path.join(tmp, "inventory.json"), encoding="utf-8") as fh: actual = json.load(fh)
            check("fixture actual rows match expected rows", norm_rows(actual.get("rows", []), PLACEHOLDER_SHA) == norm_rows(exp_rows, PLACEHOLDER_SHA))
            check("fixture actual sha equals recomputed fixture sha", actual.get("source_sha256") == real_sha)
            check("fixture actual source_file", actual.get("source_file") == "fixture_input.json")
            check("fixture actual counts match expected", actual.get("count") == exp.get("count") and actual.get("valid") == exp.get("valid") and actual.get("invalid") == exp.get("invalid"))
            with open(os.path.join(tmp, "inventory.csv"), encoding="utf-8") as fh: csv_rows = parse_csv_text(fh.read())
            check("fixture generated csv matches expected rows", norm_rows(csv_rows, PLACEHOLDER_SHA) == norm_rows(exp_rows, PLACEHOLDER_SHA))
    print("SELF-TEST FAILED (%d)" % len(FAILS) if FAILS else "SELF-TEST PASSED")
    return 1 if FAILS else 0

if __name__ == "__main__":
    sys.exit(main())

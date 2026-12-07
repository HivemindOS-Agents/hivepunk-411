#!/usr/bin/env python3
"""Offline self-test for inventory.py + schema.json. No args, no network."""
import argparse, json, os, re, shlex, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import inventory as tool
FAILS = []
FENCES = ("~~~", "`" * 3)
FLAG_RE = re.compile(r"(?<![\w-])--[a-z][a-z-]*")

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
        i = 2
        while i < len(t):
            if t[i].startswith("-"):
                f = t[i].split("=", 1)[0]
                if f not in flags: errs.append("unknown flag %s in %r" % (f, c))
                else:
                    used.add(f)
                    if flags[f] and "=" not in t[i]:
                        if i + 1 >= len(t) or t[i+1].startswith("-"): errs.append("flag %s needs value in %r" % (f, c))
                        else: i += 1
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

def main():
    # schema parses and covers all columns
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
    # inventory rows conform to schema columns
    row = tool.attach_provenance([tool.normalise_row({"id": "a/b", "task": ["text-classification"], "downloads": 10, "likes": 1, "lastModified": "2024-01-01", "author": "x"})], "export.json", "0"*64)[0]
    plain = {c: row[c] for c in tool.COLUMNS}
    check("normalised row keys are COLUMNS", set(plain) == set(tool.COLUMNS))
    check("normalised row values valid vs schema rules", valid_example(plain))
    check("normalised row missing_fields empty-chain", plain["missing_fields"] == "pipeline_tag")
    bad = tool.attach_provenance([tool.normalise_row({})], "e.json", "0"*64)[0]
    check("empty row missing_fields lists data fields", bad["missing_fields"] == ";".join(tool.FIELD_COLUMNS))
    # README checks
    with open(os.path.join(HERE, "README.md"), encoding="utf-8") as fh: text = fh.read()
    check("README documents card", "--dataset-card" in text and "dataset-card.md" in text)
    check("README documents filter-task", "--filter-task" in text)
    check("README documents sort-by", "--sort-by downloads|likes|dataset_id" in text)
    check("README links schema.json", "schema.json" in text)
    flags = real_flags()
    check("real flags", all(f in flags for f in ("--filter-task", "--sort-by", "--dedupe-by-id", "--summary", "--dataset-card", "--out-dir", "--prefix")))
    probs = readme_problems(text, flags)
    for p in probs: print("     readme problem: " + p)
    check("README commands match real CLI flags", probs == [])
    check("README has commands", len(cmds(text)) >= 1)
    # CLI smoke: filter + sort on fixture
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
    print("SELF-TEST FAILED (%d)" % len(FAILS) if FAILS else "SELF-TEST PASSED")
    return 1 if FAILS else 0

if __name__ == "__main__":
    sys.exit(main())

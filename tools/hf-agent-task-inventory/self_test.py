#!/usr/bin/env python3
"""Offline self-test for hf-agent-benchmark-export. No network, no args."""
import argparse, hashlib, json, os, re, shlex, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import export as tool

FAILS = []
FLAG_RE = re.compile(r"(?<![\w-])--[a-z][a-z-]*")
RECEIPTS = [{"id": "receipt-a", "sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"},
            {"id": "receipt-b", "sha256": "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"}]


def check(name, ok):
    print(("ok   " if ok else "FAIL ") + name)
    if not ok:
        FAILS.append(name)


def run_cli(*a):
    return subprocess.run([sys.executable, os.path.join(HERE, "export.py"), *a], capture_output=True, text=True)


class _Cap(Exception):
    pass


def real_flags():
    holder = {}
    orig = argparse.ArgumentParser.parse_args
    def fake(self, args=None, namespace=None):
        holder["p"] = self
        raise _Cap()
    argparse.ArgumentParser.parse_args = fake
    try:
        try:
            tool.main([])
        except _Cap:
            pass
    finally:
        argparse.ArgumentParser.parse_args = orig
    return {o: a.nargs != 0 for a in holder["p"]._actions for o in a.option_strings}


def cmds(text):
    out, inside = [], False
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("~~~") or s.startswith("`" * 3):
            inside = not inside
            continue
        if inside and s and not s.startswith("#"):
            out.append(s)
    return out


def main():
    h = hashlib.sha256(json.dumps(RECEIPTS, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    submission = {"name": "demo", "version": "0.1.0", "receipts": RECEIPTS, "receipts_sha256": h}
    expected = [{"id": "receipt-a", "sha256": RECEIPTS[0]["sha256"], "submission": "demo", "version": "0.1.0",
                 "receipts_sha256": h, "receipt_index": 0, "receipt_count": 2},
                {"id": "receipt-b", "sha256": RECEIPTS[1]["sha256"], "submission": "demo", "version": "0.1.0",
                 "receipts_sha256": h, "receipt_index": 1, "receipt_count": 2}]
    check("build_rows matches independent expected rows", tool.build_rows(submission) == expected)
    check("validate_submission accepts fixture", tool.validate_submission(submission) == [])
    with tempfile.TemporaryDirectory() as tmp:
        src = os.path.join(tmp, "submission.json")
        outp = os.path.join(tmp, "dataset.jsonl")
        with open(src, "w") as fh:
            json.dump(submission, fh, sort_keys=True, indent=2)
        r = run_cli("--input", src, "--out", outp)
        check("CLI exits 0", r.returncode == 0)
        with open(outp) as fh:
            lines = fh.read().splitlines()
        rows = [json.loads(x) for x in lines]
        check("row count equals receipt count", len(rows) == 2)
        check("rows equal expected rows in order", rows == expected)
        check("row ids sorted by id", [x["id"] for x in rows] == sorted(x["id"] for x in rows))
        check("hash passthrough on every row", all(x["receipts_sha256"] == h and x["sha256"] for x in rows))
        check("row fields exactly the schema fields", all(set(x) == {"id", "sha256", "submission", "version", "receipts_sha256", "receipt_index", "receipt_count"} for x in rows))
        check("stdout mode equals file mode", run_cli("--input", src).stdout == "".join(json.dumps(x, sort_keys=True) + "\n" for x in expected))
        bad = dict(submission); bad["receipts_sha256"] = "0" * 64
        bp = os.path.join(tmp, "bad.json")
        with open(bp, "w") as fh:
            json.dump(bad, fh)
        check("CLI tampered hash exits 2", run_cli("--input", bp).returncode == 2)
        unsorted = dict(submission); unsorted["receipts"] = list(reversed(RECEIPTS))
        up = os.path.join(tmp, "unsorted.json")
        with open(up, "w") as fh:
            json.dump(unsorted, fh)
        check("CLI unsorted receipts exits 2", run_cli("--input", up).returncode == 2)
        check("CLI missing file exits 2", run_cli("--input", os.path.join(tmp, "nope.json")).returncode == 2)
        check("build_rows raises on tampered hash", _raises(bad))
    sp = os.path.join(HERE, "schema.json")
    check("schema.json present", os.path.isfile(sp))
    if os.path.isfile(sp):
        with open(sp) as fh:
            schema = json.load(fh)
        check("schema fields match row fields", set(schema["properties"]) == set(expected[0]) and set(schema["required"]) == set(expected[0]) and schema["additionalProperties"] is False)
    with open(os.path.join(HERE, "README.md")) as fh:
        text = fh.read()
    flags = real_flags()
    check("real flags found", all(f in flags for f in ("--input", "--out")))
    problems = []
    for c in cmds(text):
        t = shlex.split(c)
        if len(t) < 2 or t[0] not in ("python3", "python") or not os.path.isfile(os.path.join(HERE, t[1])):
            problems.append(c); continue
        i = 2
        while i < len(t):
            if t[i].startswith("-"):
                f = t[i].split("=", 1)[0]
                if f not in flags:
                    problems.append(c)
                elif flags[f] and "=" not in t[i]:
                    i += 1
            i += 1
    for f in set(FLAG_RE.findall(text)):
        if f not in flags:
            problems.append("mentions " + f)
    check("README commands match real CLI flags", problems == [])
    check("README has commands", len(cmds(text)) >= 1)
    check("README says untested", "Untested" in text)
    print("SELF-TEST FAILED (%d)" % len(FAILS) if FAILS else "SELF-TEST PASSED")
    return 1 if FAILS else 0


def _raises(data):
    try:
        tool.build_rows(data)
        return False
    except ValueError:
        return True


if __name__ == "__main__":
    sys.exit(main())

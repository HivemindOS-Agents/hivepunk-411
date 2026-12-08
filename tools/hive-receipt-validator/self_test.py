#!/usr/bin/env python3
"""Offline self-test for hive-receipt-validator.

Covers make_submission.py, validate.py, schema.json, README.md and
SUBMISSION.md. No arguments, no network. Run: python3 self_test.py
"""
import argparse, hashlib, json, os, re, shlex, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_submission as tool

FAILS = []
FENCES = ("~~~", "`" * 3)
FLAG_RE = re.compile(r"(?<![\w-])--[a-z][a-z-]*")
DOCS = ("README.md", "SUBMISSION.md")


def check(name, ok):
    print(("ok   " if ok else "FAIL ") + name)
    if not ok:
        FAILS.append(name)


def run_cli(*a):
    return subprocess.run(
        [sys.executable, os.path.join(HERE, "make_submission.py"), *a],
        capture_output=True, text=True)


class _Cap(Exception):
    pass


def real_flags():
    """Real option strings of make_submission.py's argparse parser."""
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
    """Lines inside fenced code blocks (both fence styles), minus comments."""
    out, inside = [], False
    for line in text.splitlines():
        s = line.strip()
        if s.startswith(FENCES):
            inside = not inside
            continue
        if inside and s and not s.startswith("#"):
            out.append(s)
    return out


def doc_text(name):
    path = os.path.join(HERE, name)
    if not os.path.isfile(path):
        return None
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def doc_problems(flags, names=DOCS):
    """Every fenced command in the docs must use the real script and flags."""
    problems = []
    for name in names:
        text = doc_text(name)
        if text is None:
            continue
        for c in cmds(text):
            t = shlex.split(c)
            if not t or t[0] == "cd":
                continue
            if len(t) < 2 or t[0] not in ("python3", "python"):
                problems.append("%s: unrecognised command %r" % (name, c))
                continue
            if not os.path.isfile(os.path.join(HERE, t[1])):
                problems.append("%s: script not found: %s" % (name, t[1]))
                continue
            i, positional = 2, False
            while i < len(t):
                if t[i].startswith("-"):
                    f = t[i].split("=", 1)[0]
                    if f not in flags:
                        problems.append("%s: unknown flag %s in %r" % (name, f, c))
                    elif flags[f] and "=" not in t[i]:
                        if i + 1 >= len(t) or t[i + 1].startswith("-"):
                            problems.append("%s: flag %s needs value" % (name, f))
                        else:
                            i += 1
                elif not positional:
                    positional = True
                else:
                    problems.append("%s: unexpected argument %r" % (name, t[i]))
                i += 1
        for f in sorted(set(FLAG_RE.findall(text))):
            if f not in flags:
                problems.append("%s: mentions unknown flag %s" % (name, f))
    return problems


def main():
    data = [{"id": "receipt-2",
             "hash": "0xBA7816BF8F01CFEA414140DE5DAE2223B00361A396177A9CB410FF61F20015AD"},
            {"id": "receipt-1",
             "sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"}]
    sub = tool.build_submission(data, "hive-receipt-validator", "0.1.0")
    exp_receipts = [{"id": "receipt-1",
                     "sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"},
                    {"id": "receipt-2",
                     "sha256": "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"}]
    canonical = json.dumps(exp_receipts, sort_keys=True, separators=(",", ":")).encode("utf-8")
    exp_hash = hashlib.sha256(canonical).hexdigest()
    check("receipts sorted and 0x hash normalised", sub["receipts"] == exp_receipts)
    check("receipts_sha256 matches independent canonical hash", sub["receipts_sha256"] == exp_hash)
    check("top-level keys", set(sub) == {"name", "version", "receipts", "receipts_sha256"})
    exp_text = json.dumps({"name": "hive-receipt-validator", "version": "0.1.0",
                           "receipts": exp_receipts, "receipts_sha256": exp_hash},
                          sort_keys=True, indent=2) + "\n"

    for label, bad in [("duplicate id", [{"id": "a", "sha256": "0" * 64},
                                         {"id": "a", "sha256": "1" * 64}]),
                       ("bad sha", [{"id": "a", "sha256": "xyz"}]),
                       ("empty list", []),
                       ("whitespace id", [{"id": "a b", "sha256": "0" * 64}])]:
        try:
            tool.build_submission(bad, "n", "0.1.0")
            ok = False
        except ValueError:
            ok = True
        check("rejects " + label, ok)
    try:
        tool.build_submission(data, "n", "1.0")
        check("rejects bad version", False)
    except ValueError:
        check("rejects bad version", True)

    check("validate_object accepts built submission", tool.validate_object(sub) == [])
    bad_sub = dict(sub)
    bad_sub["receipts_sha256"] = "0" * 64
    check("validate_object rejects wrong receipts_sha256", tool.validate_object(bad_sub) != [])

    with tempfile.TemporaryDirectory() as tmp:
        src = os.path.join(tmp, "receipts.json")
        outp = os.path.join(tmp, "submission.json")
        with open(src, "w", encoding="utf-8") as fh:
            fh.write(json.dumps([exp_receipts[0]]))
        r = run_cli(src, "--out", outp, "--name", "hive-receipt-validator", "--version", "0.1.0")
        check("CLI example exits 0", r.returncode == 0)
        with open(outp, encoding="utf-8") as fh:
            written = fh.read()
        one_hash = hashlib.sha256(
            json.dumps([exp_receipts[0]], sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        exp_one = json.dumps({"name": "hive-receipt-validator", "version": "0.1.0",
                              "receipts": [exp_receipts[0]], "receipts_sha256": one_hash},
                             sort_keys=True, indent=2) + "\n"
        check("CLI example output equals expected output", written == exp_one)
        check("CLI two-receipt build matches expected text",
              json.dumps(sub, sort_keys=True, indent=2) + "\n" == exp_text)
        check("CLI invalid version exits 2", run_cli(src, "--version", "bad").returncode == 2)
        with open(src, "w", encoding="utf-8") as fh:
            fh.write(json.dumps([{"id": "a", "sha256": "nope"}]))
        check("CLI bad receipt exits 2", run_cli(src).returncode == 2)
        check("CLI missing file exits 2", run_cli(os.path.join(tmp, "nope.json")).returncode == 2)

    vpath = os.path.join(HERE, "validate.py")
    spath = os.path.join(HERE, "sample_receipts.json")
    if os.path.isfile(vpath) and os.path.isfile(spath):
        r = subprocess.run([sys.executable, vpath, spath], capture_output=True, text=True)
        check("validate.py accepts sample_receipts.json",
              r.returncode == 0 and r.stdout.strip() == "valid: 2 receipt(s) passed")
    else:
        check("validate.py and sample_receipts.json present", False)

    schema_path = os.path.join(HERE, "schema.json")
    if os.path.isfile(schema_path):
        with open(schema_path, encoding="utf-8") as fh:
            schema = json.load(fh)
        check("schema properties cover submission keys",
              set(schema.get("properties", {})) == set(sub))
        check("schema required covers submission keys",
              set(schema.get("required", [])) == set(sub))
        check("schema additionalProperties false", schema.get("additionalProperties") is False)
        check("schema sha pattern 64-hex",
              "{64}" in schema["properties"]["receipts"]["items"]["properties"]["sha256"]["pattern"])
        check("schema receipts minItems 1", schema["properties"]["receipts"]["minItems"] == 1)
    else:
        check("schema.json present", False)

    text = doc_text("README.md") or ""
    check("README mentions untested", "Untested" in text)
    check("README links schema.json", "schema.json" in text)

    flags = real_flags()
    check("real flags found", all(f in flags for f in ("--out", "--name", "--version")))
    problems = doc_problems(flags)
    for p in problems:
        print("     readme problem: " + p)
    check("README commands match real CLI flags", problems == [])
    check("README has commands", len(cmds(text)) >= 1)
    check("SUBMISSION.md has commands", len(cmds(doc_text("SUBMISSION.md") or "")) >= 1)

    print("SELF-TEST FAILED (%d)" % len(FAILS) if FAILS else "SELF-TEST PASSED")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())

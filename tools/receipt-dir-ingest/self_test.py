#!/usr/bin/env python3
"""Offline self-test for receipt-dir-ingest. No network, no args."""
import argparse, hashlib, json, os, re, shlex, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ingest as tool

FAILS = []
FLAG_RE = re.compile(r"(?<![\w-])--[a-z][a-z-]*")


def check(name, ok):
    print(("ok   " if ok else "FAIL ") + name)
    if not ok:
        FAILS.append(name)


def run_cli(*a):
    return subprocess.run([sys.executable, os.path.join(HERE, "ingest.py"), *a], capture_output=True, text=True)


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
    with tempfile.TemporaryDirectory() as tmp:
        d = os.path.join(tmp, "from_dir")
        os.mkdir(d)
        with open(os.path.join(d, "2026-01-02-beta.json"), "w") as fh:
            json.dump({"id": "receipt-b", "hash": "0xBA7816BF8F01CFEA414140DE5DAE2223B00361A396177A9CB410FF61F20015AD"}, fh)
        with open(os.path.join(d, "2026-01-01-alpha.json"), "w") as fh:
            json.dump({"id": "receipt-a", "sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"}, fh)
        with open(os.path.join(d, "2026-01-03-gamma.json"), "w") as fh:
            json.dump({"id": "receipt-c", "sha256": "zz", "hash": "0x" + "0" * 64}, fh)
        with open(os.path.join(d, "notes.json"), "w") as fh:
            fh.write(json.dumps({"title": "not a receipt"}))
        with open(os.path.join(d, "readme.txt"), "w") as fh:
            fh.write('{"id": "receipt-d", "sha256": "' + "0" * 64 + '"}')
        loaded = tool.load_receipts_from_dir(d)
        exp = [{"id": "receipt-a", "sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"},
               {"id": "receipt-b", "sha256": "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"},
               {"id": "receipt-c", "sha256": "0" * 64}]
        check("load_receipts_from_dir sorted, normalised, skips non-receipts", loaded == exp)
        check("hash fallback when sha256 invalid", tool.normalise_receipt({"id": "x", "sha256": "zz", "hash": "0x" + "1" * 64}) == {"id": "x", "sha256": "1" * 64})
        check("no usable hash rejected", tool.normalise_receipt({"id": "x", "sha256": "zz", "hash": "nope"}) is None)
        outp = os.path.join(tmp, "submission.json")
        r = run_cli("--from-dir", d, "--out", outp, "--name", "receipt-dir-ingest", "--version", "0.1.0")
        check("CLI from-dir exits 0", r.returncode == 0)
        with open(outp) as fh:
            written = fh.read()
        h = hashlib.sha256(json.dumps(exp, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        exp_text = json.dumps({"name": "receipt-dir-ingest", "version": "0.1.0", "receipts": exp, "receipts_sha256": h}, sort_keys=True, indent=2) + "\n"
        check("CLI output byte-for-byte equals independent expected", written == exp_text)
        check("validate_object accepts output", tool.validate_object(json.loads(written)) == [])
        check("CLI missing dir exits 2", run_cli("--from-dir", os.path.join(tmp, "nope")).returncode == 2)
        check("CLI bad version exits 2", run_cli("--from-dir", d, "--version", "bad").returncode == 2)
        empty = os.path.join(tmp, "empty"); os.mkdir(empty)
        check("CLI empty dir exits 2", run_cli("--from-dir", empty).returncode == 2)
        dup = os.path.join(tmp, "dup"); os.mkdir(dup)
        for fn in ("a.json", "b.json"):
            with open(os.path.join(dup, fn), "w") as fh:
                json.dump({"id": "x", "sha256": "0" * 64}, fh)
        check("CLI duplicate id exits 2", run_cli("--from-dir", dup).returncode == 2)
    sp = os.path.join(HERE, "schema.json")
    check("schema.json present", os.path.isfile(sp))
    if os.path.isfile(sp):
        with open(sp) as fh:
            schema = json.load(fh)
        check("schema keys match submission", set(schema["properties"]) == {"name", "version", "receipts", "receipts_sha256"} and schema["additionalProperties"] is False)
    with open(os.path.join(HERE, "README.md")) as fh:
        text = fh.read()
    flags = real_flags()
    check("real flags found", all(f in flags for f in ("--from-dir", "--out", "--name", "--version")))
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


if __name__ == "__main__":
    sys.exit(main())

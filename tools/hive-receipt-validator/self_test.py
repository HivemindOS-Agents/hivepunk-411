#!/usr/bin/env python3
"""Offline self-test for make_submission.py. No args, no network.

Includes a README self-check: every command in README.md is compared
with make_submission.py's real argparse flags, and the README's
make_submission.py commands are run offline in a temp dir.
Also covers validate.py / receipt_schema.json / sample_receipts.json.
"""
import argparse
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
import make_submission as tool
import validate as validator

FAILS = []
FENCES = ("~~~", "`" * 3)
FLAG_RE = re.compile(r"(?<![\w-])--[a-z][a-z-]*")


def check(name, ok):
    print(("ok   " if ok else "FAIL ") + name)
    if not ok:
        FAILS.append(name)


def run_cli(*args):
    return subprocess.run([sys.executable, os.path.join(HERE, "make_submission.py"), *args], capture_output=True, text=True)


def run_validator(*args):
    return subprocess.run([sys.executable, os.path.join(HERE, "validate.py"), *args], capture_output=True, text=True)


# ---- README command self-check -------------------------------------------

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
    parser = holder["p"]
    flags = {}
    for action in parser._actions:
        for opt in action.option_strings:
            flags[opt] = action.nargs != 0
    return flags


def extract_commands(text):
    cmds = []
    infence = False
    for line in text.splitlines():
        s = line.strip()
        if s.startswith(FENCES):
            infence = not infence
            continue
        if infence and s and not s.startswith("#"):
            cmds.append(s)
    return cmds


def check_readme(text, flags, here=HERE):
    errors = []
    used = set()
    for c in extract_commands(text):
        try:
            toks = shlex.split(c)
        except ValueError as exc:
            errors.append("cannot parse command %r: %s" % (c, exc))
            continue
        if not toks or toks[0] == "cd":
            continue
        if toks[0] not in ("python3", "python"):
            errors.append("unrecognised command %r" % c)
            continue
        if len(toks) < 2:
            errors.append("no script in %r" % c)
            continue
        script = toks[1]
        if not os.path.isfile(os.path.join(here, script)):
            errors.append("script not found: %s" % script)
            continue
        if script != "make_submission.py":
            continue
        i = 2
        while i < len(toks):
            t = toks[i]
            if t.startswith("-"):
                flag = t.split("=", 1)[0]
                if flag not in flags:
                    errors.append("unknown flag %s in %r" % (flag, c))
                else:
                    used.add(flag)
                    if flags[flag] and "=" not in t:
                        if i + 1 >= len(toks) or toks[i + 1].startswith("-"):
                            errors.append("flag %s needs a value in %r" % (flag, c))
                        else:
                            i += 1
            else:
                errors.append("unexpected argument %r in %r" % (t, c))
            i += 1
    for f in sorted(set(FLAG_RE.findall(text))):
        if f not in flags:
            errors.append("README mentions unknown flag %s" % f)
    for f in sorted(flags):
        if f in ("-h", "--help"):
            continue
        if f not in used:
            errors.append("real flag %s not shown in any README command" % f)
    return errors


def run_readme_commands(text, tmp):
    out = os.path.join(tmp, "out")
    os.makedirs(out, exist_ok=True)
    codes = []
    for c in extract_commands(text):
        toks = shlex.split(c)
        if len(toks) < 2 or toks[0] not in ("python3", "python") or toks[1] != "make_submission.py":
            continue
        args = []
        for t in toks[2:]:
            if t.startswith("/tmp/out"):
                t = out + t[len("/tmp/out"):]
            args.append(t)
        r = subprocess.run([sys.executable, os.path.join(HERE, "make_submission.py")] + args, capture_output=True, text=True, cwd=HERE)
        codes.append(r.returncode)
    return codes


def readme_checks():
    flags = real_flags()
    check("real flags include name/version/out-dir/validate", all(f in flags for f in ("--name", "--version", "--out-dir", "--validate")))
    with open(os.path.join(HERE, "README.md"), encoding="utf-8") as fh:
        text = fh.read()
    cmds = extract_commands(text)
    check("README has commands", len(cmds) >= 3)
    problems = check_readme(text, flags)
    for p in problems:
        print("     readme problem: " + p)
    check("README commands match real CLI flags", problems == [])
    with tempfile.TemporaryDirectory() as tmp:
        codes = run_readme_commands(text, tmp)
        check("README make_submission commands ran", len(codes) >= 2)
        check("README make_submission commands exit 0", bool(codes) and all(c == 0 for c in codes))
    good = "~~~bash\npython3 make_submission.py --name a --version 0.1.0 --out-dir /tmp/out\npython3 make_submission.py --validate /tmp/out/submission.json\n~~~\n"
    check("checker accepts a good README", check_readme(good, flags) == [])
    typo = good.replace("--version", "--versoin")
    check("checker flags a misspelled flag", any("unknown flag --versoin" in e for e in check_readme(typo, flags)))
    noval = good.replace("--out-dir /tmp/out", "--out-dir")
    check("checker flags a missing value", any("needs a value" in e for e in check_readme(noval, flags)))
    noscript = good + "~~~bash\npython3 nosuch.py --x\n~~~\n"
    check("checker flags a missing script", any("script not found" in e for e in check_readme(noscript, flags)))
    partial = "~~~bash\npython3 make_submission.py --out-dir /tmp/out\n~~~\n"
    check("checker flags undocumented real flag", any("not shown" in e for e in check_readme(partial, flags)))
    prose = good + "Use `--bogus` for fun.\n"
    check("checker flags unknown prose flag", any("README mentions unknown flag --bogus" in e for e in check_readme(prose, flags)))


def validator_checks(tmp):
    schema_path = os.path.join(HERE, "receipt_schema.json")
    check("receipt_schema.json exists", os.path.isfile(schema_path))
    schema = validator.load_schema()
    check("schema required matches real fields", schema.get("required") == ["name", "version", "receipts", "receipts_sha256"])
    check("schema properties match real fields", set(schema.get("properties", {}).keys()) == {"name", "version", "receipts", "receipts_sha256"})
    check("schema receipt keys are id/sha256", set(schema["properties"]["receipts"]["items"]["properties"].keys()) == {"id", "sha256"})
    sample_path = os.path.join(HERE, "sample_receipts.json")
    check("sample_receipts.json exists", os.path.isfile(sample_path))
    with open(sample_path, encoding="utf-8") as fh:
        sample = json.load(fh)
    check("sample is list of 2 receipts", isinstance(sample, list) and len(sample) == 2)
    check("sample receipts validate", validator.validate_receipts_list(sample) == [])
    check("sample receipts match make fields", all(set(r.keys()) == {"id", "sha256"} for r in sample))
    check("sample cli exits 0", run_validator(sample_path).returncode == 0)
    check("sample cli message", "valid: 2 receipt(s) passed" in run_validator(sample_path).stdout)
    obj = tool.build_submission("cli-agent", "0.1.0")
    check("validator accepts generated submission", validator.validate_data(obj) == [])
    tampered = json.loads(json.dumps(obj)); tampered["receipts"][0]["sha256"] = hashlib.sha256(b"other").hexdigest()
    check("validator rejects tampered submission", bool(validator.validate_data(tampered)))
    bad = json.loads(json.dumps(obj)); bad["url"] = "https://example.invalid"
    check("validator rejects stale url field", bool(validator.validate_data(bad)))
    check("validator rejects bad receipt list", bool(validator.validate_receipts_list([{"id": "x", "sha256": "xyz"}])))
    check("validator rejects duplicate ids", bool(validator.validate_receipts_list([sample[0], sample[0]])))
    gen = os.path.join(tmp, "gen_submission.json")
    with open(gen, "w", encoding="utf-8") as fh:
        json.dump(obj, fh)
    check("validator cli on submission exits 0", run_validator(gen).returncode == 0)
    badpath = os.path.join(tmp, "bad_receipts.json")
    with open(badpath, "w", encoding="utf-8") as fh:
        json.dump([{"id": "x", "sha256": "xyz"}], fh)
    check("validator cli invalid exits 1", run_validator(badpath).returncode == 1)
    badjson = os.path.join(tmp, "bad.json")
    open(badjson, "w").write("{not json")
    check("validator cli bad json exits 2", run_validator(badjson).returncode == 2)
    check("validator cli missing file exits 2", run_validator(os.path.join(tmp, "nope.json")).returncode == 2)
    check("validator cli no args exits 2", run_validator().returncode == 2)


def main():
    obj = tool.build_submission("cli-agent", "0.1.0")
    check("build name/version", obj["name"] == "cli-agent" and obj["version"] == "0.1.0")
    check("build receipts hash", obj["receipts_sha256"] == tool.receipts_hash(obj["receipts"]))
    check("valid object passes", tool.validate_object(obj) == [])
    bad = dict(obj); bad["version"] = "1.0"
    check("bad version rejected", bool(tool.validate_object(bad)))
    bad2 = json.loads(json.dumps(obj)); bad2["receipts"][0]["sha256"] = "xyz"
    check("bad receipt sha rejected", bool(tool.validate_object(bad2)))
    bad3 = json.loads(json.dumps(obj)); bad3["extra"] = 1
    check("extra top key rejected", bool(tool.validate_object(bad3)))
    bad4 = json.loads(json.dumps(obj)); bad4["receipts"].append(dict(bad4["receipts"][0]))
    check("duplicate receipt id rejected", bool(tool.validate_object(bad4)))
    tampered = json.loads(json.dumps(obj)); tampered["receipts"][0]["sha256"] = hashlib.sha256(b"other").hexdigest()
    check("tampered receipt hash rejected", bool(tool.validate_object(tampered)))
    with tempfile.TemporaryDirectory() as tmp:
        r = run_cli("--name", "cli-agent", "--version", "0.1.0", "--out-dir", tmp)
        check("CLI exits 0", r.returncode == 0)
        path = os.path.join(tmp, "submission.json")
        check("CLI wrote submission.json", os.path.isfile(path))
        check("CLI output names submission", "submission.json" in r.stdout)
        first = open(path, "rb").read()
        r2 = run_cli("--name", "cli-agent", "--version", "0.1.0", "--out-dir", tmp)
        check("CLI regenerated exits 0", r2.returncode == 0)
        check("regenerated matches first", open(path, "rb").read() == first)
        v = run_cli("--validate", path)
        check("CLI --validate exits 0", v.returncode == 0)
        missing = run_cli("--name", "x", "--version", "0.1.0", "--out-dir", os.path.join(tmp, "nope"))
        check("CLI missing dir exits 2", missing.returncode == 2)
        badver = run_cli("--name", "x", "--version", "nope", "--out-dir", tmp)
        check("CLI bad version exits 2", badver.returncode == 2)
        badjson = os.path.join(tmp, "bad.json")
        open(badjson, "w").write("{not json")
        bj = run_cli("--validate", badjson)
        check("CLI bad JSON exits 2", bj.returncode == 2)
        validator_checks(tmp)
    readme_checks()
    print("SELF-TEST FAILED (%d)" % len(FAILS) if FAILS else "SELF-TEST PASSED")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())

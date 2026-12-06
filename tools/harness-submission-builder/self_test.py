#!/usr/bin/env python3
"""Offline self-test for make_submission.py. No args, no network."""
import argparse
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

FAILS = []
FENCES = ("~~~", "`" * 3)
FLAG_RE = re.compile(r"(?<![\w-])--[a-z][a-z-]*")


def check(name, ok):
    print(("ok   " if ok else "FAIL ") + name)
    if not ok:
        FAILS.append(name)


def run_cli(*args):
    return subprocess.run([sys.executable, os.path.join(HERE, "make_submission.py"), *args], capture_output=True, text=True)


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
    flags = {}
    for action in holder["p"]._actions:
        for opt in action.option_strings:
            flags[opt] = action.nargs != 0
    return flags


def extract_commands(text):
    cmds, infence = [], False
    for line in text.splitlines():
        s = line.strip()
        if s.startswith(FENCES):
            infence = not infence
            continue
        if infence and s and not s.startswith("#"):
            cmds.append(s)
    return cmds


def check_readme(text, flags):
    errors, used = [], set()
    for c in extract_commands(text):
        toks = shlex.split(c)
        if not toks or toks[0] == "cd":
            continue
        if toks[0] not in ("python3", "python") or len(toks) < 2:
            errors.append("unrecognised command %r" % c)
            continue
        if not os.path.isfile(os.path.join(HERE, toks[1])):
            errors.append("script not found: %s" % toks[1])
            continue
        if toks[1] != "make_submission.py":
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
        if f not in ("-h", "--help") and f not in used:
            errors.append("real flag %s not shown in any README command" % f)
    return errors


def main():
    check("required fields list", tool.REQUIRED_FIELDS == ["name", "repo_url", "entry_command", "version", "description", "source_url", "schema_confirmed"])
    for agent in ("zed", "swival"):
        entry = tool.build_entry(agent)
        check("%s entry validates" % agent, tool.validate_entry(entry) == [])
        check("%s entry has all required fields" % agent, all(f in entry for f in tool.REQUIRED_FIELDS))
        check("%s entry fields exactly required" % agent, set(entry.keys()) == set(tool.REQUIRED_FIELDS))
        check("%s entry urls are https" % agent, entry["repo_url"].startswith("https://") and entry["source_url"].startswith("https://"))
        check("%s schema_confirmed is false" % agent, entry["schema_confirmed"] is False)
    zed = tool.build_entry("zed")
    check("zed name/repo", zed["name"] == "Zed" and zed["repo_url"] == "https://github.com/zed-industries/zed")
    swival = tool.build_entry("swival")
    check("swival name", swival["name"] == "Swival")
    missing = dict(zed); del missing["entry_command"]
    check("missing entry_command rejected", any("entry_command" in e for e in tool.validate_entry(missing)))
    badurl = dict(zed); badurl["repo_url"] = "not-a-url"
    check("bad repo_url rejected", bool(tool.validate_entry(badurl)))
    extra = dict(zed); extra["bogus"] = 1
    check("extra field rejected", bool(tool.validate_entry(extra)))
    confirmed = dict(zed); confirmed["schema_confirmed"] = True
    check("schema_confirmed true rejected", any("schema_confirmed" in e for e in tool.validate_entry(confirmed)))
    try:
        tool.build_entry("nope")
        check("unknown agent raises", False)
    except ValueError:
        check("unknown agent raises", True)
    with tempfile.TemporaryDirectory() as tmp:
        sub = os.path.join(tmp, "submissions"); os.makedirs(sub)
        for agent in ("zed", "swival"):
            r = run_cli("--agent", agent, "--out-dir", sub)
            check("CLI %s exits 0" % agent, r.returncode == 0)
            check("CLI %s warns do not submit" % agent, "do not submit" in r.stdout.lower())
        zpath = os.path.join(sub, "zed.json")
        check("CLI wrote submissions/zed.json", os.path.isfile(zpath))
        with open(zpath, encoding="utf-8") as fh:
            written = json.load(fh)
        check("written zed schema_confirmed false", written.get("schema_confirmed") is False)
        v = run_cli("--validate", zpath)
        check("CLI --validate zed exits 0", v.returncode == 0)
        lst = run_cli("--list")
        check("CLI --list shows zed+swival", lst.returncode == 0 and "zed" in lst.stdout and "swival" in lst.stdout)
        check("CLI unknown agent exits 2", run_cli("--agent", "nope", "--out-dir", sub).returncode == 2)
        check("CLI missing out-dir exits 2", run_cli("--agent", "zed", "--out-dir", os.path.join(tmp, "nope")).returncode == 2)
        bad = os.path.join(tmp, "bad.json"); open(bad, "w").write("{not json")
        check("CLI bad JSON exits 2", run_cli("--validate", bad).returncode == 2)
    flags = real_flags()
    check("real flags", all(f in flags for f in ("--agent", "--out-dir", "--validate", "--list")))
    with open(os.path.join(HERE, "README.md"), encoding="utf-8") as fh:
        text = fh.read()
    check("README warns do not submit", "DO NOT SUBMIT" in text)
    check("README says schema_confirmed false", "schema_confirmed:false" in text or "schema_confirmed` is `false" in text)
    check("README says fields unconfirmed", "unconfirmed" in text.lower())
    check("README asks maintainers for schema", "maintainers" in text.lower() and "publish" in text.lower())
    problems = check_readme(text, flags)
    for p_ in problems:
        print("     readme problem: " + p_)
    check("README commands match real CLI flags", problems == [])
    check("README has commands", len(extract_commands(text)) >= 4)
    good = "~~~bash\npython3 make_submission.py --agent zed --out-dir submissions\npython3 make_submission.py --validate submissions/zed.json\npython3 make_submission.py --list\n~~~\n"
    check("checker accepts good README", check_readme(good, flags) == [])
    typo = good.replace("--agent", "--agnet")
    check("checker flags misspelled flag", any("unknown flag --agnet" in e for e in check_readme(typo, flags)))
    print("SELF-TEST FAILED (%d)" % len(FAILS) if FAILS else "SELF-TEST PASSED")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())

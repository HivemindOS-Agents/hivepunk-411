#!/usr/bin/env python3
"""Self-test for beast_config_check.py. Run alone: python3 self_test.py (no network)."""
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "beast_config_check.py")
FAILURES = []


def check(name, cond):
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        FAILURES.append(name)


def run(args):
    return subprocess.run([sys.executable, SCRIPT] + args, cwd=HERE, capture_output=True, text=True)


def parse(r):
    try:
        return json.loads(r.stdout)
    except ValueError:
        return None


GOOD = {"container_runtime": "docker", "build_completed": True,
        "api_endpoint": "https://example.invalid/v1", "model": "example-model",
        "prompt": "fix the failing test"}


def main():
    sys.path.insert(0, HERE)
    import beast_config_check as mod
    ev = mod.evaluate(dict(GOOD))
    check("evaluate good ready", ev["ready"] is True and ev["missing_required"] == [])
    check("evaluate urls", ev["discussion_url"].endswith("/discussions/44") and ev["repo_url"] == "https://github.com/jhughes2112/beast")
    check("evaluate offline untested live", ev["offline"] is True and ev["live_behaviour"] == "untested")
    check("seed optional absent", ev["warnings"] == [] and ev["values"]["seed"] is None)
    ev2 = mod.evaluate({"runtime": "podman", "built": True, "endpoint": "https://x.invalid", "model_name": "m", "prompt": "p", "seed": 42})
    check("aliases ready", ev2["ready"] is True)
    check("seed warning unknown support", any("seed_support_unknown" in w for w in ev2["warnings"]))
    ev3 = mod.evaluate({"container_runtime": "docker"})
    check("missing required listed", ev3["ready"] is False and set(ev3["missing_required"]) == {"build_completed", "api_endpoint", "model", "prompt"})
    check("build false missing", "build_completed" in mod.evaluate(dict(GOOD, build_completed=False))["missing_required"])
    check("bad seed type warning", any("integer" in w for w in mod.evaluate(dict(GOOD, seed="x"))["warnings"]))
    check("text render", "ready: true" in mod.render_text(ev) and "container_runtime" in mod.render_text(ev))
    ex = mod.render_explain(mod.evaluate({}))
    check("explain render guidance", "explain: true" in ex and "container_runtime" in ex and "prompt goes last always" in ex and "missing_required:" in ex)
    check("explain render missing", "required-missing" not in ex and "[missing]" in ex and "ready: false" in ex)

    with tempfile.TemporaryDirectory() as tmp:
        def p(n):
            return os.path.join(tmp, n)
        good = p("config.json")
        with open(good, "w", encoding="utf-8") as fh:
            json.dump(GOOD, fh)
        r = run(["--input", good, "--format", "json"])
        o = parse(r)
        check("cli json good exit0", r.returncode == 0)
        check("cli json good ready", isinstance(o, dict) and o.get("ready") is True and o.get("missing_required") == [])
        check("cli json keys", isinstance(o, dict) and set(o) == {"discussion_url", "repo_url", "offline", "live_behaviour", "fields", "values", "missing_required", "warnings", "ready"})
        check("cli json field names", isinstance(o, dict) and [f["name"] for f in o.get("fields", [])] == ["container_runtime", "build_completed", "api_endpoint", "model", "prompt", "seed"])
        r = run(["--input", good])
        check("cli text good exit0", r.returncode == 0 and "ready: true" in r.stdout and "Beast minimal config" in r.stdout)
        r = run(["--explain"])
        check("explain alone exit0", r.returncode == 0 and "Beast config explain" in r.stdout and "explain: true" in r.stdout and "ready: false" in r.stdout)
        r = run(["--explain", "--format", "json"])
        o = parse(r)
        check("explain json exit0 keys same", r.returncode == 0 and isinstance(o, dict) and o.get("ready") is False and set(o) == {"discussion_url", "repo_url", "offline", "live_behaviour", "fields", "values", "missing_required", "warnings", "ready"})
        r = run(["--explain", "--runtime", "docker"])
        check("explain partial exit0", r.returncode == 0 and "container_runtime [provided]" in r.stdout)
        r = run(["--explain", "--input", p("missing.json")])
        check("explain bad input exit2", r.returncode == 2 and r.stdout == "")
        out = p("out.json")
        r = run(["--runtime", "docker", "--built", "--endpoint", "https://example.invalid", "--model", "m", "--prompt", "p", "--seed", "7", "--format", "json", "--out", out])
        check("flags+out silent stdout", r.returncode == 0 and r.stdout == "" and json.load(open(out)).get("ready") is True)
        bad = p("bad.json")
        with open(bad, "w", encoding="utf-8") as fh:
            json.dump({"container_runtime": "docker"}, fh)
        r = run(["--input", bad, "--format", "json"])
        o = parse(r)
        check("missing exit2 not ready", r.returncode == 2 and isinstance(o, dict) and o.get("ready") is False and "model" in o.get("missing_required", []))
        badseed = p("badseed.json")
        with open(badseed, "w", encoding="utf-8") as fh:
            json.dump(dict(GOOD, seed="nope"), fh)
        r = run(["--input", badseed, "--format", "json"])
        check("bad seed exit2", r.returncode == 2)
        r = run([])
        check("no args exit2", r.returncode == 2 and r.stdout == "" and r.stderr.startswith("error: "))
        r = run(["--input", p("missing.json")])
        check("missing file exit2", r.returncode == 2 and r.stdout == "")
        broken = p("broken.json")
        open(broken, "w").write("{no")
        r = run(["--input", broken])
        check("bad json exit2", r.returncode == 2 and r.stdout == "")
        lst = p("list.json")
        open(lst, "w").write("[1]")
        r = run(["--input", lst])
        check("non-object exit2", r.returncode == 2 and r.stdout == "")
        r = run(["--seed", "notanint", "--model", "m"])
        check("bad --seed exit2", r.returncode == 2 and r.stdout == "")
    r = run(["--help"])
    check("help exit0 lists flags", r.returncode == 0 and "--input" in r.stdout and "--model" in r.stdout and "--prompt" in r.stdout and "--seed" in r.stdout and "--explain" in r.stdout and "--format" in r.stdout and "--out" in r.stdout)
    real = set(re.findall(r"--[a-zA-Z][a-zA-Z-]*", r.stdout))
    check("real flags found", {"--help", "--input", "--runtime", "--built", "--endpoint", "--model", "--prompt", "--seed", "--explain", "--format", "--out"} <= real)
    readme = open(os.path.join(HERE, "README.md"), encoding="utf-8").read()
    check("README commands", "python3 beast_config_check.py --help" in readme and "python3 beast_config_check.py --input" in readme and "python3 beast_config_check.py --runtime" in readme and "python3 beast_config_check.py --explain" in readme and "python3 self_test.py" in readme)
    check("README says untested", "untested" in readme.lower())
    check("README flags match CLI", set(re.findall(r"--[a-zA-Z][a-zA-Z-]*", readme)) <= real)
    check("README names discussion", "harness-leaderboard/discussions/44" in readme)
    check("README prompt-last note", "prompt goes last always" in readme)
    if FAILURES:
        print("SELF-TEST FAILED (%d)" % len(FAILURES))
        return 1
    print("SELF-TEST PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())

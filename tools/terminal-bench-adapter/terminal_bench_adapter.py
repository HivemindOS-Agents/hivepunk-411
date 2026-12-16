#!/usr/bin/env python3
"""Adapter wrapping a CLI agent command for Terminal-Bench/Harbor.

Stdlib only. Builds a command from a template with placeholders
{agent} {model} {dataset} {task} {work_dir} {cost} {python},
then either prints it (--dry-run), simulates it (--mock), or runs
it without a shell. Exit 0 ok, 1 agent failed/not found/timeout,
2 validation error. Template text is operator-supplied config,
not remote instructions; nothing is fetched.
"""
import argparse
import json
import os
import shlex
import subprocess
import sys
import time

# Legacy long-form template (unconfirmed flag names). Kept as a module
# constant because the existing self_test.py builds commands from it.
DEFAULT_TEMPLATE = (
    "harbor run --agent {agent} --model {model} --dataset {dataset} "
    "--task {task} --work-dir {work_dir} --max-trial-cost-usd {cost}"
)
# CLI default: command shown in the terminal-bench-2-1 README
# (core -d/-a/-m also in Harbor docs). Extras are appended separately.
HARBOR_TEMPLATE = "harbor run -d terminal-bench/terminal-bench-2-1 -a {agent} -m {model}"
PLACEHOLDERS = ("agent", "model", "dataset", "task", "work_dir", "cost", "python")


def _template(a):
    t = getattr(a, "template", None)
    if t is None or t == "":
        t = getattr(a, "agent_cmd", "") or ""
    return t


def validate(a):
    errs = []
    if not (a.agent or "").strip():
        errs.append("--agent must be non-empty")
    if not _template(a).strip():
        errs.append("--agent-cmd template must be non-empty")
    if a.cost is not None:
        try:
            c = float(a.cost)
            if c < 0:
                errs.append("--cost must be >= 0")
        except (TypeError, ValueError):
            errs.append("--cost must be a number (got %r)" % a.cost)
    if a.timeout is not None and a.timeout <= 0:
        errs.append("--timeout must be > 0")
    if getattr(a, "task_path", "") and not os.path.exists(a.task_path):
        errs.append("--task-path does not exist: %s" % a.task_path)
    return errs


def build_command(a):
    vals = {
        "agent": a.agent, "model": a.model or "", "dataset": a.dataset or "",
        "task": a.task or "", "work_dir": a.work_dir,
        "cost": ("" if a.cost is None else str(a.cost)), "python": sys.executable,
    }
    text = _template(a)
    for k in PLACEHOLDERS:
        text = text.replace("{%s}" % k, vals[k])
    argv = shlex.split(text)
    unresolved = [t for t in argv if "{" in t or "}" in t]
    for kv in (getattr(a, "ak", None) or []):
        argv += ["--ak", kv]
    for flag, name in (("-k", "k"), ("-n", "n"), ("-e", "e")):
        v = getattr(a, name, None)
        if v not in (None, ""):
            argv += [flag, str(v)]
    return argv, unresolved, vals


def run(a):
    errs = validate(a)
    argv, unresolved, vals = ([], [], {})
    if not errs:
        argv, unresolved, vals = build_command(a)
        if unresolved:
            errs.append("unresolved placeholders in command: %s" % ", ".join(sorted(set(unresolved))))
        if not argv:
            errs.append("built command is empty")
    report = {
        "tool": "terminal-bench-adapter", "mode": ("dry-run" if a.dry_run else "mock" if a.mock else "run"),
        "agent": a.agent, "model": a.model, "dataset": a.dataset, "task": a.task,
        "work_dir": a.work_dir, "cost": a.cost, "command": argv,
        "status": "error" if errs else "ok", "errors": errs,
        "returncode": None, "duration_s": 0.0, "stdout_tail": "", "stderr_tail": "",
    }
    if errs:
        report["exit_code"] = 2
        return report
    if a.dry_run:
        report["status"] = "dry-run"; report["exit_code"] = 0
        return report
    if a.mock:
        report["status"] = "mock-pass"; report["exit_code"] = 0
        report["stdout_tail"] = "mock agent completed (nothing executed)"
        return report
    start = time.time()
    try:
        p = subprocess.run(argv, cwd=a.work_dir, capture_output=True, text=True, timeout=a.timeout)
        report.update(returncode=p.returncode, stdout_tail=p.stdout[-2000:], stderr_tail=p.stderr[-2000:])
        report["status"] = "passed" if p.returncode == 0 else "failed"
        report["exit_code"] = 0 if p.returncode == 0 else 1
    except FileNotFoundError as e:
        report.update(status="failed", errors=[str(e)], exit_code=1, stderr_tail=str(e))
    except subprocess.TimeoutExpired as e:
        report.update(status="failed", errors=["agent timed out after %ss" % a.timeout], exit_code=1,
                      stdout_tail=(e.stdout or "")[-2000:] if isinstance(e.stdout, str) else "",
                      stderr_tail=(e.stderr or "")[-2000:] if isinstance(e.stderr, str) else "")
    report["duration_s"] = round(time.time() - start, 3)
    return report


def emit(report, as_json):
    if as_json:
        print(json.dumps(report, indent=2, sort_keys=True))
    else:
        print("%s mode=%s agent=%s task=%s" % (report["status"].upper(), report["mode"], report["agent"], report["task"]))
        if report["command"]:
            print("command:", shlex.join(report["command"]))
        for e in report["errors"]:
            print("- " + e)
        if report.get("stdout_tail"):
            print(report["stdout_tail"])
        if report.get("stderr_tail"):
            print(report["stderr_tail"], file=sys.stderr)


def main(argv=None):
    p = argparse.ArgumentParser(description="Wrap a CLI agent command for Terminal-Bench/Harbor. Exit 0 ok, 1 agent failed/not found/timeout, 2 validation error.")
    p.add_argument("--agent", default="blufox", help="agent name passed to harbor -a (default: blufox)")
    p.add_argument("--agent-cmd", default=HARBOR_TEMPLATE, help="command template with {agent} {model} {dataset} {task} {work_dir} {cost} {python} placeholders (default: confirmed Harbor command)")
    p.add_argument("--model", default="", help="model as provider/model, passed to -m")
    p.add_argument("--dataset", default="terminal-bench/terminal-bench-2-1", help="dataset placeholder value (default template hardcodes -d terminal-bench/terminal-bench-2-1)")
    p.add_argument("--task", default="", help="task name/path placeholder value")
    p.add_argument("--task-path", default="", help="optional local sample-task path that must exist")
    p.add_argument("--work-dir", default=".", help="working directory for the agent command (default: .)")
    p.add_argument("--cost", default=None, help="cost placeholder value (unused by the default template)")
    p.add_argument("--timeout", type=float, default=None, help="seconds before the command is killed")
    p.add_argument("--ak", action="append", default=[], help="agent key=value, appended as --ak (README-only meaning); repeatable")
    p.add_argument("-k", dest="k", default=None, help="appended as -k (README-only; meaning unconfirmed)")
    p.add_argument("-n", dest="n", default=None, help="appended as -n (README: concurrency)")
    p.add_argument("-e", dest="e", default=None, help="appended as -e (README: sandbox/environment)")
    p.add_argument("--dry-run", action="store_true", help="build and show the command; execute nothing")
    p.add_argument("--mock", action="store_true", help="simulate a passing agent; execute nothing")
    p.add_argument("--json", action="store_true", help="emit a machine-readable JSON report")
    a = p.parse_args(argv)
    a.template = a.agent_cmd
    report = run(a)
    emit(report, a.json)
    return report["exit_code"]


if __name__ == "__main__":
    sys.exit(main())

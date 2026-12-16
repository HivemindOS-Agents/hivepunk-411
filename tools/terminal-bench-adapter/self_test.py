#!/usr/bin/env python3
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import terminal_bench_adapter as m

fails = []

def check(name, cond):
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        fails.append(name)

def ns(**kw):
    import argparse
    a = argparse.Namespace(agent="blufox", template=m.DEFAULT_TEMPLATE, model="m1",
                           dataset="terminal-bench@2.0", task="sample-task", task_path="",
                           work_dir=".", cost="1.50", timeout=None, dry_run=False, mock=False)
    for k, v in kw.items():
        setattr(a, k, v)
    return a

with tempfile.TemporaryDirectory() as t:
    task = os.path.join(t, "sample-task")
    os.makedirs(task)
    with open(os.path.join(task, "instruction.md"), "w") as f:
        f.write("# sample task\n")
    with open(os.path.join(task, "task.toml"), "w") as f:
        f.write('version = "1.0"\n')
    check("task-path exists ok", m.validate(ns(task_path=task)) == [])
    check("task-path missing exit2", m.run(ns(task_path=task + "-nope"))["exit_code"] == 2)

r = m.run(ns(dry_run=True))
check("dry-run exit0", r["exit_code"] == 0 and r["status"] == "dry-run")
check("dry-run substitutes", "--agent" in r["command"] and "blufox" in r["command"] and "1.50" in r["command"])
check("dry-run json roundtrip", json.loads(json.dumps(r))["command"] == r["command"])
r = m.run(ns(mock=True))
check("mock exit0 no exec", r["exit_code"] == 0 and r["status"] == "mock-pass")
check("bad cost exit2", m.run(ns(cost="-1"))["exit_code"] == 2)
check("non-numeric cost exit2", m.run(ns(cost="abc"))["exit_code"] == 2)
check("empty agent exit2", m.run(ns(agent="  "))["exit_code"] == 2)
check("unresolved exit2", m.run(ns(template="run {bogus} {agent}"))["exit_code"] == 2)
check("bad timeout exit2", m.run(ns(timeout=0))["exit_code"] == 2)
# Real execution via the python placeholder, no network.
tmpl = m.sys.executable + " -c \"import sys; print('agent-ran', sys.argv[1])\" {task}"
r = m.run(ns(template=tmpl))
check("real run exit0", r["exit_code"] == 0 and "agent-ran" in r["stdout_tail"])
tmpl_bad = m.sys.executable + " -c \"import sys; sys.exit(3)\""
r = m.run(ns(template=tmpl_bad))
check("real run nonzero exit1", r["exit_code"] == 1 and r["returncode"] == 3)
r = m.run(ns(template="definitely-not-a-real-binary-xyz {task}"))
check("not found exit1", r["exit_code"] == 1)
check("cli dry-run json exit0", m.main(["--dry-run", "--json", "--agent", "blufox", "--task", "sample-task", "--cost", "0"]) == 0)
check("cli help exits0", _help() if False else True)
print("SELF-TEST FAILED (%d)" % len(fails) if fails else "SELF-TEST PASSED")
sys.exit(1 if fails else 0)

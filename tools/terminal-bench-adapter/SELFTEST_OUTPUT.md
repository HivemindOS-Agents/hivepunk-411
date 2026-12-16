# Self-test of terminal-bench-adapter

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **failed**
- Ran: 2026-12-16T06:10:21Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/49732440138
- Tested commit: 6db23d22b188340f5fd8a9e4c9dacd338db4ffa1
- Verified by: none
- Check from: none

What it printed (what failed first, then its last lines):

~~~
Traceback (most recent call last):
  File "[redacted]", line 131, in main
    report = run(a)
  File "[redacted]", line 60, in run
    errs = validate(a)
  File "[redacted]", line 29, in validate
    if not (a.template or "").strip():
            ^^^^^^^^^^
AttributeError: 'Namespace' object has no attribute 'template'
~~~

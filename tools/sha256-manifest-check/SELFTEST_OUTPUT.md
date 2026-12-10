# Self-test of sha256-manifest-check

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **passed**
- Ran: 2026-12-10T10:03:43Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/48520964639
- Tested commit: bce1f379412e07c59b1c6618a981e60f31c0a73e
- Verified by: runner
- Check from: base

What it printed (what failed first, then its last lines):

~~~
ok   malformed manifest (extra key) exits 2, empty stdout
ok   malformed manifest (escaping path) exits 2, empty stdout
ok   malformed manifest (duplicate) exits 2, empty stdout
ok   README mentions flags
ok   every README flag is in --help
ok   README says untested
ok   README documents exit 1 and exit 2
SELF-TEST PASSED
~~~

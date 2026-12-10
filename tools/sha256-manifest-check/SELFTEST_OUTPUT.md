# Self-test of sha256-manifest-check

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **failed**
- Ran: 2026-12-10T01:18:44Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/48447264204
- Tested commit: 9efe295c83fba0baab78d9cceb3aba14e269767f
- Verified by: none
- Check from: none

What it printed (what failed first, then its last lines):

~~~
FAIL clean verify exits 0 with empty output
FAIL tamper exits 1 with exact mismatch row
FAIL missing exits 1 with exact missing row
FAIL extra exits 1 with exact extra row
ok   malformed manifest (extra key) exits 2, empty stdout
ok   malformed manifest (escaping path) exits 2, empty stdout
ok   malformed manifest (duplicate) exits 2, empty stdout
ok   README mentions flags
ok   every README flag is in --help
ok   README says untested
ok   README documents exit 1 and exit 2
SELF-TEST FAILED (5)
~~~

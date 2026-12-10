# Self-test of sha256-manifest-check

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **passed**
- Ran: 2026-12-10T01:51:50Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/48451788946
- Tested commit: f2a55f2acef1938bf4e85960ffa0547cef920e84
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

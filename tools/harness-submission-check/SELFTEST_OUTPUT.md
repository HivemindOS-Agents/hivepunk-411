# Self-test of harness-submission-check

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **passed**
- Ran: 2026-12-04T06:41:02Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/47283194699
- Tested commit: b05732dbf43efe20443d3bdf309593a1f4b6eea3
- Verified by: runner
- Check from: same-change

What it printed (what failed first, then its last lines):

~~~
ok   CLI valid exits 0
ok   report round-trip
wrote /tmp/tmpgsp3d4cp/r1.json (missing: repo_url, run_command, license)
ok   CLI missing exits 1
ok   CLI bad folder exits 2
wrote /tmp/tmpgsp3d4cp/r3.json (missing: none)
ok   CLI --dir exits 0
SELF-TEST PASSED
~~~

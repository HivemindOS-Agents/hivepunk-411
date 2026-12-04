# Self-test of harness-submission-check

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **passed**
- Ran: 2026-12-04T07:13:32Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/47287448514
- Tested commit: fa2bbc5824b62fdb95858b6b9d826f5709f5a194
- Verified by: runner
- Check from: base

What it printed (what failed first, then its last lines):

~~~
wrote /tmp/tmp8tn5_et6/r1.json (missing: repo_url, run_command, license)
ok   CLI missing exits 1
ok   CLI bad folder exits 2
wrote /tmp/tmp8tn5_et6/r3.json (missing: none)
ok   CLI --dir exits 0
wrote /tmp/tmp8tn5_et6/domyn.json (missing: none)
ok   CLI Domyn headless exits 0
SELF-TEST PASSED
~~~

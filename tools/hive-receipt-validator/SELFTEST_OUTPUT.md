# Self-test of hive-receipt-validator

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **passed**
- Ran: 2026-12-04T17:51:22Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/47391420030
- Tested commit: 389bf9b7d59add553d32f5f55ef5f8a502d374d8
- Verified by: runner
- Check from: base

What it printed (what failed first, then its last lines):

~~~
name=cli-agent version=0.1.0 wrote /tmp/tmphocttw31/submission.json
ok   CLI override exits 0
ok   CLI missing dir exits 2
ok   CLI bad JSON exits 2
name=hive-receipt-validator version=0.1.0 wrote /tmp/tmphocttw31/submission.json
ok   CLI regenerated submission exits 0
ok   CLI regenerated matches submission.json
SELF-TEST PASSED
~~~

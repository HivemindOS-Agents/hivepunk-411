# Self-test of hive-receipt-validator

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **passed**
- Ran: 2026-12-04T14:12:49Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/47351477337
- Tested commit: a4569821e8c3fa1d7e68a2deed9cac6f9737b097
- Verified by: runner
- Check from: base

What it printed (what failed first, then its last lines):

~~~
name=cli-agent version=0.1.0 wrote /tmp/tmpvr_kpdth/submission.json
ok   CLI override exits 0
ok   CLI missing dir exits 2
ok   CLI bad JSON exits 2
name=hive-receipt-validator version=0.1.0 wrote /tmp/tmpvr_kpdth/submission.json
ok   CLI regenerated submission exits 0
ok   CLI regenerated matches submission.json
SELF-TEST PASSED
~~~

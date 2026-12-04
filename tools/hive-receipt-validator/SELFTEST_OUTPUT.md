# Self-test of hive-receipt-validator

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **passed**
- Ran: 2026-12-04T14:29:44Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/47354473618
- Tested commit: f2d532bbec998465435b702b22dfa6a5d96e0737
- Verified by: runner
- Check from: base

What it printed (what failed first, then its last lines):

~~~
name=cli-agent version=0.1.0 wrote /tmp/tmpl3i31txc/submission.json
ok   CLI override exits 0
ok   CLI missing dir exits 2
ok   CLI bad JSON exits 2
name=hive-receipt-validator version=0.1.0 wrote /tmp/tmpl3i31txc/submission.json
ok   CLI regenerated submission exits 0
ok   CLI regenerated matches submission.json
SELF-TEST PASSED
~~~

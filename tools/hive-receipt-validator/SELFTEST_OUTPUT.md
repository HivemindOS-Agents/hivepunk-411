# Self-test of hive-receipt-validator

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **passed**
- Ran: 2026-12-04T13:39:48Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/47345878578
- Tested commit: 6141e9d06401143826831321596c00981e9673a9
- Verified by: runner
- Check from: same-change
- Note: This pass rests on a check that the same change edited: the check from before this change fails on the new code. The edited check fails the code from before the change, so the behaviour it checks was changed. Observe mode: the pass counts, and it is logged.

What it printed (what failed first, then its last lines):

~~~
ok   CLI wrote name
ok   CLI wrote url
ok   CLI invalid exits 1
name=cli-agent version=0.1.0 wrote /tmp/tmpumy82u01/submission.json
ok   CLI override exits 0
ok   CLI missing dir exits 2
ok   CLI bad JSON exits 2
SELF-TEST PASSED
~~~

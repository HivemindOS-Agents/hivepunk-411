# Self-test of hive-receipt-validator

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **passed**
- Ran: 2026-12-06T02:13:00Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/47597015722
- Tested commit: fb79aee514620b14f5ea88d7f22565c6c40e7c17
- Verified by: runner
- Check from: same-change
- Note: This pass rests on a check that the same change edited: the check from before this change fails on the new code. The edited check fails the code from before the change, so the behaviour it checks was changed. Observe mode: the pass counts, and it is logged.

What it printed (what failed first, then its last lines):

~~~
ok   CLI output names submission
ok   CLI regenerated exits 0
ok   regenerated matches first
ok   CLI --validate exits 0
ok   CLI missing dir exits 2
ok   CLI bad version exits 2
ok   CLI bad JSON exits 2
SELF-TEST PASSED
~~~

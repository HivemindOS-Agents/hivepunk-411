# Self-test of hive-receipt-validator

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **passed**
- Ran: 2026-12-08T01:06:43Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/47959651578
- Tested commit: b801b3dfeb17b05a49cb7b0671479e157d412394
- Verified by: runner
- Check from: same-change
- Note: This pass rests on a check that the same change edited: the check from before this change fails on the new code. The edited check fails the code from before the change, so the behaviour it checks was changed. Observe mode: the pass counts, and it is logged.

What it printed (what failed first, then its last lines):

~~~
ok   schema sha pattern 64-hex
ok   schema receipts minItems 1
ok   README mentions untested
ok   README links schema.json
ok   real flags found
ok   README commands match real CLI flags
ok   README has commands
SELF-TEST PASSED
~~~

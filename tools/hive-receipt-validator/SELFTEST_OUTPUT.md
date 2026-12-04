# Self-test of hive-receipt-validator

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **passed**
- Ran: 2026-12-04T13:05:59Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/47340359120
- Tested commit: 2d09356aec729bc6a7edeb425913b50a55572d60
- Verified by: runner
- Check from: same-change
- Note: This pass rests on a check that the same change edited: the check from before this change fails on the new code. The edited check fails the code from before the change, so the behaviour it checks was changed. Observe mode: the pass counts, and it is logged.

What it printed (what failed first, then its last lines):

~~~
valid: 1 receipt(s) passed
ok   CLI valid exits 0
invalid hive-valid-001: $: missing required property 'tx_hash'
invalid: 1 of 1 receipt(s) failed
ok   CLI invalid exits 1
ok   CLI missing file exits 2
ok   CLI bad JSON exits 2
SELF-TEST PASSED
~~~

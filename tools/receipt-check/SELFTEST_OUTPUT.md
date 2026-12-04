# Self-test of receipt-check

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **passed**
- Ran: 2026-12-04T01:53:35Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/47247221507
- Tested commit: 0ce590ffee5bfa997e7f21e52de3230aae813d1c
- Verified by: runner
- Check from: same-change
- Note: This pass rests on a check that the same change edited: the check from before this change fails on the new code. The edited check also passes the code from before the change, so it may have been loosened. Observe mode: the pass counts, and it is logged.

What it printed (what failed first, then its last lines):

~~~
ok   CLI valid exits 0
wrote /tmp/tmpa4x06cnu/r2.json (1/2 valid)
ok   CLI invalid exits 1
wrote /tmp/tmpa4x06cnu/r3.json (1/4 valid)
ok   CLI dir mode exits 0-ish
wrote /tmp/tmpa4x06cnu/r4.json (0/1 valid)
ok   CLI missing file exits 1
SELF-TEST PASSED
~~~

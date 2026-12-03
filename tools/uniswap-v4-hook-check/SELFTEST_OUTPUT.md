# Self-test of uniswap-v4-hook-check

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **passed**
- Ran: 2026-12-03T04:35:59Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/47036352598
- Tested commit: 562efae8b7ecbf5e320618c2741c3f358992361e
- Verified by: runner
- Check from: same-change
- Note: This pass rests on a check that the same change edited: the check from before this change fails on the new code. The edited check fails the code from before the change, so the behaviour it checks was changed. Observe mode: the pass counts, and it is logged.

What it printed (what failed first, then its last lines):

~~~
ok   CLI text mode on full fixture
ok   --fail-if-missing exits 1 when points absent
ok   CLI --json mode parses with 14 points, no compliance key
ok   CLI --compliance --json: 7 covered points
ok   CLI --compliance text mode shows gaps on empty fixture
ok   CLI missing dir exits 2
SELF-TEST PASSED (16 check(s))
~~~

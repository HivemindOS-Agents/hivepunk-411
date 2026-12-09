# Self-test of dataset-row-checker

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **passed**
- Ran: 2026-12-09T02:32:32Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/48213858366
- Tested commit: 6872b5196f7c0fa65006e93f4b1b6becebcde558
- Verified by: runner
- Check from: same-change
- Note: This pass rests on a check that the same change edited: the check from before this change fails on the new code. The edited check fails the code from before the change, so the behaviour it checks was changed. Observe mode: the pass counts, and it is logged.

What it printed (what failed first, then its last lines):

~~~
ok   not json line exits 2
ok   empty file exits 2
ok   missing file exits 2
ok   missing --input exits 2
ok   README mentions flags
ok   every README flag is in --help
ok   README says untested
SELF-TEST PASSED
~~~

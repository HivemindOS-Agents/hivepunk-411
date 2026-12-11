# Self-test of hf-jsonl-normalize

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **passed**
- Ran: 2026-12-11T11:18:32Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/48771776787
- Tested commit: 8f83a153c22c881112e4fa66d4d4733c94a24434
- Verified by: runner
- Check from: same-change
- Note: This pass rests on a check that the same change edited: the check from before this change fails on the new code. The edited check fails the code from before the change, so the behaviour it checks was changed. Observe mode: the pass counts, and it is logged.

What it printed (what failed first, then its last lines):

~~~
ok   filter missing input exits 2
ok   filter bad has-self-test choice exits 2
ok   schema.json matches stats and row shape
ok   README mentions flags
ok   every README flag is in help
ok   README says untested
ok   README documents exit 1 and exit 2
SELF-TEST PASSED
~~~

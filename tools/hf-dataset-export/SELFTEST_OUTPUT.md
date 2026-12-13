# Self-test of hf-dataset-export

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **passed**
- Ran: 2026-12-13T00:11:38Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/49044237505
- Tested commit: e0124ee3b2700b4df54c78ceb363a5300c61a54e
- Verified by: runner
- Check from: same-change
- Note: This pass rests on a check that the same change edited: the check from before this change fails on the new code. The edited check fails the code from before the change, so the behaviour it checks was changed. Observe mode: the pass counts, and it is logged.

What it printed (what failed first, then its last lines):

~~~
ok   schema severity enum
ok   schema line is non-negative integer
ok   README has commands
ok   README says untested
ok   README commands match real CLI flags
ok   README embeds good sample
ok   README embeds bad sample
SELF-TEST PASSED
~~~

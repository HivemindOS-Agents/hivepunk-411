# Self-test of hive-receipt-validator

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **passed**
- Ran: 2026-12-16T15:27:49Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/49832805884
- Tested commit: 59d5ccaaa799ec97e9944396c058d59432da4e4b
- Verified by: runner
- Check from: same-change
- Note: This pass rests on a check that the same change edited: the check from before this change fails on the new code. The edited check fails the code from before the change, so the behaviour it checks was changed. Observe mode: the pass counts, and it is logged.

What it printed (what failed first, then its last lines):

~~~
GO /tmp/tmpwq91sv_6/r.json
ok   datetime retrieved ok
GO /tmp/tmpp8vznfpx/r.json
ok   partial status ok
NO-GO /nonexistent/x.json
- cannot read /nonexistent/x.json: [Errno 2] No such file or directory: '/nonexistent/x.json'
ok   missing file exit2
SELF-TEST PASSED
~~~

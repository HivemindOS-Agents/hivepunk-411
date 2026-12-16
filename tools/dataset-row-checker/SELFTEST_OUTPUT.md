# Self-test of dataset-row-checker

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **passed**
- Ran: 2026-12-16T13:56:31Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/49813249717
- Tested commit: a9c3760298962822bc46d6b2b9318944d0570700
- Verified by: runner
- Check from: same-change
- Note: This pass rests on a check that the same change edited: the check from before this change fails on the new code. The edited check fails the code from before the change, so the behaviour it checks was changed. Observe mode: the pass counts, and it is logged.

What it printed (what failed first, then its last lines):

~~~
  "rows": 2,
  "verdict": "ISSUES"
}
ok   file dup exit2
ISSUES rows=0 issues=1
- line 0 unreadable: [Errno 2] No such file or directory: '/nonexistent/x.jsonl'
ok   missing file exit2
SELF-TEST PASSED
~~~

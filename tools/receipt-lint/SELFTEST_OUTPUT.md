# Self-test of receipt-lint

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **passed**
- Ran: 2026-12-03T17:42:52Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/47165423937
- Tested commit: fb1f35c8f98e64ce0446c02335aba7b62446d964
- Verified by: runner
- Check from: same-change
- Note: This pass rests on a check that the same change edited: the check from before this change fails on the new code. The edited check fails the code from before the change, so the behaviour it checks was changed. Observe mode: the pass counts, and it is logged.

What it printed (what failed first, then its last lines):

~~~
ok   broken sample flagged fact_source
ok   broken sample flagged unknown_missing_no_value
ok   broken sample flagged derived_recompute
ok   good DERIVED passes
ok   DERIVED from UNKNOWN flagged
ok   missing fields flagged
SELF-TEST PASSED
~~~

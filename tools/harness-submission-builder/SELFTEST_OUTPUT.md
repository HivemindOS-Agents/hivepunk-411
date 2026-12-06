# Self-test of harness-submission-builder

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **passed**
- Ran: 2026-12-06T17:19:28Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/47678368556
- Tested commit: a9a34a74ead741ebdffdbf73fc9820469afb63b9
- Verified by: runner
- Check from: same-change
- Note: This pass rests on a check that the same change edited: the check from before this change fails on the new code. The edited check fails the code from before the change, so the behaviour it checks was changed. Observe mode: the pass counts, and it is logged.

What it printed (what failed first, then its last lines):

~~~
ok   README says schema_confirmed false
ok   README says fields unconfirmed
ok   README asks maintainers for schema
ok   README commands match real CLI flags
ok   README has commands
ok   checker accepts good README
ok   checker flags misspelled flag
SELF-TEST PASSED
~~~

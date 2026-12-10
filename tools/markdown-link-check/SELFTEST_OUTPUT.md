# Self-test of markdown-link-check

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **passed**
- Ran: 2026-12-10T05:40:35Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/48481271701
- Tested commit: e369dfb58f4ee123c545979c74cb4ce28df3a61b
- Verified by: runner
- Check from: same-change
- Note: This pass rests on a check that the same change edited: the check from before this change fails on the new code. The edited check fails the code from before the change, so the behaviour it checks was changed. Observe mode: the pass counts, and it is logged.

What it printed (what failed first, then its last lines):

~~~
ok   nonexistent root exits 2 with stderr error
ok   root that is a file exits 2
ok   unwritable --out exits 2
ok   README mentions flags
ok   every README flag is in --help
ok   README says untested
ok   README documents exit 1 and exit 2
SELF-TEST PASSED
~~~

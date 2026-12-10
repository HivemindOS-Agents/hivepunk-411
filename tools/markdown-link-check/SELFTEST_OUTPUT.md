# Self-test of markdown-link-check

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **failed**
- Ran: 2026-12-10T05:07:35Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/48477056227
- Tested commit: e5870a5127468e73dbdee5f7975867411ff20a6a
- Verified by: none
- Check from: none

What it printed (what failed first, then its last lines):

~~~
FAIL inline links exact output, exit 1
FAIL --out equals stdout and exits 1
FAIL anchor check on this tree adds nothing
FAIL clean tree exits 0 with empty output
ok   nonexistent root exits 2 with stderr error
ok   root that is a file exits 2
ok   unwritable --out exits 2
ok   README mentions flags
ok   every README flag is in --help
ok   README says untested
ok   README documents exit 1 and exit 2
SELF-TEST FAILED (8)
~~~

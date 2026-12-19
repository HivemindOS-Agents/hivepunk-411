# Self-test of frontmatter-unclosed-check

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **passed**
- Ran: 2026-12-19T10:05:44Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/50474183957
- Tested commit: 5e27d8f2cb2938505bd3d6628cb8179ab349dec2
- Verified by: runner
- Check from: same-change

What it printed (what failed first, then its last lines):

~~~
PASS: unclosed fails (cli exit 1)
PASS: unclosed reports file:line
PASS: no frontmatter passes (cli exit 0)
PASS: --- later in body not flagged (cli exit 0)
PASS: mixed clean set exits 0
PASS: mixed set with unclosed exits 1
PASS: directory scan finds the one unclosed file
SELF-TEST PASSED
~~~

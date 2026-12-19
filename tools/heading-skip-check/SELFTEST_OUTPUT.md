# Self-test of heading-skip-check

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **passed**
- Ran: 2026-12-19T10:29:34Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/50476374049
- Tested commit: bee48f959bf875927f0cf0b01c970e9a8612dc47
- Verified by: runner
- Check from: same-change

What it printed (what failed first, then its last lines):

~~~
ok: sequential headings pass
ok: skipped level fails
ok: skipped level reports file:line
ok: skipped level mentions h1 -> h3
ok: first heading h2 passes
ok: headings in code fences ignored
ok: real skip after fence still fails
all checks passed
~~~

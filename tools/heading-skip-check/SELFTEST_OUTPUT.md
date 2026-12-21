# Self-test of heading-skip-check

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **passed**
- Ran: 2026-12-21T00:08:51Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/50698831718
- Tested commit: a0f99dee592553a5edca4c8e0572468a246a07aa
- Verified by: runner
- Check from: base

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

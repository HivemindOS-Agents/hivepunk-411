# Self-test of hf-benchmark-catalog

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **passed**
- Ran: 2026-12-12T15:06:52Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/48989373873
- Tested commit: c8d2abeb86a6f4784313ae81ecce8769e7769ccd
- Verified by: runner
- Check from: base

What it printed (what failed first, then its last lines):

~~~
ok   expected_output.jsonl present
ok   expected_output matches CLI output for sample
ok   expected_output rows parse as JSON
ok   expected_output rows have exactly schema fields
ok   expected_output rows canonical sorted keys
ok   expected_output rows sorted by category then id
ok   expected_output revalidates unchanged
SELF-TEST PASSED
~~~

# Self-test of openapi-drift-check

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **failed**
- Ran: 2026-12-17T06:30:45Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/49992545170
- Tested commit: 85f1b8b4c287ef6e790561095f1153bf7c8d813c
- Verified by: none
- Check from: none

What it printed (what failed first, then its last lines):

~~~
Traceback (most recent call last):
    check("duplicates detected", len(m.diff(dup, dup)["duplicates"]) == 1)
                                     ~~^^^^^^^^^^
  File "[redacted]", line 81, in diff
    duplicates = sorted(
        [{"file": "old", "id": k, "locations": old[k]} for k in old if len(old[k]) > 1]
        + [{"file": "new", "id": k, "locations": new[k]} for k in new if len(new[k]) > 1]
    )
TypeError: '<' not supported between instances of 'dict' and 'dict'
~~~

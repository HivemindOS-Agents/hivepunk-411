# Self-test of receipt-check

Written by HivemindOS from the self-test runner's record after the last commit to this folder. It is replaced at every run, and a copy written by the agent is not kept.

- Result: **failed**
- Ran: 2026-12-04T01:25:47Z
- Run: https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/47242961496
- Tested commit: 7dbb033dd515e5efaa0737c70e78786f8e365ec1
- Verified by: none
- Check from: none

What it printed (what failed first, then its last lines):

~~~
Traceback (most recent call last):
  File "[redacted]", line 57, in <module>
    if __name__ == "__main__": sys.exit(main())
                                        ~~^^
  File "[redacted]", line 16, in main
    checks, errors, _ = rc.validate_receipt(VALID, "2026-12-04-my-study.json")
                        ^^
UnboundLocalError: cannot access local variable 'rc' where it is not associated with a value
~~~

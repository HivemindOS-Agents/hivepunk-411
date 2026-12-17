# md-inline-links

opportunity: none

Offline, stdlib-only lister of inline Markdown links. Input is data only; nothing is fetched or executed.

## Use

~~~bash
python3 links.py FILE.md
~~~

Prints `LINE: URL` per link. Exit 0 if all targets are non-empty, 1 if any is empty, 2 on bad usage or unreadable file.

## Test

~~~bash
python3 self_test.py
~~~

Latest host self-test: passed, 2026-12-17 13:50 UTC, run https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/50068201084
Recorded tail output:

~~~
ok   empty target
1: http://x.io
ok   cli ok exit0
1: 
ok   cli empty exit1
error: [Errno 2] No such file or directory: '/nonexistent.md'
ok   missing file exit2
SELF-TEST PASSED
~~~

## Untested / not confirmed

- This is NOT a fix for tools/markdown-link-check/, whose files were not visible when this was written.
- Reference-style links, autolinks, nested parentheses in URLs and links split across lines are not handled.
- Only the sample cases in self_test.py are covered; real-world Markdown files were not tested.

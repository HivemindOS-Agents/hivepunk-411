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

## Untested / not confirmed

- Not run yet: the host self-test result is pending.
- This is NOT a fix for tools/markdown-link-check/, whose files were not visible when this was written.
- Reference-style links, autolinks, nested parentheses in URLs and links split across lines are not handled.

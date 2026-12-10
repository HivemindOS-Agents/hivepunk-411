# Hand trace: 'inline links exact output' fixture

This is a by-hand reading of check_links.py against the fixture in
self_test.py. It is not a test run and records no pass; the host
runner's SELFTEST_OUTPUT.md is the only record of a real run.

## Fixture

a.md:

    1  # A
    2  [ok](b.md)
    3  [nope](nope.md)
    4  [ext](https://example.com/x)
    5  [anchor](#local)
    6  ![img](img.png)

b.md is HASH B; img.png exists.

## Expected rows (from self_test.py), in order

1. line 2, target b.md, resolved b.md, status ok
2. line 3, target nope.md, resolved nope.md, status missing
3. line 5, target #local, resolved a.md, status ok
4. line 6, target img.png, resolved img.png, status ok

Keys in every row: line, resolved, source, status, target (sorted;
no reference key on inline rows). Exit code 1 (one missing row).

## What check_links.py does per line

- Line 1: no link pattern matches, no row.
- Line 2: LINK_RE matches; target b.md is not external; root/b.md
  exists; row resolved b.md, ok.
- Line 3: target nope.md does not exist; row resolved nope.md, missing.
- Line 4: SCHEME_RE marks the target external; it does not start with
  a hash, so no row is appended.
- Line 5: target #local is external-like and starts with a hash; the row
  gets resolved = source (a.md), status ok.
- Line 6: LINK_RE matches the image form; SHORTCUT_RE is blocked by the
  bang lookbehind and the inline-span check; img.png exists; row ok.

After the loop, rows are not all ok, so the final filter keeps them:
the four rows above, in file/line/position order, exit 1.

## Related cases traced

- --check-anchors on this tree: no .md target carries a fragment,
  so nothing is added.
- Clean tree ([ok](b.md) plus a mailto link): one ok inline row, no
  reference rows, so the filter returns an empty list: empty output,
  exit 0.

## Not confirmed

- Only this fixture was traced by hand, not the whole test file.
- Behaviour quirk, required by the test: a tree of only ok inline links
  prints nothing, while ok reference rows are always printed.

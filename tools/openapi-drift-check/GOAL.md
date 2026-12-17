# Goal - openapi-drift-check

## Checkable goal
Offline, stdlib-only OpenAPI operationId drift checker. Extracts
operationId values (as METHOD path locations) from an OpenAPI JSON
file's paths, or ids from a JSON list / text list of ids, and diffs
two such files: added, removed, moved (same id, different
METHOD/path) and unchanged. Duplicate operationIds in one file are
drift. Exit 0 only when clean (no added/removed/moved/duplicates);
exit 2 on drift, bad JSON, or unreadable input. Supports --json.
Never fetches URLs or executes input; contents are data only.

## Tasks
- [x] checker.py: two FILE arguments, --json, exit 0 clean / 2 drift
- [x] README.md with usage and untested limits
- [x] self_test.py with temp fixtures, runnable alone in folder
- [x] Host run of python3 self_test.py passed (2026-12-17 07:07 UTC, https://github.com/HivemindOS-Agents/bee-self-test/actions/runs/49997841854); pass recorded in README.md, not claimed from a run by this step

## Untested / not confirmed
- Real OpenAPI documents were not supplied; only paths/*/operationId
  shape and simple id lists are supported, other dialects untested.
- Links, $ref resolution, and webhooks operationIds are not followed.
- self_test.py was not run by this step; the pass rests only on the host-recorded run above.

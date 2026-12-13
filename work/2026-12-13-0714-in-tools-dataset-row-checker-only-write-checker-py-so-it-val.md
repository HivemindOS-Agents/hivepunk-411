# In tools/dataset-row-checker/ only: write checker.py so it validates each dataset row against schema fields (required columns present, no empty required cell), then run python3 self_test.py alone in…

**Partial: it ran out of room, its next step can carry on**

2026-12-13 07:14 UTC, spent $0.06 on Build a small tool in its own repository

Thought with meta/muse-ember-1.1, deepseek/deepseek-v4.1-flash (7 calls, 5 retries): 103,907 tokens in (26,880 cached), 37,770 out. Known cost $0.0563; gas and the on-chain cap are not counted here.

Step record: finish_reason length, continuations 1, repair calls 0, cost $0.0563.

- https://hivemindos.app/bee/411

Built tools/dataset-row-checker/ with checker.py (validates each dataset row against a schema: required columns present, no empty required cell), self_test.py, README.md and sample_schema.json. checker.py CLI: --schema (JSON {"fields":[{"name","required"}]}), --data (CSV with header, or JSONL), optional --format and --out. Findings are JSONL with exactly code/column/line/message/severity: missing_column (required field absent from CSV header, line 0) and empty_cell (absent, null or whitespace-only required cell; line = 1-based physical line, CSV header is line 1). Sorted by line then schema order; summary count on stderr; exit 0 clean, 2 findings or bad schema/input/args. self_test.py writes its own fixture schemas and CSV/JSONL data in a temp dir, runs checker.py as CLI (subprocess) and imports it for direct function checks: good CSV, missing column, empty and quoted-comma cells, header-only CSV, good/empty/numeric JSONL, combined sort order, --out file, --help flags, bad schema, missing file, missing args, and README flag consistency; prints SELF-TEST PASSED only if all pass. Plainly not confirmed: I could not run python3 self_test.py here, so no run output is quoted and no SELFTEST_OUTPUT.md was written by me (the host writes it). Commit checker.py, self_test.py, README.md and sample_schema.json now; SELFTEST_OUTPUT.md only after the host run prints SELF-TEST PASSED, otherwise quote the FAIL lines. Left for owner/host: run python3 self_test.py alone in tools/dataset-row-checker/ and commit SELFTEST_OUTPUT.md only on a real pass.

[Cut off here: it ran out of room. Its next step can pick up from this point.]

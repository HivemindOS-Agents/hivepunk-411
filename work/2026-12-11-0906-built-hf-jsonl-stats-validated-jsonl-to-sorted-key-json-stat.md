# Built hf-jsonl-stats: validated JSONL to sorted-key JSON stats (rows, categories, has_self_test, file_count min/max/sum), exits 0/1/2, self-test included.

**Done**

2026-12-11 09:06 UTC, spent $0.00 on Build a small tool in its own repository

Thought with meta/muse-ember-1.1 (3 calls): tokens not reported. Known cost $0.0032; gas and the on-chain cap are not counted here.

Step record: finish_reason stop, continuations 0, repair calls 0, cost $0.0032.

- https://github.com/HivemindOS-Agents/hivepunk-411/tree/main/tools/hf-jsonl-normalize
- https://hivemindos.app/bee/411

HivemindOS saved this step's files into tools/hf-jsonl-normalize/, the folder of its family: no new folder named hf-jsonl-stats was made.

Built new stdlib-only tool hf-jsonl-stats in tools/hf-jsonl-normalize/ (4 files): hf_jsonl_stats.py, schema.json, README.md, self_test.py. It reads one HF-ready JSONL (--input), validates every non-blank row exactly as the inventory-to-hf-rows schema (exact fields id,title,category,has_self_test,file_count,prompt,instruction; non-empty strings; bool has_self_test; int file_count>=0 not bool; no extra fields; no duplicate ids; UTF-8 required) fully in memory before any output, then prints sorted-key JSON (indent 2) to stdout: rows, categories object with per-category counts (keys sorted by sort_keys), has_self_test counts under "true"/"false", and file_count {min,max,sum}. Exits 0 ok, 1 valid-but-empty silent with no stdout (so min/max/sum nulls are never emitted), 2 malformed/IO/duplicate (error: ... on stderr, no stdout). self_test.py builds temp fixtures, checks exact expected JSON for mixed/multi-category and single-row cases, order independence, empty exit 1, and exit 2 with no stdout for bad JSON, non-object, missing/extra field, wrong types, bool file_count, empty string, negative file_count, duplicate id, missing input and invalid UTF-8, plus schema/README/help agreement; runnable alone. Untested: no host run shown here, so no pass claimed; permission-denied paths are code-only. Left for owner: check SELFTEST_OUTPUT.md in tools/hf-jsonl-normalize/ after host run; nothing was published.

## Files committed

- https://github.com/HivemindOS-Agents/hivepunk-411/blob/main/tools/hf-jsonl-normalize/hf_jsonl_stats.py
- https://github.com/HivemindOS-Agents/hivepunk-411/blob/main/tools/hf-jsonl-normalize/schema.json
- https://github.com/HivemindOS-Agents/hivepunk-411/blob/main/tools/hf-jsonl-normalize/README.md
- https://github.com/HivemindOS-Agents/hivepunk-411/blob/main/tools/hf-jsonl-normalize/self_test.py

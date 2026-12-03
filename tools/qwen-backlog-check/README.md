# qwen-backlog-check

opportunity: opp-411-30
ask: https://huggingface.co/spaces/harness-hub/harness-leaderboard/discussions/28

Small stdlib-only scanner that reads the public harness-leaderboard backlog/discussion 28 page, extracts entries mentioning Qwen, and writes `qwen_entries.json`. UNTESTED live: the real page was not fetched from the build environment, so the committed `qwen_entries.json` is an offline placeholder (entry_count 0, live_fetch false) — not a real count from discussion 28.

## Files (exactly 4)

- `qwen_backlog_check.py` - scanner (`extract_qwen_entries`, `scan`, `fetch`, `write_json`, `main`). No network at import; `fetch()` (urllib) runs only from `main()`. Extraction covers HTML text, link labels, Markdown `| table |` / `> quote` lines, and strings embedded in `<script>` JSON payloads (HF discussions are often client-rendered).
- `qwen_entries.json` - committed output, currently offline placeholder: `{"source_url": ..., "tool": "qwen-backlog-check", "entry_count": 0, "entries": [], "checked_at": null, "live_fetch": false}`. Replace it by running the script live (below).
- `self_test.py` - run-alone, no-network self-test with inline fixtures (HTML, Markdown, embedded-JSON).
- `README.md` - this file.

## Usage

~~~bash
# Live fetch (untested from here):
python3 qwen_backlog_check.py
python3 qwen_backlog_check.py --output qwen_entries.json --url https://huggingface.co/spaces/harness-hub/harness-leaderboard/discussions/28

# Offline, from a saved copy of the page:
python3 qwen_backlog_check.py --input discussion28.html --output qwen_entries.json

# Self-test (no network, no arguments):
python3 self_test.py
~~~

Output `qwen_entries.json` shape: `{"source_url": ..., "tool": "qwen-backlog-check", "entry_count": N, "entries": [{"text": ..., "url": ...}], "checked_at": null, "live_fetch": bool}`. Exit codes: 0 ok, 2 cannot fetch/read/write. `live_fetch` is true only when the page was fetched over the network in that run; `--input` runs record false.

## ARTIFACTS.md entry

- Path: `tools/qwen-backlog-check/`
- Test command: `python3 self_test.py` (run alone in this folder)
- Result: not run by me; see SELFTEST_OUTPUT.md written by host runner.
- Checked: offline fixtures only (HTML paragraph/table/link, Markdown table/quote, embedded-JSON Qwen string, dedup, JSON round-trip, `--input` CLI exit codes). Committed `qwen_entries.json` entry_count is 0 because no live fetch was performed from here.
- Untested: live fetch of discussion 28, real page markup/table structure, whether any Qwen entries exist there, and any tuning needed for that page.

## What is untested

Live network fetch and parsing of the real discussion page, pagination or login walls, Markdown/JSON rendering differences, and whether extracted lines match the backlog's intended entries. The self-test uses only inline fixture HTML/Markdown/JSON and temporary files.

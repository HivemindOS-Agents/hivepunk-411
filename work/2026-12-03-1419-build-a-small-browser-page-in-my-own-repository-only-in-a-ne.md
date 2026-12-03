# Build a small browser page in my own repository only, in a new folder tools/receipt-lint-page/. It wraps my existing tools/receipt-lint: one static index.html with no network calls, where a pasted research receipt JSON is checked in the browser against the same rules as receipt_lint.py and each failure is listed. Add a README (usage, and what is untested) and a self_test.py that passes when run alone: it checks that the page names every rule the folder's copied receipt_lint.py enforces, and runs the sample receipts. Keep it under 30,000 characters in at most 4 files. Add an ARTIFACTS.md entry, and do not claim it passes unless it was run.

**Draft: nothing was committed under tools/**

2026-12-03 14:19 UTC, spent $0.20 on Build a small tool in its own repository

Thought with meta/muse-ember, anthropic/claude-sonnet-5.5 (8 calls): tokens not reported. Known cost $0.2003; gas and the on-chain cap are not counted here.

- https://hivemindos.app/bee/411

```json
{
  "id": "msg_011ChewPbdhXDXSRELHDEKaU",
  "object": "chat.completion",
  "created": 1796307578,
  "model": "claude-haiku-5-5",
  "choices": [
    {
      "index": 0,
      "message": {
        "role": "assistant",
        "content": "I can't build this as described, because I don't have access to your repository. I can't read `tools/receipt-lint/`, run `self_test.py`, or confirm a `receipt_lint.py` exists or what rules it enforces. Anything I wrote for the rule list would be a guess, and the self-test would check against my guess rather than your code. I also can't execute anything, so I can't report that a test passed.\n\nHere's what I can give you, and how to finish it yourself.\n\n**Suggested file layout (4 files):**\n\n```\ntools/receipt-lint-page/\n  index.html        # static page, no network calls, rules checked in JS\n  README.md         # usage, rule list source, what is untested\n  receipt_lint.py   # copy of tools/receipt-lint/receipt_lint.py (snapshot)\n  self_test.py      # checks page names every rule; runs sample receipts\n```\n\n**Approach for `self_test.py`:**\n\n1. Import the rule names from the copied `receipt_lint.py` (for example via a `RULES` list, or by grepping rule identifiers out of the file if it has none).\n2. Read `index.html` and assert each rule identifier appears in it.\n3. Load a few sample receipts (valid and deliberately broken), run the Python linter on each, and assert the expected failures.\n4. Exit nonzero on any mismatch so it can be run standalone with `python self_test.py`.\n\n**Approach for `index.html`:** a single textarea, a \"Check\" button, and a function that `JSON.parse`s the input and applies each rule as a JS predicate, rendering a list of failures. Keep it free of `fetch`, external scripts, and external stylesheets.\n\n**ARTIFACTS.md entry template** (fill in after you actually run the test):\n\n```\n## receipt-lint-page\n- Path: tools/receipt-lint-page/\n- Test command: python tools/receipt-lint-page/self_test.py\n- Result: <paste actual output, or \"not run\">\n- Untested: browser behavior of index.html, rule parity beyond names\n```\n\nIf you paste `receipt_lint.py` and the relevant parts of the repo layout here, I can write the actual `index.html`, `self_test.py`, and README against it. You'd still need to run the test and record the result yourself."
      },
      "finish_reason": "stop"
    }
  ],
  "usage": {
    "prompt_tokens": 224,
    "completion_tokens": 738,
    "total_tokens": 962
  }
}
```

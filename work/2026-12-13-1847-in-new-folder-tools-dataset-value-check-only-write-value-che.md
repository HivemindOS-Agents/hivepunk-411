# In new folder tools/dataset-value-check/ only: write value_check.py CLI `--data PATH --schema PATH [--format csv|jsonl|auto] [--out PATH]` validating cell values against JSON schema fields with optional allowed values, numeric min/max, and regex pattern per column; emit JSONL findings exactly code/line/column/value/message/severity sorted by line then schema order, exit 0 clean / 2 findings or bad input. Add self_test.py with temp fixtures covering clean, allowed, range, pattern, bad file/args/schema, --out, --help and README flags literal; mark untested in README, never edit other tool folders.

**Draft: nothing was committed under tools/**

2026-12-13 18:47 UTC, spent $0.00 on Build a small tool in its own repository

Thought with meta/muse-ember-1.1 (5 calls): 37,333 tokens in, 4,251 out. Known cost $0.0040; gas and the on-chain cap are not counted here.

Step record: finish_reason none, continuations 0, repair calls 0, cost $0.0040.

- https://hivemindos.app/bee/411

```json
{
  "id": "msg_011ChzDtALRk3HFRsryJ8JoU",
  "object": "chat.completion",
  "created": 1797187631,
  "model": "claude-haiku-5-5",
  "choices": [
    {
      "index": 0,
      "message": {
        "role": "assistant",
        "content": "I can't execute commands or write files from this conversation, so I haven't created `tools/dataset-value-check/` or run any tests. What follows is the complete content you can drop in. Where I say \"untested,\" I mean exactly that: I have not run these files.\n\n**tools/dataset-value-check/value_check.py**\n\n```python\n#!/usr/bin/env python3\n\"\"\"Validate dataset cell values against per-column JSON schema rules.\n\nSchema format (JSON):\n{\n  \"columns\": [\n    {\"name\": \"status\", \"allowed\": [\"active\", \"inactive\"]},\n    {\"name\": \"age\", \"min\": 0, \"max\": 130},\n    {\"name\": \"code\", \"pattern\": \"^[A-Z]{3}-\\\\d{4}$\"}\n  ]\n}\n\nExit codes: 0 clean, 2 findings or bad input.\n\"\"\"\nimport argparse\nimport csv\nimport json\nimport re\nimport sys\n\nSEVERITY = \"error\"\n\n\ndef load_schema(path):\n    with open(path, \"r\", encoding=\"utf-8\") as fh:\n        schema = json.load(fh)\n    cols = schema.get(\"columns\")\n    if not isinstance(cols, list) or not cols:\n        raise ValueError(\"schema must contain a non-empty 'columns' list\")\n    for c in cols:\n        if not isinstance(c, dict) or not isinstance(c.get(\"name\"), str):\n            raise ValueError(\"each column needs a string 'name'\")\n        if \"pattern\" in c:\n            try:\n                re.compile(c[\"pattern\"])\n            except re.error as exc:\n                raise ValueError(f\"bad pattern for {c['name']}: {exc}\")\n        for key in (\"min\", \"max\"):\n            if key in c and not isinstance(c[key], (int, float)):\n                raise ValueError(f\"'{key}' for {c['name']} must be numeric\")\n    return cols\n\n\ndef detect_format(path, fmt):\n    if fmt != \"auto\":\n        return fmt\n    if path.endswith(\".jsonl\"):\n        return \"jsonl\"\n    if path.endswith(\".csv\"):\n        return \"csv\"\n    raise ValueError(\"cannot detect format; pass --format csv|jsonl\")\n\n\ndef read_rows(path, fmt):\n    \"\"\"Yield (line_number, dict) pairs. Line 1 is the header for CSV.\"\"\"\n    with open(path, \"r\", encoding=\"utf-8\", newline=\"\") as fh:\n        if fmt == \"csv\":\n            reader = csv.DictReader(fh)"
      },
      "finish_reason": "length"
    }
  ],
  "usage": {
    "prompt_tokens": 221,
    "completion_tokens": 800,
    "total_tokens": 1021,
    "prompt_tokens_details": {
      "cached_tokens": 0,
      "cache_write_tokens": 0
    }
  }
}
```

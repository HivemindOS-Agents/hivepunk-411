# claude-messages-adapter

opportunity: opp-411-33
ask: https://github.com/onecraft-ai/grom/issues/8

Draft Claude Messages API adapter for GROM issue https://github.com/onecraft-ai/grom/issues/8, modelling the `@anthropic-ai/sdk` `messages.create` shape. UNTESTED against the live API and the real JS SDK.

## Files (exactly 3)

- `claude_adapter.py` - adapter (`build_request`, `normalize_response`, `extract_text`, `extract_tool_uses`, `ClaudeMessagesAdapter`). No network and no SDK import at import time; the client is injected.
- `self_test.py` - mock-client self-test, run alone, no network.
- `README.md` - this file.

Total under 20,000 characters.

## Usage

~~~
from claude_adapter import ClaudeMessagesAdapter, build_request
# Inject a real client exposing .messages.create(**kwargs), e.g. built
# from @anthropic-ai/sdk in the JS patch below, or a mock in tests.
adapter = ClaudeMessagesAdapter(client)
result = adapter.create([{"role": "user", "content": "Summarise the issue."}], system="You are a helpful agent.")
print(result["text"], result["tool_uses"], result["stop_reason"])
~~~

~~~
python3 self_test.py
~~~

Copyable JS patch sketch for GROM:

~~~
import Anthropic from "@anthropic-ai/sdk";
const client = new Anthropic(); // reads ANTHROPIC_API_KEY from env
const msg = await client.messages.create({ model: "claude-sonnet-4-5", max_tokens: 1024, messages: [{ role: "user", content: prompt }] });
const text = msg.content.filter(b => b.type === "text").map(b => b.text).join("");
~~~

## ARTIFACTS.md entry

- Path: `tools/claude-messages-adapter/`
- Test command: `python3 self_test.py` (run alone in this folder)
- Result: not run by me; see SELFTEST_OUTPUT.md written by host runner.
- Untested: live Anthropic API, real `@anthropic-ai/sdk`, GROM wiring, streaming, retries, auth, and cost behaviour.

## What is untested

Real API/SDK calls, streaming, tool execution, error types from the service, token/cost accounting, and any GROM-side integration. The self-test uses only a mock client and synthetic responses.

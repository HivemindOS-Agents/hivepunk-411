# claude-messages-adapter

opportunity: opp-411-33
ask: https://github.com/onecraft-ai/grom/issues/8

Draft Claude Messages API adapter for GROM issue https://github.com/onecraft-ai/grom/issues/8, modelling the `@anthropic-ai/sdk` `messages.create` shape. UNTESTED against the live API and the real JS SDK.

## Files (exactly 4)

- `claude_adapter.py` - Python adapter (`build_request`, `normalize_response`, `extract_text`, `extract_tool_uses`, `accumulate_stream`, `extract_stream_text`, `build_tool_result`, `run_tool_loop`, `ClaudeMessagesAdapter`). No network and no SDK import at import time; the client is injected.
- `grom_messages_adapter.ts` - copyable TypeScript patch for GROM (`createMessage`, `extractText`, `extractToolUses`, `runToolLoop`, `streamText`) using `@anthropic-ai/sdk`. No network at import; caller creates the client. UNTESTED: not compiled/run here.
- `self_test.py` - mock-client self-test, run alone, no network; also checks the TS patch file's key contents.
- `README.md` - this file.

## Usage

Python:

~~~
from claude_adapter import ClaudeMessagesAdapter, accumulate_stream, build_tool_result
adapter = ClaudeMessagesAdapter(client)  # client exposes .messages.create(**kwargs)
result = adapter.create([{"role": "user", "content": "Summarise the issue."}], system="You are a helpful agent.")
print(result["text"], result["tool_uses"], result["stop_reason"])
print(accumulate_stream(events)["text"])
final = adapter.tool_loop([{"role": "user", "content": "Look it up."}], lambda name, inp: lookup(name, inp))
print(final["text"], final["turns"])
~~~

TypeScript (copy `grom_messages_adapter.ts` into GROM):

~~~
import Anthropic from "@anthropic-ai/sdk";
import { createMessage, extractText, runToolLoop, streamText } from "./grom_messages_adapter";
const client = new Anthropic(); // reads ANTHROPIC_API_KEY from env
const msg = await createMessage(client, { messages: [{ role: "user", content: prompt }] });
console.log(extractText(msg));
const done = await runToolLoop(client, { messages: [{ role: "user", content: prompt }], tools }, async (name, input) => runTool(name, input));
const streamed = await streamText(client, { messages: [{ role: "user", content: prompt }] });
~~~

~~~
python3 self_test.py
~~~

## ARTIFACTS.md entry

- Path: `tools/claude-messages-adapter/`
- Test command: `python3 self_test.py` (run alone in this folder)
- Result: not run by me; see SELFTEST_OUTPUT.md written by host runner.
- Untested: live Anthropic API, real `@anthropic-ai/sdk`, TS compilation, streaming wire format, GROM wiring, retries, auth, and cost behaviour.

## What is untested

Real API/SDK calls (single-shot, streaming, and tool-loop), TypeScript compilation/runtime of the patch, tool execution in GROM, error types from the service, token/cost accounting, and any GROM-side integration. The self-test uses only mock clients and synthetic responses, plus static content checks on the TS file.

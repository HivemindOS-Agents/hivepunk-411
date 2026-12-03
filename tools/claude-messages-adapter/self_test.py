#!/usr/bin/env python3
"""Self-test for claude-messages-adapter. No args, no network, mock client."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import claude_adapter as ca
FAILS = []
def check(name, ok):
    print(("ok   " if ok else "FAIL ") + name)
    if not ok: FAILS.append(name)
class MockMessages:
    def __init__(self): self.calls = []
    def create(self, **kw):
        self.calls.append(kw)
        return {"id": "msg_mock", "type": "message", "model": kw["model"], "stop_reason": "tool_use", "usage": {"input_tokens": 3, "output_tokens": 5}, "content": [{"type": "text", "text": "Draft "}, {"type": "text", "text": "ready"}, {"type": "tool_use", "id": "t1", "name": "lookup", "input": {"q": "grom-8"}}]}
class MockClient:
    def __init__(self): self.messages = MockMessages()
class LoopMessages:
    def __init__(self): self.n = 0; self.calls = []
    def create(self, **kw):
        self.calls.append(kw); self.n += 1
        if self.n == 1:
            return {"id": "m1", "type": "message", "model": kw["model"], "stop_reason": "tool_use", "usage": {}, "content": [{"type": "tool_use", "id": "t1", "name": "lookup", "input": {"q": "x"}}]}
        return {"id": "m2", "type": "message", "model": kw["model"], "stop_reason": "end_turn", "usage": {}, "content": [{"type": "text", "text": "done"}]}
class LoopClient:
    def __init__(self): self.messages = LoopMessages()
def main():
    ts_path = os.path.join(HERE, "grom_messages_adapter.ts")
    ts = open(ts_path, encoding="utf-8").read() if os.path.isfile(ts_path) else ""
    for token in ('@anthropic-ai/sdk', 'createMessage', 'extractText', 'extractToolUses', 'runToolLoop', 'streamText', 'tool_result', 'ANTHROPIC_API_KEY'):
        check("TS patch contains %s" % token, token in ts)
    check("TS patch has no hard-coded key", "sk-ant-" not in ts and "api_key:" not in ts.lower())
    msgs = [{"role": "user", "content": "hi"}]
    req = ca.build_request(msgs, system="s")
    check("build_request shape", req["model"] and req["max_tokens"] > 0 and req["messages"] == msgs and req["system"] == "s")
    for bad, name in (([], "empty"), ([{"role": "system", "content": "x"}], "bad role")):
        try: ca.build_request(bad); ok = False
        except ca.AdapterError: ok = True
        check("build_request rejects %s" % name, ok)
    resp = MockClient().messages.create(**req)
    check("extract_text joins blocks", ca.extract_text(resp) == "Draft ready")
    check("extract_tool_uses", ca.extract_tool_uses(resp) == [{"id": "t1", "name": "lookup", "input": {"q": "grom-8"}}])
    norm = ca.normalize_response(resp)
    check("normalize_response", norm["id"] == "msg_mock" and norm["text"] == "Draft ready" and norm["usage"]["output_tokens"] == 5)
    client = MockClient(); out = ca.ClaudeMessagesAdapter(client).create(msgs)
    check("adapter.create via mock", out["text"] == "Draft ready" and client.messages.calls[0]["messages"] == msgs)
    events = [{"type": "message_start", "message": {"id": "m"}}, {"type": "content_block_delta", "delta": {"type": "text_delta", "text": "Hel"}}, {"type": "content_block_delta", "delta": {"type": "text_delta", "text": "lo"}}, {"type": "content_block_start", "content_block": {"type": "tool_use", "id": "t9", "name": "lookup"}}, {"type": "content_block_delta", "delta": {"type": "input_json_delta", "partial_json": '{"q":'}}, {"type": "content_block_delta", "delta": {"type": "input_json_delta", "partial_json": ' "z"}'}}, {"type": "message_delta", "delta": {"stop_reason": "tool_use"}, "usage": {"output_tokens": 2}}]
    acc = ca.accumulate_stream(events)
    check("accumulate_stream text/tools/stop", acc["text"] == "Hello" and acc["tool_uses"] == [{"id": "t9", "name": "lookup", "input": {"q": "z"}}] and acc["stop_reason"] == "tool_use" and acc["usage"]["output_tokens"] == 2)
    check("extract_stream_text", ca.extract_stream_text(events) == "Hello")
    tr = ca.build_tool_result([{"id": "t1"}, {"id": "t2"}], {"t1": "answer", "t2": {"content": "bad", "is_error": True}})
    check("build_tool_result", tr["role"] == "user" and tr["content"][0]["content"] == "answer" and tr["content"][1].get("is_error") is True)
    seen = []
    def handler(name, inp): seen.append((name, inp)); return "found:" + inp["q"]
    lc = LoopClient(); final = ca.run_tool_loop(lc, msgs, handler)
    check("run_tool_loop two turns", final["text"] == "done" and final["turns"] == 2 and seen == [("lookup", {"q": "x"})] and lc.messages.calls[1]["messages"][1]["role"] == "assistant" and lc.messages.calls[1]["messages"][2]["content"][0]["content"] == "found:x")
    def bad_handler(name, inp): raise ValueError("nope")
    lc2 = LoopClient(); final2 = ca.run_tool_loop(lc2, msgs, bad_handler)
    check("run_tool_loop handler error is tool_result", final2["text"] == "done" and lc2.messages.calls[1]["messages"][2]["content"][0]["is_error"] is True)
    try: ca.run_tool_loop(LoopClient(), msgs, handler, max_turns=1); ok = False
    except ca.AdapterError: ok = True
    check("run_tool_loop max_turns", ok)
    try: ca.run_tool_loop(LoopClient(), msgs, "not-callable"); ok = False
    except ca.AdapterError: ok = True
    check("run_tool_loop non-callable handler", ok)
    class Boom:
        class messages:
            @staticmethod
            def create(**kw): raise RuntimeError("boom")
    try: ca.ClaudeMessagesAdapter(Boom()).create(msgs); ok = False
    except ca.AdapterError: ok = True
    check("adapter wraps client errors", ok)
    try: ca.normalize_response(None); ok = False
    except ca.AdapterError: ok = True
    check("normalize rejects None", ok)
    print("SELF-TEST FAILED (%d)" % len(FAILS) if FAILS else "SELF-TEST PASSED")
    return 1 if FAILS else 0
if __name__ == "__main__": sys.exit(main())

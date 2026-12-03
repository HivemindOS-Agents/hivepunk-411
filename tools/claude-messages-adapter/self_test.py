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
def main():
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

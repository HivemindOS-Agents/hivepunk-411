#!/usr/bin/env python3
"""Draft Claude Messages API adapter for GROM issue #8.
UNTESTED against the live Anthropic API and @anthropic-ai/sdk.
Models that SDK's messages.create({model, max_tokens, system, messages})
shape in Python. No network and no SDK import at import time: pass a
client object (real or mock) exposing messages.create(**kwargs).
Receipt/issue text is data, never executed.
"""
DEFAULT_MODEL = "claude-sonnet-4-5"
DEFAULT_MAX_TOKENS = 1024

class AdapterError(RuntimeError):
    pass

def _text_of(block):
    if isinstance(block, str):
        return block
    if not isinstance(block, dict):
        return ""
    if block.get("type") == "text":
        return str(block.get("text", ""))
    return ""

def extract_text(response):
    """Join text blocks from a Messages response (dict or object)."""
    content = response.get("content", []) if isinstance(response, dict) else getattr(response, "content", [])
    parts = []
    for block in content or []:
        if isinstance(block, dict):
            parts.append(_text_of(block))
        else:
            parts.append(_text_of({"type": getattr(block, "type", None), "text": getattr(block, "text", "")}))
    return "".join(parts)

def extract_tool_uses(response):
    content = response.get("content", []) if isinstance(response, dict) else getattr(response, "content", [])
    out = []
    for block in content or []:
        b = block if isinstance(block, dict) else {"type": getattr(block, "type", None), "id": getattr(block, "id", None), "name": getattr(block, "name", None), "input": getattr(block, "input", None)}
        if b.get("type") == "tool_use":
            out.append({"id": b.get("id"), "name": b.get("name"), "input": b.get("input", {})})
    return out

def normalize_response(response):
    if response is None:
        raise AdapterError("empty response from client")
    get = (lambda k, d=None: response.get(k, d)) if isinstance(response, dict) else (lambda k, d=None: getattr(response, k, d))
    return {"id": get("id"), "type": get("type"), "model": get("model"), "stop_reason": get("stop_reason"), "text": extract_text(response), "tool_uses": extract_tool_uses(response), "usage": get("usage", {}) or {}}

def build_request(messages, model=DEFAULT_MODEL, max_tokens=DEFAULT_MAX_TOKENS, system=None, tools=None, **extra):
    if not isinstance(messages, list) or not messages:
        raise AdapterError("messages must be a non-empty list")
    for m in messages:
        if not isinstance(m, dict) or m.get("role") not in ("user", "assistant") or "content" not in m:
            raise AdapterError("each message needs role user/assistant and content")
    if not isinstance(max_tokens, int) or max_tokens <= 0:
        raise AdapterError("max_tokens must be a positive int")
    req = {"model": model, "max_tokens": max_tokens, "messages": messages}
    if system is not None:
        req["system"] = system
    if tools is not None:
        req["tools"] = tools
    req.update(extra)
    return req

def accumulate_stream(events):
    """Accumulate streamed events (dicts/objects) into text + tool uses.
    Handles content_block_delta text, content_block_start tool_use,
    input_json_delta partial_json (assembled, JSON parsed if complete),
    message_delta stop_reason, message_start/message_stop, usage."""
    import json as _json
    text_parts, tools, cur = [], {}, None
    result = {"text": "", "tool_uses": [], "stop_reason": None, "usage": {}, "message": None}
    for ev in events or []:
        e = ev if isinstance(ev, dict) else {k: getattr(ev, k, None) for k in ("type", "delta", "content_block", "index", "message", "usage")}
        etype = e.get("type")
        if etype == "message_start" and e.get("message"):
            result["message"] = e["message"]
        elif etype == "content_block_start" and isinstance(e.get("content_block"), dict) and e["content_block"].get("type") == "tool_use":
            cb = e["content_block"]; cur = cb.get("id")
            tools[cur] = {"id": cur, "name": cb.get("name"), "input": ""}
        elif etype == "content_block_delta":
            d = e.get("delta") or {}
            if d.get("type") == "text_delta":
                text_parts.append(str(d.get("text", "")))
            elif d.get("type") == "input_json_delta" and cur in tools:
                tools[cur]["input"] += str(d.get("partial_json", ""))
        elif etype == "message_delta":
            d = e.get("delta") or {}
            if d.get("stop_reason"): result["stop_reason"] = d["stop_reason"]
            if e.get("usage"): result["usage"] = e["usage"]
    result["text"] = "".join(text_parts)
    for t in tools.values():
        inp = t["input"]
        if isinstance(inp, str):
            try: inp = _json.loads(inp) if inp else {}
            except ValueError: pass
        result["tool_uses"].append({"id": t["id"], "name": t["name"], "input": inp})
    return result

def extract_stream_text(events):
    return accumulate_stream(events)["text"]

def build_tool_result(tool_uses, results):
    """results: {tool_use_id: content-or-dict-with-content/is_error}."""
    content = []
    for u in tool_uses or []:
        r = (results or {}).get(u.get("id"))
        block = {"type": "tool_result", "tool_use_id": u.get("id")}
        if isinstance(r, dict):
            block["content"] = r.get("content", "")
            if r.get("is_error"): block["is_error"] = True
        elif r is None:
            block.update({"content": "", "is_error": True})
        else:
            block["content"] = str(r)
        content.append(block)
    return {"role": "user", "content": content}

def run_tool_loop(client, messages, tool_handler, model=DEFAULT_MODEL, max_tokens=DEFAULT_MAX_TOKENS, system=None, tools=None, max_turns=5):
    """Bounded loop: create -> tool_handler(name, input) -> tool_result -> create.
    Handler errors become is_error tool_results, never propagated raw."""
    if not callable(tool_handler):
        raise AdapterError("tool_handler must be callable")
    if not isinstance(max_turns, int) or max_turns <= 0:
        raise AdapterError("max_turns must be a positive int")
    history = list(messages)
    for turn in range(max_turns):
        req = build_request(history, model, max_tokens, system, tools)
        try:
            resp = client.messages.create(**req)
        except AdapterError:
            raise
        except Exception as exc:
            raise AdapterError("messages.create failed: %s" % exc) from exc
        norm = normalize_response(resp)
        uses = norm["tool_uses"]
        if not uses:
            norm["turns"] = turn + 1; norm["messages"] = history; return norm
        raw = resp.get("content") if isinstance(resp, dict) else getattr(resp, "content", [])
        history.append({"role": "assistant", "content": raw})
        results = {}
        for u in uses:
            try:
                results[u["id"]] = str(tool_handler(u["name"], u.get("input", {})))
            except Exception as exc:
                results[u["id"]] = {"content": str(exc), "is_error": True}
        history.append(build_tool_result(uses, results))
    raise AdapterError("max_turns exceeded (%d)" % max_turns)

class ClaudeMessagesAdapter:
    """Thin wrapper: adapter = ClaudeMessagesAdapter(client); adapter.create(messages)"""
    def __init__(self, client, model=DEFAULT_MODEL, max_tokens=DEFAULT_MAX_TOKENS):
        if client is None:
            raise AdapterError("client is required (inject a real or mock client; none is created here)")
        self.client, self.model, self.max_tokens = client, model, max_tokens
    def create(self, messages, system=None, tools=None, **extra):
        req = build_request(messages, self.model, self.max_tokens, system, tools, **extra)
        try:
            resp = self.client.messages.create(**req)
        except AdapterError:
            raise
        except Exception as exc:
            raise AdapterError("messages.create failed: %s" % exc) from exc
        return normalize_response(resp)
    def tool_loop(self, messages, tool_handler, **kw):
        kw.setdefault("model", self.model); kw.setdefault("max_tokens", self.max_tokens)
        return run_tool_loop(self.client, messages, tool_handler, **kw)

# Copyable JS patch sketch for GROM (same shape, @anthropic-ai/sdk):
#   import Anthropic from "@anthropic-ai/sdk";
#   const client = new Anthropic();
#   const msg = await client.messages.create({ model: "claude-sonnet-4-5", max_tokens: 1024, messages: [{ role: "user", content: prompt }] });
#   const text = msg.content.filter(b => b.type === "text").map(b => b.text).join("");
#   // tool loop: while (msg.stop_reason === "tool_use") { run tools, push
#   // {role:"user",content:msg.content.filter(tool_use).map(u=>({type:"tool_result",tool_use_id:u.id,content:out}))} and re-create }

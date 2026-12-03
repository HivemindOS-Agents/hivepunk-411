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

# Copyable JS patch sketch for GROM (same shape, @anthropic-ai/sdk):
#   import Anthropic from "@anthropic-ai/sdk";
#   const client = new Anthropic();
#   const msg = await client.messages.create({ model: "claude-sonnet-4-5", max_tokens: 1024, messages: [{ role: "user", content: prompt }] });
#   const text = msg.content.filter(b => b.type === "text").map(b => b.text).join("");

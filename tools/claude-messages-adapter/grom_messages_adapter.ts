// Draft copyable patch for GROM issue #8 (opp-411-33).
// UNTESTED: not compiled or run against the live Anthropic API or @anthropic-ai/sdk.
// Uses the permissively licensed @anthropic-ai/sdk. No network at import time:
// the client is created by the caller (reads ANTHROPIC_API_KEY from env).
// Copy into GROM, e.g. src/claude/messagesAdapter.ts, then wire tools.
import Anthropic from "@anthropic-ai/sdk";

export const DEFAULT_MODEL = "claude-sonnet-4-5";
export const DEFAULT_MAX_TOKENS = 1024;

export type ToolHandler = (name: string, input: unknown) => Promise<string> | string;

export function extractText(msg: Anthropic.Message): string {
  return msg.content.filter((b) => b.type === "text").map((b) => (b as Anthropic.TextBlock).text).join("");
}

export function extractToolUses(msg: Anthropic.Message): Anthropic.ToolUseBlock[] {
  return msg.content.filter((b): b is Anthropic.ToolUseBlock => b.type === "tool_use");
}

export interface CreateOptions {
  model?: string;
  maxTokens?: number;
  system?: string;
  tools?: Anthropic.Tool[];
  messages: Anthropic.MessageParam[];
}

export async function createMessage(client: Anthropic, opts: CreateOptions): Promise<Anthropic.Message> {
  if (!opts.messages?.length) throw new Error("messages must be a non-empty array");
  return client.messages.create({
    model: opts.model ?? DEFAULT_MODEL,
    max_tokens: opts.maxTokens ?? DEFAULT_MAX_TOKENS,
    system: opts.system,
    tools: opts.tools,
    messages: opts.messages,
  });
}

// Bounded tool loop: create -> run handler -> tool_result -> create again.
// Handler errors become is_error tool_results, never thrown raw.
export async function runToolLoop(
  client: Anthropic,
  opts: CreateOptions,
  handler: ToolHandler,
  maxTurns = 5,
): Promise<{ message: Anthropic.Message; text: string; turns: number; messages: Anthropic.MessageParam[] }> {
  if (!Number.isInteger(maxTurns) || maxTurns <= 0) throw new Error("maxTurns must be a positive integer");
  const messages: Anthropic.MessageParam[] = [...opts.messages];
  for (let turn = 1; turn <= maxTurns; turn++) {
    const msg = await createMessage(client, { ...opts, messages });
    const uses = extractToolUses(msg);
    if (!uses.length) return { message: msg, text: extractText(msg), turns: turn, messages };
    messages.push({ role: "assistant", content: msg.content });
    const results = await Promise.all(uses.map(async (u) => {
      try {
        return { type: "tool_result" as const, tool_use_id: u.id, content: String(await handler(u.name, u.input)) };
      } catch (err) {
        return { type: "tool_result" as const, tool_use_id: u.id, is_error: true, content: String(err) };
      }
    }));
    messages.push({ role: "user", content: results });
  }
  throw new Error(`maxTurns exceeded (${maxTurns})`);
}

// Streaming helper: accumulate text + tool inputs from a real stream.
export async function streamText(client: Anthropic, opts: CreateOptions): Promise<{ text: string; message: Anthropic.Message }> {
  const stream = client.messages.stream({
    model: opts.model ?? DEFAULT_MODEL,
    max_tokens: opts.maxTokens ?? DEFAULT_MAX_TOKENS,
    system: opts.system,
    tools: opts.tools,
    messages: opts.messages,
  });
  const message = await stream.finalMessage();
  return { text: extractText(message), message };
}

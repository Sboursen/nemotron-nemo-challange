import assert from "node:assert/strict";
import test from "node:test";

import { registerExtension } from "../index.ts";
import type { ExperimentConfig, ThinkingLevel } from "../experiment-config.ts";
import { buildOllamaProviderConfig } from "../model-config.ts";
import { NEMOTRON_SYSTEM_PROMPT } from "../system-prompt.ts";

type RegisteredProvider = {
  name: string;
  config: ReturnType<typeof buildOllamaProviderConfig>;
};

type RegisteredTool = {
  name: string;
  description: string;
  parameters: Record<string, unknown>;
  strict: boolean;
};

type MockPi = {
  providers: RegisteredProvider[];
  tools: RegisteredTool[];
  activeToolsCalls: string[][];
  handlers: Map<string, (...args: unknown[]) => unknown>;
  registerProvider: (name: string, config: ReturnType<typeof buildOllamaProviderConfig>) => void;
  registerTool: (tool: RegisteredTool) => void;
  setActiveTools: (tools: readonly string[]) => void;
  on: (eventName: string, handler: (...args: unknown[]) => unknown) => void;
};

type MockContext = {
  thinkingLevels: ThinkingLevel[];
  setThinkingLevel: (level: ThinkingLevel) => void;
};

function createMockPi(): MockPi {
  const providers: RegisteredProvider[] = [];
  const tools: RegisteredTool[] = [];
  const activeToolsCalls: string[][] = [];
  const handlers = new Map<string, (...args: unknown[]) => unknown>();

  return {
    providers,
    tools,
    activeToolsCalls,
    handlers,
    registerProvider: (name, config) => {
      providers.push({ name, config });
    },
    registerTool: (tool) => {
      tools.push(tool);
    },
    setActiveTools: (tools) => {
      activeToolsCalls.push([...tools]);
    },
    on: (eventName, handler) => {
      handlers.set(eventName, handler);
    },
  };
}

test("extension registers provider, tool, and hook behavior", () => {
  const pi = createMockPi();
  const context: MockContext = {
    thinkingLevels: [],
    setThinkingLevel: (level) => {
      context.thinkingLevels.push(level);
    },
  };

  const config: ExperimentConfig = {
    variantName: "stage1-1d",
    requestLogPath: undefined,
    temperature: 0.1,
    modelReasoning: true,
    supportsReasoningEffort: "omit",
    thinkingLevel: "off",
    injectReasoningEffort: "none",
    injectReasoningObjectEffort: "none",
  };

  registerExtension(pi, config);

  assert.equal(pi.providers.length, 1);
  assert.deepEqual(pi.providers[0], {
    name: "ollama",
    config: buildOllamaProviderConfig(undefined, {
      modelReasoning: true,
      supportsReasoningEffort: "omit",
    }),
  });

  assert.equal(pi.tools.length, 1);
  assert.equal(pi.tools[0].name, "bit_ops");
  assert.equal(pi.tools[0].strict, true);
  assert.deepEqual(pi.tools[0].parameters, {
    type: "object",
    properties: {
      op: { type: "string", description: "One of: not, shl, shr, rotl, and, or, xor, maj, ch" },
      a: { type: "string", description: "First 8-bit binary input like 0b10101010" },
      b: { type: "string", description: "Second 8-bit binary input like 0b10101010" },
      c: { type: "string", description: "Third 8-bit binary input like 0b10101010" },
      k: { type: "string", description: "Shift or rotation amount as a string from 0 to 7" },
    },
    required: ["op"],
    additionalProperties: false,
  });

  const sessionStart = pi.handlers.get("session_start");
  const beforeAgentStart = pi.handlers.get("before_agent_start");
  const beforeProviderRequest = pi.handlers.get("before_provider_request");
  const toolCall = pi.handlers.get("tool_call");

  assert.ok(sessionStart);
  assert.ok(beforeAgentStart);
  assert.ok(beforeProviderRequest);
  assert.ok(toolCall);

  sessionStart?.({ type: "session_start" }, context);
  assert.deepEqual(pi.activeToolsCalls.at(-1), ["read", "bit_ops"]);
  assert.deepEqual(context.thinkingLevels, ["off"]);

  const beforeAgentResult = beforeAgentStart?.({ type: "before_agent_start" }, context);
  assert.deepEqual(pi.activeToolsCalls.at(-1), ["read", "bit_ops"]);
  assert.deepEqual(beforeAgentResult, { systemPrompt: NEMOTRON_SYSTEM_PROMPT });
  assert.deepEqual(context.thinkingLevels, ["off", "off"]);

  assert.deepEqual(beforeProviderRequest?.({ payload: { messages: [], reasoning: { budget: 32 } } }), {
    messages: [],
    temperature: 0.1,
    reasoning_effort: "none",
    reasoning: {
      budget: 32,
      effort: "none",
    },
  });

  assert.equal(toolCall?.({ toolName: "read", input: { path: "problem_prompt.md" } }), undefined);
  assert.equal(toolCall?.({ toolName: "read", input: { path: "./v7_vocabulary.md" } }), undefined);
  assert.deepEqual(toolCall?.({ toolName: "read", input: { path: "v7_formula.md" } }), {
    block: true,
    reason: "Read blocked: `v7_formula.md` is not available to this agent.",
  });
  assert.deepEqual(toolCall?.({ toolName: "read", input: { path: "gold_answer.md" } }), {
    block: true,
    reason: "Read blocked: only `problem_prompt.md` and `v7_vocabulary.md` may be read.",
  });
  assert.deepEqual(toolCall?.({ toolName: "bash", input: { command: "pwd" } }), {
    block: true,
    reason: "Only `read` and `bit_ops` are available for this agent.",
  });
});

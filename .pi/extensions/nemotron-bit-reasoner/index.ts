import { runBitOps, type BitOpsInput } from "./bit-ops.ts";
import { readExperimentConfig, type ExperimentConfig, type ThinkingLevel } from "./experiment-config.ts";
import { buildOllamaProviderConfig, OLLAMA_PROVIDER_NAME } from "./model-config.ts";
import { evaluateReadAccess } from "./read-guard.ts";
import { appendPayloadLog, applyRequestPatch } from "./request-patch.ts";
import { NEMOTRON_SYSTEM_PROMPT } from "./system-prompt.ts";

const TOOL_NAME = "bit_ops";
const ACTIVE_TOOLS = ["read", TOOL_NAME];

type TextToolResult = {
  content: { type: "text"; text: string }[];
};

type ToolCallBlock = {
  block: true;
  reason: string;
};

type ToolCallEvent = {
  toolName: string;
  input?: unknown;
};

type BeforeProviderRequestEvent = {
  payload: unknown;
};

type ReadToolCallEvent = {
  toolName: "read";
  input: { path: string };
};

type PiTool = {
  name: string;
  description: string;
  parameters: Record<string, unknown>;
  strict: boolean;
  execute: (input: BitOpsInput) => Promise<TextToolResult>;
};

type PiLike = {
  registerProvider: (name: string, config: ReturnType<typeof buildOllamaProviderConfig>) => void;
  registerTool: (tool: PiTool) => void;
  setActiveTools: (tools: readonly string[]) => void;
  on: {
    (eventName: "session_start", handler: (event: unknown, ctx: { setThinkingLevel: (level: ThinkingLevel) => void }) => void): void;
    (eventName: "before_agent_start", handler: (event: unknown, ctx: { setThinkingLevel: (level: ThinkingLevel) => void }) => { systemPrompt: string }): void;
    (eventName: "before_provider_request", handler: (event: BeforeProviderRequestEvent) => unknown): void;
    (eventName: "tool_call", handler: (event: ToolCallEvent) => ToolCallBlock | void): void;
  };
};

const BIT_OPS_PARAMETERS = {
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
} as const;

function isReadToolCallEvent(event: ToolCallEvent): event is ReadToolCallEvent {
  if (event.toolName !== "read" || typeof event.input !== "object" || event.input === null) {
    return false;
  }

  return typeof (event.input as { path?: unknown }).path === "string";
}

function applyThinkingLevel(ctx: { setThinkingLevel: (level: ThinkingLevel) => void }, config: ExperimentConfig) {
  if (config.thinkingLevel !== undefined) {
    ctx.setThinkingLevel(config.thinkingLevel);
  }
}

export function registerExtension(pi: PiLike, config: ExperimentConfig = readExperimentConfig()) {
  pi.registerProvider(
    OLLAMA_PROVIDER_NAME,
    buildOllamaProviderConfig(undefined, {
      modelReasoning: config.modelReasoning,
      supportsReasoningEffort: config.supportsReasoningEffort,
    }),
  );

  pi.registerTool({
    name: TOOL_NAME,
    description: "Run exact 8-bit bit operations via the canonical Python helper.",
    parameters: BIT_OPS_PARAMETERS,
    strict: true,
    execute: async (input) => {
      const text = await runBitOps(input);
      return {
        content: [{ type: "text", text }],
      };
    },
  });

  const activateTools = () => {
    pi.setActiveTools(ACTIVE_TOOLS);
  };

  pi.on("session_start", (_event, ctx) => {
    activateTools();
    applyThinkingLevel(ctx, config);
  });

  pi.on("before_agent_start", (_event, ctx) => {
    activateTools();
    applyThinkingLevel(ctx, config);
    return { systemPrompt: NEMOTRON_SYSTEM_PROMPT };
  });

  pi.on("before_provider_request", (event) => {
    const patchedPayload = applyRequestPatch(event.payload, config);
    if (config.requestLogPath !== undefined) {
      appendPayloadLog(config.requestLogPath, config, patchedPayload);
    }
    return patchedPayload;
  });

  pi.on("tool_call", (event) => {
    if (event.toolName === TOOL_NAME) {
      return;
    }

    if (isReadToolCallEvent(event)) {
      const decision = evaluateReadAccess(process.cwd(), event.input.path);
      if (decision.allowed) {
        return;
      }

      return {
        block: true,
        reason: decision.reason,
      };
    }

    return {
      block: true,
      reason: "Only `read` and `bit_ops` are available for this agent.",
    };
  });
}

const extension = (pi: PiLike) => {
  registerExtension(pi);
};

export default extension;

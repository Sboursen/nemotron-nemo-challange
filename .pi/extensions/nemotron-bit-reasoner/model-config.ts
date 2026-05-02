export const OLLAMA_PROVIDER_NAME = "ollama";
export const NEMOTRON_MODEL_ID = "nemotron-3-nano:30b-cloud";
export const NEMOTRON_MODEL_REF = `${OLLAMA_PROVIDER_NAME}/${NEMOTRON_MODEL_ID}`;

export type ProviderConfigOptions = {
  modelReasoning?: boolean;
  supportsReasoningEffort?: boolean | "omit";
};

function buildCompatConfig(supportsReasoningEffort: boolean | "omit" = false) {
  const compat: {
    supportsDeveloperRole: false;
    supportsReasoningEffort?: boolean;
  } = {
    supportsDeveloperRole: false,
  };

  if (supportsReasoningEffort !== "omit") {
    compat.supportsReasoningEffort = supportsReasoningEffort;
  }

  return compat;
}

export function buildOllamaProviderConfig(
  baseUrl = "http://127.0.0.1:11434/v1",
  options: ProviderConfigOptions = {},
) {
  const modelReasoning = options.modelReasoning ?? false;
  const supportsReasoningEffort = options.supportsReasoningEffort ?? false;
  const compat = buildCompatConfig(supportsReasoningEffort);

  return {
    baseUrl,
    apiKey: "ollama",
    api: "openai-completions",
    compat,
    models: [
      {
        id: NEMOTRON_MODEL_ID,
        name: "Nemotron 3 Nano 30B Cloud",
        api: "openai-completions",
        reasoning: modelReasoning,
        input: ["text"],
        cost: {
          input: 0,
          output: 0,
          cacheRead: 0,
          cacheWrite: 0,
        },
        contextWindow: 8192,
        maxTokens: 4096,
        compat,
      },
    ],
  };
}

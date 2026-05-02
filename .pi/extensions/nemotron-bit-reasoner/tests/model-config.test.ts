import test from "node:test";
import assert from "node:assert/strict";

import {
  buildOllamaProviderConfig,
  NEMOTRON_MODEL_ID,
  NEMOTRON_MODEL_REF,
  OLLAMA_PROVIDER_NAME,
} from "../model-config.ts";

test("provider config registers the expected Ollama model", () => {
  const config = buildOllamaProviderConfig();

  assert.equal(OLLAMA_PROVIDER_NAME, "ollama");
  assert.equal(NEMOTRON_MODEL_ID, "nemotron-3-nano:30b-cloud");
  assert.equal(NEMOTRON_MODEL_REF, "ollama/nemotron-3-nano:30b-cloud");
  assert.equal(config.baseUrl, "http://127.0.0.1:11434/v1");
  assert.equal(config.api, "openai-completions");
  assert.equal(config.apiKey, "ollama");
  assert.equal(config.compat.supportsDeveloperRole, false);
  assert.equal(config.compat.supportsReasoningEffort, false);
  assert.equal(config.models.length, 1);
  assert.deepEqual(config.models[0], {
    id: "nemotron-3-nano:30b-cloud",
    name: "Nemotron 3 Nano 30B Cloud",
    api: "openai-completions",
    reasoning: false,
    input: ["text"],
    cost: {
      input: 0,
      output: 0,
      cacheRead: 0,
      cacheWrite: 0,
    },
    contextWindow: 8192,
    maxTokens: 4096,
    compat: {
      supportsDeveloperRole: false,
      supportsReasoningEffort: false,
    },
  });
});

test("provider config can expose reasoning controls for experiments", () => {
  const config = buildOllamaProviderConfig(undefined, {
    modelReasoning: true,
    supportsReasoningEffort: "omit",
  });

  assert.equal(config.models[0].reasoning, true);
  assert.deepEqual(config.compat, {
    supportsDeveloperRole: false,
  });
  assert.deepEqual(config.models[0].compat, {
    supportsDeveloperRole: false,
  });
});

import assert from "node:assert/strict";
import test from "node:test";

import { readExperimentConfig } from "../experiment-config.ts";

test("experiment config reads defaults", () => {
  const config = readExperimentConfig({});

  assert.deepEqual(config, {
    variantName: "baseline",
    requestLogPath: undefined,
    temperature: undefined,
    modelReasoning: false,
    supportsReasoningEffort: false,
    thinkingLevel: undefined,
    injectReasoningEffort: undefined,
    injectReasoningObjectEffort: undefined,
  });
});

test("experiment config reads all supported overrides", () => {
  const config = readExperimentConfig({
    NEMOTRON_PI_VARIANT_NAME: "stage1-1d",
    NEMOTRON_PI_REQUEST_LOG_PATH: "/tmp/payloads.jsonl",
    NEMOTRON_PI_TEMPERATURE: "0.2",
    NEMOTRON_PI_MODEL_REASONING: "true",
    NEMOTRON_PI_SUPPORTS_REASONING_EFFORT: "omit",
    NEMOTRON_PI_THINKING_LEVEL: "off",
    NEMOTRON_PI_INJECT_REASONING_EFFORT: "none",
    NEMOTRON_PI_INJECT_REASONING_OBJECT_EFFORT: "none",
  });

  assert.deepEqual(config, {
    variantName: "stage1-1d",
    requestLogPath: "/tmp/payloads.jsonl",
    temperature: 0.2,
    modelReasoning: true,
    supportsReasoningEffort: "omit",
    thinkingLevel: "off",
    injectReasoningEffort: "none",
    injectReasoningObjectEffort: "none",
  });
});

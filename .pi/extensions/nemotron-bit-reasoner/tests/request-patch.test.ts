import assert from "node:assert/strict";
import { mkdtempSync, readFileSync } from "node:fs";
import os from "node:os";
import path from "node:path";
import test from "node:test";

import type { ExperimentConfig } from "../experiment-config.ts";
import { appendPayloadLog, applyRequestPatch, summarizePayloadFields } from "../request-patch.ts";

const baselineConfig: ExperimentConfig = {
  variantName: "baseline",
  requestLogPath: undefined,
  temperature: undefined,
  modelReasoning: false,
  supportsReasoningEffort: false,
  thinkingLevel: undefined,
  injectReasoningEffort: undefined,
  injectReasoningObjectEffort: undefined,
};

test("request patch injects temperature and reasoning controls", () => {
  const patched = applyRequestPatch(
    {
      messages: [{ role: "user", content: "hi" }],
      reasoning: { budget: 32 },
    },
    {
      ...baselineConfig,
      temperature: 0.1,
      injectReasoningEffort: "none",
      injectReasoningObjectEffort: "none",
    },
  );

  assert.deepEqual(patched, {
    messages: [{ role: "user", content: "hi" }],
    temperature: 0.1,
    reasoning_effort: "none",
    reasoning: {
      budget: 32,
      effort: "none",
    },
  });
});

test("payload summary reports control field presence", () => {
  assert.deepEqual(
    summarizePayloadFields({
      temperature: 0.3,
      reasoning_effort: "none",
      reasoning: { effort: "none" },
    }),
    {
      hasTemperature: true,
      temperature: 0.3,
      hasReasoningEffort: true,
      reasoningEffort: "none",
      hasReasoningObject: true,
      reasoningObjectEffort: "none",
    },
  );
});

test("payload logger writes jsonl entries", () => {
  const tempDir = mkdtempSync(path.join(os.tmpdir(), "nemotron-payload-log-"));
  const logPath = path.join(tempDir, "payloads.jsonl");

  appendPayloadLog(logPath, baselineConfig, { temperature: 0.2 });

  const lines = readFileSync(logPath, "utf8").trim().split("\n");
  assert.equal(lines.length, 1);

  const entry = JSON.parse(lines[0]);
  assert.equal(entry.variantName, "baseline");
  assert.equal(entry.payload.temperature, 0.2);
  assert.equal(entry.payloadFieldSummary.hasTemperature, true);
});

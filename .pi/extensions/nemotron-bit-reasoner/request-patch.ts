import { appendFileSync, mkdirSync } from "node:fs";
import path from "node:path";

import type { ExperimentConfig } from "./experiment-config.ts";

type JsonObject = Record<string, unknown>;

function isJsonObject(value: unknown): value is JsonObject {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function cloneJsonObject(value: JsonObject): JsonObject {
  return Object.fromEntries(
    Object.entries(value).map(([key, entryValue]) => {
      if (Array.isArray(entryValue)) {
        return [key, entryValue.map((item) => (isJsonObject(item) ? cloneJsonObject(item) : item))];
      }

      if (isJsonObject(entryValue)) {
        return [key, cloneJsonObject(entryValue)];
      }

      return [key, entryValue];
    }),
  );
}

export function applyRequestPatch(payload: unknown, config: ExperimentConfig) {
  if (!isJsonObject(payload)) {
    return payload;
  }

  const patched = cloneJsonObject(payload);

  if (config.temperature !== undefined) {
    patched.temperature = config.temperature;
  }

  if (config.injectReasoningEffort !== undefined) {
    patched.reasoning_effort = config.injectReasoningEffort;
  }

  if (config.injectReasoningObjectEffort !== undefined) {
    const reasoning = isJsonObject(patched.reasoning) ? cloneJsonObject(patched.reasoning) : {};
    reasoning.effort = config.injectReasoningObjectEffort;
    patched.reasoning = reasoning;
  }

  return patched;
}

export function summarizePayloadFields(payload: unknown) {
  if (!isJsonObject(payload)) {
    return {
      hasTemperature: false,
      temperature: undefined,
      hasReasoningEffort: false,
      reasoningEffort: undefined,
      hasReasoningObject: false,
      reasoningObjectEffort: undefined,
    };
  }

  const reasoning = isJsonObject(payload.reasoning) ? payload.reasoning : undefined;

  return {
    hasTemperature: Object.hasOwn(payload, "temperature"),
    temperature: payload.temperature,
    hasReasoningEffort: Object.hasOwn(payload, "reasoning_effort"),
    reasoningEffort: payload.reasoning_effort,
    hasReasoningObject: reasoning !== undefined,
    reasoningObjectEffort: reasoning?.effort,
  };
}

export function appendPayloadLog(logPath: string, config: ExperimentConfig, payload: unknown) {
  mkdirSync(path.dirname(logPath), { recursive: true });
  const entry = {
    variantName: config.variantName,
    temperatureSetting: config.temperature,
    modelReasoning: config.modelReasoning,
    supportsReasoningEffort: config.supportsReasoningEffort,
    thinkingLevel: config.thinkingLevel,
    injectReasoningEffort: config.injectReasoningEffort,
    injectReasoningObjectEffort: config.injectReasoningObjectEffort,
    payloadFieldSummary: summarizePayloadFields(payload),
    payload,
  };
  appendFileSync(logPath, `${JSON.stringify(entry)}\n`, "utf8");
}

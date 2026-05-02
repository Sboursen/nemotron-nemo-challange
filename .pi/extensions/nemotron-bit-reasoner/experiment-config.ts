export type ThinkingLevel = "off" | "minimal" | "low" | "medium" | "high" | "xhigh";

export type SupportsReasoningEffort = boolean | "omit";

export type ExperimentConfig = {
  variantName: string;
  requestLogPath?: string;
  temperature?: number;
  modelReasoning: boolean;
  supportsReasoningEffort: SupportsReasoningEffort;
  thinkingLevel?: ThinkingLevel;
  injectReasoningEffort?: string;
  injectReasoningObjectEffort?: string;
};

type EnvMap = Record<string, string | undefined>;

const DEFAULT_VARIANT_NAME = "baseline";

function parseBoolean(value: string | undefined, fallback: boolean) {
  if (value === undefined || value === "") {
    return fallback;
  }

  const normalized = value.trim().toLowerCase();
  if (normalized === "true") {
    return true;
  }
  if (normalized === "false") {
    return false;
  }

  throw new Error(`Invalid boolean value: ${value}`);
}

function parseSupportsReasoningEffort(value: string | undefined): SupportsReasoningEffort {
  if (value === undefined || value === "") {
    return false;
  }

  const normalized = value.trim().toLowerCase();
  if (normalized === "omit") {
    return "omit";
  }

  return parseBoolean(value, false);
}

function parseThinkingLevel(value: string | undefined): ThinkingLevel | undefined {
  if (value === undefined || value === "") {
    return undefined;
  }

  const normalized = value.trim().toLowerCase();
  if (
    normalized === "off" ||
    normalized === "minimal" ||
    normalized === "low" ||
    normalized === "medium" ||
    normalized === "high" ||
    normalized === "xhigh"
  ) {
    return normalized;
  }

  throw new Error(`Invalid thinking level: ${value}`);
}

function parseTemperature(value: string | undefined) {
  if (value === undefined || value === "") {
    return undefined;
  }

  const parsed = Number(value);
  if (Number.isNaN(parsed)) {
    throw new Error(`Invalid temperature value: ${value}`);
  }

  return parsed;
}

function cleanString(value: string | undefined) {
  if (value === undefined) {
    return undefined;
  }

  const trimmed = value.trim();
  return trimmed === "" ? undefined : trimmed;
}

export function readExperimentConfig(env: EnvMap = process.env): ExperimentConfig {
  return {
    variantName: cleanString(env.NEMOTRON_PI_VARIANT_NAME) ?? DEFAULT_VARIANT_NAME,
    requestLogPath: cleanString(env.NEMOTRON_PI_REQUEST_LOG_PATH),
    temperature: parseTemperature(env.NEMOTRON_PI_TEMPERATURE),
    modelReasoning: parseBoolean(env.NEMOTRON_PI_MODEL_REASONING, false),
    supportsReasoningEffort: parseSupportsReasoningEffort(env.NEMOTRON_PI_SUPPORTS_REASONING_EFFORT),
    thinkingLevel: parseThinkingLevel(env.NEMOTRON_PI_THINKING_LEVEL),
    injectReasoningEffort: cleanString(env.NEMOTRON_PI_INJECT_REASONING_EFFORT),
    injectReasoningObjectEffort: cleanString(env.NEMOTRON_PI_INJECT_REASONING_OBJECT_EFFORT),
  };
}

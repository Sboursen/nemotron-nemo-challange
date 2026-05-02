import path from "node:path";

const ALLOWED_READ_BASENAMES = new Set(["problem_prompt.md", "v7_vocabulary.md"]);

export type ReadAccessDecision =
  | { allowed: true; resolvedPath: string }
  | { allowed: false; reason: string };

export function evaluateReadAccess(workingDirectory: string, requestedPath: string): ReadAccessDecision {
  if (!requestedPath) {
    return { allowed: false, reason: "Read blocked: missing path." };
  }

  const cwd = path.resolve(workingDirectory);
  const resolvedPath = path.resolve(cwd, requestedPath);
  const basename = path.basename(resolvedPath);

  if (basename === "v7_formula.md") {
    return { allowed: false, reason: "Read blocked: `v7_formula.md` is not available to this agent." };
  }

  if (!ALLOWED_READ_BASENAMES.has(basename)) {
    return {
      allowed: false,
      reason: "Read blocked: only `problem_prompt.md` and `v7_vocabulary.md` may be read.",
    };
  }

  if (path.dirname(resolvedPath) !== cwd) {
    return {
      allowed: false,
      reason: "Read blocked: the agent may only read the local example copies of the allowed files.",
    };
  }

  return { allowed: true, resolvedPath };
}

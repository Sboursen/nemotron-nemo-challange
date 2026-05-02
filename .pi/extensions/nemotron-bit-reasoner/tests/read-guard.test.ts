import test from "node:test";
import assert from "node:assert/strict";
import path from "node:path";

import { evaluateReadAccess } from "../read-guard.ts";

const cwd = "/repo/examples/0245b9bb";

test("allows local problem prompt", () => {
  const decision = evaluateReadAccess(cwd, "problem_prompt.md");

  assert.deepEqual(decision, {
    allowed: true,
    resolvedPath: path.join(cwd, "problem_prompt.md"),
  });
});

test("allows local vocabulary file", () => {
  const decision = evaluateReadAccess(cwd, "./v7_vocabulary.md");

  assert.deepEqual(decision, {
    allowed: true,
    resolvedPath: path.join(cwd, "v7_vocabulary.md"),
  });
});

test("allows dot-relative local prompt", () => {
  const decision = evaluateReadAccess(cwd, "./problem_prompt.md");

  assert.deepEqual(decision, {
    allowed: true,
    resolvedPath: path.join(cwd, "problem_prompt.md"),
  });
});

test("blocks missing path", () => {
  const decision = evaluateReadAccess(cwd, "");

  assert.deepEqual(decision, {
    allowed: false,
    reason: "Read blocked: missing path.",
  });
});

test("blocks formula file explicitly", () => {
  const decision = evaluateReadAccess(cwd, "v7_formula.md");

  assert.deepEqual(decision, {
    allowed: false,
    reason: "Read blocked: `v7_formula.md` is not available to this agent.",
  });
});

test("blocks absolute path to an allowed file outside the current directory", () => {
  const decision = evaluateReadAccess(cwd, "/repo/examples/other/problem_prompt.md");

  assert.deepEqual(decision, {
    allowed: false,
    reason: "Read blocked: the agent may only read the local example copies of the allowed files.",
  });
});

test("blocks nested path to an allowed basename", () => {
  const decision = evaluateReadAccess(cwd, "subdir/problem_prompt.md");

  assert.deepEqual(decision, {
    allowed: false,
    reason: "Read blocked: the agent may only read the local example copies of the allowed files.",
  });
});

test("blocks traversal to sibling copies", () => {
  const decision = evaluateReadAccess(cwd, "../other/problem_prompt.md");

  assert.deepEqual(decision, {
    allowed: false,
    reason: "Read blocked: the agent may only read the local example copies of the allowed files.",
  });
});

test("blocks unrelated files", () => {
  const decision = evaluateReadAccess(cwd, "gold_answer.md");

  assert.deepEqual(decision, {
    allowed: false,
    reason: "Read blocked: only `problem_prompt.md` and `v7_vocabulary.md` may be read.",
  });
});

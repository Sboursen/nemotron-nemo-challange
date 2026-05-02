import test from "node:test";
import assert from "node:assert/strict";

import { buildBitOpsCommand, getBitOpsScriptPath, getTonghuikangRoot, runBitOps } from "../bit-ops.ts";

test("buildBitOpsCommand targets the canonical python helper", () => {
  const spec = buildBitOpsCommand({ op: "xor", a: "0b10101010", b: "0b01010101" });

  assert.equal(spec.command, "uv");
  assert.equal(spec.cwd, getTonghuikangRoot());
  assert.deepEqual(spec.args, [
    "run",
    "python",
    getBitOpsScriptPath(),
    "--op",
    "xor",
    "--a",
    "0b10101010",
    "--b",
    "0b01010101",
  ]);
});

test("runBitOps returns trimmed stdout from the executor", async () => {
  const output = await runBitOps(
    { op: "not", a: "0b00000000" },
    async (spec) => {
      assert.equal(spec.command, "uv");
      return {
        stdout: '{"ok": true, "result": "0b11111111"}\n',
        stderr: "",
        exitCode: 0,
      };
    },
  );

  assert.equal(output, '{"ok": true, "result": "0b11111111"}');
});

test("runBitOps surfaces stderr on failure", async () => {
  await assert.rejects(
    runBitOps({ op: "shl", a: "0b00000000", k: "9" }, async () => ({
      stdout: "",
      stderr: "invalid k\n",
      exitCode: 1,
    })),
    /invalid k/,
  );
});

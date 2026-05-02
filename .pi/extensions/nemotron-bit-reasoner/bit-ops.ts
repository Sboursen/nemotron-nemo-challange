import { spawn } from "node:child_process";
import { fileURLToPath } from "node:url";

export type BitOpsInput = {
  op: string;
  a?: string;
  b?: string;
  c?: string;
  k?: string;
};

export type CommandSpec = {
  command: string;
  args: string[];
  cwd: string;
};

export type CommandResult = {
  stdout: string;
  stderr: string;
  exitCode: number;
};

export type CommandExecutor = (spec: CommandSpec) => Promise<CommandResult>;

export function getTonghuikangRoot() {
  return fileURLToPath(new URL("../../..", import.meta.url));
}

export function getBitOpsScriptPath() {
  return fileURLToPath(new URL("../../../.opencode/tools/bit_ops.py", import.meta.url));
}

export function buildBitOpsCommand(input: BitOpsInput): CommandSpec {
  const args = ["run", "python", getBitOpsScriptPath(), "--op", input.op];

  if (input.a !== undefined) {
    args.push("--a", input.a);
  }
  if (input.b !== undefined) {
    args.push("--b", input.b);
  }
  if (input.c !== undefined) {
    args.push("--c", input.c);
  }
  if (input.k !== undefined) {
    args.push("--k", input.k);
  }

  return {
    command: "uv",
    args,
    cwd: getTonghuikangRoot(),
  };
}

export async function spawnCommand(spec: CommandSpec): Promise<CommandResult> {
  return await new Promise((resolve, reject) => {
    const child = spawn(spec.command, spec.args, {
      cwd: spec.cwd,
      stdio: ["ignore", "pipe", "pipe"],
    });

    let stdout = "";
    let stderr = "";

    child.stdout.on("data", (chunk) => {
      stdout += chunk.toString();
    });

    child.stderr.on("data", (chunk) => {
      stderr += chunk.toString();
    });

    child.on("error", reject);
    child.on("close", (code) => {
      resolve({ stdout, stderr, exitCode: code ?? 1 });
    });
  });
}

export async function runBitOps(input: BitOpsInput, executor: CommandExecutor = spawnCommand) {
  const result = await executor(buildBitOpsCommand(input));

  if (result.exitCode !== 0) {
    const message = result.stderr.trim() || `bit_ops failed with exit code ${result.exitCode}`;
    throw new Error(message);
  }

  return result.stdout.trim();
}

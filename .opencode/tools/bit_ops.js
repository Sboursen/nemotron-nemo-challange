import { z } from "zod"
import { fileURLToPath } from "node:url"

export default {
  description: "Runs exact primitive 8-bit bit operations via the Python helper",
  args: {
    op: z.string().describe("Primitive op: not, shl, shr, rotl, and, or, xor, maj, or ch"),
    a: z.string().optional().describe("Primary 8-bit input, formatted like 0b01010101 or 01010101"),
    b: z.string().optional().describe("Second 8-bit input for binary and ternary ops"),
    c: z.string().optional().describe("Third 8-bit input for ternary ops"),
    k: z.string().optional().describe("Shift or rotate distance for shl, shr, and rotl, formatted like 0, 1, ..., 7"),
  },
  async execute(args, context) {
    const script = fileURLToPath(new URL("./bit_ops.py", import.meta.url))
    const command = ["uv", "run", "python", script, "--op", args.op]

    if (args.a !== undefined) {
      command.push("--a", args.a)
    }
    if (args.b !== undefined) {
      command.push("--b", args.b)
    }
    if (args.c !== undefined) {
      command.push("--c", args.c)
    }
    if (args.k !== undefined) {
      command.push("--k", args.k)
    }

    const subprocess = Bun.spawn(command, {
      cwd: context.directory,
      stdout: "pipe",
      stderr: "pipe",
    })
    const stdout = await new Response(subprocess.stdout).text()
    const stderr = await new Response(subprocess.stderr).text()
    const exitCode = await subprocess.exited
    if (exitCode !== 0) {
      throw new Error(stderr.trim() || `bit_ops.py exited with code ${exitCode}`)
    }

    return stdout.trim()
  },
}

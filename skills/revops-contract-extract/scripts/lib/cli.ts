/** Shared CLI plumbing: strict flags, one JSON document on stdout, exit 0 or exit 1 with {"error": ...}. */

export type FlagKind = "string" | "number" | "boolean";

export class UsageError extends Error {}

export function parseFlags(argv: string[], spec: Record<string, FlagKind>, usage: string): Record<string, string | number | boolean> {
  const out: Record<string, string | number | boolean> = {};
  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i] ?? "";
    if (arg === "--help" || arg === "-h") throw new UsageError(`usage: ${usage}`);
    if (!arg.startsWith("--")) throw new UsageError(`unexpected argument "${arg}"; usage: ${usage}`);
    const [rawName, inline] = arg.slice(2).split(/=(.*)/s, 2) as [string, string | undefined];
    const kind = spec[rawName];
    if (kind === undefined) throw new UsageError(`unknown flag --${rawName}; usage: ${usage}`);
    if (kind === "boolean") {
      out[rawName] = inline === undefined ? true : inline !== "false";
      continue;
    }
    const value = inline ?? argv[i + 1];
    if (inline === undefined) i += 1;
    if (value === undefined || (inline === undefined && value.startsWith("--"))) throw new UsageError(`--${rawName} needs a value; usage: ${usage}`);
    if (kind === "number") {
      const n = Number(value);
      if (!Number.isFinite(n) || n <= 0) throw new UsageError(`--${rawName} must be a positive number`);
      out[rawName] = n;
    } else out[rawName] = value;
  }
  return out;
}

export function requireString(flags: Record<string, unknown>, name: string, usage: string): string {
  const value = flags[name];
  if (typeof value !== "string" || value === "") throw new UsageError(`--${name} is required; usage: ${usage}`);
  return value;
}

export function emit(doc: unknown): void {
  process.stdout.write(`${JSON.stringify(doc, null, 2)}\n`);
}

export function fail(message: string, extra: Record<string, unknown> = {}): never {
  process.stdout.write(`${JSON.stringify({ error: message, ...extra }, null, 2)}\n`);
  process.exit(1);
}

/** Run a CLI body: any error becomes {"error"} on stdout and exit 1, with no stack trace. */
export function runCli(body: () => Promise<void>): void {
  const onError = (error: unknown): void => {
    const message = error instanceof Error ? error.message : String(error);
    const extra = (error as { kind?: string })?.kind !== undefined ? { kind: (error as { kind: string }).kind } : {};
    fail(message.split("\n")[0] ?? "unknown error", extra);
  };
  process.on("uncaughtException", onError);
  process.on("unhandledRejection", onError);
  body().catch(onError);
}

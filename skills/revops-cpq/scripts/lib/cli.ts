import { InputError } from "./check.ts";

/**
 * One CLI per job: flags in, one JSON document on stdout, exit 0; or `{"error": ...}` on stdout and exit 1. No prompts,
 * nothing read from stdin, nothing sent anywhere.
 */

export type Args = Record<string, string | boolean>;

export function parseArgs(argv: readonly string[], values: readonly string[], flags: readonly string[] = []): Args {
  const out: Args = {};
  for (let at = 0; at < argv.length; at += 1) {
    const arg = argv[at]!;
    if (!arg.startsWith("--")) throw new InputError(`unexpected argument "${arg}"`);
    const [name, inline] = arg.slice(2).split(/=(.*)/s, 2) as [string, string | undefined];
    if (flags.includes(name)) {
      out[name] = true;
      continue;
    }
    if (!values.includes(name)) throw new InputError(`unknown option --${name}; options: ${[...values, ...flags].map((one) => `--${one}`).join(", ")}`);
    const value = inline ?? argv[at + 1];
    if (value === undefined || (inline === undefined && value.startsWith("--"))) throw new InputError(`--${name} needs a value`);
    out[name] = value;
    if (inline === undefined) at += 1;
  }
  return out;
}

export function need(args: Args, name: string): string {
  const value = args[name];
  if (typeof value !== "string" || value.trim() === "") throw new InputError(`--${name} is required`);
  return value;
}
export const maybe = (args: Args, name: string): string | undefined => (typeof args[name] === "string" ? (args[name] as string) : undefined);

/** Run a command: its result as JSON on stdout and exit 0, or the error as JSON and exit 1. */
export function run(command: () => Record<string, unknown>): void {
  try {
    const result = command();
    process.stdout.write(`${JSON.stringify(result, null, 2)}\n`);
    process.exitCode = result["ok"] === false ? 1 : 0;
  } catch (thrown) {
    const error = thrown instanceof InputError ? { error: thrown.message, ...(thrown.details ?? {}) } : { error: `unexpected failure: ${thrown instanceof Error ? thrown.message : String(thrown)}` };
    process.stdout.write(`${JSON.stringify(error, null, 2)}\n`);
    process.exitCode = 1;
  }
}

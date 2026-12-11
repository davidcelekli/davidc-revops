/**
 * Hand-written input checks. Each reader takes a value and the path it came from, returns the typed value or throws an
 * InputError naming the path, so a mistake in a file says where it is. Unknown keys are refused, so a typo is never
 * silently ignored.
 */

import { plainDecimal, WHOLE_DIGITS } from "./money.ts";

export class InputError extends Error {
  readonly details: Record<string, unknown> | undefined;
  constructor(message: string, details?: Record<string, unknown>) {
    super(message);
    this.details = details;
  }
}

export type Obj = Record<string, unknown>;
export const DATE = /^\d{4}-\d{2}-\d{2}$/;
export const KEY = /^[a-z][a-z0-9_]{0,40}$/;
/** A name in a quote's `values`: `seller_name`. Dotted names belong to customer.* and the signatories. */
export const VALUE_KEY_PATTERN = /^[a-z][a-z0-9_]*$/;
/** Variables the engine and the roster fill; a quote's `values` may not set them. */
export const RESERVED_VALUES = ["currency", "term", "term_months", "start_on", "end_on", "tcv", "acv", "net_total", "total", "customer", "name"] as const;
/** Why `key` cannot be a quote value, or null. */
export function valueKeyProblem(key: string): string | null {
  if (!VALUE_KEY_PATTERN.test(key)) return `"${key}" is not a valid name (lower case letters, digits, underscores; customer.* goes in customer, a signer's name, email and title in signatories)`;
  if ((RESERVED_VALUES as readonly string[]).includes(key)) return `"${key}" is filled by the engine from the quote itself and cannot be set in values`;
  return null;
}

export const fail = (path: string, message: string): never => {
  throw new InputError(`${path}: ${message}`);
};

export function object(value: unknown, path: string, allowed?: readonly string[]): Obj {
  if (typeof value !== "object" || value === null || Array.isArray(value)) return fail(path, "must be an object");
  if (allowed !== undefined) {
    const unknown = Object.keys(value).filter((key) => !allowed.includes(key));
    if (unknown.length > 0) fail(path, `unknown key${unknown.length > 1 ? "s" : ""} ${unknown.map((key) => `"${key}"`).join(", ")}; allowed: ${allowed.join(", ")}`);
  }
  return value as Obj;
}

export function array(value: unknown, path: string, min = 0, max = 1000): unknown[] {
  if (!Array.isArray(value)) return fail(path, "must be a list");
  if (value.length < min) fail(path, `needs at least ${min} item${min === 1 ? "" : "s"}`);
  if (value.length > max) fail(path, `has more than ${max} items`);
  return value;
}

interface TextOptions { min?: number; max?: number; pattern?: RegExp; hint?: string }
export function text(value: unknown, path: string, options: TextOptions = {}): string {
  if (typeof value !== "string") return fail(path, "must be text");
  const { min = 0, max = 2000, pattern, hint } = options;
  if (value.trim().length < min) fail(path, min === 1 ? "must not be empty" : `needs at least ${min} characters`);
  if (value.length > max) fail(path, `is longer than ${max} characters`);
  if (pattern !== undefined && !pattern.test(value)) fail(path, hint ?? `does not match ${pattern}`);
  return value;
}
export const optionalText = (value: unknown, path: string, options: TextOptions = {}): string | undefined =>
  value === undefined || value === null ? undefined : text(value, path, options);

/** A decimal written as text ("12.5") or a plain JSON number that reads as one; kept as text. `whole`: digits before the point. */
export function decimal(value: unknown, path: string, range?: { min?: bigint; max?: bigint; whole?: number }): string {
  const raw = typeof value === "number" && Number.isFinite(value) ? String(value) : value;
  if (typeof raw !== "string") return fail(path, "must be a decimal number such as \"12.5\"");
  const whole = range?.whole ?? WHOLE_DIGITS;
  const clean = plainDecimal(raw, whole);
  if (clean === null) return fail(path, `"${raw}" is not a decimal number (up to ${whole} digits, 6 after the point; commas only between thousands)`);
  if (range !== undefined) {
    const [digits = "0", fraction = ""] = clean.replace(/^-/, "").split(".");
    const millionths = (BigInt(digits) * 1_000_000n + BigInt(fraction.padEnd(6, "0"))) * (clean.startsWith("-") ? -1n : 1n);
    if (range.min !== undefined && millionths < range.min * 1_000_000n) fail(path, `must be at least ${range.min}`);
    if (range.max !== undefined && millionths > range.max * 1_000_000n) fail(path, `must be at most ${range.max}`);
  }
  return clean;
}
export const optionalDecimal = (value: unknown, path: string, range?: { min?: bigint; max?: bigint; whole?: number }): string | undefined =>
  value === undefined || value === null || value === "" ? undefined : decimal(value, path, range);

export function integer(value: unknown, path: string, min: number, max: number): number {
  const raw = typeof value === "string" && /^-?\d+$/.test(value.trim()) ? Number(value.trim()) : value;
  if (typeof raw !== "number" || !Number.isInteger(raw)) return fail(path, "must be a whole number");
  if (raw < min || raw > max) fail(path, `must be from ${min} to ${max}`);
  return raw;
}

export function bool(value: unknown, path: string, fallback: boolean): boolean {
  if (value === undefined || value === null || value === "") return fallback;
  if (typeof value === "boolean") return value;
  if (typeof value === "string") {
    const clean = value.trim().toLowerCase();
    if (["true", "yes", "y", "1"].includes(clean)) return true;
    if (["false", "no", "n", "0"].includes(clean)) return false;
  }
  return fail(path, "must be true or false");
}

export function date(value: unknown, path: string): string {
  const raw = text(value, path, { pattern: DATE, hint: "must be a date as YYYY-MM-DD" });
  const [y, m, d] = raw.split("-").map(Number) as [number, number, number];
  const back = new Date(Date.UTC(y, m - 1, d)).toISOString().slice(0, 10);
  if (back !== raw) fail(path, `${raw} is not a calendar date`);
  return raw;
}
export const optionalDate = (value: unknown, path: string): string | null => (value === undefined || value === null || value === "" ? null : date(value, path));

export function oneOf<T extends string>(value: unknown, path: string, options: readonly T[]): T {
  if (typeof value !== "string" || !(options as readonly string[]).includes(value)) return fail(path, `must be one of ${options.join(", ")}`);
  return value as T;
}

/** A record of text values with checked keys. */
export function textRecord(value: unknown, path: string, keyPattern: RegExp, max = 2000, keyProblem?: (key: string) => string | null): Record<string, string> {
  if (value === undefined || value === null) return {};
  const raw = object(value, path);
  const out: Record<string, string> = {};
  for (const [key, one] of Object.entries(raw)) {
    if (!keyPattern.test(key)) fail(`${path}.${key}`, `"${key}" is not a valid name (lower case letters, digits, underscores)`);
    const problem = keyProblem?.(key) ?? null;
    if (problem !== null) fail(`${path}.${key}`, problem);
    out[key] = typeof one === "number" ? String(one) : text(one, `${path}.${key}`, { max });
  }
  return out;
}

const STAMP = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})(?::(\d{2})(?:\.\d+)?)?(Z|[+-]\d{2}:\d{2})?$/;

/** An ISO date and time (2026-12-07T09:30:00, with or without Z or an offset), checked as a real moment; or null. */
export function readStamp(value: string): { wall: number; offsetMinutes: number | null } | null {
  const match = STAMP.exec(value);
  if (match === null) return null;
  const [, y, mo, d, h, mi, s = "00", zone] = match;
  const wall = Date.UTC(Number(y), Number(mo) - 1, Number(d), Number(h), Number(mi), Number(s));
  const back = new Date(wall);
  if (back.getUTCFullYear() !== Number(y) || back.getUTCMonth() !== Number(mo) - 1 || back.getUTCDate() !== Number(d) || Number(h) > 23 || Number(mi) > 59 || Number(s) > 59) return null;
  if (zone === undefined) return { wall, offsetMinutes: null };
  if (zone === "Z") return { wall, offsetMinutes: 0 };
  const hours = Number(zone.slice(1, 3));
  const minutes = Number(zone.slice(4, 6));
  if (hours > 14 || minutes > 59) return null;
  return { wall, offsetMinutes: (zone.startsWith("-") ? -1 : 1) * (hours * 60 + minutes) };
}

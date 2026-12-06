import { mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { spawnSync } from "node:child_process";
import assert from "node:assert/strict";
import { SKILL_DIR } from "./lib/pipeline.ts";

/** Shared by the tests: a scratch folder, small input files, and a CLI run that returns its JSON and exit code. */

export const scratch = (): string => mkdtempSync(join(tmpdir(), "revops-cpq-test-"));
export const SAMPLES = join(SKILL_DIR, "examples-input");

export function writeJson(dir: string, name: string, value: unknown): string {
  const path = join(dir, name);
  writeFileSync(path, `${JSON.stringify(value, null, 2)}\n`);
  return path;
}
export function writeText(dir: string, name: string, text: string): string {
  const path = join(dir, name);
  writeFileSync(path, text);
  return path;
}

export function cli(script: string, args: readonly string[]): { code: number; json: Record<string, unknown>; stdout: string } {
  const result = spawnSync(process.execPath, [join(SKILL_DIR, "scripts", script), ...args], { encoding: "utf8", cwd: SKILL_DIR });
  let json: Record<string, unknown> = {};
  try {
    json = JSON.parse(result.stdout) as Record<string, unknown>;
  } catch {
    json = { unparsed: result.stdout, stderr: result.stderr };
  }
  return { code: result.status ?? -1, json, stdout: result.stdout };
}

/** A two-signer quote over the sample catalogue, ready for a document. */
export function readyQuote(overrides: Record<string, unknown> = {}): Record<string, unknown> {
  return {
    name: "Test order form", template: "order_form", currency: "USD", term_months: 12, start_on: "2027-01-01",
    lines: [{ sku: "PLAT-CORE", quantity: "1" }, { sku: "SEAT", quantity: "20" }],
    customer: { name: "Test Customer", billing_address: "1 Test Road" },
    values: { seller_name: "Seller Ltd", seller_address: "2 Seller Road", order_number: "T-1", offer_expires: "2026-12-31", billing_frequency: "Annually", payment_terms: "Net 30", agreement_date: "2026-01-01" },
    signatories: [
      { role: "client", name: "Casey Client", email: "casey@example.com", title: "CEO" },
      { role: "provider", name: "Pat Provider", email: "pat@example.org", title: "CRO" },
    ],
    ...overrides,
  };
}

/** The hex strings drawn by Tj, decoded from WinAnsi; one entry per text run. */
export function pdfStrings(pdf: Buffer): string[] {
  const text = pdf.toString("latin1");
  const decode = (code: number) => {
    const back: Record<number, string> = { 0x80: "€", 0x91: "‘", 0x92: "’", 0x93: "“", 0x94: "”", 0x95: "•", 0x96: "–", 0x97: "—" };
    return back[code] ?? String.fromCharCode(code);
  };
  const runs = [...text.matchAll(/<([0-9a-f]+)> Tj/g)].map((match) => (match[1]!.match(/../g) ?? []).map((pair) => decode(parseInt(pair, 16))).join(""));
  return [runs.join(""), ...runs];
}

/** Checks the cross-reference table: every offset lands on its object, and startxref on the table. */
export function checkStructure(pdf: Buffer): number {
  const text = pdf.toString("latin1");
  assert.ok(text.startsWith("%PDF-1.4\n"));
  assert.ok(text.endsWith("%%EOF\n"));
  const start = Number(/startxref\n(\d+)\n%%EOF\n$/.exec(text)?.[1]);
  assert.equal(text.slice(start, start + 5), "xref\n");
  const [, first, count] = /^xref\n(\d+) (\d+)\n/.exec(text.slice(start)) ?? [];
  assert.equal(first, "0");
  const entries = text.slice(start).split("\n").slice(2, 2 + Number(count));
  assert.equal(entries[0], "0000000000 65535 f ");
  entries.slice(1).forEach((entry, index) => {
    const offset = Number(entry.slice(0, 10));
    assert.equal(text.slice(offset, offset + `${index + 1} 0 obj`.length), `${index + 1} 0 obj`, `object ${index + 1} is not at its offset`);
  });
  for (const match of text.matchAll(/<< \/Length (\d+) >>\nstream\n/g)) {
    const at = match.index! + match[0].length;
    assert.equal(text.slice(at + Number(match[1]), at + Number(match[1]) + "\nendstream".length), "\nendstream", "a stream length is wrong");
  }
  return Number(count) - 1;
}


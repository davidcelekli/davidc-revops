import { mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { spawnSync } from "node:child_process";
import assert from "node:assert/strict";
import { SKILL_DIR } from "./lib/pipeline.ts";

/** Shared by the tests: a scratch folder, small input files, and a CLI run that returns its JSON and exit code. */

const scratched: string[] = [];
process.on("exit", () => {
  for (const dir of scratched) {
    try {
      rmSync(dir, { recursive: true, force: true });
    } catch {
      // a folder that cannot be removed must not fail a passing test, or keep the others
    }
  }
});
/** A new folder in the system temp folder, removed when this test process ends, also when a test fails. */
export function scratch(): string {
  const dir = mkdtempSync(join(tmpdir(), "revops-cpq-test-"));
  scratched.push(dir);
  return dir;
}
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
    customer: {
      name: "Test Customer", billing_address: "1 Test Road", company_number: "TC-000001", registered_address: "1 Test Road", tax_id: "TX-000001",
      phone: "555-0100", billing_contact: "Bill Payer", billing_email: "billing@example.com", po_number: "PO-1",
    },
    values: {
      seller_name: "Seller Ltd", seller_address: "2 Seller Road", order_number: "T-1", offer_expires: "2026-12-31", billing_frequency: "Annually", payment_terms: "Net 30", agreement_date: "2026-01-01",
      use_case: "Test reporting", permitted_users: "Named users only", entities_covered: "Test Customer only", data_region: "United States",
      payment_method: "Bank transfer", seller_legal_name: "Seller Ltd", remittance_details: "Bank details are printed on each invoice",
    },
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


/**
 * A fixed order form (the starter as it was before it grew billing, use-case and services sections), for tests that
 * edit sections by number: they keep their numbers when the starter in templates/ changes.
 */
export const ORDER_FORM_FIXTURE: Record<string, unknown> = {
  "slug": "order_form",
  "name": "Order form",
  "note": "Example terms, not legal advice. Have your own lawyer review any template before you send it.",
  "roles": [
    {
      "slug": "client",
      "name": "Customer",
      "kind": "signer",
      "step": 1
    },
    {
      "slug": "provider",
      "name": "Provider",
      "kind": "signer",
      "step": 2
    }
  ],
  "sections": [
    {
      "kind": "header",
      "name": "{{seller_name}}",
      "lines": [
        "{{seller_address}}"
      ],
      "reference": "Order {{order_number}}"
    },
    {
      "kind": "title",
      "text": "Order Form"
    },
    {
      "kind": "text",
      "body": "**Example terms, not legal advice.** Replace them with your own reviewed wording before use."
    },
    {
      "kind": "details",
      "title": "Customer",
      "columns": 2,
      "rows": [
        {
          "label": "Customer",
          "value": "{{customer.name}}"
        },
        {
          "label": "Billing address",
          "value": "{{customer.billing_address}}"
        },
        {
          "label": "Contact",
          "value": "{{client.name}}"
        },
        {
          "label": "Contact email",
          "value": "{{client.email}}"
        },
        {
          "label": "Order number",
          "value": "{{order_number}}"
        },
        {
          "label": "Offer valid until",
          "value": "{{offer_expires}}"
        }
      ]
    },
    {
      "kind": "details",
      "title": "Subscription",
      "columns": 2,
      "rows": [
        {
          "label": "Start date",
          "value": "{{start_on}}"
        },
        {
          "label": "End date",
          "value": "{{end_on}}"
        },
        {
          "label": "Term",
          "value": "{{term}}"
        },
        {
          "label": "Currency",
          "value": "{{currency}}"
        },
        {
          "label": "Billing",
          "value": "{{billing_frequency}}"
        },
        {
          "label": "Payment terms",
          "value": "{{payment_terms}}"
        }
      ]
    },
    {
      "kind": "pricing",
      "key": "year_1",
      "title": "Pricing",
      "period": "Year 1",
      "currency": "USD",
      "columns": [
        "sku",
        "description",
        "quantity",
        "unit_price",
        "discount",
        "total"
      ],
      "items": [],
      "show_list_total": true,
      "show_discount_total": true
    },
    {
      "kind": "terms",
      "title": "Commercial terms",
      "numbered": true,
      "clauses": [
        {
          "heading": "Fees",
          "text": "The customer pays the net total of each year shown above, invoiced as set out under Billing and due within the payment terms. Taxes are added where they apply."
        },
        {
          "heading": "Term and renewal",
          "text": "The subscription runs from the start date to the end date. Any renewal is agreed in a new order form."
        },
        {
          "heading": "More units",
          "text": "Units added during the term are priced at the unit prices above, for the rest of the term, on a further order form."
        },
        {
          "heading": "Governing agreement",
          "text": "This order form is made under the agreement between the parties dated {{agreement_date}}. Where the two differ, this order form decides for the items listed above."
        }
      ]
    },
    {
      "kind": "signatures",
      "title": "Signatures",
      "intro": "Each party signs to accept this order form.",
      "parties": [
        {
          "role": "client",
          "label": "{{customer.name}}",
          "lines": [
            "name",
            "title",
            "signature",
            "date"
          ]
        },
        {
          "role": "provider",
          "label": "{{seller_name}}",
          "lines": [
            "name",
            "title",
            "signature",
            "date"
          ]
        }
      ]
    }
  ]
};

/** Legal's approval of exactly the wording a run asked about, as a person would record it. */
export const legalEntry = (pending: unknown): Record<string, unknown> => {
  const need = (pending as { sku: string; wording_hash: string }[]).find((one) => one.sku === "legal_wording");
  assert.ok(need !== undefined, `no legal_wording approval is asked for: ${JSON.stringify(pending)}`);
  return { year: "all", sku: "legal_wording", discount_percent: "0", by: "Lee Park", role: "General Counsel", wording_hash: need.wording_hash };
};
const asks = (json: Record<string, unknown>) => ((json["approvals_pending"] ?? []) as { sku: string }[]).some((one) => one.sku === "legal_wording");

/** price.ts, and when legal wording waits, again with legal's approval recorded in the quote: for tests about something else. */
export function priceLegal(args: readonly string[]): ReturnType<typeof cli> {
  const first = cli("price.ts", args);
  if (!asks(first.json)) return first;
  const at = args.indexOf("--quote") + 1;
  const quote = JSON.parse(readFileSync(args[at]!, "utf8")) as { approved?: unknown[] };
  const path = writeJson(scratch(), "approved.json", { ...quote, approved: [...(quote.approved ?? []), legalEntry(first.json["approvals_pending"])] });
  return cli("price.ts", args.map((one, index) => (index === at ? path : one)));
}
/** document.ts, and when only the wording of this template waits, again with legal's approval in the priced quote. */
export function documentLegal(args: readonly string[]): ReturnType<typeof cli> {
  const first = cli("document.ts", args);
  if (!asks(first.json)) return first;
  const path = args[args.indexOf("--quote") + 1]!;
  const file = JSON.parse(readFileSync(path, "utf8")) as { quote: { approved: unknown[] } };
  file.quote.approved.push(legalEntry(first.json["approvals_pending"]));
  writeFileSync(path, JSON.stringify(file));
  return cli("document.ts", args);
}

/**
 * Which paper in a family may change a term: not one that was withdrawn, replaced, marked as a draft or written for
 * another customer, and not a sentence that only talks about a change.
 */
import assert from "node:assert/strict";
import { test } from "node:test";
import { type FamilyJson, readFamily } from "../lib/family.ts";
import { defaultSchemaUrl, extractFields, loadSchema } from "../lib/fields.ts";
import { DEFAULT_LIMITS, parseBytes } from "../lib/pipeline.ts";

const schema = loadSchema(defaultSchemaUrl());
const parse = (name: string, text: string) => parseBytes(name, new TextEncoder().encode(text), DEFAULT_LIMITS);
const ORDER = `ORDER FORM OF-5512

Customer: Marlin Freight Ltd
Subscription Start Date: 1 March 2026
Subscription End Date: 28 February 2029
Subscription Term: 36 months
Annual Fee: $84,000
Payment Terms: Net 30
Uplift on renewal will not exceed 4%.
This Order renews automatically for successive 12-month terms unless either party gives notice of non-renewal at least 45 days before the end of the term.
`;
const AMD = (n: number, body: string, head = ""): string => `AMENDMENT NO. ${n} TO ORDER FORM OF-5512\n\n${head}Customer: Marlin Freight Ltd\n\n${body}\n\nAll other terms stay as they are.\n`;
async function family(...amendments: string[]): Promise<FamilyJson> {
  const members = [{ doc: await parse("order.txt", ORDER), kind: "original" as const }];
  const rest = await Promise.all(amendments.map(async (text, i) => ({ doc: await parse(`amd${i + 1}.txt`, text), kind: "amendment" as const })));
  return readFamily([...members, ...rest], schema);
}
const field = (f: FamilyJson, name: string) => f.fields.find((x) => x.name === name);
const amended = (f: FamilyJson, name: string) => field(f, name)?.amended?.value;
const flags = (f: FamilyJson, name: string): string => (field(f, name)?.flags ?? []).join("; ");

test("'from A to B' is a change whatever the verb", async () => {
  for (const [line, name, value] of [
    ["Notice of non-renewal moves from 45 days to 75 days.", "notice_period", 75],
    ["The uplift cap goes from 4% to 7%.", "price_uplift_cap", 7],
    ["Payment Terms shift from Net 30 to Net 50.", "payment_terms", "Net 50"],
    ["Notice of non-renewal is 75 days instead of 45 days.", "notice_period", 75],
    ["The Subscription End Date moves from 28 February 2029 to 31 August 2029.", "end_date", "2029-08-31"],
    ["Payment Terms slide from Net 30 to Net 35.", "payment_terms", "Net 35"],
    ["The Annual Fee steps down from $84,000 to $79,000.", "arr", "79000.00"],
  ] as const) {
    const f = await family(AMD(1, line));
    assert.equal(String(amended(f, name)), String(value), `${line} ${flags(f, name)}`);
    assert.equal(amended(f, "start_date"), undefined, line);
  }
});

test("billing that changes reads the new rhythm", async () => {
  const doc = await parse("a.txt", "AMENDMENT NO. 1\n\nBilling Frequency changes from monthly in arrears to quarterly in advance.\n");
  const f = extractFields(doc, schema, "x").fields.find((x) => x.name === "billing_frequency");
  assert.equal(f?.value, "quarterly in advance");
});

test("an amendment that speaks of a term in words no rule reads says so", async () => {
  for (const [line, name] of [
    ["Our ceiling on renewal increases to the fees goes up: 4% becomes 7%.", "price_uplift_cap"],
    ["The uplift is waived for the next renewal.", "price_uplift_cap"],
    ["No uplift applies to the next renewal.", "price_uplift_cap"],
    ["What Customer is charged each year drops to $71,000.", "arr"],
    ["The last day of the order is brought forward to 30 June 2028.", "end_date"],
  ] as const) {
    const f = await family(AMD(1, line));
    assert.ok(amended(f, name) !== undefined || /amendment_unclear/.test(flags(f, name)), `${line} ${flags(f, name)}`);
  }
  const quiet = await family(AMD(1, "Support hours are extended to 8 pm."));
  assert.ok(!quiet.fields.some((x) => (x.flags ?? []).some((y) => /amendment_unclear/.test(y))));
});

test("a range is no change", async () => {
  const f = await family(AMD(1, "Uplifts granted to other customers range from 2% to 6%."));
  assert.equal(amended(f, "price_uplift_cap"), undefined);
});

test("a second, different value in the sentence is never silent", async () => {
  const f = await family(AMD(1, "Payment Terms: Net 30 for licences, Net 60 for services."));
  assert.equal(amended(f, "payment_terms"), undefined);
  assert.match(flags(f, "payment_terms"), /amendment_unclear/);
});

test("talk and conditions never amend", async () => {
  for (const line of [
    "Customer requested Payment Terms: Net 75. Provider declined.",
    "The parties discussed moving Payment Terms to Net 75 but left them as they are.",
    "If Customer signs a further three-year term, Payment Terms will become Net 75.",
    "The parties may agree Payment Terms of Net 75 next year.",
    "Provider's own payment terms with its data centre change from Net 45 to Net 75.",
    "Provider would accept Payment Terms of Net 75 if Customer adds 100 seats.",
  ]) {
    const f = await family(AMD(1, line));
    assert.equal(amended(f, "payment_terms"), undefined, line);
  }
  const real = await family(AMD(1, "At Customer's request, Payment Terms are changed to Net 75."));
  assert.equal(amended(real, "payment_terms"), "Net 75");
});

test("a withdrawn or replaced amendment sets nothing, and the check names it", async () => {
  const first = AMD(1, "The Annual Fee is changed from $84,000 to $99,000.\nPayment Terms are changed to Net 60.", "Effective Date: 1 September 2026\n");
  for (const line of ["This Amendment No. 2 replaces Amendment No. 1 in its entirety.", "Amendment No. 1 is withdrawn and has no effect.", "The parties hereby rescind Amendment No. 1.", "The First Amendment is void.", "Amendment No. 1 is deemed never to have been signed."]) {
    const f = await family(first, AMD(2, `${line}\nThe Annual Fee is changed from $84,000 to $88,000.`, "Effective Date: 1 April 2026\n"));
    assert.equal(amended(f, "arr"), "88000.00", line);
    assert.equal(amended(f, "payment_terms"), undefined, line);
    assert.match(flags(f, "payment_terms"), /not_used.*Net 60/, line);
    assert.ok(f.checks.some((c) => /amd1\.txt/.test(c) && /not used/.test(c) && /amd2\.txt/.test(c)), `${line} ${f.checks.join(" / ")}`);
  }
  // Near misses: the other amendment stays in force, or the sentence is about something in it.
  for (const line of ["Amendment No. 1 is not withdrawn.", "Amendment No. 1 remains in force.", "Section 3 of Amendment No. 1 is replaced by the text below.", "If the fee is not paid, Amendment No. 1 is void."]) {
    const f = await family(first, AMD(2, line, "Effective Date: 1 October 2026\n"));
    assert.equal(amended(f, "payment_terms"), "Net 60", line);
  }
});

test("a marked draft sets nothing; an unsigned paper is named", async () => {
  for (const mark of ["DRAFT - FOR REVIEW", "Draft v3", "NOT FOR SIGNATURE", "Subject to contract"]) {
    const f = await family(`${mark}\n\n${AMD(1, "Payment Terms are changed to Net 60.")}`);
    assert.equal(amended(f, "payment_terms"), undefined, mark);
    assert.ok(f.checks.some((c) => /amd1\.txt/.test(c) && /draft/i.test(c)), mark);
  }
  const brewer = await family(AMD(1, "Payment Terms are changed to Net 60.\nDraft reports are sent each month."));
  assert.equal(amended(brewer, "payment_terms"), "Net 60");
  const blank = await family(AMD(1, "Payment Terms are changed to Net 60.\n\nSigned: ______________   Date: ________"));
  assert.ok(blank.checks.some((c) => /amd1\.txt/.test(c) && /blank/.test(c)));
  assert.equal(amended(blank, "payment_terms"), "Net 60");
  const signed = await family(AMD(1, "Payment Terms are changed to Net 60.\n\nSigned: R. Osei   Date: 3 May 2026"));
  assert.ok(!signed.checks.some((c) => /blank/.test(c)));
});

test("another customer's paper for another order sets nothing", async () => {
  const other = "AMENDMENT NO. 1 TO ORDER FORM OF-9071\n\nCustomer: Tern Robotics Inc\n\nPayment Terms are changed to Net 60.\n";
  const f = await family(other);
  assert.equal(amended(f, "payment_terms"), undefined);
  assert.ok(f.checks.some((c) => /amd1\.txt/.test(c) && /not used/.test(c) && /Tern Robotics/.test(c)), f.checks.join(" / "));
  // Same order, a renamed customer: used, and the name is checked by a person.
  const renamed = await family(other.replace("OF-9071", "OF-5512"));
  assert.equal(amended(renamed, "payment_terms"), "Net 60");
});

test("the date an amendment takes effect is read in other words", async () => {
  for (const line of ["This Amendment is signed on 3 March 2026 and takes effect on 1 April 2026.", "This Amendment applies with effect from 1 April 2026.", "This Amendment comes into force on 1 April 2026.", "This Amendment shall apply from 1 April 2026."]) {
    const f = await family(AMD(1, `${line}\nPayment Terms are changed to Net 60.`));
    assert.equal(f.documents[1]?.effective, "2026-04-01", line);
  }
});

test("the same holds for amendments inside one file", async () => {
  const doc = await parse("bundle.txt", `${ORDER}\n${AMD(1, "Payment Terms are changed to Net 60.")}\n${AMD(2, "Amendment No. 1 is withdrawn and has no effect.")}`);
  const f = extractFields(doc, schema, "x").fields.find((x) => x.name === "payment_terms");
  assert.equal(f?.value, "Net 30");
  assert.equal(f?.amended, undefined);
  assert.match((f?.flags ?? []).join(";"), /not_used/);
});

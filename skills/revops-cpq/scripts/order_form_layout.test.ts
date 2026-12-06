import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { loadTemplate } from "./lib/pipeline.ts";
import { readQuote } from "./lib/inputs.ts";
import { yearPeriod } from "./lib/quote.ts";
import type { Section } from "./lib/types.ts";

const HERE = import.meta.dirname;
const labels = (section: Section | undefined) => (section !== undefined && section.kind === "details" ? section.rows.map((row) => row.label) : []);

test("the starter order form: the customer's own details, then billing and order, then the term under the services", () => {
  const sections = loadTemplate("order_form").sections;
  const customer = sections.findIndex((one) => one.kind === "details" && one.title === "Customer and order");
  assert.deepEqual(labels(sections[customer]), ["Customer (legal name)", "Company number", "Registered address", "Tax ID / VAT number", "Primary contact", "Contact email", "Contact title", "Contact phone"]);
  // The billing and order table has no heading of its own: it sits under Customer and order.
  const billing = sections[customer + 1];
  assert.equal(billing?.kind === "details" ? billing.title : "not details", undefined);
  assert.deepEqual(labels(billing), ["Billing contact", "Billing email", "Billing address", "Purchase order number", "Order form number", "Offer valid until", "Currency"]);
  const services = sections.findIndex((one) => one.kind === "services");
  const term = sections[services + 1];
  assert.equal(term?.kind === "details" ? term.title : "not details", undefined);
  assert.deepEqual(labels(term), ["Start date", "End date", "Subscription term", "Payment terms"]);
  assert.equal(sections[services + 2]?.kind, "pricing");
  const payment = sections.find((one) => one.kind === "details" && one.title === "Payment");
  assert.ok(!labels(payment).includes("Payment terms"), "payment terms are shown once, under the services");
});

test("each year's pricing line names the dates that year of service covers", () => {
  const three = { start_on: "2027-02-01", term_months: 36 };
  assert.deepEqual([0, 1, 2].map((index) => yearPeriod(three, { label: `Year ${index + 1}` }, index)), [
    "Year 1: 2027-02-01 to 2028-01-31",
    "Year 2: 2028-02-01 to 2029-01-31",
    "Year 3: 2029-02-01 to 2030-01-31",
  ]);
  // A term the last year cuts short: 18 months is a year, then six months.
  assert.equal(yearPeriod({ start_on: "2027-01-01", term_months: 18 }, { label: "Year 2" }, 1), "Year 2: 2028-01-01 to 2028-06-30");
  // A period the quote gives wins, and with no start date there are no dates to show.
  assert.equal(yearPeriod(three, { label: "Year 1", period: "Pilot year" }, 0), "Pilot year");
  assert.equal(yearPeriod({ start_on: null, term_months: 12 }, { label: "Year 1" }, 0), "Year 1");
});

test("the three-year example's quote reads with a start date, so its document shows each year's dates", () => {
  const quote = readQuote(JSON.parse(readFileSync(join(HERE, "..", "examples-input", "quote_three_year.json"), "utf8")));
  assert.equal(quote.years.length, 3);
  assert.equal(yearPeriod(quote, quote.years[2]!, 2), "Year 3: 2029-02-01 to 2030-01-31");
});

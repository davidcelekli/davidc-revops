/** The shapes every script shares. Inputs are checked by hand in inputs.ts; nothing here validates. */

export const RULE_KINDS = ["volume_tier", "term_discount", "bundle", "package", "upgrade", "discount_limit", "minimum", "year_uplift",
  "requires", "excludes", "quantity_rule", "spend_discount", "margin_floor", "payment_terms", "legal_wording"] as const;
export type RuleKind = (typeof RULE_KINDS)[number];

export interface Product {
  sku: string;
  name: string;
  family: string | null;
  description: string;
  list_price: string | null;
  unit: string;
  billing: string | null;
  active: boolean;
  currency: string | null;
  /** What one unit costs you for the same period as the list price. Internal: it never reaches a document. */
  cost?: string;
  /** Its list price of 0 is meant (a free plan, a trial), so nothing flags it. Absent unless the catalogue says so. */
  free_item?: true;
}

export interface Rule {
  name: string;
  kind: RuleKind;
  skus: string[];
  families: string[];
  priority: number;
  active: boolean;
  starts_on: string | null;
  ends_on: string | null;
  config: Record<string, unknown>;
}

/** `unit_price`: what the customer pays a year for one now; without it the credit is taken at list price, with a warning. */
export interface UpgradeFrom { sku: string; quantity?: string; remaining_months: number; unit_price?: string }

export interface QuoteLine {
  sku: string;
  quantity: string;
  /** A price agreed for this line, instead of the list price and tiers. */
  unit_price?: string;
  /** A discount agreed for this line, instead of the rules' discounts. */
  discount_percent?: string;
  /** The line's agreed net for the year; the engine derives the discount from it (never with discount_percent). */
  total?: string;
  description?: string;
  one_time?: boolean;
  /** The package this line came in with (a package rule's name). */
  package?: string;
  /** This line replaces a product the customer has: credit what is left of it. */
  upgrade_from?: UpgradeFrom;
  /** A usage line: the price per unit used above the committed quantity (billed as used, usually monthly in arrears). */
  overage_unit_price?: string;
  /** A usage line: what happens to committed units not used (e.g. "expires at the end of each year", "rolls over once"). */
  unused_commitment?: string;
  /** The line starts inside its contract year (a ramp, or an add-on that ends with the contract): its first day. */
  starts_on?: string;
}

export interface QuoteYear { key: string; label: string; period?: string; lines: QuoteLine[] }
export interface SpecialTerm { heading?: string; text: string }
/**
 * An approval of one discount, special term or custom line (the `year`, `sku` and `discount_percent` the report names).
 * `role` is the approver's title, checked against a limit's approver tiers (else `by` is read for a title). `at` is when it was given; `expires_on` the last quote start date it holds for;
 * `quote_hash` the content hash (price.ts prints it) of the priced quote it saw. Without `quote_hash` it is not bound.
 */
export interface Approved {
  year: string; sku: string; discount_percent: string; by: string; role?: string; at?: string; expires_on?: string; quote_hash?: string;
  /** The wording the approver read (price.ts prints it). A legal_wording approval needs it; on any other approval it binds the wording too. */
  wording_hash?: string;
  /** The free text the customer would see when this was given (price.ts prints it on every pending entry). It does not bind this approval: it shows legal when that text changed. */
  free_text_hash?: string;
  /** The quote hash without the facts that are not terms. Given, it binds the commercial terms in place of quote_hash. */
  terms_hash?: string;
  /** The approver's titles when one person holds several: with legal's and the deal desk's, a legal_wording approval releases the special terms too. */
  roles?: string[];
  /** When approval was asked for and when it was given (ISO date and time): for turnaround only, never hashed or bound. */
  requested_at?: string; decided_at?: string;
}
/** How the quote is billed, as fields. `net_days`: days from the invoice to its due date. */
export interface BillingTerms { frequency: "monthly" | "quarterly" | "semiannual" | "annual" | "upfront"; timing: "advance" | "arrears"; net_days: number }
export interface Signatory { role: string; name: string; email: string; title?: string; label?: string }

/** Free text a quote puts in front of the customer, and where it stands. */
export interface FreeText { where: string; text: string }

export interface Quote {
  /** What the quote is called; the document's title when given. */
  name?: string;
  template: string;
  currency: string;
  term_months: number;
  start_on: string | null;
  years: QuoteYear[];
  /** Customer values, read in templates as {{customer.<key>}}. */
  customer: Record<string, string>;
  /** Other values, read as {{<key>}}. */
  values: Record<string, string>;
  special_terms: SpecialTerm[];
  /** The renewal uplift as a structured field (percent a year at renewal), printed as its own clause; not a special term. */
  renewal_uplift_percent?: string;
  /** The quote's own copy of its template's sections, once taken (price.ts takes it). */
  sections: Section[] | null;
  approved: Approved[];
  /** The free text the quote was approved with, written by price.ts: any change to it reopens legal's approval. */
  approved_free_text?: FreeText[];
  signatories: Signatory[];
  /** The CRM opportunity this quote belongs to, and its stage when priced (optional; not part of quote_hash). */
  opportunity_id?: string;
  opportunity_stage?: string;
  billing?: BillingTerms;
  /** How part of a year is priced from a yearly list price: by whole months or by days. Without it, a part year needs an agreed price. */
  proration?: "monthly" | "daily";
  /** Products the customer already has, for the `requires` and `excludes` rules. */
  owned_skus?: string[];
}

/** One line as a pricing table shows it: decimal strings, never floats. */
export interface PriceLine {
  sku?: string;
  description: string;
  quantity: string;
  unit_price: string;
  discount_percent?: string;
  one_time?: boolean;
}

// ------------------------------------------------------------------- sections

export const PRICING_COLUMNS = ["sku", "description", "quantity", "unit_price", "discount", "total"] as const;
export type PricingColumn = (typeof PRICING_COLUMNS)[number];
export const SIGNATURE_LINES = ["name", "title", "email", "signature", "date"] as const;
export type SignatureLine = (typeof SIGNATURE_LINES)[number];
export const SECTION_KINDS = ["header", "title", "details", "pricing", "table", "text", "terms", "signatures", "page_break", "services"] as const;
export const SERVICE_COLUMNS = ["sku", "name", "description", "unit", "billing"] as const;
export type ServiceColumn = (typeof SERVICE_COLUMNS)[number];
/** One product on a quote, as the catalogue describes it ("-" where it says nothing); written by price.ts into priced_quote.json. */
export interface ServiceRow { sku: string; name: string; description: string; unit: string; billing: string }

export type Section =
  | { kind: "header"; name: string; lines: string[]; reference?: string }
  | { kind: "title"; text: string }
  | { kind: "details"; title?: string; columns: 1 | 2; rows: { label: string; value: string }[] }
  | { kind: "pricing"; key: string; title?: string; period?: string; currency: string; columns: PricingColumn[]; items: PriceLine[]; show_list_total: boolean; show_discount_total: boolean; note?: string }
  | { kind: "table"; title?: string; columns: string[]; rows: string[][]; /** Columns of amounts, set right-aligned; only the engine's own tables have them. */ amounts?: number[] }
  | { kind: "text"; title?: string; body: string }
  | { kind: "terms"; title?: string; numbered: boolean; clauses: { heading?: string; text: string }[] }
  | { kind: "signatures"; title?: string; intro?: string; parties: { role: string; label: string; lines: SignatureLine[] }[] }
  | { kind: "page_break" }
  | { kind: "services"; title?: string; intro?: string; columns: ServiceColumn[] };

export interface Role { slug: string; name: string; kind: "signer" | "cc"; step: number }
export interface Template { slug: string; name: string; note?: string; roles: Role[]; sections: Section[] }

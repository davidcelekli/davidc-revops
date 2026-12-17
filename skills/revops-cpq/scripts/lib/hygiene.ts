import type { Product, Rule } from "./types.ts";
import type { Catalogue, RuleSet } from "./inputs.ts";
import { decimalText, HUNDRED, ONE, parseDecimal, percentOf } from "./money.ts";
import { neutralise } from "./sections.ts";

/**
 * Catalogue and rule hygiene: what in the product list or the pricing rules will price a quote wrongly, quietly, or
 * without anyone approving it. Each finding names its subject; each kind of finding becomes one recommendation
 * candidate in the pack's format.
 */

export interface Finding { check: string; severity: "high" | "medium" | "low"; subject: string; detail: string }
export interface Candidate { when: "this week" | "this quarter"; what: string; why: string; measure: string; owner: string; effort: "S" | "M" | "L"; decision?: boolean }

const dec = (text: unknown) => (typeof text === "string" ? parseDecimal(text) : null);
const appliesTo = (rule: Rule, product: Product) =>
  (rule.skus.length === 0 && rule.families.length === 0) || rule.skus.includes(product.sku) || (product.family !== null && rule.families.includes(product.family));
const byPriority = (a: Rule, b: Rule) => b.priority - a.priority || (a.name < b.name ? -1 : a.name > b.name ? 1 : 0);

/** Every SKU a rule names, wherever it names one. */
export function skusNamed(rule: Rule): string[] {
  const config = rule.config;
  const items = (key: string) => ((config[key] as { sku: string }[] | undefined) ?? []).map((one) => one.sku);
  return [...rule.skus, ...((config["skus"] as string[] | undefined) ?? []), ...items("includes"), ...items("items"),
    ...((config["all_of"] as string[] | undefined) ?? []), ...((config["any_of"] as string[] | undefined) ?? []), ...(typeof config["match_sku"] === "string" ? [config["match_sku"]] : []),
    ...(typeof config["from_sku"] === "string" ? [config["from_sku"]] : []), ...(typeof config["to_sku"] === "string" ? [config["to_sku"]] : [])];
}

export function checkCatalogue(catalogue: Catalogue, ruleSet: RuleSet, asOf: string): { findings: Finding[]; candidates: Candidate[]; counts: Record<string, number> } {
  const findings: Finding[] = [];
  const add = (check: string, severity: Finding["severity"], subject: string, detail: string) => findings.push({ check, severity, subject, detail });
  const products = catalogue.products;
  const families = new Set([...products.values()].map((one) => one.family).filter((one): one is string => one !== null));

  for (const sku of new Set(catalogue.duplicates)) {
    const rows = catalogue.rows.filter((one) => one.product.sku === sku).map((one) => one.row);
    add("duplicate_sku", "high", sku, `listed on rows ${rows.join(", ")}; quotes use the first row only`);
  }
  // A bundle that gives a product away says its price of 0 is meant; so does the catalogue's free_item column.
  const given = new Set(ruleSet.rules.filter((rule) => rule.active && rule.kind === "bundle" && (rule.ends_on === null || rule.ends_on >= asOf)).flatMap((rule) => (rule.config["includes"] as { sku: string }[]).map((one) => one.sku)));
  // So does a volume tier with its own prices: the list price is then never charged.
  const tiered = (product: Product) => ruleSet.rules.some((rule) => rule.active && rule.kind === "volume_tier" && (rule.ends_on === null || rule.ends_on >= asOf) && appliesTo(rule, product) && (rule.config["tiers"] as { unit_price?: string }[]).some((tier) => tier.unit_price !== undefined && dec(tier.unit_price) !== 0n));
  for (const { product } of catalogue.rows) {
    // Quotes use the first row of a duplicate, and each currency's row of a price book.
    if (!product.active || (products.get(product.sku) !== product && !catalogue.price_books.has(product.sku))) continue;
    const where = catalogue.price_books.has(product.sku) ? ` in ${product.currency}` : "";
    const list = dec(product.list_price);
    if (product.list_price === null) add("no_list_price", "medium", product.sku, `active, with no list price${where}: every quote line needs an agreed unit price`);
    else if (list === 0n && product.free_item !== true && !given.has(product.sku) && !tiered(product)) add("zero_list_price", "medium", product.sku, `active, with a list price of 0${where}: a quote gives it away with no discount to approve; set its price, or put true in its free_item column if it is meant to be free`);
    else if (list !== 0n && product.free_item === true) add("free_item_with_price", "medium", product.sku, `marked free_item, with a list price of ${product.list_price}${where}: quotes charge the price; clear one of the two`);
  }
  for (const { row, product } of catalogue.rows) {
    const cost = dec(product.cost);
    const list = dec(product.list_price);
    if (product.active && cost !== null && list !== null && cost > list) add("cost_above_list", "high", product.sku, `row ${row}: costs ${product.cost} against a list price of ${product.list_price}, so it loses money at full price`);
  }
  for (const problem of ruleSet.problems) add("rule_does_not_read", "high", problem.name, `row ${problem.row}: ${problem.reason}; the rule is never applied`);

  const live = ruleSet.rules.filter((rule) => rule.active && (rule.starts_on === null || rule.starts_on <= asOf) && (rule.ends_on === null || rule.ends_on >= asOf));
  for (const rule of ruleSet.rules) {
    if (rule.ends_on !== null && rule.ends_on < asOf) add("expired_rule", rule.active ? "medium" : "low", rule.name, `ended ${rule.ends_on}${rule.active ? " but is still marked active" : ""}; quotes starting after that date skip it`);
    else if (rule.starts_on !== null && rule.starts_on > asOf) add("future_rule", "low", rule.name, `starts ${rule.starts_on}; quotes starting before then skip it`);
    if (rule.ends_on !== null && rule.starts_on !== null && rule.ends_on < rule.starts_on) add("rule_dates_reversed", "high", rule.name, `ends ${rule.ends_on} before it starts ${rule.starts_on}; it never applies`);
  }

  for (const rule of ruleSet.rules) {
    const unknown = [...new Set(skusNamed(rule).filter((sku) => !products.has(sku)))];
    if (unknown.length > 0) add("rule_names_unknown_sku", "high", rule.name, `names ${unknown.join(", ")}, not in the catalogue`);
    const unknownFamilies = rule.families.filter((family) => !families.has(family));
    if (unknownFamilies.length > 0) add("rule_names_unknown_family", "medium", rule.name, `names the family ${unknownFamilies.join(", ")}, which no product has`);
    if (rule.kind === "bundle" || rule.kind === "package") {
      const inside = rule.kind === "bundle" ? [...(rule.config["skus"] as string[]), ...((rule.config["includes"] as { sku: string }[]).map((one) => one.sku))] : (rule.config["items"] as { sku: string }[]).map((one) => one.sku);
      const inactive = [...new Set(inside.filter((sku) => products.get(sku)?.active === false))];
      if (inactive.length > 0) add("inactive_in_bundle", "medium", rule.name, `${rule.kind} holds the inactive product${inactive.length > 1 ? "s" : ""} ${inactive.join(", ")}`);
    }
    if (rule.kind === "volume_tier") {
      const tiers = (rule.config["tiers"] as { from: string; unit_price?: string }[]).map((one) => ({ ...one, at: dec(one.from) ?? 0n }));
      const froms = tiers.map((one) => one.at);
      if (new Set(froms.map(String)).size !== froms.length) add("overlapping_tiers", "high", rule.name, "two tiers start at the same quantity");
      const lowest = froms.reduce((a, b) => (b < a ? b : a), froms[0] ?? ONE);
      if (rule.config["mode"] === "graduated" && lowest > ONE) add("tier_gap", "high", rule.name, `graduated bands start at ${decimalText(lowest)}: units 1 to ${decimalText(lowest - ONE)} are priced at the first band's price, with a warning on every quote; start the first band at 1`);
      if (rule.config["mode"] === "graduated" && lowest < ONE) add("tier_starts_at_zero", "medium", rule.name, `the first graduated band starts at ${decimalText(lowest)}; a band's from is its first unit, so it is read as 1; write 1`);
      const sorted = [...tiers].sort((a, b) => (a.at < b.at ? -1 : a.at > b.at ? 1 : 0));
      for (let at = 1; at < sorted.length; at += 1) {
        const before = dec(sorted[at - 1]!.unit_price);
        const after = dec(sorted[at]!.unit_price);
        if (before !== null && after !== null && after > before) add("tier_price_rises", "medium", rule.name, `the tier from ${decimalText(sorted[at]!.at)} costs more per unit than the one before it`);
      }
    }
  }

  // Rules that cannot both be kept: a product that needs another it may not be sold with.
  for (const rule of live.filter((one) => one.kind === "requires")) {
    const all = (rule.config["all_of"] as string[] | undefined) ?? [];
    const any = (rule.config["any_of"] as string[] | undefined) ?? [];
    for (const product of products.values()) {
      if (!product.active || !appliesTo(rule, product)) continue;
      const barred = new Set<string>();
      for (const no of live.filter((one) => one.kind === "excludes" && one.config["level"] !== "warn")) {
        const listed = no.config["skus"] as string[];
        if (appliesTo(no, product)) listed.forEach((sku) => barred.add(sku));
        if (listed.includes(product.sku)) [...products.values()].filter((other) => appliesTo(no, other)).forEach((other) => barred.add(other.sku));
      }
      barred.delete(product.sku);
      const clash = all.filter((sku) => barred.has(sku));
      if (clash.length > 0 || (any.length > 0 && any.every((sku) => barred.has(sku)))) add("rules_contradict", "high", product.sku, `${rule.name} says it needs ${(clash.length > 0 ? clash : any).join(", ")}, and an excludes rule says they cannot be sold together: it can never be quoted`);
    }
  }
  const floors = live.filter((rule) => rule.kind === "margin_floor");
  for (const product of products.values()) {
    const floor = floors.find((rule) => appliesTo(rule, product));
    if (product.active && floor !== undefined && catalogue.rows.some((one) => one.product.sku === product.sku && one.product.cost === undefined)) add("no_cost", "medium", product.sku, `the margin floor ${floor.name} covers it, and it has no cost${catalogue.price_books.has(product.sku) ? " in every currency" : ""}: the floor is not checked on it`);
  }
  for (const rule of live.filter((one) => one.kind === "volume_tier" && one.config["currency"] === undefined && (one.config["tiers"] as { unit_price?: string }[]).some((tier) => tier.unit_price !== undefined))) {
    const several = [...catalogue.price_books.keys()].filter((sku) => appliesTo(rule, products.get(sku)!));
    if (several.length > 0) add("tier_without_currency", "high", rule.name, `gives tier prices with no currency, and ${several.join(", ")} ${several.length === 1 ? "has" : "have"} a price per currency: every quote on ${several.length === 1 ? "it" : "them"} is blocked`);
  }

  // Volume tier rules that cover the same product: only the highest priority one ever applies.
  for (const product of products.values()) {
    if (!product.active) continue;
    const found = live.filter((rule) => rule.kind === "volume_tier" && appliesTo(rule, product)).sort(byPriority);
    // Rules for different currencies never meet on one quote.
    const tiers = found.filter((rule) => found.some((other) => other !== rule && (other.config["currency"] === undefined || rule.config["currency"] === undefined || other.config["currency"] === rule.config["currency"])));
    if (tiers.length > 1) add("overlapping_tiers", "medium", product.sku, `${tiers.map((rule) => rule.name).join(" and ")} both cover it; only ${tiers[0]!.name} applies`);
  }

  // Stacked discounts: the most the rules can take off a product without anyone agreeing a discount on the line.
  const limitsExist = live.some((rule) => rule.kind === "discount_limit");
  let uncovered = 0;
  for (const product of products.values()) {
    if (!product.active) continue;
    const list = dec(product.list_price);
    const tier = live.filter((rule) => rule.kind === "volume_tier" && appliesTo(rule, product)).sort(byPriority)[0];
    const tiers = (tier?.config["tiers"] as { unit_price?: string; discount_percent?: string }[] | undefined) ?? [];
    const tierDiscount = tiers.reduce((max, one) => { const pct = dec(one.discount_percent) ?? 0n; return pct > max ? pct : max; }, 0n);
    const lowestPrice = tiers.reduce<bigint | null>((min, one) => { const price = dec(one.unit_price); return price !== null && (min === null || price < min) ? price : min; }, null);
    const term = live.filter((rule) => rule.kind === "term_discount" && appliesTo(rule, product)).reduce((max, rule) => { const pct = dec(rule.config["discount_percent"]) ?? 0n; return pct > max ? pct : max; }, 0n);
    const bundles = live.filter((rule) => rule.kind === "bundle" && (rule.config["skus"] as string[]).includes(product.sku)).reduce((sum, rule) => sum + (dec(rule.config["discount_percent"]) ?? 0n), 0n);
    const pack = live.filter((rule) => rule.kind === "package" && (rule.config["items"] as { sku: string }[]).some((one) => one.sku === product.sku)).reduce((max, rule) => { const pct = dec(rule.config["discount_percent"]) ?? 0n; return pct > max ? pct : max; }, 0n);
    let stack = tierDiscount + term + bundles + pack;
    if (stack > HUNDRED) stack = HUNDRED;
    const limit = live.filter((rule) => rule.kind === "discount_limit" && appliesTo(rule, product)).map((rule) => ({ rule, max: dec(rule.config["max_percent"]) ?? HUNDRED })).sort((a, b) => (a.max < b.max ? -1 : a.max > b.max ? 1 : 0))[0];
    const parts = [tierDiscount > 0n ? `tier ${decimalText(tierDiscount)}%` : "", term > 0n ? `term ${decimalText(term)}%` : "", bundles > 0n ? `bundle ${decimalText(bundles)}%` : "", pack > 0n ? `package ${decimalText(pack)}%` : ""].filter(Boolean).join(" + ");
    if (limit === undefined) {
      if (stack > 0n || (lowestPrice !== null && list !== null && lowestPrice < list)) uncovered += 1;
      if (limitsExist && stack > 0n) add("no_discount_limit", "medium", product.sku, `no discount limit covers it, so automatic discounts up to ${decimalText(stack)}% (${parts}) and any agreed discount go unapproved`);
      continue;
    }
    if (stack > limit.max) add("stack_over_limit", "low", product.sku, `automatic discounts alone reach ${decimalText(stack)}% (${parts}), above the ${decimalText(limit.max)}% limit (${limit.rule.name}): every such quote waits for approval`);
    // A tier price below list counts against the limit (the engine measures net against list), so every quote at that
    // volume waits for approval: the rule and the limit disagree.
    if (lowestPrice !== null && list !== null && list > 0n && lowestPrice < list) {
      const net = (lowestPrice * (HUNDRED - stack)) / HUNDRED;
      const effective = percentOf(list - net, list);
      if (effective !== null && parseDecimal(effective)! > limit.max && stack <= limit.max) {
        const graduated = tier?.config["mode"] === "graduated";
        add("tier_over_limit", graduated ? "low" : "medium", product.sku, `${graduated ? "units in the top graduated band are priced at" : "a tier price of"} ${decimalText(lowestPrice)} against a list price of ${decimalText(list)}${parts === "" ? "" : `, with ${parts}`}, ${effective}% off list, above the ${decimalText(limit.max)}% limit (${limit.rule.name}): every quote that reaches it waits for approval, though no one agreed a discount; raise the limit for it or the tier price`);
      }
    }
  }
  if (!limitsExist && uncovered > 0) add("no_discount_limit", "high", "all products", `no discount_limit rule is in force: ${uncovered} products can be discounted by the rules, and any discount agreed on a line is never sent for approval`);

  const counts: Record<string, number> = {};
  for (const finding of findings) counts[finding.check] = (counts[finding.check] ?? 0) + 1;
  return { findings, candidates: candidates(counts, findings), counts };
}

function candidates(counts: Record<string, number>, findings: readonly Finding[]): Candidate[] {
  const subjects = (check: string) => {
    const list = [...new Set(findings.filter((one) => one.check === check).map((one) => neutralise(one.subject)))];
    return `${list.slice(0, 5).join(", ")}${list.length > 5 ? ` and ${list.length - 5} more` : ""}`;
  };
  const out: Candidate[] = [];
  const has = (check: string) => (counts[check] ?? 0) > 0;
  const count = (check: string, one: string, many: string) => `${counts[check] ?? 0} ${(counts[check] ?? 0) === 1 ? one : many}`;
  if (has("duplicate_sku")) out.push({ when: "this week", what: "Give every product one row: merge or rename the duplicate SKUs", why: `${count("duplicate_sku", "SKU is", "SKUs are")} listed more than once (${subjects("duplicate_sku")}), so which price a quote uses depends on row order`, measure: "duplicate SKUs in the catalogue", owner: "RevOps", effort: "S" });
  if (has("rule_does_not_read") || has("rule_dates_reversed")) out.push({ when: "this week", what: "Fix the pricing rules that never apply", why: `${(counts["rule_does_not_read"] ?? 0) + (counts["rule_dates_reversed"] ?? 0)} rules (${[subjects("rule_does_not_read"), subjects("rule_dates_reversed")].filter(Boolean).join(", ")}) have settings or dates that do not read, so quotes are priced as if they did not exist`, measure: "rules that do not read", owner: "RevOps", effort: "S" });
  if (has("no_discount_limit")) out.push({ when: "this week", what: "Cover every product the rules discount with an approval limit", why: `${counts["no_discount_limit"]} finding${counts["no_discount_limit"] === 1 ? "" : "s"} of discounts no limit covers (${subjects("no_discount_limit")})`, measure: "products the rules discount with no limit", owner: "RevOps and finance", effort: "M", decision: true });
  if (has("tier_over_limit")) out.push({ when: "this week", what: "Make the volume tier prices and the discount limits agree", why: `${count("tier_over_limit", "product", "products")} (${subjects("tier_over_limit")}) have tier prices further below list than their limit, so every quote at that volume waits for approval though nobody agreed a discount`, measure: "quotes waiting for approval only because of a tier price", owner: "RevOps and finance", effort: "S", decision: true });
  if (has("rule_names_unknown_sku") || has("rule_names_unknown_family")) out.push({ when: "this week", what: "Point each rule at products that exist", why: `rules name SKUs or families that are not in the catalogue (${[subjects("rule_names_unknown_sku"), subjects("rule_names_unknown_family")].filter(Boolean).join(", ")}); those parts of the rule never apply`, measure: "rules naming unknown SKUs or families", owner: "RevOps", effort: "S" });
  if (has("overlapping_tiers") || has("tier_gap") || has("tier_starts_at_zero") || has("tier_price_rises")) out.push({ when: "this quarter", what: "Give each product one volume tier table whose bands start at 1, with prices that fall with volume", why: `tier problems on ${[subjects("overlapping_tiers"), subjects("tier_gap"), subjects("tier_starts_at_zero"), subjects("tier_price_rises")].filter(Boolean).join(", ")}: an overlapping table is ignored, a first band above 1 prices the units below it at its own price with a warning on every quote, a first band at 0 is read as 1, a rising price punishes buying more`, measure: "tier findings in this check", owner: "RevOps", effort: "S" });
  if (has("rules_contradict") || has("tier_without_currency")) out.push({ when: "this week", what: "Fix the rules that block every quote on a product", why: `${(counts["rules_contradict"] ?? 0) + (counts["tier_without_currency"] ?? 0)} findings (${[subjects("rules_contradict"), subjects("tier_without_currency")].filter(Boolean).join(", ")}) of rules that contradict each other or give tier prices without a currency`, measure: "rules_contradict and tier_without_currency findings at 0", owner: "RevOps", effort: "S" });
  if (has("cost_above_list")) out.push({ when: "this week", what: "Check the cost and the list price of products that lose money at full price", why: `${count("cost_above_list", "row costs", "rows cost")} more than its list price (${subjects("cost_above_list")})`, measure: "cost_above_list findings at 0", owner: "Finance with RevOps", effort: "S", decision: true });
  if (has("no_cost")) out.push({ when: "this quarter", what: "Give every product under a margin floor its cost", why: `${count("no_cost", "product has", "products have")} no cost (${subjects("no_cost")}), so the floor is not checked on them`, measure: "no_cost findings at 0", owner: "Finance", effort: "M" });
  if (has("no_list_price")) out.push({ when: "this quarter", what: "Set a list price on every active product, or mark it inactive", why: `${count("no_list_price", "active product", "active products")} (${subjects("no_list_price")}) ${counts["no_list_price"] === 1 ? "has" : "have"} no list price, so every quote line for them is a hand-typed price no limit compares with list`, measure: "active products with no list price", owner: "RevOps and product", effort: "S" });
  if (has("zero_list_price") || has("free_item_with_price")) out.push({ when: "this week", what: "Set the price of every active product at 0, or mark the ones that are meant to be free", why: `${(counts["zero_list_price"] ?? 0) + (counts["free_item_with_price"] ?? 0)} active product rows (${[subjects("zero_list_price"), subjects("free_item_with_price")].filter(Boolean).join(", ")}) have a price and a free_item mark that do not agree; a zero price after a launch usually means the price was never set, and no limit stops it going out free`, measure: "zero_list_price and free_item_with_price findings at 0", owner: "RevOps and product", effort: "S" });
  if (has("inactive_in_bundle")) out.push({ when: "this quarter", what: "Take inactive products out of bundles and packages, or bring them back", why: `bundles or packages hold inactive products (${subjects("inactive_in_bundle")}), so quotes built from them carry warnings or retired items`, measure: "bundles and packages holding inactive products", owner: "RevOps", effort: "S" });
  if (has("expired_rule") || has("stack_over_limit")) out.push({ when: "this quarter", what: "Retire expired rules, and align automatic discounts with the approval limit", why: [has("expired_rule") ? `${count("expired_rule", "rule has", "rules have")} ended (${subjects("expired_rule")})` : "", has("stack_over_limit") ? `automatic discounts alone exceed the limit on ${count("stack_over_limit", "product", "products")} (${subjects("stack_over_limit")}), so routine quotes queue for approval` : ""].filter(Boolean).join("; "), measure: "expired rules still listed; quotes waiting for approval on automatic discounts only", owner: "RevOps", effort: "S", decision: has("stack_over_limit") });
  return out;
}

export function hygieneReport(result: ReturnType<typeof checkCatalogue>, meta: { products: number; rules: number; asOf: string }): string {
  const L: string[] = ["# Catalogue and pricing rule check", "", `${meta.products} products and ${meta.rules} rules, checked as of ${meta.asOf}. ${result.findings.length} findings.`, ""];
  L.push("## Findings", "");
  if (result.findings.length === 0) L.push("None.");
  else {
    L.push("| Severity | Check | Subject | Detail |", "| --- | --- | --- | --- |");
    const order = { high: 0, medium: 1, low: 2 };
    for (const finding of [...result.findings].sort((a, b) => order[a.severity] - order[b.severity])) L.push(`| ${finding.severity} | ${finding.check} | ${neutralise(finding.subject)} | ${neutralise(finding.detail)} |`);
  }
  L.push("", "## Recommendation candidates", "", "The agent turns these into the final recommendations (see SKILL.md).", "");
  for (const r of result.candidates) L.push(`- **${r.when}:** ${r.what}${r.decision === true ? " **(decision for you)**" : ""}. Why: ${r.why}. Measure: ${r.measure}. Owner: ${r.owner}. Effort: ${r.effort}.`);
  if (result.candidates.length === 0) L.push("None.");
  L.push("");
  return L.join("\n");
}

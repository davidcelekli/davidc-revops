/**
 * The pricing calculator: one line priced by the engine, with no quote file. Give a discount and get the total, or a
 * total (or a discount amount) and get the discount.
 *
 *   node scripts/calc.ts --unit-price 360 --quantity 150 --discount 12
 *   node scripts/calc.ts --sku SEAT --catalogue products.csv --rules price_rules.csv [--year 2 --term-months 36] \
 *     --quantity 150 [--currency USD] [--start-on YYYY-MM-DD] --total 40000            (or --discount-amount 6480)
 */
import { maybe, need, parseArgs, run } from "./lib/cli.ts";
import { calculate } from "./lib/calc.ts";

run(() => {
  const args = parseArgs(process.argv.slice(2), ["unit-price", "sku", "catalogue", "rules", "quantity", "currency", "year", "term-months", "start-on", "discount", "discount-amount", "total"]);
  const pick = (name: string, key: string) => (maybe(args, name) === undefined ? {} : { [key]: maybe(args, name)! });
  return calculate({
    quantity: need(args, "quantity"),
    ...pick("unit-price", "unitPrice"), ...pick("sku", "sku"), ...pick("catalogue", "catalogue"), ...pick("rules", "rules"), ...pick("currency", "currency"),
    ...pick("year", "year"), ...pick("term-months", "termMonths"), ...pick("start-on", "startOn"), ...pick("discount", "discount"), ...pick("discount-amount", "discountAmount"), ...pick("total", "total"),
  });
});

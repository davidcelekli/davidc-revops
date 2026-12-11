/**
 * order_row.ts --doc <parse out dir> --deal-id <id> [--csv orders.csv]
 *              [--quote priced_quote.json | --quote-total <amount> --quote-currency <ISO>] [--tolerance-pct 0.5]
 * One signed-order row for the deal desk from a parsed order form: the stated total (total_contract_value, else the
 * net_price table total), its currency, page, confidence and flags. Never computed or summed. With a quote total it
 * adds quote_total, difference and match. With --csv it writes the row (or appends it under the same header) with the
 * columns deal_id,order_total,currency,page,source_field,confidence,flags,document. Reads the folder; never writes to it.
 */
import { emit, parseFlags, requireString, runCli, UsageError } from "./lib/cli.ts";
import { appendCsv, compare, DEFAULT_TOLERANCE_PCT, orderRow, quoteFromPriced, readDecimal } from "./lib/order_row.ts";

const USAGE = "node scripts/order_row.ts --doc <out dir> --deal-id <id> [--csv orders.csv] [--quote priced_quote.json | --quote-total <amount> --quote-currency <ISO>] [--tolerance-pct 0.5]";

runCli(async () => {
  const flags = parseFlags(process.argv.slice(2), { doc: "string", "deal-id": "string", csv: "string", quote: "string", "quote-total": "string", "quote-currency": "string", "tolerance-pct": "string" }, USAGE);
  const doc = requireString(flags, "doc", USAGE);
  const dealId = requireString(flags, "deal-id", USAGE);
  if (dealId.length > 200) throw new UsageError("--deal-id is longer than 200 characters");
  const given = typeof flags["quote-total"] === "string";
  if (typeof flags["quote"] === "string" && given) throw new UsageError(`give --quote or --quote-total, not both; usage: ${USAGE}`);
  if (given !== (typeof flags["quote-currency"] === "string")) throw new UsageError(`--quote-total and --quote-currency go together; usage: ${USAGE}`);
  const currency = flags["quote-currency"] as string | undefined;
  if (currency !== undefined && !/^[A-Z]{3}$/.test(currency)) throw new UsageError("--quote-currency must be a three-letter code in capitals, such as USD");
  const tolerance = readDecimal((flags["tolerance-pct"] as string | undefined) ?? DEFAULT_TOLERANCE_PCT, "--tolerance-pct");
  if (tolerance.startsWith("-")) throw new UsageError("--tolerance-pct must be 0 or more");
  const quote = typeof flags["quote"] === "string"
    ? { ...quoteFromPriced(flags["quote"]), source: "priced_quote.json priced.totals.tcv" }
    : given ? { total: readDecimal(flags["quote-total"] as string, "--quote-total"), currency: currency!, source: "--quote-total" } : null;
  const row = orderRow(doc, dealId);
  const csv = typeof flags["csv"] === "string" ? flags["csv"] : null;
  const written = csv === null ? null : appendCsv(csv, row);
  emit({
    ...row,
    ...(quote === null ? {} : compare(row, quote, tolerance)),
    ...(csv === null ? {} : { csv, csv_write: written }),
  });
});

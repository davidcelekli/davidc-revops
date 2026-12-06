/**
 * Templates: create, inspect, edit and preview. The first argument is the job.
 *
 *   node scripts/template.ts new --from <order_form|amendment|enterprise_agreement|dpa|blank|path.json> --slug <key> --name "<name>" --out <file.json> [--force]
 *   node scripts/template.ts show --template <name|path>
 *   node scripts/template.ts edit --template <name|path> --changes <changes.json> --out <file.json> [--force]
 *   node scripts/template.ts preview --template <name|path> [--catalogue products.csv --rules price_rules.csv --quote quote.json] --out <dir>
 */
import { maybe, need, parseArgs, run } from "./lib/cli.ts";
import { InputError } from "./lib/check.ts";
import { editTemplate, newTemplate, previewTemplate, showTemplate } from "./lib/template_jobs.ts";

run(() => {
  const [job, ...rest] = process.argv.slice(2);
  switch (job) {
    case "new": {
      const args = parseArgs(rest, ["from", "slug", "name", "out"], ["force"]);
      return newTemplate({ from: need(args, "from"), slug: need(args, "slug"), name: need(args, "name"), out: need(args, "out"), force: args["force"] === true });
    }
    case "show":
      return showTemplate({ template: need(parseArgs(rest, ["template"]), "template") });
    case "edit": {
      const args = parseArgs(rest, ["template", "changes", "out"], ["force"]);
      return editTemplate({ template: need(args, "template"), changes: need(args, "changes"), out: need(args, "out"), force: args["force"] === true });
    }
    case "preview": {
      const args = parseArgs(rest, ["template", "catalogue", "rules", "quote", "out"]);
      const optional = Object.fromEntries((["catalogue", "rules", "quote"] as const).flatMap((name) => (maybe(args, name) === undefined ? [] : [[name, maybe(args, name)!]])));
      return previewTemplate({ template: need(args, "template"), ...optional, out: need(args, "out") });
    }
    default:
      throw new InputError(`the first argument is the job: new, show, edit or preview${job === undefined ? "" : ` (got "${job}")`}`);
  }
});

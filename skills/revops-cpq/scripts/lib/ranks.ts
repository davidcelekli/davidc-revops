/**
 * Approver ranks, the same scale as revops-deal-desk: 0 none; 1 manager, director; 2 VP, head of sales, CRO; 3 CFO, CEO.
 * A title counts only as a whole: "Assistant to the CFO", "Former CEO" and "CFO (pending)" are other titles.
 */
const TITLES: Record<number, readonly string[]> = {
  0: ["none"],
  1: ["manager", "sales manager", "regional sales manager", "director", "sales director", "director of sales", "regional director"],
  2: ["vp", "vice president", "vp sales", "vp of sales", "vice president sales", "vice president of sales", "sales vp", "svp", "svp sales", "senior vice president", "senior vice president of sales", "evp sales", "executive vice president of sales", "regional vp",
    "head of sales", "cro", "chief revenue officer", "cso", "chief sales officer"],
  3: ["cfo", "chief financial officer", "ceo", "chief executive officer", "chief executive", "president and ceo", "ceo and founder", "founder and ceo", "co founder and ceo"],
};
const RANKS = new Map(Object.entries(TITLES).flatMap(([rank, titles]) => titles.map((title) => [title, Number(rank)] as const)));

/** A title without case and punctuation: what titles are compared by. */
export const wholeTitle = (value: string): string => value.toLowerCase().replace(/&/g, " and ").replace(/[^a-z0-9]+/g, " ").trim();

/**
 * The titles an approval is given with: `role` and `roles`. With neither, `by` is read: a bare title ("CFO"), or a name
 * with its title in brackets at the end ("Ana Ruiz (CFO)"). Anything else in `by` is a name and gives no title.
 */
export function titlesGiven(given: { by: string; role?: string; roles?: readonly string[] }): string[] {
  const named = [...(given.role === undefined ? [] : [given.role]), ...(given.roles ?? [])];
  if (named.length > 0) return named;
  const bracketed = /^([^()]+) \(([^()]+)\)$/.exec(given.by.trim());
  return [bracketed === null || isTitle(bracketed[1]!) ? given.by : bracketed[2]!];
}
const isTitle = (value: string) => RANKS.has(wholeTitle(value));

export const approverRank = (title: string): number | null => RANKS.get(wholeTitle(title)) ?? null;

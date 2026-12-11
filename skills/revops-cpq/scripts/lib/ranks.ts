/**
 * Approver ranks, the same scale as revops-deal-desk: 0 none; 1 manager, sales manager, director; 2 VP, vice president,
 * head of sales, CRO, chief revenue officer, chief sales officer; 3 CFO, chief financial officer, CEO, chief executive
 * officer. A title is read as a whole word or phrase anywhere in the text, the longest first ("Ana Ruiz (CFO)" is 3).
 */
const RANKS: Record<string, number> = {
  none: 0, manager: 1, "sales manager": 1, director: 1, vp: 2, "vp sales": 2, "vice president": 2, "head of sales": 2,
  cro: 2, "chief revenue officer": 2, "chief sales officer": 2, cfo: 3, "chief financial officer": 3, ceo: 3, "chief executive officer": 3,
};

export function approverRank(title: string): number | null {
  const words = title.toLowerCase().replace(/[^a-z0-9]+/g, " ").trim();
  if (words in RANKS) return RANKS[words]!;
  for (const key of Object.keys(RANKS).sort((a, b) => b.length - a.length)) {
    if (new RegExp(`(^| )${key}( |$)`).test(words)) return RANKS[key]!;
  }
  return null;
}

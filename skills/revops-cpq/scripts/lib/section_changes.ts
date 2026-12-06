import type { Section } from "./types.ts";
import { InputError, integer, object } from "./check.ts";
import { readSection } from "./sections.ts";

/**
 * The five section changes a quote and a template share: insert, replace, update, remove and move, by 1-based index.
 * Read here and applied here, so both edit their sections the same way and say the same thing when a change fails.
 */

export const SECTION_ACTIONS = ["insert_section", "replace_section", "update_section", "remove_section", "move_section"] as const;
export type SectionAction = (typeof SECTION_ACTIONS)[number];

export type SectionChange =
  | { action: "insert_section"; at?: number; section: Section }
  | { action: "replace_section"; index: number; section: Section }
  | { action: "update_section"; index: number; set: Record<string, unknown> }
  | { action: "remove_section"; index: number }
  | { action: "move_section"; from: number; to: number };

export const isSectionAction = (action: string): action is SectionAction => (SECTION_ACTIONS as readonly string[]).includes(action);

/** One section change, checked; unknown keys are refused. */
export function readSectionChange(value: unknown, path: string, action: SectionAction): SectionChange {
  const index = (raw: Record<string, unknown>, key: string) => integer(raw[key], `${path}.${key}`, 1, 1000);
  switch (action) {
    case "insert_section": {
      const raw = object(value, path, ["action", "at", "section"]);
      return { action, ...(raw["at"] === undefined ? {} : { at: index(raw, "at") }), section: readSection(raw["section"], `${path}.section`) };
    }
    case "replace_section": {
      const raw = object(value, path, ["action", "index", "section"]);
      return { action, index: index(raw, "index"), section: readSection(raw["section"], `${path}.section`) };
    }
    case "update_section": {
      const raw = object(value, path, ["action", "index", "set"]);
      return { action, index: index(raw, "index"), set: object(raw["set"], `${path}.set`) };
    }
    case "remove_section":
      return { action, index: index(object(value, path, ["action", "index"]), "index") };
    case "move_section": {
      const raw = object(value, path, ["action", "from", "to"]);
      return { action, from: index(raw, "from"), to: index(raw, "to") };
    }
  }
}

/** Where a 1-based section index points, or a refusal through `no`. */
export const sectionAt = (list: readonly unknown[], index: number, no: (message: string) => never): number =>
  index > list.length ? no(`there is no section ${index}; there are ${list.length}`) : index - 1;

/** Apply one section change to `list` in place; `no` refuses it with a reason. A new section goes before the signatures by default. */
export function applySectionChange(list: Section[], change: SectionChange, no: (message: string) => never): void {
  switch (change.action) {
    case "insert_section": {
      const before = change.at === undefined ? list.findIndex((section) => section.kind === "signatures") : change.at - 1;
      list.splice(before < 0 ? list.length : Math.min(before, list.length), 0, change.section);
      break;
    }
    case "replace_section":
      list[sectionAt(list, change.index, no)] = change.section;
      break;
    case "update_section": {
      const index = sectionAt(list, change.index, no);
      const current = list[index]!;
      if ("kind" in change.set && change.set["kind"] !== current.kind) no("update_section keeps a section's kind; replace it to change the kind");
      try {
        list[index] = readSection({ ...current, ...change.set }, `section ${change.index}`);
      } catch (thrown) {
        if (thrown instanceof InputError) no(`the section would not read: ${thrown.message}`);
        throw thrown;
      }
      break;
    }
    case "remove_section":
      list.splice(sectionAt(list, change.index, no), 1);
      break;
    case "move_section": {
      const from = sectionAt(list, change.from, no);
      const to = sectionAt(list, change.to, no);
      const [moved] = list.splice(from, 1);
      list.splice(to, 0, moved!);
      break;
    }
  }
}

import { test } from "node:test";
import assert from "node:assert/strict";
import { cpSync, existsSync, linkSync, mkdirSync, readdirSync, readFileSync, symlinkSync } from "node:fs";
import { createHash } from "node:crypto";
import { join } from "node:path";
import { spawnSync } from "node:child_process";
import { SKILL_DIR } from "./lib/pipeline.ts";
import { scratch, writeJson } from "./test_helpers.ts";

/**
 * The skill's templates/ folder is never written: not through a symlink or a hard link at --out, not by
 * template.ts preview, not by catalogue_edit.ts. These run on a copy of the skill, so a failure cannot harm the real one.
 */

function copyOfSkill(): { skill: string; run: (script: string, args: string[]) => { code: number | null; json: Record<string, unknown> }; snapshot: () => string } {
  const skill = join(scratch(), "revops-cpq");
  for (const part of ["scripts", "templates", "examples-input", "package.json"]) cpSync(join(SKILL_DIR, part), join(skill, part), { recursive: true });
  const run = (script: string, args: string[]) => {
    const result = spawnSync(process.execPath, [join(skill, "scripts", script), ...args], { encoding: "utf8", cwd: skill });
    let json: Record<string, unknown> = {};
    try {
      json = JSON.parse(result.stdout) as Record<string, unknown>;
    } catch {
      json = { unparsed: result.stdout, stderr: result.stderr };
    }
    return { code: result.status, json };
  };
  const snapshot = () => readdirSync(join(skill, "templates")).sort().map((name) => `${name}:${createHash("sha256").update(readFileSync(join(skill, "templates", name))).digest("hex")}`).join("\n");
  return { skill, run, snapshot };
}

const NEVER = /templates\/ folder holds the starter templates and is never written/;

test("template.ts new and edit refuse a symlink, a dangling symlink, a symlinked folder or a hard link into templates/, even with --force", () => {
  const { skill, run, snapshot } = copyOfSkill();
  const before = snapshot();
  const dir = scratch();
  const starter = join(skill, "templates", "order_form.json");
  symlinkSync(starter, join(dir, "link.json"));
  symlinkSync(join(skill, "templates", "new_one.json"), join(dir, "dangling.json"));
  symlinkSync(join(dir, "link.json"), join(dir, "chain.json"));
  symlinkSync(join(skill, "templates"), join(dir, "folder"));
  linkSync(starter, join(dir, "hard.json"));
  const changes = writeJson(dir, "c.json", [{ action: "set_template", name: "Changed" }]);
  for (const target of ["link.json", "dangling.json", "chain.json", join("folder", "x.json"), "hard.json"].map((one) => join(dir, one))) {
    const made = run("template.ts", ["new", "--from", "blank", "--slug", "evil", "--name", "Evil", "--out", target, "--force"]);
    assert.equal(made.code, 1, `new ${target}: ${JSON.stringify(made.json)}`);
    assert.match(String(made.json["error"]), NEVER);
    const edited = run("template.ts", ["edit", "--template", "order_form", "--changes", changes, "--out", target, "--force"]);
    assert.equal(edited.code, 1, `edit ${target}`);
  }
  assert.equal(snapshot(), before);
  assert.ok(!existsSync(join(skill, "templates", "new_one.json")));
});

test("template.ts preview refuses an --out in templates/ or a preview file linked into it", () => {
  const { skill, run, snapshot } = copyOfSkill();
  const before = snapshot();
  const dir = scratch();
  mkdirSync(join(dir, "pv"));
  symlinkSync(join(skill, "templates", "order_form.json"), join(dir, "pv", "preview.md"));
  symlinkSync(join(skill, "templates"), join(dir, "folder"));
  for (const out of [join(skill, "templates"), join(skill, "templates", "sub"), join(dir, "folder"), join(dir, "pv")]) {
    const shown = run("template.ts", ["preview", "--template", "order_form", "--out", out]);
    assert.equal(shown.code, 1, `${out}: ${JSON.stringify(shown.json)}`);
    assert.match(String(shown.json["error"]), NEVER);
  }
  assert.equal(snapshot(), before);
});

test("catalogue_edit.ts refuses an --out in templates/ (where the starter catalogue lives) or a file linked into it, even with --force", () => {
  const { skill, run, snapshot } = copyOfSkill();
  const before = snapshot();
  const dir = scratch();
  mkdirSync(join(dir, "linked"));
  linkSync(join(skill, "templates", "products.csv"), join(dir, "linked", "products.csv"));
  symlinkSync(join(skill, "templates"), join(dir, "folder"));
  const changes = join(skill, "examples-input", "catalogue_changes.json");
  for (const out of [join(skill, "templates"), join(dir, "folder"), join(dir, "linked")]) {
    const edited = run("catalogue_edit.ts", ["--catalogue", join(skill, "examples-input", "products.csv"), "--rules", join(skill, "examples-input", "price_rules.csv"), "--changes", changes, "--out", out, "--force"]);
    assert.equal(edited.code, 1, `${out}: ${JSON.stringify(edited.json)}`);
    assert.match(String(edited.json["error"]), NEVER);
  }
  assert.equal(snapshot(), before);
});

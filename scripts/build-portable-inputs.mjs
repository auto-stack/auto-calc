#!/usr/bin/env node
// Native delivery uses the same seven Auto modules as the interactive VM.
import { spawnSync } from "node:child_process";
import { cpSync, mkdirSync, mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { parseArgs } from "node:util";

const { values } = parseArgs({ options: {
  "autostack-root": { type: "string" },
  "build-root": { type: "string" },
  "auto": { type: "string" },
  "auto-ui-tool": { type: "string" },
  "emit-only": { type: "boolean" },
}});
if (!values["build-root"]) throw new Error("--build-root is required");
const repo = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const root = resolve(values["autostack-root"] || process.env.AUTOSTACK_ROOT || join(repo, ".."));
const out = resolve(values["build-root"]);
mkdirSync(out, { recursive: true });
const staging = mkdtempSync(join(out, "source-"));
for (const name of ["pac.at", "src", "vendor"]) {
  cpSync(join(repo, name), join(staging, name), { recursive: true });
}
const version = /^version:\s*"([^"]+)"/mu.exec(readFileSync(join(staging, "pac.at"), "utf8"))[1];
const env = {
  ...process.env, AUTO_VM_MERGE: "0",
  AUTO_LANG_ROOT: join(root, "auto-lang"), AUTO_UI_ROOT: join(root, "auto-ui"),
  CARGO_MANIFEST_DIR: join(root, "auto-lang", "crates", "auto-lang"),
};
if (values["auto-ui-tool"]) env.AUTO_UI_TOOL_BIN = resolve(values["auto-ui-tool"]);
function run(tool, args, cwd, env) {
  const p = spawnSync(tool, args, { cwd, env, stdio: "inherit" });
  if (p.error) throw p.error;
  if (p.status !== 0) throw new Error(tool + " failed: " + p.status);
}

// The current A2R emitter accepts value bindings in named form.
const appFile = join(staging, "src/front/app.at");
const app = readFileSync(appFile, "utf8");
// A resizable standalone window must also scroll through tall programmer/history panels.
writeFileSync(appFile, app
  .replace(/input \.(\w+) \{/gu, "input (value: .$1) {")
  .replace(/style: if \.compact \{ shell_card_mini \}.*$/mu,
    'style: "w-full h-full overflow-y-auto bg-card"'));
run(values.auto || "auto", ["gen", "-r", "rust", "-o", "generated"], staging, env);
const code = readFileSync(join(staging, "generated/src/main.rs"), "utf8");
const end = code.indexOf("fn main() ->");
if (end < 0 || code.includes("compile_error!(")) throw new Error("A2R failed to emit a native component");

// A2R makes anonymous multi-control branches into columns even inside
// a row. Keep both groups on the primary toolbar horizontal.
const toolbar = code.indexOf('View::row().style("w-full items-center justify-between gap-1")');
const badges = code.indexOf('.child(if self.toast != ""', toolbar);
if (toolbar < 0 || badges < 0 || badges > end) throw new Error("A2R toolbar changed");
const row = code.slice(toolbar, badges).replaceAll("View::col().child", 'View::row().style("gap-1").child');
// Current A2R emits duplicate calls for computed getters, wrong types for
// the two word-width getters and an empty nested translation expression.
const component = (code.slice(0, toolbar) + row + code.slice(badges, end))
  .replaceAll("()()", "()")
  .replace("fn pbits(&self) -> i64", "fn pbits(&self) -> i32")
  .replace("fn pboff(&self) -> String", "fn pboff(&self) -> i32")
  .replace('if self.dark_mode {  } else { "".to_string() }',
    'match (self.dark_mode, self.lang.as_str()) { (true,"zh")=>"深色", (false,"zh")=>"浅色", (true,_)=>"Dark", (false,_)=>"Light" }.to_owned()')
  .replace("self.dark_mode = !(self.dark_mode);", "$& theme::set_dark_mode(self.dark_mode);");
const crate = join(out, "native");
mkdirSync(join(crate, "src"), { recursive: true });
writeFileSync(join(crate, "src/main.rs"), '#![cfg_attr(windows, windows_subsystem = "windows")]\n' +
  component + readFileSync(join(repo, "desktop/entry.rs"), "utf8"));
const manifest = readFileSync(join(repo, "desktop/Cargo.toml.in"), "utf8")
  .replaceAll("@ROOT@", root.replaceAll("\\", "/")).replace("@VERSION@", version);
writeFileSync(join(crate, "Cargo.toml"), manifest);
for (const name of ["build.rs", "calculator.ico", "calculator.rc"]) {
  cpSync(join(repo, "desktop", name), join(crate, name));
}
if (!values["emit-only"]) {
  run("cargo", ["build", "--release", "-j", "3"], crate, process.env);
}

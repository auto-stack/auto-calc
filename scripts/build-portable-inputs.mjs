#!/usr/bin/env node
// Cross-platform builder for AutoCalc portable bundle inputs (zero Rust backend).
// Builds:
//   1. launcher/target/release/auto-calc[.exe]
//   2. gen/front/vue/ (via `auto-ui-tool gen-vue <repoRoot>`)
//   3. gen/front/vue/dist/ (via `pnpm exec vite build`)

import { spawnSync } from "node:child_process";
import { existsSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { parseArgs } from "node:util";

const repoRoot = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const isWin = process.platform === "win32";
const exeExt = isWin ? ".exe" : "";

function run(command, args, options = {}) {
  const res = spawnSync(command, args, {
    stdio: "inherit",
    ...options,
  });
  if (res.error) {
    throw new Error(`failed to execute ${command}: ${res.error.message}`);
  }
  if (res.status !== 0) {
    throw new Error(`${command} ${args.join(" ")} failed with exit code ${res.status}`);
  }
}

function whichFirst(candidates) {
  for (const c of candidates) {
    if (!c) continue;
    if (c.includes("/") || c.includes("\\")) {
      if (existsSync(c)) return resolve(c);
      continue;
    }
    const probe = spawnSync(isWin ? "where.exe" : "which", [c], { encoding: "utf8" });
    if (probe.status === 0 && probe.stdout) {
      const first = probe.stdout.split(/\r?\n/u).find((l) => l.trim().length > 0);
      if (first) return first.trim();
    }
  }
  return null;
}

function inferAutostackRoot(explicit) {
  if (explicit) return resolve(explicit);
  const envRoot = process.env.AUTOSTACK_ROOT;
  if (envRoot && existsSync(envRoot)) return resolve(envRoot);
  for (const candidate of [resolve(repoRoot, ".."), resolve(repoRoot, "..", ".."), resolve(repoRoot, "..", "..", "..")]) {
    if (existsSync(join(candidate, "auto-lang")) && existsSync(join(candidate, "auto-ui"))) {
      return candidate;
    }
  }
  return resolve(repoRoot, "..");
}

function main() {
  const { values } = parseArgs({
    options: {
      "autostack-root": { type: "string" },
      "auto-ui-tool": { type: "string" },
      "skip-launcher": { type: "boolean", default: false },
      "skip-gen": { type: "boolean", default: false },
      "skip-vue": { type: "boolean", default: false },
    },
  });

  const startMs = Date.now();
  const autostackRoot = inferAutostackRoot(values["autostack-root"]);
  const autoUiTool = whichFirst([
    values["auto-ui-tool"],
    process.env.AUTO_UI_TOOL_BIN,
    process.env.PACS_AUTO_UI_TOOL,
    join(autostackRoot, "auto-ui", "target", "release", `auto-ui-tool${exeExt}`),
    join(autostackRoot, "auto-ui", "target", "debug", `auto-ui-tool${exeExt}`),
    join(repoRoot, "..", "auto-ui", "target", "release", `auto-ui-tool${exeExt}`),
    join(repoRoot, "..", "auto-ui", "target", "debug", `auto-ui-tool${exeExt}`),
    "auto-ui-tool",
  ]);

  const buildEnv = { ...process.env };
  const stdlibManifestDir = join(autostackRoot, "auto-lang", "crates", "auto-lang");
  if (!buildEnv.CARGO_MANIFEST_DIR && existsSync(join(autostackRoot, "auto-lang", "stdlib", "auto"))) {
    buildEnv.CARGO_MANIFEST_DIR = stdlibManifestDir;
  }

  // 1. Portable launcher (release)
  if (!values["skip-launcher"]) {
    process.stdout.write("[build-inputs] 1/3 building release launcher...\n");
    run("cargo", ["build", "--release", "--manifest-path", join(repoRoot, "launcher", "Cargo.toml")], {
      cwd: repoRoot,
      env: buildEnv,
    });
  }
  const launcherBin = join(repoRoot, "launcher", "target", "release", `auto-calc${exeExt}`);
  if (!existsSync(launcherBin)) {
    throw new Error(`launcher release binary missing: ${launcherBin}`);
  }

  // 2. Vue codegen from pac.at
  if (!values["skip-gen"]) {
    process.stdout.write("[build-inputs] 2/3 generating Vue frontend from pac.at...\n");
    if (!autoUiTool) {
      throw new Error("auto-ui-tool not found; pass --auto-ui-tool or set AUTO_UI_TOOL_BIN");
    }
    run(autoUiTool, ["gen-vue", repoRoot], {
      cwd: repoRoot,
      env: buildEnv,
    });
  }

  // 3. Vue production bundle
  const vueDir = join(repoRoot, "gen", "front", "vue");
  if (!values["skip-vue"]) {
    process.stdout.write("[build-inputs] 3/3 building Vue production bundle...\n");
    if (!existsSync(join(vueDir, "package.json"))) {
      throw new Error(`missing generated Vue project: ${join(vueDir, "package.json")}`);
    }
    const pnpmCmd = isWin ? "pnpm.cmd" : "pnpm";
    const pnpmOpts = { cwd: vueDir, env: buildEnv, shell: isWin };
    if (!existsSync(join(vueDir, "node_modules", ".bin", isWin ? "vite.cmd" : "vite"))) {
      const frozen = spawnSync(pnpmCmd, ["install", "--frozen-lockfile"], { stdio: "inherit", ...pnpmOpts });
      if (frozen.status !== 0) {
        const plain = spawnSync(pnpmCmd, ["install"], { stdio: "inherit", ...pnpmOpts });
        if (plain.status !== 0) {
          run(pnpmCmd, ["install", "--prefer-offline", "--no-frozen-lockfile", "--registry=https://registry.npmmirror.com"], pnpmOpts);
        }
      }
    }
    run(pnpmCmd, ["exec", "vite", "build"], pnpmOpts);
  }

  const webDistDir = join(vueDir, "dist");
  if (!values["skip-vue"] && !existsSync(join(webDistDir, "index.html"))) {
    throw new Error(`missing built Vue bundle: ${join(webDistDir, "index.html")}`);
  }

  process.stdout.write(
    `${JSON.stringify(
      {
        ok: true,
        autostack_root: autostackRoot,
        launcher: launcherBin,
        web_dist: webDistDir,
        elapsed_ms: Date.now() - startMs,
      },
      null,
      2,
    )}\n`,
  );
}

main();

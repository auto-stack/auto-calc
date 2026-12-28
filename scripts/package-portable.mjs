#!/usr/bin/env node
// Cross-platform portable packager for AutoCalc via AutoPacs.

import { spawnSync } from "node:child_process";
import { cpSync, lstatSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { parseArgs } from "node:util";

const repoRoot = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const defaultOs = process.platform === "win32" ? "windows" : "linux";
const defaultArch = process.arch === "arm64" ? "aarch64" : process.arch === "x64" ? "x86_64" : process.arch;

async function main() {
  const { values } = parseArgs({
    options: {
      "output-dir": { type: "string" },
      commit: { type: "string" },
      tag: { type: "string" },
      version: { type: "string" },
      os: { type: "string" },
      arch: { type: "string" },
      "native-bin": { type: "string" },
      packager: { type: "string" },
      "pacs-root": { type: "string" },
      products: { type: "string" },
      approvals: { type: "string" },
      "patch-from-dir": { type: "string" },
      "release-notes": { type: "string" },
    },
  });

  const outputDir = values["output-dir"];
  const commit = values.commit;
  const tag = values.tag;
  const osName = values.os || defaultOs;
  const arch = values.arch || defaultArch;
  const pacsRoot = resolve(values["pacs-root"] || join(repoRoot, "..", "auto-pacs"));

  if (!outputDir) throw new Error("--output-dir is required");
  if (!commit || !/^[0-9a-f]{40}$/u.test(commit)) throw new Error("--commit must be 40 lowercase hex chars");
  if (!tag) throw new Error("--tag is required");

  const { packagePayload, verifyPayload } = await import(pathToFileURL(join(pacsRoot, "scripts", "package-payload.mjs")).href);

  const ext = osName === "windows" ? ".exe" : "";
  if (osName !== defaultOs || arch !== defaultArch || !["win32", "linux"].includes(process.platform)) {
    throw new Error("verify the native build on the target OS and architecture");
  }
  if (!values["native-bin"]) throw new Error("--native-bin is required");
  const nativeBin = resolve(values["native-bin"]);
  if (!lstatSync(nativeBin).isFile()) throw new Error("--native-bin must be a regular file");
  const stage = mkdtempSync(join(tmpdir(), "auto-calc-pkg-"));
  try {
    const inputDir = join(stage, "input");
    mkdirSync(inputDir, { recursive: true });

    const pacRaw = readFileSync(join(repoRoot, "pac.at"), "utf8");
    const verMatch = /version:\s*"([^"]+)"/u.exec(pacRaw);
    const version = verMatch?.[1];
    if (!version || (values.version && values.version !== version)) {
      throw new Error("version must match pac.at");
    }
    const effectivePac = join(repoRoot, "pac.at");
    const entry = join(inputDir, `auto-calc${ext}`);
    cpSync(nativeBin, entry);
    const check = spawnSync(entry, ["--self-check"], {
      cwd: inputDir, timeout: 8000, encoding: "utf8", windowsHide: true,
      env: { ...process.env, TMP: stage, TEMP: stage, TMPDIR: stage },
    });
    if (check.status !== 0 || check.stdout?.trim() !== `auto-calc ${version} native OK`) {
      throw new Error(`native self-check failed: ${check.error || check.stderr || check.status}`);
    }

    const packager = values.packager || process.env.PACS_PACKAGER;
    const products = values.products || join(pacsRoot, "catalog", "products.at");
    const approvals = values.approvals || join(pacsRoot, "catalog", "approved-repositories.json");

    const res = packagePayload({
      inputDir,
      pac: effectivePac,
      outputDir,
      emitFilemap: true,
      patchFromDir: values["patch-from-dir"],
      os: osName,
      arch,
      commit,
      tag,
      entrypoint: `auto-calc${ext}`,
      releaseNotes: values["release-notes"],
      products,
      approvals,
      packager,
    });

    const absOut = resolve(outputDir);
    const verified = verifyPayload({
      pac: effectivePac,
      outputDir: absOut,
      os: osName,
      arch,
      commit,
      tag,
      entrypoint: `auto-calc${ext}`,
      releaseNotes: values["release-notes"],
      products,
      approvals,
      packager,
    });
    if (!verified.verified) {
      throw new Error("packagePayload verify-only failed");
    }

    const artifactRaw = readFileSync(join(absOut, "artifact.json"), "utf8");
    const uniqueArtifactName = `${res.zip}.artifact.json`;
    writeFileSync(join(absOut, uniqueArtifactName), artifactRaw, "utf8");

    process.stdout.write(
      `${JSON.stringify({ ...res, artifact_asset: uniqueArtifactName, sha256: verified.sha256, bytes: verified.bytes, verified: verified.verified }, null, 2)}\n`,
    );
  } finally {
    rmSync(stage, { recursive: true, force: true });
  }
}

main().catch((err) => {
  process.stderr.write(`package-portable failed: ${err.message}\n`);
  process.exitCode = 1;
});

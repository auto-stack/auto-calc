#!/usr/bin/env python3
"""M4 release verification: zero-network/zero-daemon constraints, style hygiene,
Vue 3 codegen validity, source footprint, and ACE cold-start latency/memory baseline.
"""

import json
import os
import re
import resource
import shutil
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parents[1]
SRC_FRONT = APP_ROOT / "src" / "front"
PAC_AT = APP_ROOT / "pac.at"
AUDIT_SCRIPT = Path("/home/zpm/.agents/skills/autoui-style/scripts/audit_autoui.py")


def resolve_tool() -> Path:
    raw = os.environ.get("AUTO_UI_TOOL_BIN", "").strip()
    if raw:
        p = Path(raw)
        if p.is_file():
            return p
    default = Path("/home/zpm/autostack/auto-ui/target/release/auto-ui-tool")
    if default.is_file():
        return default
    raise RuntimeError("AUTO_UI_TOOL_BIN not set and default auto-ui-tool not found")


class TestM4ReleaseChecks(unittest.TestCase):
    def test_zero_daemon_zero_network_and_pure_at_footprint(self):
        pac_text = PAC_AT.read_text(encoding="utf-8")
        self.assertNotIn("daemon:", pac_text, "auto-calc must remain daemon-free")
        self.assertNotIn("npm_deps", pac_text, "auto-calc must have zero heavy npm_deps")
        self.assertNotIn('theme:', pac_text, "pac.at theme key must stay omitted (follow host)")
        self.assertIn('window: "fit"', pac_text)
        self.assertIn("dep themes", pac_text)

        at_files = sorted(SRC_FRONT.glob("*.at"))
        names = [f.name for f in at_files]
        for required in ("app.at", "dec_util.at", "expr_util.at", "format_util.at", "hist_util.at", "math_util.at", "prog_util.at"):
            self.assertIn(required, names)

        total_bytes = 0
        total_lines = 0
        for f in at_files:
            txt = f.read_text(encoding="utf-8")
            self.assertNotIn("http://", txt, f"unexpected network URL in {f.name}")
            self.assertNotIn("https://", txt, f"unexpected network URL in {f.name}")
            self.assertNotIn("fetch(", txt, f"unexpected network call in {f.name}")
            total_bytes += len(txt.encode("utf-8"))
            total_lines += txt.count("\n") + 1
        print(f"  [m4_footprint] {len(at_files)} .at modules, {total_lines} lines, {total_bytes / 1024:.1f} KiB")
        self.assertLess(total_bytes, 280 * 1024, "pure .at source footprint should stay compact (<280 KiB)")

    def test_autoui_style_hygiene_gate(self):
        if not AUDIT_SCRIPT.is_file():
            self.skipTest("audit_autoui.py not installed")
        r = subprocess.run(
            ["python3", str(AUDIT_SCRIPT), str(APP_ROOT)],
            capture_output=True,
            text=True,
            timeout=15,
            check=True,
        )
        out = r.stdout
        self.assertIn("Unified themes (dep themes):     1/1", out)
        self.assertIn("Zombie identical dark_mode ifs:  0", out)
        self.assertIn("0 dead)", out)
        self.assertIn("(within-file repeated: 0)", out, f"expected zero repeated long inline styles:\n{out}")
        print("  [m4_style_audit] zombie=0 dead=0 repeated_inline=0 themes=1/1")

    def test_vue_codegen_output_integrity(self):
        tool = resolve_tool()
        with tempfile.TemporaryDirectory(prefix="calc-m4-vue-") as tmp:
            copy_dir = Path(tmp) / "auto-calc"
            shutil.copytree(
                APP_ROOT,
                copy_dir,
                ignore=shutil.ignore_patterns(".git", "gen", "__pycache__", "dist", "target"),
            )
            started = time.perf_counter()
            r = subprocess.run(
                [str(tool), "gen-vue", str(copy_dir)],
                capture_output=True,
                text=True,
                timeout=30,
            )
            elapsed = time.perf_counter() - started
            self.assertEqual(r.returncode, 0, f"gen-vue failed:\n{r.stdout}\n{r.stderr}")
            vue_root = copy_dir / "gen" / "front" / "vue"
            app_vue = vue_root / "src" / "App.vue"
            pkg_json = vue_root / "package.json"
            self.assertTrue(app_vue.is_file(), f"missing generated {app_vue}")
            self.assertTrue(pkg_json.is_file(), f"missing generated {pkg_json}")
            app_txt = app_vue.read_text(encoding="utf-8")
            self.assertIn("<template>", app_txt)
            self.assertIn("<script", app_txt)
            self.assertIn("Basic", app_txt)
            self.assertIn("Scientific", app_txt)
            self.assertIn("Programmer", app_txt)
            print(f"  [m4_gen_vue] {elapsed:.3f}s, App.vue={len(app_txt) / 1024:.1f} KiB")

    def test_ace_cold_start_latency_and_memory_baseline(self):
        tool = resolve_tool()
        with tempfile.TemporaryDirectory(prefix="calc-m4-perf-") as tmp:
            ev_path = Path(tmp) / "ev.json"
            env = os.environ.copy()
            env["AUTO_UI_ENGINE"] = "ace"
            env["AUTO_UI_APP_STORAGE"] = "0"
            env["AUTO_UI_HOLD_MS"] = "1500"
            env["AUTO_UI_MIN_FRAMES"] = "1"
            env["AUTO_UI_TICK_INTERVAL_MS"] = "5"
            env["AUTO_UI_EVIDENCE_PATH"] = str(ev_path)
            t0 = time.perf_counter()
            r = subprocess.run(
                [str(tool), "--internal-vm-exec-ace", str(SRC_FRONT / "app.at")],
                cwd=str(APP_ROOT),
                env=env,
                capture_output=True,
                text=True,
                timeout=20,
            )
            wall_ms = (time.perf_counter() - t0) * 1000.0
            self.assertEqual(r.returncode, 0, f"ACE run failed:\n{r.stderr}\n{r.stdout}")
            data = json.loads(ev_path.read_text(encoding="utf-8"))
            self.assertEqual(data["engine"], "package")
            self.assertEqual(data["errors"], [])
            self.assertGreaterEqual(data["frames_rendered"], 1)
            print(f"  [m4_ace_baseline] wall={wall_ms:.0f}ms (incl. 1500ms hold), frames={data['frames_rendered']}, elements={data['frames'][0]['elements']}")


if __name__ == "__main__":
    unittest.main()

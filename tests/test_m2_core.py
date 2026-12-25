#!/usr/bin/env python3
"""M2 core unit test suite for hist_util.at (history stack + memory arithmetic)."""

import json
import os
import shutil
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parents[1]
SRC_FRONT = APP_ROOT / "src" / "front"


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


class TestM2HistAndMemoryCore(unittest.TestCase):
    def test_history_stack_cap_paging_and_memory_math(self):
        tool = resolve_tool()
        started = time.perf_counter()
        with tempfile.TemporaryDirectory(prefix="calc-m2-core-") as tmp:
            p = Path(tmp)
            (p / "pac.at").write_text('name: "m2_core_test"\nversion: "0.1.0"\nscene: "ui"\n')
            front = p / "src" / "front"
            front.mkdir(parents=True)
            for name in ("math_util.at", "dec_util.at", "format_util.at", "hist_util.at"):
                shutil.copy2(SRC_FRONT / name, front / name)

            app_src = '''use hist_util: hist_push, hist_count, hist_get_expr, hist_get_res, hist_row_label, hist_btn_label, hist_page_info, mem_add, mem_sub

fn run_m2_suite() str {
    var fails str = ""
    var h str = ""
    if hist_count(h) != 0 { fails = fails + "c0; " }
    if hist_page_info(h, 0, 5) != "No history yet" { fails = fails + "p0; " }
    h = hist_push(h, "2+3", "5")
    h = hist_push(h, "100*12", "1200")
    if hist_count(h) != 2 { fails = fails + "c2; " }
    if hist_get_expr(h, 0) != "100*12" { fails = fails + "e0; " }
    if hist_get_res(h, 0) != "1200" { fails = fails + "r0; " }
    if hist_get_expr(h, 1) != "2+3" { fails = fails + "e1; " }
    if hist_get_res(h, 1) != "5" { fails = fails + "r1; " }
    if hist_row_label(h, 0) != "100*12 = 1,200" { fails = fails + "lbl0:" + hist_row_label(h, 0) + "; " }
    if hist_btn_label(h) != "◷ History (2)" { fails = fails + "btn2; " }
    if hist_page_info(h, 0, 5) != "1-2 / 2" { fails = fails + "p2; " }
    // Verify 50-entry cap
    var k int = 0
    while k < 60 {
        h = hist_push(h, "k+" + k.to_string(), k.to_string())
        k = k + 1
    }
    if hist_count(h) != 50 { fails = fails + "cap50:" + hist_count(h).to_string() + "; " }
    if hist_get_res(h, 0) != "59" { fails = fails + "cap_top:" + hist_get_res(h, 0) + "; " }
    if hist_get_res(h, 49) != "10" { fails = fails + "cap_bot:" + hist_get_res(h, 49) + "; " }
    // Memory arithmetic
    var m1 str = mem_add("10", "5.5", "NORM")
    if m1 != "15.5" { fails = fails + "ma1:" + m1 + "; " }
    var m2 str = mem_sub(m1, "3.25", "NORM")
    if m2 != "12.25" { fails = fails + "ms1:" + m2 + "; " }
    if fails == "" { return "ALL_PASS" }
    return fails
}

widget App {
    msg { Run }
    model { var out str = "" }
    view { col { button "Run" { onclick: .Run } text .out } }
    on { .Run -> { .out = run_m2_suite() } }
}
'''
            (front / "app.at").write_text(app_src, encoding="utf-8")
            ev = p / "ev.json"
            env = os.environ.copy()
            env["AUTO_UI_ENGINE"] = "ace"
            env["AUTO_UI_APP_STORAGE"] = "0"
            env["AUTO_UI_HOLD_MS"] = "5000"
            env["AUTO_UI_MIN_FRAMES"] = "1"
            env["AUTO_UI_TICK_INTERVAL_MS"] = "5"
            env["AUTO_UI_EVIDENCE_PATH"] = str(ev)
            env["AUTO_UI_SCRIPT"] = "1:click:0:0"

            r = subprocess.run(
                [str(tool), "--internal-vm-exec-ace", str(front / "app.at")],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                timeout=20,
            )
            elapsed = time.perf_counter() - started
            if r.returncode != 0:
                self.fail(f"ACE compile/run failed (rc={r.returncode}):\n{r.stderr}\n{r.stdout}")
            data = json.loads(ev.read_text(encoding="utf-8"))
            self.assertEqual(data["errors"], [])
            out = dict(data["frames"][0]["states"]).get("out", "")
            print(f"  [m2_core: history cap/paging + memory math] {elapsed:.3f}s -> {out}")
            self.assertEqual(out, "ALL_PASS", f"M2 core failures: {out}")


if __name__ == "__main__":
    unittest.main()

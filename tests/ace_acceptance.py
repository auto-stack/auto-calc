#!/usr/bin/env python3
"""Permanent ACE acceptance suite for auto-calc (PLAN-064 B-A11 + PLAN-001 M1 + PLAN-002 M2).

Covers tests/acceptance.atd (T1-T18), dual-instance isolation, close/late/reopen
lifecycle, cross-restart storage persistence, and negative no-fallback control
through the prepared ACE candidate tool (`AUTO_UI_TOOL_BIN`, `AUTO_UI_ENGINE=ace`).

Usage:
    AUTO_UI_TOOL_BIN=<path/to/auto-ui-tool> python3 -m unittest tests/ace_acceptance.py -v
"""

import json
import os
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parents[1]
APP_ENTRY = APP_ROOT / "src" / "front" / "app.at"

# Basic mode action target indices (v2.1: segmented tabs + de-cluttered toolbar + click-to-copy readout + memory/cursor + keypad).
B_BASIC, B_SCI, B_PROG = 0, 1, 2
B_HIST, B_FRAC, B_PASTE, B_HELP, B_SETTINGS, B_MINI = 3, 4, 5, 6, 7, 8
B_READOUT = 9
B_MC, B_MR, B_MADD, B_MSUB, B_MS, B_CUR_L, B_CUR_R = 10, 11, 12, 13, 14, 15, 16
B_PERCENT, B_CE, B_CLEAR, B_BACK = 17, 18, 19, 20
B_LPAREN, B_RPAREN, B_SQRT, B_DIV = 21, 22, 23, 24
B_7, B_8, B_9, B_MUL = 25, 26, 27, 28
B_4, B_5, B_6, B_SUB = 29, 30, 31, 32
B_1, B_2, B_3, B_ADD = 33, 34, 35, 36
B_NEG, B_0, B_DOT, B_EQ = 37, 38, 39, 40

# Scientific mode action target indices (v2.1).
S_ANGLE, S_CONSTS, S_HIST, S_FRAC, S_PASTE, S_HELP, S_SETTINGS, S_MINI = 3, 4, 5, 6, 7, 8, 9, 10
S_READOUT = 11
S_MC, S_MR, S_MADD, S_MSUB, S_MS, S_CUR_L, S_CUR_R = 12, 13, 14, 15, 16, 17, 18
S_2ND, S_HYP, S_PI, S_E, S_ANS = 19, 20, 21, 22, 23
S_SIN, S_COS, S_TAN, S_LN, S_LOG = 24, 25, 26, 27, 28
S_SQ, S_SQRT, S_POW, S_FACT, S_MOD = 29, 30, 31, 32, 33
S_PERCENT, S_CE, S_CLEAR, S_BACK = 34, 35, 36, 37
S_LPAREN, S_RPAREN, S_SQRT2, S_DIV = 38, 39, 40, 41
S_7, S_8, S_9, S_MUL = 42, 43, 44, 45
S_4, S_5, S_6, S_SUB = 46, 47, 48, 49
S_1, S_2, S_3, S_ADD = 50, 51, 52, 53
S_NEG, S_0, S_DOT, S_EQ = 54, 55, 56, 57

# Programmer mode action target indices (v2.1).
P_WORD, P_SIGNED, P_BITVIEW, P_FLOAT, P_EXPR, P_HELP, P_SETTINGS, P_MINI = 3, 4, 5, 6, 7, 8, 9, 10
P_READOUT = 11
P_HEX, P_DEC, P_OCT, P_BIN = 12, 13, 14, 15
P_COPY_BYTES = 20
P_BSWAP = 32
P_A, P_B, P_C, P_D, P_E, P_F = 33, 34, 35, 36, 37, 38
P_1, P_ADD, P_NEG, P_EQ = 51, 54, 55, 58
# In Bit Grid view (DWORD 32-bit): bits 31..0 map to actions 21..52 (action 52 = bit 0, action 44 = bit 8).
BG_BIT8, BG_BIT0, BG_BSWAP = 44, 52, 55
# In Expr open view: 21 = PExprChanged, 22 = PExprEval.
PE_EVAL = 22
# In Compact Mini Mode: 0 = Full, 1 = S<=>D, 2 = Readout(Copy), 16 = '2', 17 = '3', 18 = '+', 22 = '='.
M_FULL, M_2, M_3, M_ADD, M_EQ = 0, 16, 17, 18, 22


def require_tool() -> Path:
    raw = os.environ.get("AUTO_UI_TOOL_BIN", "").strip()
    if not raw:
        raise RuntimeError(
            "ace_acceptance: AUTO_UI_TOOL_BIN is not set (prepared ACE candidate tool required; tests never build)"
        )
    tool = Path(raw)
    if not tool.is_file():
        raise RuntimeError(f"ace_acceptance: prepared AUTO_UI_TOOL_BIN missing: {tool}")
    return tool


def script_clicks(targets, start_tick=1, instance=0):
    return [f"{start_tick + i}:click:{instance}:{t}" for i, t in enumerate(targets)]


def run_ace_window(script_parts, instances=1, hold_ms=9000, min_frames=1, xdg_state=None):
    tool = require_tool()
    started = time.perf_counter()
    with tempfile.TemporaryDirectory(prefix="p064-a11-calc-") as tmp:
        ev_path = Path(tmp) / "evidence.json"
        env = os.environ.copy()
        env["AUTO_UI_ENGINE"] = "ace"
        env["AUTO_UI_INSTANCES"] = str(instances)
        env["AUTO_UI_HOLD_MS"] = str(hold_ms)
        env["AUTO_UI_MIN_FRAMES"] = str(min_frames)
        env["AUTO_UI_TICK_INTERVAL_MS"] = "5"
        env["AUTO_UI_EVIDENCE_PATH"] = str(ev_path)
        if xdg_state is not None:
            env.pop("AUTO_UI_APP_STORAGE", None)
            env["XDG_STATE_HOME"] = str(xdg_state)
        else:
            env["AUTO_UI_APP_STORAGE"] = "0"
        if script_parts:
            env["AUTO_UI_SCRIPT"] = ",".join(script_parts)
        else:
            env.pop("AUTO_UI_SCRIPT", None)
        proc = subprocess.run(
            [str(tool), "--internal-vm-exec-ace", str(APP_ENTRY)],
            cwd=str(APP_ROOT),
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=20,
        )
        elapsed = time.perf_counter() - started
        if proc.returncode != 0:
            raise AssertionError(
                f"ACE window failed (exit {proc.returncode}, {elapsed:.3f}s)\n"
                f"STDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
            )
        if not ev_path.is_file():
            raise AssertionError(f"evidence file missing after exit 0: {ev_path}")
        data = json.loads(ev_path.read_text(encoding="utf-8"))
        if data.get("engine") != "package":
            raise AssertionError(
                f"expected ACE package engine, got {data.get('engine')!r}"
            )
        return data, elapsed


def state_of(evidence, instance=0):
    return dict(evidence["frames"][instance]["states"])


class TestCalculatorAceAcceptance(unittest.TestCase):
    def test_t1_t2_structure_and_initial_state(self):
        ev, elapsed = run_ace_window([])
        self.assertEqual(ev["node"], "App")
        self.assertEqual(ev["errors"], [])
        self.assertGreaterEqual(ev["frames_rendered"], 1)
        frame = ev["frames"][0]
        self.assertGreaterEqual(frame["elements"], 50)
        labels = set(frame["labels"])
        for required in (
            "Basic", "Scientific", "Programmer", "0", "1", "9", "+", "−", "×", "÷", "=", "C", "CE",
            "MC", "MR", "M+", "M-", "MS", "Paste", "?", "⚙",
        ):
            self.assertIn(required, labels, f"missing label {required!r}")
        st = state_of(ev)
        self.assertEqual(st["display"], "0")
        self.assertEqual(st["mode"], "basic")
        self.assertEqual(st["error"], "")
        print(f"  [t1_t2] {elapsed:.3f}s")

    def test_t3_integer_eval(self):
        ev, elapsed = run_ace_window(script_clicks([B_2, B_ADD, B_3, B_EQ]))
        self.assertEqual(ev["errors"], [])
        self.assertEqual(state_of(ev)["display"], "5")
        self.assertEqual(state_of(ev)["expr_line"], "2+3 =")
        print(f"  [t3] {elapsed:.3f}s")

    def test_t4_chained_eval(self):
        ev, elapsed = run_ace_window(script_clicks([B_1, B_ADD, B_2, B_ADD, B_3, B_EQ]))
        self.assertEqual(ev["errors"], [])
        self.assertEqual(state_of(ev)["display"], "6")
        self.assertEqual(state_of(ev)["expr_line"], "1+2+3 =")
        print(f"  [t4] {elapsed:.3f}s")

    def test_t5_decimal_eval(self):
        ev, elapsed = run_ace_window(script_clicks([B_3, B_DOT, B_5, B_ADD, B_1, B_EQ]))
        self.assertEqual(ev["errors"], [])
        self.assertEqual(state_of(ev)["display"], "4.5")
        self.assertEqual(state_of(ev)["expr_line"], "3.5+1 =")
        print(f"  [t5] {elapsed:.3f}s")

    def test_t6a_operator_precedence(self):
        ev, elapsed = run_ace_window(script_clicks([B_2, B_ADD, B_3, B_MUL, B_4, B_EQ]))
        self.assertEqual(ev["errors"], [])
        st = state_of(ev)
        self.assertEqual(st["display"], "14")
        self.assertEqual(st["expr_line"], "2+3*4 =")
        self.assertEqual(st["error"], "")
        print(f"  [t6a] {elapsed:.3f}s")

    def test_t6b_parens_override_precedence(self):
        ev, elapsed = run_ace_window(
            script_clicks([B_LPAREN, B_2, B_ADD, B_3, B_RPAREN, B_PERCENT, B_EQ])
        )
        self.assertEqual(ev["errors"], [])
        st = state_of(ev)
        self.assertEqual(st["display"], "0.05")
        self.assertEqual(st["expr_line"], "(2+3)% =")
        self.assertEqual(st["error"], "")
        print(f"  [t6b] {elapsed:.3f}s")

    def test_t7_clear_resets_display(self):
        ev, elapsed = run_ace_window(script_clicks([B_7, B_CLEAR]))
        self.assertEqual(ev["errors"], [])
        self.assertEqual(state_of(ev)["display"], "0")
        self.assertEqual(state_of(ev)["expr"], "")
        print(f"  [t7] {elapsed:.3f}s")

    def test_t8a_scientific_pow(self):
        ev, elapsed = run_ace_window(script_clicks([B_SCI, S_2, S_POW, S_1, S_0, S_EQ]))
        self.assertEqual(ev["errors"], [])
        st = state_of(ev)
        self.assertEqual(st["mode"], "scientific")
        self.assertEqual(st["display"], "1024")
        self.assertEqual(st["expr_line"], "2^10 =")
        self.assertIn("1,024", ev["frames"][0]["labels"])
        print(f"  [t8a] {elapsed:.3f}s")

    def test_t8b_scientific_sqrt_real_eval(self):
        ev, elapsed = run_ace_window(script_clicks([B_SCI, S_SQRT, S_9, S_RPAREN, S_EQ]))
        self.assertEqual(ev["errors"], [])
        st = state_of(ev)
        self.assertEqual(st["mode"], "scientific")
        self.assertEqual(st["display"], "3")
        self.assertEqual(st["expr_line"], "sqrt(9) =")
        print(f"  [t8b] {elapsed:.3f}s")

    def test_t9_programmer_hex_arithmetic(self):
        ev, elapsed = run_ace_window(script_clicks([B_PROG, P_HEX, P_F, P_F, P_ADD, P_1, P_EQ]))
        self.assertEqual(ev["errors"], [])
        st = state_of(ev)
        self.assertEqual(st["mode"], "programmer")
        self.assertEqual(st["pbase"], "HEX")
        self.assertEqual(st["pacc_lo"], "256")
        self.assertIn("HEX  100", ev["frames"][0]["labels"])
        print(f"  [t9] {elapsed:.3f}s")

    def test_t10a_divzero_sets_error(self):
        ev, elapsed = run_ace_window(script_clicks([B_2, B_DIV, B_0, B_EQ]))
        self.assertEqual(ev["errors"], [])
        st = state_of(ev)
        self.assertEqual(st["expr_line"], "2/0 =")
        self.assertEqual(st["error"], "Cannot divide by zero")
        print(f"  [t10a] {elapsed:.3f}s")

    def test_t10b_divzero_clear_recovery(self):
        ev, elapsed = run_ace_window(script_clicks([B_2, B_DIV, B_0, B_EQ, B_CLEAR]))
        self.assertEqual(ev["errors"], [])
        log = ev.get("dispatch_log", [])
        self.assertGreaterEqual(len(log), 5, f"expected 5 dispatched clicks: {log}")
        before_clear = dict(log[3]["states"])
        self.assertEqual(before_clear["error"], "Cannot divide by zero")
        st = state_of(ev)
        self.assertEqual(st["error"], "")
        self.assertEqual(st["display"], "0")
        self.assertEqual(st["expr"], "")
        self.assertEqual(st["expr_line"], "")
        print(f"  [t10b] {elapsed:.3f}s")

    def test_t11_scientific_trig_and_angle_cycle(self):
        ev, elapsed = run_ace_window(
            script_clicks([B_SCI, S_SIN, S_3, S_0, S_EQ, S_ANGLE, S_SIN, S_PI, S_DIV, S_2, S_EQ])
        )
        self.assertEqual(ev["errors"], [])
        log = ev.get("dispatch_log", [])
        after_deg = dict(log[4]["states"])
        self.assertEqual(after_deg["display"], "0.5")
        st = state_of(ev)
        self.assertEqual(st["angle_unit"], "RAD")
        self.assertEqual(st["display"], "1")
        print(f"  [t11_trig] {elapsed:.3f}s")

    def test_t12_live_preview_and_continuation(self):
        ev, elapsed = run_ace_window(script_clicks([B_2, B_ADD, B_3, B_MUL, B_4]))
        self.assertEqual(ev["errors"], [])
        self.assertIn("= 14", ev["frames"][0]["labels"])
        ev2, e2 = run_ace_window(script_clicks([B_2, B_ADD, B_3, B_EQ, B_7]))
        self.assertEqual(state_of(ev2)["display"], "7")
        ev3, e3 = run_ace_window(script_clicks([B_2, B_ADD, B_3, B_EQ, B_ADD, B_4, B_EQ]))
        self.assertEqual(state_of(ev3)["display"], "9")
        print(f"  [t12_preview_cont] {elapsed + e2 + e3:.3f}s")

    def test_t13_repeat_equals_and_intuitive_percent(self):
        ev1, e1 = run_ace_window(script_clicks([B_1, B_0, B_ADD, B_5, B_EQ, B_EQ, B_EQ]))
        self.assertEqual(state_of(ev1)["display"], "25")
        ev2, e2 = run_ace_window(script_clicks([B_1, B_0, B_0, B_ADD, B_1, B_0, B_PERCENT, B_EQ]))
        self.assertEqual(state_of(ev2)["display"], "110")
        print(f"  [t13_repeat_pct] {e1 + e2:.3f}s")

    def test_t14_ce_negate_and_error_backspace_recovery(self):
        ev1, e1 = run_ace_window(script_clicks([B_1, B_2, B_ADD, B_3, B_4, B_5, B_CE, B_8, B_EQ]))
        self.assertEqual(state_of(ev1)["display"], "20")
        ev2, e2 = run_ace_window(script_clicks([B_SQRT, B_4, B_NEG, B_RPAREN, B_EQ]))
        self.assertEqual(state_of(ev2)["error"], "Math domain error")
        ev3, e3 = run_ace_window(script_clicks([B_2, B_DIV, B_0, B_EQ, B_BACK, B_2, B_EQ]))
        self.assertEqual(state_of(ev3)["error"], "")
        self.assertEqual(state_of(ev3)["display"], "1")
        print(f"  [t14_ce_err] {e1 + e2 + e3:.3f}s")

    def test_t15_memory_register_lifecycle(self):
        # 10 MS -> Clear -> 5 M+ -> Clear -> 3 M- -> Clear -> MR => 12; then MC clears.
        ev1, e1 = run_ace_window(
            script_clicks([
                B_1, B_0, B_MS, B_CLEAR,
                B_5, B_MADD, B_CLEAR,
                B_3, B_MSUB, B_CLEAR,
                B_MR,
            ])
        )
        st1 = state_of(ev1)
        self.assertEqual(st1["mem_val"], "12")
        self.assertEqual(st1["mem_set"], "true")
        self.assertEqual(st1["display"], "12")
        self.assertIn("M:12", ev1["frames"][0]["labels"])
        ev2, e2 = run_ace_window(script_clicks([B_7, B_MS, B_MC]))
        st2 = state_of(ev2)
        self.assertEqual(st2["mem_val"], "0")
        self.assertEqual(st2["mem_set"], "false")
        print(f"  [t15_memory] {e1 + e2:.3f}s")

    def test_t16_history_record_recall_and_clear(self):
        # History open actions (v2.1): 10=Prev,11=Next,12=Export,13=Clear, 14=Query,15=Note,16=Tag,
        # slot 0: 17=UseRes,18=UseExpr,19=Sel,20=Del; slot 1: 21=UseRes,22=UseExpr,23=Sel,24=Del
        ev1, e1 = run_ace_window(
            script_clicks([B_2, B_ADD, B_3, B_EQ, B_4, B_MUL, B_6, B_EQ, B_HIST, 22])
        )
        st1 = state_of(ev1)
        self.assertEqual(st1["hist_data"], "4*6||24\n2+3||5")
        self.assertEqual(st1["display"], "2+3")
        ev2, e2 = run_ace_window(
            script_clicks([B_2, B_ADD, B_3, B_EQ, B_HIST, 13])
        )
        self.assertEqual(state_of(ev2)["hist_data"], "")
        print(f"  [t16_history] {e1 + e2:.3f}s")

    def test_t17_sanitized_paste_eval(self):
        # Toggle Paste (B_PASTE=5), type unicode expression into PasteChanged (10), click PasteEval (12)
        ev, elapsed = run_ace_window([
            f"1:click:0:{B_PASTE}",
            "2:await-type:0:PasteChanged:1200 × 3 ÷ 2 − 1",
            "3:click:0:12",
        ])
        self.assertEqual(ev["errors"], [])
        st = state_of(ev)
        self.assertEqual(st["display"], "1799")
        self.assertEqual(st["expr_line"], "1200*3/2-1 =")
        self.assertIn("1200*3/2-1||1799", st["hist_data"])
        print(f"  [t17_paste] {elapsed:.3f}s")

    def test_t18_cross_restart_persistence(self):
        with tempfile.TemporaryDirectory(prefix="calc-persist-") as xdg:
            # Process 1: Scientific + RAD + 2+3=5 + MS
            ev1, e1 = run_ace_window(
                script_clicks([B_SCI, S_ANGLE, S_2, S_ADD, S_3, S_EQ, S_MS]),
                xdg_state=xdg,
            )
            self.assertEqual(state_of(ev1)["mode"], "scientific")
            self.assertEqual(state_of(ev1)["angle_unit"], "RAD")
            storage_file = Path(xdg) / "autoos" / "calculator" / "storage.json"
            self.assertTrue(storage_file.is_file(), f"storage.json missing at {storage_file}")
            # Process 2: fresh launch reads persisted state via .Init
            ev2, e2 = run_ace_window([], xdg_state=xdg)
            st2 = state_of(ev2)
            self.assertEqual(st2["mode"], "scientific")
            self.assertEqual(st2["angle_unit"], "RAD")
            self.assertEqual(st2["mem_val"], "5")
            self.assertEqual(st2["mem_set"], "true")
            self.assertEqual(st2["hist_data"], "2+3||5")
            print(f"  [t18_persist] {e1 + e2:.3f}s")

    def test_t19_programmer_word_width_and_signed_twos_complement(self):
        # Programmer -> Signed -> 1 -> NEG (-1 in DWORD = FFFF FFFF) -> cycle WORD -> cycle BYTE (FF, DEC -1)
        ev, elapsed = run_ace_window(
            script_clicks([B_PROG, P_SIGNED, P_1, P_NEG, P_WORD, P_WORD])
        )
        self.assertEqual(ev["errors"], [])
        st = state_of(ev)
        self.assertEqual(st["pword"], "BYTE")
        self.assertEqual(st["psigned"], "true")
        labels = set(ev["frames"][0]["labels"])
        self.assertIn("HEX  FF", labels)
        self.assertIn("DEC  -1", labels)
        print(f"  [t19_prog_word_sign] {elapsed:.3f}s")

    def test_t20_programmer_bit_grid_toggle_and_bswap(self):
        # Programmer -> Bit Grid -> toggle bit 0 & bit 8 (0x101 = 257) -> BSWAP (0x01010000 = 101 0000)
        ev1, e1 = run_ace_window(script_clicks([B_PROG, P_BITVIEW, BG_BIT0, BG_BIT8]))
        self.assertEqual(ev1["errors"], [])
        lbls1 = ev1["frames"][0]["labels"]
        self.assertIn("HEX  101", lbls1)
        self.assertIn("DEC  257", lbls1)
        self.assertTrue(any("IPv4 0.0.1.1" in s and "bits:2" in s for s in lbls1), f"missing decode strip: {lbls1}")
        ev2, e2 = run_ace_window(script_clicks([B_PROG, P_BITVIEW, BG_BIT0, BG_BIT8, BG_BSWAP]))
        self.assertIn("HEX  101 0000", ev2["frames"][0]["labels"])
        print(f"  [t20_bitgrid_bswap] {e1 + e2:.3f}s")

    def test_t21_programmer_mixed_radix_expr_and_ascii_decoder(self):
        # Programmer -> Expr -> eval "(1 << 16) - 1" => HEX FFFF; and eval "0x4142" => ASCII 'AB'
        ev1, e1 = run_ace_window([
            f"1:click:0:{B_PROG}",
            f"2:click:0:{P_EXPR}",
            "3:await-type:0:PExprChanged:(1 << 16) - 1",
            f"4:click:0:{PE_EVAL}",
        ])
        self.assertEqual(ev1["errors"], [])
        self.assertIn("HEX  FFFF", ev1["frames"][0]["labels"])
        ev2, e2 = run_ace_window([
            f"1:click:0:{B_PROG}",
            f"2:click:0:{P_EXPR}",
            "3:await-type:0:PExprChanged:0x4142",
            f"4:click:0:{PE_EVAL}",
        ])
        lbls2 = ev2["frames"][0]["labels"]
        self.assertTrue(any("ASCII 'AB'" in s for s in lbls2), f"missing ASCII 'AB': {lbls2}")
        print(f"  [t21_prog_expr_ascii] {e1 + e2:.3f}s")

    def test_t22_compact_mini_mode_eval_and_restore(self):
        # Switch to Mini mode (B_MINI=5), compute 2 + 3 = 5, verify compact frame & restore to Full (M_FULL=0)
        with tempfile.TemporaryDirectory(prefix="calc-mini-") as xdg:
            ev1, e1 = run_ace_window(
                script_clicks([B_MINI, M_2, M_ADD, M_3, M_EQ]),
                xdg_state=xdg,
            )
            self.assertEqual(ev1["errors"], [])
            st1 = state_of(ev1)
            self.assertEqual(st1["compact"], "true")
            self.assertEqual(st1["display"], "5")
            self.assertIn("Full", ev1["frames"][0]["labels"])
            self.assertNotIn("Scientific", ev1["frames"][0]["labels"])
            # Process 2 restores Mini mode, then clicks Full (0) to expand back
            ev2, e2 = run_ace_window(script_clicks([M_FULL]), xdg_state=xdg)
            st2 = state_of(ev2)
            self.assertEqual(st2["compact"], "false")
            self.assertIn("Scientific", ev2["frames"][0]["labels"])
            print(f"  [t22_mini_mode] {e1 + e2:.3f}s")

    def test_dual_instance_isolation(self):
        steps = [f"1:click:0:{B_2}", f"2:click:1:{B_7}"]
        ev, elapsed = run_ace_window(steps, instances=2)
        self.assertEqual(ev["errors"], [])
        self.assertEqual(state_of(ev, 0)["display"], "2")
        self.assertEqual(state_of(ev, 1)["display"], "7")
        print(f"  [dual_iso] {elapsed:.3f}s")

    def test_close_late_click_and_reopen_lifecycle(self):
        ev, elapsed = run_ace_window([f"1:click:0:{B_7}", "2:close", "3:late", "4:reopen"])
        self.assertEqual(ev["errors"], [])
        sessions = ev.get("sessions", [])
        self.assertGreaterEqual(len(sessions), 2, f"expected close+reopen sessions: {sessions}")
        first, second = sessions[0], sessions[1]
        self.assertTrue(first.get("closed"), f"session 0 must be closed: {first}")
        self.assertEqual(first.get("applies"), 1, f"pre-close click must apply once: {first}")
        self.assertGreaterEqual(
            first.get("late_dropped", 0), 1, f"late click after close must be dropped: {first}"
        )
        self.assertFalse(second.get("closed"), f"reopened session must stay open: {second}")
        self.assertGreater(
            second.get("generation", 0),
            first.get("generation", 0),
            f"reopened session generation must advance: {sessions}",
        )
        self.assertEqual(
            state_of(ev)["display"],
            "0",
            "reopened session must start clean without leaking pre-close '7'",
        )
        print(f"  [lifecycle] {elapsed:.3f}s")

    def test_negative_legacy_engine_refused_without_fallback(self):
        tool = require_tool()
        started = time.perf_counter()
        env = os.environ.copy()
        env["AUTO_UI_ENGINE"] = "vm"
        proc = subprocess.run(
            [str(tool), "--internal-vm-exec-ace", str(APP_ENTRY)],
            cwd=str(APP_ROOT),
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=10,
        )
        elapsed = time.perf_counter() - started
        self.assertNotEqual(proc.returncode, 0, "legacy engine name must be refused")
        combined = proc.stdout + proc.stderr
        self.assertIn("requires AUTO_UI_ENGINE=ace|a2r|ac", combined)
        print(f"  [neg_legacy] {elapsed:.3f}s")


if __name__ == "__main__":
    unittest.main()

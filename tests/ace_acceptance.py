#!/usr/bin/env python3
"""PLAN-064 B-A11: Permanent ACE acceptance suite for 011-calculator.

Covers tests/acceptance.atd (T1-T10), dual-instance isolation, close/late/reopen
lifecycle, and negative no-fallback control through the prepared ACE candidate
tool (`AUTO_UI_TOOL_BIN`, `AUTO_UI_ENGINE=ace`). Never compiles prerequisites.

Usage:
    AUTO_UI_TOOL_BIN=<path/to/auto-ui-tool.exe> python -m unittest tests/ace_acceptance.py -v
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

# Basic mode action target indices (verified against ace_node_desktop package frame).
B_BASIC = 0
B_SCI = 1
B_PROG = 2
B_CLEAR = 4
B_PERCENT = 6
B_DIV = 7
B_7, B_8, B_9, B_MUL = 8, 9, 10, 11
B_4, B_5, B_6, B_SUB = 12, 13, 14, 15
B_1, B_2, B_3, B_ADD = 16, 17, 18, 19
B_LPAREN, B_0, B_DOT, B_EQ, B_RPAREN = 20, 21, 22, 23, 24

# Scientific mode action target indices (6 SciFn/Op buttons shift Basic keypad by +6).
S_SQRT = 7
S_POW = 8
S_CLEAR = 10
S_7, S_8, S_9, S_MUL = 14, 15, 16, 17
S_4, S_5, S_6, S_SUB = 18, 19, 20, 21
S_1, S_2, S_3, S_ADD = 22, 23, 24, 25
S_LPAREN, S_0, S_DOT, S_EQ, S_RPAREN = 26, 27, 28, 29, 30

# Programmer mode action target indices.
P_HEX = 4
P_F = 25
P_1 = 37
P_ADD = 40
P_EQ = 42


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


def run_ace_window(script_parts, instances=1, hold_ms=9000, min_frames=1):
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
        for required in ("Basic", "Scientific", "Programmer", "0", "1", "9", "+", "-", "*", "/", "=", "C"):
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
        # 2 + 3 * 4 = 14 (precedence distinguishes * before + from left-to-right 20).
        ev, elapsed = run_ace_window(script_clicks([B_2, B_ADD, B_3, B_MUL, B_4, B_EQ]))
        self.assertEqual(ev["errors"], [])
        st = state_of(ev)
        self.assertEqual(st["display"], "14")
        self.assertEqual(st["expr_line"], "2+3*4 =")
        self.assertEqual(st["error"], "")
        print(f"  [t6a] {elapsed:.3f}s")

    def test_t6b_parens_override_precedence(self):
        # (2 + 3) / 100 = 0.05 (dropping parens would evaluate 2 + 3/100 = 2.03).
        ev, elapsed = run_ace_window(
            script_clicks([B_LPAREN, B_2, B_ADD, B_3, B_RPAREN, B_PERCENT, B_EQ])
        )
        self.assertEqual(ev["errors"], [])
        st = state_of(ev)
        self.assertEqual(st["display"], "0.05")
        self.assertEqual(st["expr_line"], "(2+3)/100 =")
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
        print(f"  [t8a] {elapsed:.3f}s")

    def test_t8b_scientific_sqrt_contract(self):
        ev, elapsed = run_ace_window(script_clicks([B_SCI, S_SQRT, S_9, S_RPAREN, S_EQ]))
        self.assertEqual(ev["errors"], [])
        st = state_of(ev)
        self.assertEqual(st["mode"], "scientific")
        self.assertEqual(st["display"], "9")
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
        # 2 / 0 = -> Clear directly (no trailing Digit that could mask a broken Clear).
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

    def test_dual_instance_isolation(self):
        # Instance 0 enters "2" while Instance 1 enters "7": zero state cross-talk.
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

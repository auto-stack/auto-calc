#!/usr/bin/env python3
"""v2.0 Ultimate Perfection verification suite:
- Unlimited-precision BigDecimal arithmetic (40+ digits, 100!, 2^100, 1e1000, 50-digit pi/sqrt)
- Exact rational S<=>D fraction toggle (1/3, 1/7, 11/4, -5/8)
- Combinatorics & number theory (nCr, nPr, gcd, lcm) & SI physics constants (c, g, h, kB, NA, phi)
- Mid-expression cursor editing (caret rendering, insert/backspace at cursor)
- History item notes & batch tape export
- Programmer IEEE-754 Float32 bit decoder/encoder & LE/BE endian byte array view
- Live ACE UI end-to-end tests (S<=>D, bilingual zh/en toggle, F32, endian, bitwise keyboard shortcuts)
"""

import json
import math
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


FACT_100 = str(math.factorial(100))
POW_2_100 = str(2 ** 100)
NCR_100_50 = str(math.comb(100, 50))


class TestV2Perfection(unittest.TestCase):
    def test_v2_bigdecimal_math_cursor_notes_ieee_endian_core(self):
        tool = resolve_tool()
        started = time.perf_counter()
        with tempfile.TemporaryDirectory(prefix="calc-v2-core-") as tmp:
            p = Path(tmp)
            (p / "pac.at").write_text('name: "v2_core_test"\nversion: "0.2.0"\nscene: "ui"\n')
            front = p / "src" / "front"
            front.mkdir(parents=True)
            for name in ("math_util.at", "dec_util.at", "format_util.at", "expr_util.at", "hist_util.at", "prog_util.at"):
                shutil.copy2(SRC_FRONT / name, front / name)

            suite_body = f'''
    // 1. Unlimited-precision BigDecimal arithmetic
    var r1 str = eval_expr_full("0.1+0.2", "DEG", "0", "NORM")
    if r1 != "OK:0.3" {{ fails = fails + "dec_01_02:" + r1 + "; " }}
    var r2 str = eval_expr_full("1234567890123456789012345678901234567890+1", "DEG", "0", "NORM")
    if r2 != "OK:1234567890123456789012345678901234567891" {{ fails = fails + "dec_40d:" + r2 + "; " }}
    var r3 str = eval_expr_full("99999999999999999999*99999999999999999999", "DEG", "0", "NORM")
    if r3 != "OK:9999999999999999999800000000000000000001" {{ fails = fails + "dec_mul20:" + r3 + "; " }}
    var r4 str = eval_expr_full("100!", "DEG", "0", "NORM")
    if r4 != "OK:{FACT_100}" {{ fails = fails + "fact100:" + r4 + "; " }}
    var r5 str = eval_expr_full("2^100", "DEG", "0", "NORM")
    if r5 != "OK:{POW_2_100}" {{ fails = fails + "pow2_100:" + r5 + "; " }}
    var r6 str = eval_expr_prec("1/3", "DEG", "0", "NORM", 34)
    if r6 != "OK:0.3333333333333333333333333333333333" {{ fails = fails + "div_34d:" + r6 + "; " }}
    var r7 str = eval_expr_prec("pi", "DEG", "0", "NORM", 50)
    if r7 != "OK:3.1415926535897932384626433832795028841971693993751" {{ fails = fails + "pi_50d:" + r7 + "; " }}
    var r8 str = eval_expr_full("1e1000+1e1000", "DEG", "0", "NORM")
    if r8 != "OK:2e+1000" {{ fails = fails + "e1000:" + r8 + "; " }}
    var r9 str = eval_expr_full("1.5e-50*2", "DEG", "0", "NORM")
    if r9 != "OK:3e-50" {{ fails = fails + "e_neg50:" + r9 + "; " }}
    var r10 str = eval_expr_prec("sqrt(2)", "DEG", "0", "NORM", 34)
    if r10 != "OK:1.414213562373095048801688724209698" {{ fails = fails + "sqrt2_34d:" + r10 + "; " }}

    // 2. S<=>D exact rational fractions
    var f1 str = dec_to_fraction("0.3333333333333333333333333333333333", 1000000)
    if f1 != "1/3" {{ fails = fails + "frac_1_3:" + f1 + "; " }}
    var f2 str = dec_to_fraction("0.1428571428571428571428571428571429", 1000000)
    if f2 != "1/7" {{ fails = fails + "frac_1_7:" + f2 + "; " }}
    var f3 str = dec_to_fraction("2.75", 1000000)
    if f3 != "11/4" {{ fails = fails + "frac_11_4:" + f3 + "; " }}
    var f4 str = dec_to_fraction("-0.625", 1000000)
    if f4 != "-5/8" {{ fails = fails + "frac_neg:" + f4 + "; " }}

    // 3. Combinatorics, number theory, and physics constants
    var c1 str = eval_expr_full("nCr(100, 50)", "DEG", "0", "NORM")
    if c1 != "OK:{NCR_100_50}" {{ fails = fails + "ncr100:" + c1 + "; " }}
    var c2 str = eval_expr_full("nPr(10, 3)", "DEG", "0", "NORM")
    if c2 != "OK:720" {{ fails = fails + "npr10:" + c2 + "; " }}
    var c3 str = eval_expr_full("gcd(48, 18)", "DEG", "0", "NORM")
    if c3 != "OK:6" {{ fails = fails + "gcd:" + c3 + "; " }}
    var c4 str = eval_expr_full("lcm(12, 18)", "DEG", "0", "NORM")
    if c4 != "OK:36" {{ fails = fails + "lcm:" + c4 + "; " }}
    var c5 str = eval_expr_full("phi^2-phi", "DEG", "0", "NORM")
    if c5 != "OK:1" {{ fails = fails + "phi:" + c5 + "; " }}
    var c6 str = eval_expr_full("c", "DEG", "0", "NORM")
    if c6 != "OK:299792458" {{ fails = fails + "const_c:" + c6 + "; " }}
    var c7 str = eval_expr_full("g", "DEG", "0", "NORM")
    if c7 != "OK:9.80665" {{ fails = fails + "const_g:" + c7 + "; " }}
    var sn_fn str = sanitize_expr_text("nCr(10, 3) + 1,200")
    if sn_fn != "nCr(10,3)+1200" {{ fails = fails + "san_fn:" + sn_fn + "; " }}

    // 4. Mid-expression cursor editing
    var cur1 int = cursor_move_left("12+34", -1)
    if cur1 != 4 {{ fails = fails + "curL1:" + cur1.to_string() + "; " }}
    var cur2 int = cursor_move_left("12+34", 2)
    if cur2 != 1 {{ fails = fails + "curL2:" + cur2.to_string() + "; " }}
    var caret str = expr_with_caret("12+34", 2, false)
    if caret != "12|+34" {{ fails = fails + "caret:" + caret + "; " }}
    var ins str = insert_at_cursor("12+34", 2, "9")
    if cursor_unpack_expr(ins) != "129+34" || cursor_unpack_pos(ins) != 3 {{ fails = fails + "ins:" + ins + "; " }}
    var bs str = backspace_at_cursor("129+34", 3)
    if cursor_unpack_expr(bs) != "12+34" || cursor_unpack_pos(bs) != 2 {{ fails = fails + "bs:" + bs + "; " }}

    // 5. History notes & batch export
    var hd str = hist_push("", "100+20%", "120")
    hd = hist_push(hd, "2+3", "5")
    hd = hist_set_note(hd, 0, "tax")
    if hist_get_note(hd, 0) != "tax" {{ fails = fails + "note_get:" + hist_get_note(hd, 0) + "; " }}
    if hist_row_label(hd, 0) != "[tax] 2+3 = 5" {{ fails = fails + "note_lbl:" + hist_row_label(hd, 0) + "; " }}
    var exp_all str = hist_export_all(hd)
    if exp_all != "2+3 = 5  # tax\\n100+20% = 120" {{ fails = fails + "exp_all:" + exp_all + "; " }}

    // 6. Programmer IEEE-754 Float32 inspector/encoder & Endian byte arrays
    var v1234 str = p64_eval_val(p64_eval_expr("0x12345678", "HEX", 32, false))
    var le_s str = p64_endian_bar(v1234, 32, false)
    if le_s != "LE: {{0x78, 0x56, 0x34, 0x12}}" {{ fails = fails + "le32:" + le_s + "; " }}
    var be_s str = p64_endian_bar(v1234, 32, true)
    if be_s != "BE: {{0x12, 0x34, 0x56, 0x78}}" {{ fails = fails + "be32:" + be_s + "; " }}
    var f_one str = p64_eval_val(p64_eval_expr("0x3F800000", "HEX", 32, false))
    var d_one str = p64_ieee_f32_decode(f_one)
    if d_one != "F32: s=0 e=127(+0) m=0x000000 => 1" {{ fails = fails + "f32_one:" + d_one + "; " }}
    var f_neg25 str = p64_ieee_f32_encode("-2.5")
    var h_neg25 str = p64_fmt(f_neg25, "HEX", 32, false, false)
    if h_neg25 != "C0200000" {{ fails = fails + "f32_enc:" + h_neg25 + "; " }}
    var d_neg25 str = p64_ieee_f32_decode(f_neg25)
    if d_neg25 != "F32: s=1 e=128(+1) m=0x200000 => -2.5" {{ fails = fails + "f32_dec25:" + d_neg25 + "; " }}
    var f_inf str = p64_eval_val(p64_eval_expr("0x7F800000", "HEX", 32, false))
    if p64_ieee_f32_decode(f_inf) != "F32: s=0 e=255 m=0x000000 => +Inf" {{ fails = fails + "f32_inf:" + p64_ieee_f32_decode(f_inf) + "; " }}

    // 7. v2.1: IEEE-754 Float64 (binary64) bidirectional encode/decode
    var d64_1 str = p64_ieee_f64_encode("1.0")
    if p64_fmt(d64_1, "HEX", 64, false, false) != "3FF0000000000000" {{ fails = fails + "f64_enc1:" + p64_fmt(d64_1, "HEX", 64, false, false) + "; " }}
    if p64_ieee_f64_decode(d64_1) != "F64: s=0 e=1023(+0) m=0x0000000000000 => 1" {{ fails = fails + "f64_dec1:" + p64_ieee_f64_decode(d64_1) + "; " }}
    var d64_n25 str = p64_ieee_f64_encode("-2.5")
    if p64_fmt(d64_n25, "HEX", 64, false, false) != "C004000000000000" {{ fails = fails + "f64_enc25:" + p64_fmt(d64_n25, "HEX", 64, false, false) + "; " }}
    if p64_ieee_f64_decode(d64_n25) != "F64: s=1 e=1024(+1) m=0x4000000000000 => -2.5" {{ fails = fails + "f64_dec25:" + p64_ieee_f64_decode(d64_n25) + "; " }}
    var d64_01 str = p64_ieee_f64_encode("0.1")
    if p64_fmt(d64_01, "HEX", 64, false, false) != "3FB999999999999A" {{ fails = fails + "f64_enc01:" + p64_fmt(d64_01, "HEX", 64, false, false) + "; " }}

    // 8. v2.1: Pretty typographic math display, full-precision wrapping, and History filter/delete
    if fmt_pretty_expr("2*3/4-1") != "2 × 3 ÷ 4 − 1" {{ fails = fails + "pretty1:" + fmt_pretty_expr("2*3/4-1") + "; " }}
    if fmt_pretty_expr("sqrt(pi)+phi") != "√(π) + φ" {{ fails = fails + "pretty2:" + fmt_pretty_expr("sqrt(pi)+phi") + "; " }}
    if fmt_pretty_expr("1/3") != "1/3" {{ fails = fails + "pretty_frac:" + fmt_pretty_expr("1/3") + "; " }}
    if fmt_pretty_expr("-5/8") != "−5/8" {{ fails = fails + "pretty_nfrac:" + fmt_pretty_expr("-5/8") + "; " }}
    if fmt_wrap_line("1234567890", 4, 1) != "5678" {{ fails = fails + "wrap:" + fmt_wrap_line("1234567890", 4, 1) + "; " }}
    var hf str = hist_filter(hd, "TAX")
    if hist_count(hf) != 1 || hist_get_note(hf, 0) != "tax" {{ fails = fails + "hfilt:" + hf + "; " }}
    var hdel str = hist_delete(hd, 0)
    if hist_count(hdel) != 1 || hist_get_expr(hdel, 0) != "100+20%" {{ fails = fails + "hdel:" + hdel + "; " }}
'''
            app_src = (
                "use dec_util: dec_to_fraction\n"
                "use expr_util: eval_expr_full, eval_expr_prec, expr_with_caret, cursor_move_left, insert_at_cursor, backspace_at_cursor, cursor_unpack_pos, cursor_unpack_expr\n"
                "use format_util: sanitize_expr_text, fmt_pretty_expr, fmt_wrap_line\n"
                "use hist_util: hist_push, hist_count, hist_get_expr, hist_set_note, hist_get_note, hist_row_label, hist_export_all, hist_filter, hist_delete\n"
                "use prog_util: p64_eval_expr, p64_eval_val, p64_fmt, p64_endian_bar, p64_ieee_f32_decode, p64_ieee_f32_encode, p64_ieee_f64_decode, p64_ieee_f64_encode\n\n"
                "fn run_suite() str {\n"
                '    var fails str = ""\n'
                + suite_body
                + '    if fails == "" { return "ALL_PASS" }\n'
                "    return fails\n"
                "}\n\n"
                "widget App {\n"
                "    msg { Run }\n"
                '    model { var out str = "" }\n'
                '    view { col { button "Run" { onclick: .Run } text .out } }\n'
                "    on {\n"
                "        .Run -> { .out = run_suite() }\n"
                "    }\n"
                "}\n"
            )
            (front / "app.at").write_text(app_src, encoding="utf-8")

            ev = p / "ev.json"
            env = os.environ.copy()
            env["AUTO_UI_ENGINE"] = "ace"
            env["AUTO_UI_HOLD_MS"] = "6000"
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
                timeout=30,
            )
            elapsed = time.perf_counter() - started
            if r.returncode != 0:
                self.fail(f"ACE compile/run failed (rc={r.returncode}, {elapsed:.3f}s):\n{r.stderr}\n{r.stdout}")
            data = json.loads(ev.read_text(encoding="utf-8"))
            self.assertEqual(data["errors"], [])
            st = dict(data["frames"][0]["states"])
            out = st.get("out", "")
            print(f"  [v2_core: 36 BigDecimal/S<=>D/combinatorics/cursor/notes/IEEE-F32/endian checks] {elapsed:.3f}s -> {out[:120]}")
            self.assertEqual(out, "ALL_PASS", f"v2 core failures: {out}")

    def test_v2_live_ui_sd_toggle_i18n_f32_and_endian(self):
        tool = resolve_tool()
        with tempfile.TemporaryDirectory(prefix="calc-v2-ui-") as tmp:
            ev = Path(tmp) / "ev.json"
            env = os.environ.copy()
            env["AUTO_UI_ENGINE"] = "ace"
            env["AUTO_UI_APP_STORAGE"] = "0"
            env["AUTO_UI_HOLD_MS"] = "4000"
            env["AUTO_UI_MIN_FRAMES"] = "1"
            env["AUTO_UI_TICK_INTERVAL_MS"] = "5"
            env["AUTO_UI_EVIDENCE_PATH"] = str(ev)
            # v2.1 UI flow:
            # 1 / 3 = -> S<=>D (4) -> Click-to-Copy Readout (10, since Full badge is 9!) -> Settings (7)
            # -> Lang zh (11, inside Settings!) -> Programmer (2) -> Float (6) -> F64 toggle (21)
            # -> Load "-2.5" (23) -> Settings (9) -> BE (23) -> Help '?' (8)
            env["AUTO_UI_SCRIPT"] = ",".join([
                "1:click:0:33",   # '1'
                "2:click:0:24",   # '÷'
                "3:click:0:35",   # '3'
                "4:click:0:40",   # '=' -> 0.333... (34 chars -> wrap_badge appears at idx 9, readout at idx 10)
                "5:click:0:4",    # S<=>D -> 1/3
                "6:click:0:10",   # Click-to-Copy main readout -> toast "✓ Copied"
                "7:click:0:7",    # Open Settings (idx 7) -> inside: 11=Lang, 12=Theme, 13=Prec, 14=Fmt
                "8:click:0:11",   # Toggle Lang -> zh
                "9:click:0:2",    # Switch to Programmer (Settings stays open; Programmer toolbar: 3..10, readout=11)
                "10:click:0:23",  # Endian LE->BE inside Programmer Settings (21=Lang, 22=Theme, 23=LE/BE, 24=0x)
                "11:click:0:6",   # Open Float inspector (closes Settings) -> 21=F32/F64, 22=Input, 23=Load
                "12:click:0:21",  # Toggle F32 -> F64 (also switches to QWORD)
                "13:await-type:0:PFloatChanged:-2.5",
                "14:click:0:23",  # Load -2.5 as F64 -> 0xC004000000000000
                "15:click:0:11",  # Click-to-Copy Programmer readout -> toast "✓ 已复制"
            ])
            r = subprocess.run(
                [str(tool), "--internal-vm-exec-ace", str(SRC_FRONT / "app.at")],
                cwd=str(APP_ROOT),
                env=env,
                capture_output=True,
                text=True,
                timeout=25,
            )
            self.assertEqual(r.returncode, 0, f"ACE UI run failed:\n{r.stderr}\n{r.stdout}")
            data = json.loads(ev.read_text(encoding="utf-8"))
            self.assertEqual(data["errors"], [])
            st = dict(data["frames"][-1]["states"])
            labels = data["frames"][-1]["labels"]
            self.assertEqual(st.get("display"), "0.3333333333333333333333333333333333")
            self.assertEqual(st.get("frac_mode"), "true")
            self.assertEqual(st.get("lang"), "zh")
            self.assertEqual(st.get("mode"), "programmer")
            self.assertEqual(st.get("pword"), "QWORD")
            self.assertEqual(st.get("pfloat_64"), "true")
            self.assertEqual(st.get("pbig_endian"), "true")
            self.assertEqual(st.get("toast"), "✓ 已复制")
            self.assertEqual(st.get("last_copied"), "13836183955189006336")
            self.assertIn("标准", labels)
            self.assertIn("HEX  C004 0000 0000 0000", labels)
            self.assertIn("BE: {0xC0, 0x04, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00}", labels)
            self.assertIn("F64: s=1 e=1024(+1) m=0x4000000000000 => -2.5", labels)
            print("  [v2.1_live_ui] 1/3(34D) + S<=>D + Settings + zh + F64(-2.5=0xC004000000000000) + BE + Toast PASS")

    def test_v21_live_ui_help_wrap_and_history_search_delete(self):
        tool = resolve_tool()
        # Pass 1: 1 ÷ 3 = (34D) -> expand Full-Wrap (9) -> open Help '?' (6)
        with tempfile.TemporaryDirectory(prefix="calc-v21-wrap-help-") as td:
            ev = Path(td) / "ev.json"
            env = os.environ.copy()
            env["AUTO_UI_ENGINE"] = "ace"
            env["AUTO_UI_APP_STORAGE"] = "0"
            env["AUTO_UI_HOLD_MS"] = "3000"
            env["AUTO_UI_MIN_FRAMES"] = "1"
            env["AUTO_UI_TICK_INTERVAL_MS"] = "5"
            env["AUTO_UI_EVIDENCE_PATH"] = str(ev)
            env["AUTO_UI_SCRIPT"] = ",".join([
                "1:click:0:33",   # '1'
                "2:click:0:24",   # '÷'
                "3:click:0:35",   # '3'
                "4:click:0:40",   # '=' -> 34-char decimal -> wrap_badge at 9
                "5:click:0:9",    # Expand Full-Wrap -> w0 & w1 visible
                "6:click:0:6",    # Open Help '?' cheat-sheet drawer
            ])
            r = subprocess.run(
                [str(tool), "--internal-vm-exec-ace", str(SRC_FRONT / "app.at")],
                cwd=str(APP_ROOT),
                env=env,
                capture_output=True,
                text=True,
                timeout=25,
            )
            self.assertEqual(r.returncode, 0, f"ACE UI run failed:\n{r.stderr}\n{r.stdout}")
            data = json.loads(ev.read_text(encoding="utf-8"))
            self.assertEqual(data["errors"], [])
            st = dict(data["frames"][-1]["states"])
            labels = data["frames"][-1]["labels"]
            self.assertEqual(st.get("full_wrap"), "true")
            self.assertEqual(st.get("show_help"), "true")
            self.assertIn("1 ÷ 3 =", labels)
            self.assertIn("Full (36 chars)", labels)
            self.assertIn("0.33333333333333333333333333333333", labels)
            self.assertIn("33", labels)
            self.assertIn("Enter / =  Eval", labels)
            self.assertIn("Ctrl+H/M   Hist/Mini", labels)

        # Pass 2: History Search Filter + Per-Item Delete + Export Toast
        with tempfile.TemporaryDirectory(prefix="calc-v21-hist-") as td:
            ev = Path(td) / "ev.json"
            env = os.environ.copy()
            env["AUTO_UI_ENGINE"] = "ace"
            env["AUTO_UI_APP_STORAGE"] = "0"
            env["AUTO_UI_HOLD_MS"] = "3500"
            env["AUTO_UI_MIN_FRAMES"] = "1"
            env["AUTO_UI_TICK_INTERVAL_MS"] = "5"
            env["AUTO_UI_EVIDENCE_PATH"] = str(ev)
            # Compute 2+3=5 and 7+8=15 -> Open History (3) -> Filter "2+3" -> Delete matched item (20) -> Clear filter -> Export (12)
            # With History open (no wrap_badge): 9=readout, 10=◀, 11=▶, 12=Export, 13=Clear,
            # 14=Search input, 15=Note input, 16=Tag, 17=Row0 Res, 18=Row0 Expr, 19=Row0 ✎, 20=Row0 ×
            env["AUTO_UI_SCRIPT"] = ",".join([
                "1:click:0:34",   # '2'
                "2:click:0:36",   # '+'
                "3:click:0:35",   # '3'
                "4:click:0:40",   # '=' -> 5
                "5:click:0:25",   # '7'
                "6:click:0:36",   # '+'
                "7:click:0:26",   # '8'
                "8:click:0:40",   # '=' -> 15
                "9:click:0:3",    # Open History (rows: [7+8=15, 2+3=5])
                "10:await-type:0:HistQueryChanged:2+3",
                "11:click:0:20",  # Delete filtered Row 0 ('2+3=5') via hist_orig_idx!
                "12:await-type:0:HistQueryChanged:",
                "13:click:0:12",  # Export remaining history ('7+8 = 15')
            ])
            r = subprocess.run(
                [str(tool), "--internal-vm-exec-ace", str(SRC_FRONT / "app.at")],
                cwd=str(APP_ROOT),
                env=env,
                capture_output=True,
                text=True,
                timeout=25,
            )
            self.assertEqual(r.returncode, 0, f"ACE UI run failed:\n{r.stderr}\n{r.stdout}")
            data = json.loads(ev.read_text(encoding="utf-8"))
            self.assertEqual(data["errors"], [])
            st = dict(data["frames"][-1]["states"])
            self.assertEqual(st.get("toast"), "✓ Exported")
            self.assertIn("7+8 = 15", st.get("last_copied", ""))
            self.assertNotIn("2+3", st.get("last_copied", ""))
            print("  [v2.1_ux_flow] Full-Wrap + Help '?' + History Search + Filtered Delete + Export PASS")


if __name__ == "__main__":
    unittest.main()

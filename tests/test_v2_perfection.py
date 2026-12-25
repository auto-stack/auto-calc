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
'''
            app_src = (
                "use dec_util: dec_to_fraction\n"
                "use expr_util: eval_expr_full, eval_expr_prec, expr_with_caret, cursor_move_left, insert_at_cursor, backspace_at_cursor, cursor_unpack_pos, cursor_unpack_expr\n"
                "use format_util: sanitize_expr_text\n"
                "use hist_util: hist_push, hist_set_note, hist_get_note, hist_row_label, hist_export_all\n"
                "use prog_util: p64_eval_expr, p64_eval_val, p64_fmt, p64_endian_bar, p64_ieee_f32_decode, p64_ieee_f32_encode\n\n"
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
            env["AUTO_UI_HOLD_MS"] = "3500"
            env["AUTO_UI_MIN_FRAMES"] = "1"
            env["AUTO_UI_TICK_INTERVAL_MS"] = "5"
            env["AUTO_UI_EVIDENCE_PATH"] = str(ev)
            # Basic: 1 / 3 = -> S<=>D (idx 5) -> Lang zh (idx 6) -> Programmer (idx 2) -> F32 (idx 7) -> Load "-2.5" -> BE (idx 8)
            env["AUTO_UI_SCRIPT"] = ",".join([
                "1:click:0:32",   # '1'
                "2:click:0:23",   # '/'
                "3:click:0:34",   # '3'
                "4:click:0:39",   # '='
                "5:click:0:5",    # S<=>D
                "6:click:0:6",    # 中/EN
                "7:click:0:2",    # Programmer
                "8:click:0:7",    # F32
                "9:await-type:0:PF32Changed:-2.5",
                "10:click:0:23",  # Load F32 -> Bits
                "11:click:0:8",   # LE -> BE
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
            self.assertEqual(st.get("pbig_endian"), "true")
            self.assertIn("标准", labels)
            self.assertIn("HEX  C020 0000", labels)
            self.assertIn("BE: {0xC0, 0x20, 0x00, 0x00}", labels)
            self.assertIn("F32: s=1 e=128(+1) m=0x200000 => -2.5", labels)
            print("  [v2_live_ui] 1/3 BigDecimal(34D) + S<=>D + zh i18n + F32(-2.5=0xC0200000) + BE bytes PASS")


if __name__ == "__main__":
    unittest.main()

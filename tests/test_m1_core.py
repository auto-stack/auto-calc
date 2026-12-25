#!/usr/bin/env python3
"""M1 core unit test suite for math_util.at, format_util.at, and expr_util.at.

Executes pure Auto test cases directly through the ACE package engine
(`AUTO_UI_TOOL_BIN`, `AUTO_UI_ENGINE=ace`) without mocking or Python re-evaluation.
"""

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


CASES = [
    # (name, expr, ang, ans, fmt, expected)
    # 1. Basic arithmetic, precedence, parentheses
    ("add", "2+3", "DEG", "0", "NORM", "OK:5"),
    ("chain", "1+2+3", "DEG", "0", "NORM", "OK:6"),
    ("decimal", "3.5+1", "DEG", "0", "NORM", "OK:4.5"),
    ("prec_mul", "2+3*4", "DEG", "0", "NORM", "OK:14"),
    ("parens", "2*(3+4)", "DEG", "0", "NORM", "OK:14"),
    ("auto_close_paren", "2*(3+4", "DEG", "0", "NORM", "OK:14"),
    ("float_denoise", "0.1+0.2", "DEG", "0", "NORM", "OK:0.3"),
    # 2. Unary minus, right-associative power, implicit multiplication
    ("unary_paren", "-(3+4)", "DEG", "0", "NORM", "OK:-7"),
    ("unary_pow_prec", "-2^2", "DEG", "0", "NORM", "OK:-4"),
    ("paren_neg_pow", "(-2)^2", "DEG", "0", "NORM", "OK:4"),
    ("neg_odd_pow", "(-2)^3", "DEG", "0", "NORM", "OK:-8"),
    ("pow_right_assoc", "2^3^2", "DEG", "0", "NORM", "OK:512"),
    ("pow_neg_exp", "2^-3", "DEG", "0", "NORM", "OK:0.125"),
    ("pow_10", "2^10", "DEG", "0", "NORM", "OK:1024"),
    ("imp_mul_paren", "2(3+4)", "DEG", "0", "NORM", "OK:14"),
    ("imp_mul_two_parens", "(1+2)(3+4)", "DEG", "0", "NORM", "OK:21"),
    ("imp_mul_fn", "2sqrt(9)", "DEG", "0", "NORM", "OK:6"),
    ("sci_lit_neg", "1.5e-2*100", "DEG", "0", "NORM", "OK:1.5"),
    ("imp_mul_e", "2e/e", "DEG", "0", "NORM", "OK:2"),
    # 3. Intuitive percentage semantics
    ("pct_single", "50%", "DEG", "0", "NORM", "OK:0.5"),
    ("pct_parens", "(2+3)%", "DEG", "0", "NORM", "OK:0.05"),
    ("pct_add", "100+10%", "DEG", "0", "NORM", "OK:110"),
    ("pct_sub", "200-15%", "DEG", "0", "NORM", "OK:170"),
    ("pct_mul", "100*10%", "DEG", "0", "NORM", "OK:10"),
    ("pct_div", "50/25%", "DEG", "0", "NORM", "OK:200"),
    ("pct_compound", "100+2*10%", "DEG", "0", "NORM", "OK:100.2"),
    # 4. Scientific functions (DEG / RAD / GRAD)
    ("sqrt_9", "sqrt(9)", "DEG", "0", "NORM", "OK:3"),
    ("sqrt_2", "sqrt(2)^2", "DEG", "0", "NORM", "OK:2"),
    ("cbrt_neg", "cbrt(-27)", "DEG", "0", "NORM", "OK:-3"),
    ("cbrt_pos", "cbrt(64)", "DEG", "0", "NORM", "OK:4"),
    ("sin_30_deg", "sin(30)", "DEG", "0", "NORM", "OK:0.5"),
    ("sin_90_deg", "sin(90)", "DEG", "0", "NORM", "OK:1"),
    ("sin_180_deg", "sin(180)", "DEG", "0", "NORM", "OK:0"),
    ("cos_60_deg", "cos(60)", "DEG", "0", "NORM", "OK:0.5"),
    ("cos_90_deg", "cos(90)", "DEG", "0", "NORM", "OK:0"),
    ("tan_45_deg", "tan(45)", "DEG", "0", "NORM", "OK:1"),
    ("sin_pi2_rad", "sin(pi/2)", "RAD", "0", "NORM", "OK:1"),
    ("cos_pi_rad", "cos(pi)", "RAD", "0", "NORM", "OK:-1"),
    ("sin_100_grad", "sin(100)", "GRAD", "0", "NORM", "OK:1"),
    ("asin_half_deg", "asin(0.5)", "DEG", "0", "NORM", "OK:30"),
    ("acos_half_deg", "acos(0.5)", "DEG", "0", "NORM", "OK:60"),
    ("atan_1_deg", "atan(1)", "DEG", "0", "NORM", "OK:45"),
    ("sinh_0", "sinh(0)", "DEG", "0", "NORM", "OK:0"),
    ("cosh_0", "cosh(0)", "DEG", "0", "NORM", "OK:1"),
    ("tanh_0", "tanh(0)", "DEG", "0", "NORM", "OK:0"),
    ("asinh_0", "asinh(0)", "DEG", "0", "NORM", "OK:0"),
    ("acosh_1", "acosh(1)", "DEG", "0", "NORM", "OK:0"),
    ("atanh_0", "atanh(0)", "DEG", "0", "NORM", "OK:0"),
    # 5. Logs, exp, factorial, abs, floor, ceil, mod, ans
    ("ln_e", "ln(e)", "DEG", "0", "NORM", "OK:1"),
    ("log10_1000", "log(1000)", "DEG", "0", "NORM", "OK:3"),
    ("log2_8", "log2(8)", "DEG", "0", "NORM", "OK:3"),
    ("exp_0", "exp(0)", "DEG", "0", "NORM", "OK:1"),
    ("fact_0", "0!", "DEG", "0", "NORM", "OK:1"),
    ("fact_5", "5!", "DEG", "0", "NORM", "OK:120"),
    ("fact_expr", "(2+3)!", "DEG", "0", "NORM", "OK:120"),
    ("abs_neg", "abs(-7.5)", "DEG", "0", "NORM", "OK:7.5"),
    ("floor_pos", "floor(3.9)", "DEG", "0", "NORM", "OK:3"),
    ("ceil_pos", "ceil(3.1)", "DEG", "0", "NORM", "OK:4"),
    ("mod_op", "10 mod 3", "DEG", "0", "NORM", "OK:1"),
    ("ans_ref", "ans*2+1", "DEG", "21", "NORM", "OK:43"),
    # 6. Number formats: FIX / SCI / ENG
    ("fmt_fix", "1/4", "DEG", "0", "FIX", "OK:0.2500"),
    ("fmt_sci", "1234", "DEG", "0", "SCI", "OK:1.234e+3"),
    ("fmt_eng", "12345", "DEG", "0", "ENG", "OK:12.345e+3"),
    ("fmt_eng_small", "0.0045", "DEG", "0", "ENG", "OK:4.5e-3"),
    # 7. Error classification (negative controls)
    ("err_div0", "2/0", "DEG", "0", "NORM", "ERR:DIV0"),
    ("err_mod0", "5 mod 0", "DEG", "0", "NORM", "ERR:DIV0"),
    ("err_0_negpow", "0^-1", "DEG", "0", "NORM", "ERR:DIV0"),
    ("err_sqrt_neg", "sqrt(-4)", "DEG", "0", "NORM", "ERR:DOMAIN"),
    ("err_ln_zero", "ln(0)", "DEG", "0", "NORM", "ERR:DOMAIN"),
    ("err_ln_neg", "ln(-2)", "DEG", "0", "NORM", "ERR:DOMAIN"),
    ("err_tan_90", "tan(90)", "DEG", "0", "NORM", "ERR:DOMAIN"),
    ("err_asin_2", "asin(2)", "DEG", "0", "NORM", "ERR:DOMAIN"),
    ("err_fact_neg", "(-1)!", "DEG", "0", "NORM", "ERR:DOMAIN"),
    ("err_fact_frac", "2.5!", "DEG", "0", "NORM", "ERR:DOMAIN"),
    ("err_fact_ovf", "201!", "DEG", "0", "NORM", "ERR:OVERFLOW"),
    ("err_neg_frac_pow", "(-2)^0.5", "DEG", "0", "NORM", "ERR:DOMAIN"),
    ("err_syntax_op", "2+*3", "DEG", "0", "NORM", "ERR:SYNTAX"),
    ("err_syntax_empty_paren", "()", "DEG", "0", "NORM", "ERR:SYNTAX"),
]


class TestM1CoreEngine(unittest.TestCase):
    def test_all_core_eval_and_editing_cases(self):
        tool = resolve_tool()
        started = time.perf_counter()
        with tempfile.TemporaryDirectory(prefix="calc-m1-core-") as tmp:
            p = Path(tmp)
            (p / "pac.at").write_text('name: "m1_core_test"\nversion: "0.1.0"\nscene: "ui"\n')
            front = p / "src" / "front"
            front.mkdir(parents=True)
            for name in ("math_util.at", "dec_util.at", "format_util.at", "expr_util.at"):
                shutil.copy2(SRC_FRONT / name, front / name)

            mid = len(CASES) // 2
            checks1 = []
            checks2 = []
            for idx, (cname, expr, ang, ans, fmt, exp) in enumerate(CASES):
                esc_expr = expr.replace("\\", "\\\\").replace('"', '\\"')
                line = (
                    f'    var r{idx} str = eval_expr_full("{esc_expr}", "{ang}", "{ans}", "{fmt}")\n'
                    f'    if r{idx} != "{exp}" {{ fails = fails + "{cname}:got=" + r{idx} + ",exp={exp}; " }}'
                )
                if idx < mid:
                    checks1.append(line)
                else:
                    checks2.append(line)

            # Also verify grouping, editing helpers, live preview, repeat-op extraction
            extra = '''
    var g1 str = fmt_grouped("1234567.5")
    if g1 != "1,234,567.5" { fails = fails + "grp1:" + g1 + "; " }
    var g2 str = fmt_grouped("-987654")
    if g2 != "-987,654" { fails = fails + "grp2:" + g2 + "; " }
    var g3 str = fmt_grouped("12+34")
    if g3 != "12+34" { fails = fails + "grp3:" + g3 + "; " }
    var d1 str = append_digit("5", "7", true)
    if d1 != "7" { fails = fails + "dig_eval:" + d1 + "; " }
    var d2 str = append_dot("3.5", false)
    if d2 != "3.5" { fails = fails + "dot_dup:" + d2 + "; " }
    var d3 str = append_dot("2+", false)
    if d3 != "2+0." { fails = fails + "dot_lead:" + d3 + "; " }
    var o1 str = append_op("2+", "*", false, "0")
    if o1 != "2*" { fails = fails + "op_rep:" + o1 + "; " }
    var o2 str = append_op("5", "+", true, "5")
    if o2 != "5+" { fails = fails + "op_cont:" + o2 + "; " }
    var n1 str = apply_negate("12+5", false, "0")
    if n1 != "12+-5" { fails = fails + "neg1:" + n1 + "; " }
    var n2 str = apply_negate("12+-5", false, "0")
    if n2 != "12+5" { fails = fails + "neg2:" + n2 + "; " }
    var n3 str = apply_negate("5", true, "5")
    if n3 != "-5" { fails = fails + "neg3:" + n3 + "; " }
    var b1 str = apply_backspace("2+sin(")
    if b1 != "2+" { fails = fails + "bs_fn:" + b1 + "; " }
    var ce1 str = apply_clear_entry("12+345")
    if ce1 != "12+" { fails = fails + "ce1:" + ce1 + "; " }
    var pv1 str = preview_expr("2+3*4", "DEG", "0", "NORM", false)
    if pv1 != "= 14" { fails = fails + "pv1:" + pv1 + "; " }
    var pv2 str = preview_expr("42", "DEG", "0", "NORM", false)
    if pv2 != "" { fails = fails + "pv2:" + pv2 + "; " }
    var rp1 str = extract_repeat_op("100*1.05")
    if rp1 != "*1.05" { fails = fails + "rp1:" + rp1 + "; " }
    var sn1 str = sanitize_expr_text("1,200 × 3 ÷ 2 − 1")
    if sn1 != "1200*3/2-1" { fails = fails + "san1:" + sn1 + "; " }
'''
            app_src = (
                "use expr_util: eval_expr_full, preview_expr, append_digit, append_dot, append_op, apply_negate, apply_backspace, apply_clear_entry, extract_repeat_op\n"
                "use format_util: fmt_grouped, sanitize_expr_text\n\n"
                "fn run_part1() str {\n"
                '    var fails str = ""\n'
                + "\n".join(checks1)
                + "\n    return fails\n}\n\n"
                "fn run_part2() str {\n"
                '    var fails str = ""\n'
                + "\n".join(checks2)
                + "\n"
                + extra
                + "    return fails\n}\n\n"
                "widget App {\n"
                "    msg { Run1, Run2 }\n"
                '    model { var out str = "" }\n'
                '    view { col { button "Run1" { onclick: .Run1 } button "Run2" { onclick: .Run2 } text .out } }\n'
                "    on {\n"
                "        .Run1 -> {\n"
                "            .out = run_part1()\n"
                "        }\n"
                "        .Run2 -> {\n"
                "            var f2 str = run_part2()\n"
                '            if .out == "" && f2 == "" { .out = "ALL_PASS" } else { .out = .out + f2 }\n'
                "        }\n"
                "    }\n"
                "}\n"
            )
            (front / "app.at").write_text(app_src, encoding="utf-8")

            ev = p / "ev.json"
            env = os.environ.copy()
            env["AUTO_UI_ENGINE"] = "ace"
            env["AUTO_UI_HOLD_MS"] = "5000"
            env["AUTO_UI_MIN_FRAMES"] = "1"
            env["AUTO_UI_TICK_INTERVAL_MS"] = "5"
            env["AUTO_UI_EVIDENCE_PATH"] = str(ev)
            env["AUTO_UI_SCRIPT"] = "1:click:0:0,2:click:0:1"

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
                self.fail(f"ACE compile/run failed (rc={r.returncode}, {elapsed:.3f}s):\n{r.stderr}\n{r.stdout}")
            data = json.loads(ev.read_text(encoding="utf-8"))
            self.assertEqual(data["errors"], [])
            st = dict(data["frames"][0]["states"])
            out = st.get("out", "")
            print(f"  [m1_core: {len(CASES)} eval + 17 editing/format cases] {elapsed:.3f}s -> {out[:120]}")
            self.assertEqual(out, "ALL_PASS", f"M1 core failures: {out}")


if __name__ == "__main__":
    unittest.main()

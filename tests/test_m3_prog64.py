#!/usr/bin/env python3
"""M3 core unit test suite for 64-bit 4-limb prog_util.at."""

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


class TestM3Prog64Core(unittest.TestCase):
    def test_64bit_limbs_widths_signed_ops_decoders_and_exprs(self):
        tool = resolve_tool()
        started = time.perf_counter()
        with tempfile.TemporaryDirectory(prefix="calc-m3-prog64-") as tmp:
            p = Path(tmp)
            (p / "pac.at").write_text('name: "m3_prog64_test"\nversion: "0.1.0"\nscene: "ui"\n')
            front = p / "src" / "front"
            front.mkdir(parents=True)
            for name in ("math_util.at", "dec_util.at", "format_util.at", "prog_util.at"):
                shutil.copy2(SRC_FRONT / name, front / name)

            app_src = '''use prog_util: p64_pack, p64_zero, p64_w, p64_mask, p64_push_digit, p64_not, p64_neg, p64_bswap, p64_popcnt, p64_toggle_bit, p64_binop, p64_fmt, p64_copy_str, p64_ascii, p64_ipv4, p64_size_hint, p64_eval_expr, p64_eval_is_ok, p64_eval_val

fn run_m3_suite() str {
    var fails str = ""
    // 1. 64-bit max & wrap: 0xFFFFFFFFFFFFFFFF + 1 = 0
    var max64 str = p64_pack(65535, 65535, 65535, 65535)
    if p64_fmt(max64, "HEX", 64, false, true) != "FFFF FFFF FFFF FFFF" { fails = fails + "max64_hex; " }
    if p64_fmt(max64, "DEC", 64, true, false) != "-1" { fails = fails + "max64_sdec:" + p64_fmt(max64, "DEC", 64, true, false) + "; " }
    var wrap str = p64_binop("+", max64, p64_pack(0, 0, 0, 1), 64, false)
    if wrap != "0:0:0:0" { fails = fails + "wrap64:" + wrap + "; " }
    if p64_popcnt(max64, 64) != 64 { fails = fails + "pop64; " }

    // 2. Word-width masking & signed 8-bit (-1 = 0xFF = 255 unsigned)
    var b_ff str = p64_mask(max64, 8)
    if p64_fmt(b_ff, "HEX", 8, false, false) != "FF" { fails = fails + "b_ff; " }
    if p64_fmt(b_ff, "DEC", 8, true, false) != "-1" { fails = fails + "b_sdec; " }
    if p64_fmt(b_ff, "DEC", 8, false, false) != "255" { fails = fails + "b_udec; " }

    // 3. 64-bit multiply & divide: 0x100000000 * 5 = 0x500000000; / 2 = 0x280000000
    var g4 str = p64_pack(0, 1, 0, 0)
    var prod str = p64_binop("*", g4, p64_pack(0, 0, 0, 5), 64, false)
    if p64_fmt(prod, "HEX", 64, false, false) != "500000000" { fails = fails + "mul64:" + p64_fmt(prod, "HEX", 64, false, false) + "; " }
    var half str = p64_binop("/", prod, p64_pack(0, 0, 0, 2), 64, false)
    if p64_fmt(half, "HEX", 64, false, false) != "280000000" { fails = fails + "div64:" + p64_fmt(half, "HEX", 64, false, false) + "; " }

    // 4. Signed division & modulo: -10 / 3 = -3, -10 MOD 3 = -1 (in 32-bit signed)
    var neg10 str = p64_neg(p64_pack(0, 0, 0, 10), 32)
    var sq str = p64_binop("/", neg10, p64_pack(0, 0, 0, 3), 32, true)
    var sr str = p64_binop("MOD", neg10, p64_pack(0, 0, 0, 3), 32, true)
    if p64_fmt(sq, "DEC", 32, true, false) != "-3" { fails = fails + "sdiv:" + p64_fmt(sq, "DEC", 32, true, false) + "; " }
    if p64_fmt(sr, "DEC", 32, true, false) != "-1" { fails = fails + "smod:" + p64_fmt(sr, "DEC", 32, true, false) + "; " }

    // 5. Shifts & Rotates: ASR preserves sign bit; ROL/ROR wrap at word width
    var b_80 str = p64_pack(0, 0, 0, 128)
    var asr2 str = p64_binop("ASR", b_80, p64_pack(0, 0, 0, 2), 8, true)
    if p64_fmt(asr2, "HEX", 8, false, false) != "E0" { fails = fails + "asr8:" + p64_fmt(asr2, "HEX", 8, false, false) + "; " }
    var rol1 str = p64_binop("ROL", b_80, p64_pack(0, 0, 0, 1), 8, false)
    if p64_fmt(rol1, "HEX", 8, false, false) != "1" { fails = fails + "rol8:" + p64_fmt(rol1, "HEX", 8, false, false) + "; " }
    var ror1 str = p64_binop("ROR", p64_pack(0, 0, 0, 1), p64_pack(0, 0, 0, 1), 8, false)
    if p64_fmt(ror1, "HEX", 8, false, false) != "80" { fails = fails + "ror8:" + p64_fmt(ror1, "HEX", 8, false, false) + "; " }

    // 6. NAND / NOR / BSWAP / Bit Toggle
    var nand_r str = p64_binop("NAND", p64_pack(0, 0, 0, 240), p64_pack(0, 0, 0, 255), 8, false)
    if p64_fmt(nand_r, "HEX", 8, false, false) != "F" { fails = fails + "nand8; " }
    var nor_r str = p64_binop("NOR", p64_pack(0, 0, 0, 240), p64_pack(0, 0, 0, 0), 8, false)
    if p64_fmt(nor_r, "HEX", 8, false, false) != "F" { fails = fails + "nor8; " }
    // BSWAP 32-bit: 0x12345678 -> 0x78563412
    var v32 str = p64_pack(0, 0, 4660, 22136)
    var sw32 str = p64_bswap(v32, 32)
    if p64_fmt(sw32, "HEX", 32, false, false) != "78563412" { fails = fails + "bswap32:" + p64_fmt(sw32, "HEX", 32, false, false) + "; " }
    // Toggle bit 0 and bit 8 -> 0x101 = 257
    var tb str = p64_toggle_bit(p64_toggle_bit(p64_zero(), 0, 32), 8, 32)
    if p64_fmt(tb, "HEX", 32, false, false) != "101" { fails = fails + "bit_tog:" + p64_fmt(tb, "HEX", 32, false, false) + "; " }

    // 7. Decoders: ASCII ('AB' = 0x4142), IPv4 (0xC0A80101 = 192.168.1.1), Size (1 MiB), Copy prefix
    var ab str = p64_pack(0, 0, 0, 16706)
    if p64_ascii(ab, 32) != "'AB'" { fails = fails + "ascii:" + p64_ascii(ab, 32) + "; " }
    var ip str = p64_pack(0, 0, 49320, 257)
    if p64_ipv4(ip) != "192.168.1.1" { fails = fails + "ipv4:" + p64_ipv4(ip) + "; " }
    if p64_size_hint(p64_pack(0, 0, 16, 0), 32) != "1 MiB" { fails = fails + "sz1m; " }
    if p64_copy_str(p64_pack(0, 0, 0, 255), "HEX", 32, false, true) != "0xFF" { fails = fails + "pfx_hex; " }

    // 8. Mixed-radix 64-bit bitwise expression evaluator
    var e1 str = p64_eval_expr("(1 << 16) - 1", "DEC", 32, false)
    if !p64_eval_is_ok(e1) || p64_fmt(p64_eval_val(e1), "HEX", 32, false, false) != "FFFF" { fails = fails + "pe1:" + e1 + "; " }
    var e2 str = p64_eval_expr("0xFF + 0b1010 + 0o10", "DEC", 32, false)
    if !p64_eval_is_ok(e2) || p64_fmt(p64_eval_val(e2), "DEC", 32, false, false) != "273" { fails = fails + "pe2:" + e2 + "; " }
    var e3 str = p64_eval_expr("~0x0F & 0xFF", "HEX", 8, false)
    if !p64_eval_is_ok(e3) || p64_fmt(p64_eval_val(e3), "HEX", 8, false, false) != "F0" { fails = fails + "pe3:" + e3 + "; " }
    var e4 str = p64_eval_expr("10 / 0", "DEC", 32, false)
    if e4 != "ERR:DIV0" { fails = fails + "pe4:" + e4 + "; " }

    if fails == "" { return "ALL_PASS" }
    return fails
}

widget App {
    msg { Run }
    model { var out str = "" }
    view { col { button "Run" { onclick: .Run } text .out } }
    on { .Run -> { .out = run_m3_suite() } }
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
            print(f"  [m3_prog64: 64-bit limbs/signed/shifts/bswap/decoders/exprs] {elapsed:.3f}s -> {out}")
            self.assertEqual(out, "ALL_PASS", f"M3 prog64 failures: {out}")


if __name__ == "__main__":
    unittest.main()

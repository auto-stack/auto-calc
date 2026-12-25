# PLAN-005: AutoCalc v2.0 — Arbitrary-Precision BigDecimal Engine & Ultimate Polish

- **Status**: `archived` (delivered & verified 2026-12-25)
- **Prerequisite**: `auto-lang` Design 84 / PLAN-1466 (language-level arbitrary-precision `Decimal` / `BigDecimal`, landed @ `20cc15202b`)

## Scope Delivered
1. **Unlimited-Precision `BigDecimal` Engine (`src/front/dec_util.at`)**:
   - Arbitrary-length base-$10^4$ chunked decimal arithmetic (`+ - * / mod`), signed decimal scale (`1e1000`, `1.5e-50`), sticky-bit `HALF_EVEN` rounding, exact `0.1 + 0.2 = 0.3`, exact `100!` (158 digits), exact `2^100`, configurable `16D / 34D / 50D` precision (persisted).
   - High-precision transcendentals (`sqrt`, `cbrt`, `pow`, `exp`, `ln`, `log10`, `log2`, `sin/cos/tan`, `asin/acos/atan`, `sinh/cosh/tanh`, `asinh/acosh/atanh`) with precision-doubling Newton-Raphson & 4-digit chunked division.
2. **Scientific & Daily UX Perfection**:
   - `S⇔D` exact continued-fraction rational toggle (`0.3333... ⇔ 1/3`, `2.75 ⇔ 11/4`, `-0.625 ⇔ -5/8`).
   - Two-argument functions (`nCr`, `nPr`, `gcd`, `lcm`, `pow`) & SI 2019 physics constants drawer (`phi`, `c`, `g`, `h`, `kB`, `NA`).
   - Mid-expression cursor editing (`←` / `→` arrows, visual `|` caret, insert/delete at cursor).
   - History item notes/tags (`[note] expr = res`) & one-click batch tape `Export` copy.
   - Bilingual UI toggle (`中` / `EN`, persisted via `storage.set("calc_lang", ...)`).
   - 4-tier adaptive readout scaling (`lg` / `md` / `sm` / `xs`).
3. **Programmer Mode Ultimate Polish**:
   - IEEE-754 Float32 (`binary32`) bidirectional bit inspector (`0x3F800000 ⇔ 1`, `0xC0200000 ⇔ -2.5`, `±Inf`, `NaN`).
   - Little-Endian / Big-Endian byte-array view (`LE: {0x78, 0x56, 0x34, 0x12}` / `BE: {0x12, 0x34, 0x56, 0x78}`) + one-click `⧉ {}` copy.
   - Direct keyboard bitwise shortcuts (`& | ^ ~ < >`).

## Verification
All 6 test suites (36/36 tests) passed against `auto-ui-tool` ACE + Vue 3 codegen + `audit_autoui.py` (`zombie=0 / dead=0 / repeated_inline=0 / themes=1/1`, 7 `.at` modules, 223.2 KiB, zero daemon/network).

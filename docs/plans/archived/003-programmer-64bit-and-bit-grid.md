---
plan_id: 003
title: "M3: 一流程序员模式 — 64-bit 肢内核、字宽/补码、Bit Grid 位翻转与数据速览"
status: archived
plan_revision: 1
current_step: 4
total_steps: 4
supersedes_spec_components: []
new_spec_components: []
touched_goals: []
---

# PLAN-003 — M3: 一流程序员模式（64-bit + Bit Grid + 速览解码 + 位表达式）

## 0. 变更摘要

按 [Design 12 §5.4 / §6.3](../../../auto-os/docs/design/12-auto-calc-product-design.md) 与 [AutoCalc 路线图](../../../auto-os/docs/roadmaps/auto-calc.md) M3 切片，将 `auto-calc` 的程序员模式从 32 位无符号原型升格为专业级 64 位程序员计算器：
- 将 `src/front/prog_util.at` 升级为 **4-limb 16-bit 64 位纯整数运算库**（`w3:w2:w1:w0`，AV / A2R / Vue 三端 64 位逐位精确一致，并保留 `pacc_lo`/`pacc_hi` 低 32 位状态向后兼容 T9）。
- 支持 **`QWORD (64)` / `DWORD (32)` / `WORD (16)` / `BYTE (8)`** 字宽切换与 **`Unsigned` / `Signed`（二补码）** 切换（持久化至 `storage`）。
- 新增完整位运算与字节操作：`AND / OR / XOR / NOT / NAND / NOR`、`SHL`、`SHR`（逻辑右移）、`ASR`（算术右移）、`ROL / ROR`（按字宽循环移位）、`BSWAP`（大小端字节交换）、`NEG`（二补码取反）、`POPCNT`。
- 新增 **交互式 Bit Grid 位翻转点阵**（按字宽显示 64 / 32 / 16 / 8 个可点击位，8-bit 分组 + 位索引标尺，点击即时翻转 `0 ↔ 1`）。
- 新增 **四进制分组可读显示**（`DEAD BEEF` / `1111 0000` / 千分位 DEC）、可选 `0x`/`0b`/`0o` 复制前缀、以及 **ASCII / IPv4 / 容量（KiB/MiB/GiB）/ POPCNT 速览条**。
- 新增 **64 位混合进制位表达式求值器**（`0xFF & 0x0F`, `(1 << 16) - 1`, `0b1010 + 0o77`），接入程序员模式快速表达式输入条；修复原键盘区重复 `÷` 键问题。

## 1. 验收标准

- **AC-01**：`tests/test_m3_prog64.py` 覆盖 64 位边界（`0xFFFFFFFFFFFFFFFF`、`-1`、`INT64_MIN`）、8/16/32/64 字宽截断、有符号/无符号除法与 `ASR`、`ROL`/`ROR`/`BSWAP`/`POPCNT`/`NAND`/`NOR`、ASCII/IPv4/容量速览与混合进制表达式求值全绿。
- **AC-02**：ACE 真窗测试验证：字宽与补码切换、Bit Grid 点击翻转同步更新四基/ASCII/IPv4、`BSWAP`/`ROL`/`ROR` 运算、混合进制表达式求值；既有 T1–T18（含 T9 `HEX FF+1=100`）100% 绿色。
- **AC-03**：`auto-ui-tool gen-vue` 成功生成、`audit_autoui.py` `zombie_dark_ifs=0` 且 `dead_recipes=0`。

## 2. 执行步骤

- [x] T-01 升级 `src/front/prog_util.at` 为 4-limb 64 位整数核 + 分组格式化 + ASCII/IPv4/容量解码 + 混合进制位表达式求值器。
- [x] T-02 在 `src/front/app.at` 集成字宽/补码切换、Bit Grid 交互点阵、新位运算键盘（修复重复 `÷`）、速览解码条与程序员表达式条。
- [x] T-03 编写并运行 `tests/test_m3_prog64.py` + 扩充 `tests/ace_acceptance.py`（T19–T21）+ `tests/acceptance.atd` + `gen-vue` + `audit_autoui.py`。
- [x] T-04 归档 Plan 003 并提交 M3 到 `main`。

## 3. 复审记录

- `stage: new` | `plan_id: 003` | `rev: 1` | `outcome: pass` | `next: work`。
- `stage: work+review` | `plan_id: 003` | `rev: 1` | `outcome: pass` | `tests`: `tests/test_m1_core.py` + `tests/test_m2_core.py` + `tests/test_m3_prog64.py` + `tests/ace_acceptance.py`（29/29 PASS，71.8s，含 T19 字宽补码、T20 Bit Grid 翻转与 BSWAP、T21 混合进制表达式与 ASCII 解码）+ `gen-vue`（exit 0）+ `audit_autoui.py`（`zombie_dark_ifs=0`, `dead_recipes=0`）。

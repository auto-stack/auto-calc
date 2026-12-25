---
plan_id: 001
title: "M1: 核心数值引擎重造与 Standard / Scientific 日常闭环"
status: archived
plan_revision: 1
current_step: 5
total_steps: 5
supersedes_spec_components: []
new_spec_components: []
touched_goals: []
---

# PLAN-001 — M1: 核心数值引擎重造与 Standard / Scientific 日常闭环

## 0. 变更摘要

按 [Design 12](../../../auto-os/docs/design/12-auto-calc-product-design.md) 与 [AutoCalc 路线图](../../../auto-os/docs/roadmaps/auto-calc.md) M1 切片，重构 `auto-calc` 的表达式求值引擎、科学数学库、格式化引擎与 Standard/Scientific UI 壳：
- 将单文件 `src/front/app.at` 拆分为纯逻辑兄弟模块 `math_util.at`、`format_util.at`、`expr_util.at` 与薄 UI `app.at`（保留 `prog_util.at`）。
- 以纯 Auto 递归下降求值器替代旧 Shunting-yard，彻底修复 T8 科学函数空壳（`sqrt(9) = 3`）、`%` 语义、`+/-` 取反、`^` 右结合、隐式乘法、括号自动补齐与 `just_evaluated` 续算状态机。
- 落地 Standard/Scientific 日常体验：灰色实时结果预览、千分位分组、自适应字号、`DEG/RAD/GRAD`、`NORM/FIX/SCI/ENG`、`2nd/HYP`、完整初等/超越函数、`CE` 与智能退格、连按 `=` 重复运算、分域错误非破坏恢复。
- 按 `autoui-style` 清理僵尸 `dark_mode` 分支与重复样式，并保持 ACE Iced/AV 与 `gen-vue` 双轨可编译通过。

## 1. 目标

交付真正可用于日常算术与科学计算的 `auto-calc` M1 里程碑，确保纯核心数学/边界/错误 Oracle 全绿、ACE 真窗回归全绿（含 T8 显式升级）与 `gen-vue` 代码生成零错误。

## 2. 架构方案

- `src/front/math_util.at`：纯 Auto 数值解析与初等/超越函数库（`m_parse_num`、`m_sin/cos/tan`、`m_asin/acos/atan`、`m_sinh/cosh/tanh`、`m_asinh/acosh/atanh`、`m_sqrt/cbrt`、`m_exp/ln/log10/log2`、`m_pow`、`m_fact`、`m_abs/floor/ceil/mod`），AV / A2R / Vue 三端同算法零外部库依赖。
- `src/front/format_util.at`：有效数字去噪、`NORM/FIX/SCI/ENG` 格式化、千分位分组显示、复制去分隔符净值、字号自适应层级。
- `src/front/expr_util.at`：无可变列表副作用的纯函数递归下降求值器（返回 `"<pos>|<val>"` / `"ERR:<kind>"`）、实时结果预览、直觉百分比（`A ± B%` 与单值 `B%`）、输入护栏（`append_digit/dot/op`、`apply_negate/backspace/ce`、`extract_repeat_op`）。
- `src/front/app.at`：薄声明式 UI，引入 Standard 日常 4 列键盘 + Scientific 科学工具条与 5 列功能区 + 保留 Programmer 现有全部功能；保持 `vendor/themes` 官方主题包与 `pac.at` `theme` 缺省 follow 语义。

## 3. 技术栈

- AutoLang / AutoUI（ACE package lane + `gen-vue`）
- 纯 `.at` 兄弟模块（`use <mod>: ...`），无后台 daemon，无网络/TLS 依赖。
- **平台实测精度边界（2026-12-25 探针证实）**：ACE checked lane 当前仅开放 `float` 类型关键字（AV 端运行期为 `f32`，Vue TS 端为 `f64`；`f64`/`double` 类型名在 ACE checked lane 报 `unknown type`）。因此 M1 全引擎使用 `float` 并在 `math_util.at`/`format_util.at` 中做好 `f32`/`f64` 共同安全区与有效数字去噪，待上游 ACE 开放 `f64` 后可一键平滑升级。

## 4. 需求分析与背景调查

- 设计与路线来源：[Design 12](../../../auto-os/docs/design/12-auto-calc-product-design.md)、[AutoCalc 路线图](../../../auto-os/docs/roadmaps/auto-calc.md) M1。
- 基线提交：`auto-calc` `685888623f6721e027df6488ec6780a00975ab97`（独立 clone `/home/zpm/autostack/auto-calc`，`main`）。
- 基线实测：`tests/ace_acceptance.py` 15/15 PASS（24.1s）；`auto-ui-tool gen-vue` 成功；`audit_autoui.py` 报告 `zombie_dark_ifs=10`。
- 授权范围：用户已确认 D-01～D-04 并授权按设计逐步推进交付全部里程碑。

## 5. 详细设计

### 5.1 错误码与恢复契约

- `ERR:DIV0` → `"Cannot divide by zero"`
- `ERR:DOMAIN` → `"Math domain error"`（`sqrt(-1)`、`ln(0)`、`asin(2)`、`tan(90°)`、`(-1)!`、`(-2)^0.5` 等）
- `ERR:OVERFLOW` → `"Overflow"`（超范围阶乘或幂溢出）
- `ERR:SYNTAX` → `"Invalid expression"`
- 错误态下保留 `.expr` 原文本，按 `⌫` 清空错误并退格编辑；按新数字开启新算式。

### 5.2 规范增量

- **SD-01（`docs/specs/theme-adoption.md` + `tests/acceptance.atd` T8）**：
  - 变更前：T8 钉定旧引擎已知缺口 `sqrt(9) = 9`（函数 token 静默忽略）。
  - 变更后：T8 正式升级为真实科学求值 `sqrt(9) = 3`，同步更新 `docs/specs/theme-adoption.md` 缺口注记与 `tests/acceptance.atd` / `tests/ace_acceptance.py`（对应 `AC-02`、`AC-05`）。
- 主题跟随合同（`pac.at` `theme` 缺省 + `vendor/themes` + `design { theme: "Auto" ... }`）不变。

## 6. 测试设计

1. **纯核心与引擎单测套件**（`tests/test_m1_core.py`，通过 `auto-ui-tool --internal-vm-exec-ace` 驱动批量表达式/函数/边界用例）：
   - 四则、优先级、括号、右结合幂（`2^3^2=512`）、隐式乘法（`2(3+4)=14`、`2pi`）、括号前一元负号（`-(3+4)=-7`、`-2^2=-4`、`(-2)^2=4`）。
   - 科学函数：`sqrt(9)=3`、`cbrt(-27)=-3`、`sin(30)=0.5` (DEG)、`cos(60)=0.5` (DEG)、`tan(45)=1` (DEG)、`sin(pi/2)=1` (RAD)、`asin(0.5)=30` (DEG)、`ln(e)=1`、`log(1000)=3`、`log2(8)=3`、`5!=120`、`abs(-7.5)=7.5`、`10 mod 3=1`。
   - 直觉百分比：`50%=0.5`、`(2+3)%=0.05`、`100+10%=110`、`200-15%=170`、`100*10%=10`。
   - 域错与除零负例：`1/0` (`DIV0`)、`sqrt(-4)` (`DOMAIN`)、`ln(0)` (`DOMAIN`)、`tan(90)` DEG (`DOMAIN`)、`asin(2)` (`DOMAIN`)、`(-1)!` (`DOMAIN`)、`2+*3` (`SYNTAX`)。
   - 格式化：`NORM`/`FIX`/`SCI`/`ENG` 与千分位分组 `1234567.5` → `1,234,567.5`。
2. **ACE 真窗端到端回归**（`tests/ace_acceptance.py`）：
   - 保留 T1–T7、T9、T10、双实例隔离、关闭/延迟/重开生命期、旧引擎名拒绝反例。
   - 升级 T8 为 `sqrt(9) = 3` 并新增：科学三角/角度切换、实时预览、`just_evaluated` 续算、连按 `=` 重复运算、`CE`/`+/-`/退格恢复。
3. **Vue 代码生成与样式卫生门**：
   - `auto-ui-tool gen-vue /home/zpm/autostack/auto-calc` 成功退出码 0。
   - `audit_autoui.py /home/zpm/autostack/auto-calc` 确认 `zombie_dark_ifs == 0`、`dead_recipes == 0`。

## 7. 验收标准

- **AC-01**：`src/front/` 模块化拆分完成（`math_util.at`、`format_util.at`、`expr_util.at`、`prog_util.at`、`app.at`），`zombie_dark_ifs == 0` 且 `dead_recipes == 0`。
- **AC-02**：核心数学/函数/百分比/优先级/域错测试套件全部通过，T8 升级为 `sqrt(9) = 3`。
- **AC-03**：Standard 与 Scientific 日常交互（实时预览、`just_evaluated` 续算、重复 `=`、`CE`、`+/-`、非破坏退格、`DEG/RAD/GRAD`、`NORM/FIX/SCI/ENG`、`2nd/HYP`）在 ACE 真窗测试中全部通过。
- **AC-04**：既有 T1–T7、T9（Programmer HEX `FF+1=100`）、T10、双实例隔离、生命期、负控反例 100% 通过。
- **AC-05**：`auto-ui-tool gen-vue` 成功生成且无编译报错；规范增量 SD-01 同步更新。

## 8. 执行步骤

- [x] T-01 实现 `src/front/math_util.at` 与 `src/front/format_util.at`（纯 Auto 数值/超越函数库与多制式格式化）。
- [x] T-02 实现 `src/front/expr_util.at`（递归下降求值器、实时预览、直觉百分比与输入编辑状态机）。
- [x] T-03 重构 `src/front/app.at`（Standard / Scientific 新布局与交互 + 主题卫生清理 + 保持 Programmer 兼容）。
- [x] T-04 编写并执行核心引擎单测与升级版 `tests/ace_acceptance.py` + `tests/acceptance.atd` + `gen-vue` + `audit_autoui.py`。
- [x] T-05 更新 `docs/specs/theme-adoption.md`（SD-01）、独立复审并提交 M1 到 `main`。

## 9. 复审记录

- `stage: new` | `plan_id: 001` | `rev: 1` | `outcome: pass` | `next: work` | `base: 6858886`（独立 clone `/home/zpm/autostack/auto-calc`）。
- `stage: work+review` | `plan_id: 001` | `rev: 1` | `outcome: pass` | `tests`: `tests/test_m1_core.py`（95/95 PASS，1.95s）+ `tests/ace_acceptance.py`（19/19 PASS，42.4s，总 20/20 44.35s）+ `auto-ui-tool gen-vue`（exit 0）+ `audit_autoui.py`（`zombie_dark_ifs=0`, `dead_recipes=0`, prio 68→8）| `SD-01`: `docs/specs/theme-adoption.md` 与 `tests/acceptance.atd` T8 已同步更新（`sqrt(9)=3`）。

## 10. 待澄清事项

- 无（D-01～D-04 已在 Design 12 冻结；`f32` vs `f64` 实测边界已记入 §3）。

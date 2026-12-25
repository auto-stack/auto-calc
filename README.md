# auto-calc

跨平台、极致小巧的日常计算器应用，使用纯 AutoLang / AutoUI（`.at`）开发，零后台 daemon、零网络/TLS 依赖。

## 核心能力（v1.0，M1–M4 已交付）

- **Standard（标准模式）**：递归下降表达式引擎、灰色实时结果预览、`just_evaluated` 智能续算与连按 `=` 重复运算、直觉百分比（`100+10%=110` 与单值 `50%=0.5`）、`CE` / `+/-` / 函数 token 级退格、千分位分组、自适应字号、分域错误（除零/域错/溢出/语法）非破坏退格恢复。
- **Scientific（科学模式）**：纯 Auto 初等与超越函数库（`sin/cos/tan`、`asin/acos/atan`、`sinh/cosh/tanh`、`asinh/acosh/atanh`、`sqrt/cbrt`、`ln/log10/log2/exp`、`x^2/x^3/1/x/n!/abs/mod/EXP`、`pi/e/ans`）、`DEG/RAD/GRAD` 角度制、`NORM/FIX/SCI/ENG` 计数法、`2nd/HYP` 翻页、右结合幂运算与隐式乘法。
- **Programmer（64 位程序员模式）**：4-limb 16-bit 64 位纯整数核（AV/A2R/Vue 三端逐位一致）、`QWORD(64)/DWORD(32)/WORD(16)/BYTE(8)` × `Signed(二补码)/Unsigned`、交互式 **Bit Grid 位翻转点阵**、`AND/OR/XOR/NOT/NAND/NOR/SHL/SHR/ASR/ROL/ROR/BSWAP/NEG/POPCNT`、四进制分组可读显示、可选 `0x`/`0b`/`0o` 复制前缀、**ASCII / IPv4 / 容量 / POPCNT 速览条**，以及混合进制位表达式求值器（`(1 << 16) - 1`、`0xFF + 0b1010`）。
- **日常效率与紧凑形态**：50 条分页历史抽屉（单击回填结果/表达式）、内存寄存器（`MC/MR/M+/M-/MS`）、清洗粘贴条（自动处理千分位与 `× ÷ −`）、完整键盘快捷键（`Alt+1/2/3`、`Ctrl+H/M/C/V`、`Delete` 等）、**Compact Mini Mode（`w-72` 迷你模式）**、以及基于 `storage.get/set` 的跨重启原子持久化（`$XDG_STATE_HOME/autoos/calculator/storage.json`）。

## 源码模块（纯 `.at`，共 6 个单元）

```text
src/front/
├── app.at          # 薄声明式 UI 壳、官方主题接入、键盘绑定与交互编排
├── math_util.at    # 纯 Auto 数值解析与初等/超越数学函数库
├── format_util.at  # NORM/FIX/SCI/ENG 格式化、千分位分组与粘贴清洗
├── expr_util.at    # 递归下降表达式求值器、实时预览与编辑状态机
├── hist_util.at    # 50 条历史栈序列化与内存寄存器算术
└── prog_util.at    # 4-limb 64 位程序员内核、解码器与混合进制位表达式引擎
```

## 运行与验证

### 运行全量测试套件（34 项：核心单测 + 发布门控 + ACE 真窗 T1–T22）

```sh
AUTO_UI_TOOL_BIN=<path/to/auto-ui-tool> python3 -m unittest \
  tests/test_m1_core.py \
  tests/test_m2_core.py \
  tests/test_m3_prog64.py \
  tests/test_m4_release_checks.py \
  tests/ace_acceptance.py -v
```

### Vue 3 代码生成与样式卫生审计

```sh
<path/to/auto-ui-tool> gen-vue .
```

前端端口：`17810`；`window: "fit"`；无 `daemon`；无外部网络依赖。

## 主题（PLAN-053 接入）

- `vendor/themes` 为 UI 官方主题包固定快照（`themes` 0.2.0），经 `pac.at` `dep themes` 消费；`pac.at` 保持无显式 `theme` 键 = **follow 宿主**，`src/front/app.at` `design { theme: "Auto", mode: ... }` 为独立默认腿。
- 类目色豁免（运算符 `bg-orange-500`、科学键 `bg-indigo-700`）按键位色彩编码保留，其余控件全面使用语义主题 token。

## 文档与归属

- 顶层设计与路线：`auto-os` `docs/design/12-auto-calc-product-design.md`、`docs/roadmaps/auto-calc.md`
- 交付报告：[docs/reports/v1.0-delivery-report.md](docs/reports/v1.0-delivery-report.md)
- 主题合同：[docs/specs/theme-adoption.md](docs/specs/theme-adoption.md)
- 验收契约：[tests/acceptance.atd](tests/acceptance.atd)

# auto-calc

跨平台、极致小巧的日常计算器应用，使用纯 AutoLang / AutoUI（`.at`）开发，零后台 daemon、零网络/TLS 依赖。

## 核心能力（v2.1 商用旗舰版，M1–M6 已交付）

- **任意精度 BigDecimal 引擎（`dec_util.at`，对齐 `auto-lang` Design 84 / PLAN-1466）**：不限位数 base-10000 十进制计算内核，彻底消除二进制浮点误差（`0.1 + 0.2 = 0.3`）、支持任意大数与超长整数精确运算（`100!` 158 位、`2^100`、`1e1000 + 1e1000`、`1.5e-50`）、`16D / 34D / 50D` 可切换有效精度、粘滞位精确银行家舍入与 34–50 位高精度初等/超越函数。
- **商用旗舰级 UI/UX（v2.1 / PLAN-006）**：
  - **视觉降噪与分段导航**：Segmented Pill 分段模式切换器 + 精简主工具栏 + **`⚙` 设置抽屉**（收拢语言、Dark/Light 主题持久化、精度、计数法、字节序与 `0x` 前缀）+ **`?` 交互式快捷键速查表**。
  - **出版级数学排版与全文展开**：主显示与表达式自动美化为 `× ÷ − √( π φ`（保留 `1.5e-6` 与分数 `1/3`）；超过 24 位结果一键展开 **5 行等宽换行全景视图**（`Full (N chars)`）。
  - **点击即复制 + 即时 Toast 反馈**：单击主屏幕即可复制结果并弹出 `✓ Copied` / `✓ 已复制` 胶囊提示（历史导出、记忆存入、备注保存、字节复制均带即时微反馈，ACE/Vue 双端零错）。
- **Standard（标准模式）**：递归下降 BigDecimal 表达式引擎、灰色实时结果预览、`just_evaluated` 智能续算与连按 `=` 重复运算、直觉百分比（`100+10%=110` 与单值 `50%=0.5`）、`S⇔D` 精确分数/小数一键切换（`0.3333... ⇔ 1/3`、`2.75 ⇔ 11/4`）、**句中光标编辑（`←` / `→` 移动与 `|` 插入/退格）**、`CE` / `+/-` / 函数 token 级退格、千分位分组、4 档自适应字号、分域错误非破坏退格恢复。
- **Scientific（科学模式）**：高精度初等与超越函数库（`sin/cos/tan`、`asin/acos/atan`、`sinh/cosh/tanh`、`asinh/acosh/atanh`、`sqrt/cbrt`、`ln/log10/log2/exp`、`x^2/x^3/1/x/n!/abs/mod/EXP`、`pi/e/ans`）、二元组合与数论函数（`nCr(n,r)`、`nPr(n,r)`、`gcd(a,b)`、`lcm(a,b)`）、**SI 2019 物理常数与组合抽屉**（`phi/c/g/h/kB/NA`）、`DEG/RAD/GRAD` 角度制、`NORM/FIX/SCI/ENG` 计数法、`16D/34D/50D` 精度切换与 `2nd/HYP` 翻页。
- **Programmer（64 位程序员模式）**：4-limb 16-bit 64 位纯整数核（AV/A2R/Vue 三端逐位一致）、`QWORD(64)/DWORD(32)/WORD(16)/BYTE(8)` × `Signed(二补码)/Unsigned`、交互式 **Bit Grid 位翻转点阵**、`AND/OR/XOR/NOT/NAND/NOR/SHL/SHR/ASR/ROL/ROR/BSWAP/NEG/POPCNT`、**IEEE-754 Float32 / Float64 (`binary64`) 双向位解析/编码器**（`0x3FF0000000000000 ⇔ 1.0`、`0xC004000000000000 ⇔ -2.5`、`0x3FB999999999999A ⇔ 0.1`）、**LE/BE 字节序数组视图与 `{0x..}` 一键复制**、直接位运算快捷键（`& | ^ ~ < >`）、四进制分组可读显示、可选 `0x`/`0b`/`0o` 复制前缀、**ASCII / IPv4 / 容量 / POPCNT 速览条**与混合进制位表达式求值器。
- **日常效率、双语与紧凑形态**：50 条分页历史抽屉（单击回填结果/表达式、**关键词实时过滤、任意条目 `✎` 备注、单条精准删除 `×` 与批量导出 `Export`**）、BigDecimal 内存寄存器（`MC/MR/M+/M-/MS`）、清洗粘贴条（兼容千分位与函数逗号 `nCr(10, 3)`）、**中英双语 + 深浅主题持久化**、完整键盘快捷键、**Compact Mini Mode（`w-72` 迷你模式）**、以及跨重启原子持久化。

## 源码模块（纯 `.at`，共 7 个单元）

```text
src/front/
├── app.at          # 薄声明式 UI 壳、官方主题接入、中英双语、键盘绑定与交互编排
├── dec_util.at     # 任意精度 BigDecimal 引擎、高精度超越函数、组合/数论与 S⇔D 分数
├── math_util.at    # 纯 Auto 基础数值解析与辅助数学函数
├── format_util.at  # NORM/FIX/SCI/ENG 格式化、千分位分组、4 档字号与粘贴清洗
├── expr_util.at    # BigDecimal 递归下降求值器、2 参函数、物理常数、实时预览与光标编辑
├── hist_util.at    # 50 条历史栈（含备注与批量导出）与 BigDecimal 内存算术
└── prog_util.at    # 4-limb 64 位程序员内核、IEEE-754 F32、LE/BE 字节数组与位表达式引擎
```

## 运行与验证

### Windows / Linux 原生发行

从 2.1.1 开始，桌面发行入口将 `src/front` 的七个模块编译为 AutoUI / Iced 原生程序，内嵌主题和 Windows 图标。安装目录只需 `auto-calc.exe` 或 `auto-calc`。旧的 `launcher/` 和 Vue 生成物仅供历史版本或 Web 开发使用，禁止用于 AutoPacs 桌面发布。

构建机需安装 Node.js、Rust、目标系统编译工具链，并准备同一 AutoStack 根目录下的 `auto-ui`、`auto-lang`、`auto` 和 `auto-ui-tool`。以下命令在目标系统上运行，`--build-root` 选择源码仓库外的专用构建目录。若两个工具已在 PATH 中，可省略相应参数。

```sh
node scripts/build-portable-inputs.mjs --autostack-root <AutoStack> --auto <auto> --auto-ui-tool <auto-ui-tool> --build-root <build>
<build>/native/target/release/auto-calc --self-check
node scripts/package-portable.mjs --native-bin <build>/native/target/release/auto-calc --commit <40位提交号> --tag <Git标签> --output-dir <out> --pacs-root <auto-pacs>
```

Windows 路径要加 `.exe`。如需复用已验证的原生依赖，可在构建命令中指定 `--emit-only`，用生成的 `<build>/native` 项目单独编译。自检在隔离的临时存储中检查数字键、基础计算、精确小数、科学函数和位运算。打包时会在独立目录复验自检输出和版本，发布前还需要从仅含程序的目录实际打开窗口、操作按键并确认没有启动浏览器。

### 运行全量测试套件（37 项：核心单测 + v2.0/v2.1 专项 + 发布门控 + ACE 真窗 T1–T22）

```sh
AUTO_UI_TOOL_BIN=<path/to/auto-ui-tool> python3 -m unittest \
  tests/test_m1_core.py \
  tests/test_m2_core.py \
  tests/test_m3_prog64.py \
  tests/test_m4_release_checks.py \
  tests/test_v2_perfection.py \
  tests/ace_acceptance.py -v
```

### Vue 3 代码生成与样式卫生审计

```sh
<path/to/auto-ui-tool> gen-vue .
```

前端端口：`17810`；`window: "fit"`；无 `daemon`；无外部网络依赖。

## 主题（PLAN-053 接入）

- `vendor/themes` 为 UI 官方主题包固定快照（`themes` 0.2.0），经 `pac.at` `dep themes` 消费；`pac.at` 保持无显式 `theme` 键 = **follow 宿主**，`src/front/app.at` `design { theme: "Auto", mode: ... }` 为独立默认腿。
- 类目色豁免（运算符 `bg-orange-500`）按键位色彩编码保留，科学键已收敛至主题自适应语义 token `bg-accent text-accent-foreground`，深浅双模式视觉和谐统一。

## 文档与归属

- 顶层设计与路线：`auto-os` `docs/design/12-auto-calc-product-design.md`、`docs/roadmaps/auto-calc.md`
- 交付报告：[docs/reports/v2.1-delivery-report.md](docs/reports/v2.1-delivery-report.md)（v2.0：[v2.0-delivery-report.md](docs/reports/v2.0-delivery-report.md)，v1.0：[v1.0-delivery-report.md](docs/reports/v1.0-delivery-report.md)）
- 主题合同：[docs/specs/theme-adoption.md](docs/specs/theme-adoption.md)
- 验收契约：[tests/acceptance.atd](tests/acceptance.atd)

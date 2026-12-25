---
plan_id: 002
title: "M2: 日常效率闭环 — 历史记录、内存寄存器、全键盘、清洗粘贴与持久化"
status: archived
plan_revision: 1
current_step: 4
total_steps: 4
supersedes_spec_components: []
new_spec_components: []
touched_goals: []
---

# PLAN-002 — M2: 日常效率闭环（历史 / 记忆 / 全键盘 / 清洗粘贴 / 持久化）

## 0. 变更摘要

按 [Design 12 §5.1–§5.2](../../../auto-os/docs/design/12-auto-calc-product-design.md) 与 [AutoCalc 路线图](../../../auto-os/docs/roadmaps/auto-calc.md) M2 切片，为 `auto-calc` 补齐日常高频效率能力：
- 新增纯 Auto 历史/记忆管理模块 `src/front/hist_util.at`（最多 50 条历史序列化、分页读取、回填结果/回填表达式、内存加减/存取纯运算）。
- 在 `src/front/app.at` 接入可折叠 **History 历史抽屉**（支持 `Ctrl+H` 与顶栏按钮切换、单击结果回填、单击表达式重编辑、翻页浏览与清空）与 **Memory 内存条（`MC / MR / M+ / M- / MS` + 实时 `M` 徽标）**。
- 接入 **Quick Input / 清洗粘贴条**（支持原生 `Ctrl+V` 粘贴含千分位逗号和 Unicode `× ÷ −` 的表达式，一键清洗并求值/填入）与更完整的键盘快捷键（`Ctrl+H` 历史、`Ctrl+C` 复制、`Alt+1/2/3` 切模式、`Delete` CE、`!` 阶乘、`^` 幂等）。
- 接入 `storage.get/set` 本地偏好与历史/记忆持久化（遵循 `ace_app_storage` `$XDG_STATE_HOME/autoos/calculator/storage.json` 只读包隔离契约）。

## 1. 目标

让用户能够在日常多步算账、工程验算与跨应用数据搬运中完全不切记事本：随时回查历史、复用记忆寄存器、清洗粘贴外部表达式，并在重开应用后保留偏好与历史。

## 2. 架构方案

- `src/front/hist_util.at`：纯函数操作紧凑文本格式的历史栈（`\n` 分隔条、`||` 分隔表达式与结果，上限 50 条）与内存寄存器浮点加减运算，兼容 `storage.get/set` 字符串键值与 ACE AV / Vue 双轨。
- `src/front/app.at`：
  - 新增 `MC / MR / M+ / M- / MS` 内存条（Standard/Scientific 共享）。
  - 新增折叠式 History 面板（8 条/页 + 上下翻页 + 清空 + 点击结果回填 / 点击表达式回填）。
  - 新增折叠式快速输入/粘贴条（`input` + `Apply` + `Eval`，调用 `sanitize_expr_text` 清洗全角/千分位符号）。
  - 通过 `storage.set("calc_mode" | "calc_angle" | "calc_fmt" | "calc_mem" | "calc_hist", ...)` 持久化关键状态，并在启动/恢复路径安全读取。

## 3. 技术栈与上游边界

- `storage.get/set` 已由 `auto-ui-runtime` `ace_app_storage.rs` 原子持久化至 `$XDG_STATE_HOME/autoos/calculator/storage.json`（测试中可设 `AUTO_UI_APP_STORAGE=0` 或独立 `XDG_STATE_HOME` 验证跨进程持久化）。
- 无窗口级无焦点 `dom.paste_text()`（上游 `UP-2` 仍记录为后续增强），本阶段通过原生 `input` 清洗粘贴框实现真实剪贴板粘贴闭环。

## 4. 验收标准

- **AC-01**：`hist_util.at` 单测覆盖历史压栈、50 条截断、分页提取、表达式/结果提取、内存 `M+/M-/MS/MC` 全绿。
- **AC-02**：ACE 真窗测试验证：计算多步自动写入历史、展开历史回填结果与表达式、清空历史；`MS / M+ / M- / MR / MC` 全流程正确。
- **AC-03**：清洗粘贴流程对 `"1,200 × 3 ÷ 2 − 1"` 正确清洗并算出 `"1799"`。
- **AC-04**：跨进程重启（独立 `XDG_STATE_HOME`）验证模式、角度制、记忆与历史持久化回读；既有 T1–T14 与 `gen-vue` / `audit_autoui.py` 100% 绿色。

## 5. 执行步骤

- [x] T-01 实现 `src/front/hist_util.at`（历史栈管理 + 内存算术辅助）。
- [x] T-02 在 `src/front/app.at` 集成 Memory 条、History 抽屉、Quick Paste 输入条与 `storage` 持久化。
- [x] T-03 编写并运行 `tests/test_m2_core.py` + 扩充 `tests/ace_acceptance.py`（T15–T18 含跨重启持久化）+ `gen-vue` + `audit_autoui.py`。
- [x] T-04 归档 Plan 002 并提交 M2 到 `main`。

## 6. 复审记录

- `stage: new` | `plan_id: 002` | `rev: 1` | `outcome: pass` | `next: work` | `base: 5df0eb1`。
- `stage: work+review` | `plan_id: 002` | `rev: 1` | `outcome: pass` | `tests`: `tests/test_m1_core.py` + `tests/test_m2_core.py` + `tests/ace_acceptance.py`（25/25 PASS，58.3s，含 T15 内存、T16 历史、T17 清洗粘贴、T18 跨重启磁盘持久化）+ `gen-vue`（exit 0）+ `audit_autoui.py`（`zombie_dark_ifs=0`, `dead_recipes=0`, prio 4）。

---
plan_id: 004
title: "M4: 紧凑迷你模式、样式卫生清零、跨平台同构核验与资源基线收口"
status: archived
plan_revision: 1
current_step: 4
total_steps: 4
supersedes_spec_components: []
new_spec_components: []
touched_goals: []
---

# PLAN-004 — M4: 紧凑迷你模式、跨平台同构核验与资源基线收口

## 0. 变更摘要

按 [Design 12 §5.1 / §7](../../../auto-os/docs/design/12-auto-calc-product-design.md) 与 [AutoCalc 路线图](../../../auto-os/docs/roadmaps/auto-calc.md) M4 切片，完成 `auto-calc` v1.0 收口：
- 新增 **紧凑迷你模式（Compact Mini Mode）**（`w-72` 紧凑卡片 + 极简顶栏 + `Ctrl+M` 快捷键 + 跨重启持久化），配合 `window: "fit"` 在迷你/标准/科学/程序员形态间自然收缩展开；实事求是登记上游 OS 级窗口置顶（`UP-6`）边界。
- 清理 `src/front/app.at` 剩余重复长内联样式，使 `autoui-style` 审计达到 `repeated_inline == 0`、`zombie_dark_ifs == 0`、`dead_recipes == 0`。
- 建立 **M4 资源、启动耗时、Vue 代码生成与零重依赖验证套件**（`tests/test_m4_release_checks.py`），实测源码规模、零 daemon/零网络约束、ACE 冷启动到首帧耗时与内存峰值，以及 `gen-vue` 生成产物结构检查。
- 产出 `docs/reports/v1.0-delivery-report.md` 与更新 `README.md`，同步更新 AutoOS 设计与路线文档状态。

## 1. 验收标准

- **AC-01**：Compact Mini Mode 切换、计算、恢复完整视图与跨重启持久化在 `tests/ace_acceptance.py`（T22）中通过。
- **AC-02**：`audit_autoui.py` 确认 `zombie_dark_ifs == 0`、`dead_recipes == 0`、`within_file_repeated == 0`（`Prio == 0`）。
- **AC-03**：`tests/test_m4_release_checks.py` 通过：验证零 daemon/零网络配置、纯 `.at` 模块清单、`gen-vue` 生成有效 Vue 3 工程与 `App.vue`、ACE 首帧启动耗时与内存实测记录落地。
- **AC-04**：全量测试（M1+M2+M3+M4 核心 + ACE 验收 T1–T22）100% 绿色，交付报告与 README 更新完成。

## 2. 执行步骤

- [x] T-01 在 `src/front/app.at` 加入 Compact Mini Mode（`w-72`、`Ctrl+M`、持久化）并消除最后 4 处重复内联样式。
- [x] T-02 编写 `tests/test_m4_release_checks.py` 与 `tests/ace_acceptance.py` T22，执行全量测试与指标实测。
- [x] T-03 更新 `README.md`、编写 `docs/reports/v1.0-delivery-report.md`，归档 Plan 004 并提交 M4 到 `main`。
- [x] T-04 同步更新 AutoOS 路线与设计状态文档，核对子模块边界。

## 3. 复审记录

- `stage: new` | `plan_id: 004` | `rev: 1` | `outcome: pass` | `next: work`。
- `stage: work+review` | `plan_id: 004` | `rev: 1` | `outcome: pass` | `tests`: 全量 5 套件 34/34 PASS（80.40s）+ `audit_autoui.py`（`zombie=0 / dead=0 / repeated_inline=0 / themes=1/1`）+ `gen-vue`（0.535s）+ 交付报告 `docs/reports/v1.0-delivery-report.md`。

# auto-calc

计算器，使用 AutoLang / AutoUI 开发的独立应用。

本仓是首批产品源码基线；当前能力以导入版本为准，仓库描述中的产品方向不表示全部已实现。

## 运行

安装对应版本的 `auto` CLI 后，从本仓根执行：

```sh
auto run
auto run -r vm
```

### ACE 桌面验收（PLAN-064 B-A11）

使用已构建的候选 `auto-ui-tool`（带 `ace-vue` / `ace-bridge`）运行永久 ACE 验收套件（覆盖 `tests/acceptance.atd` T1–T10、双实例隔离、关闭/延迟输入/重开生命期与旧引擎名无回退反例）：

```sh
AUTO_UI_TOOL_BIN=<candidate>/auto-ui-tool.exe python -m unittest tests/ace_acceptance.py -v
```

当前支持格边界：
- **ACE Iced/AV（包面）**：`tests/ace_acceptance.py` 已在独立 ACE 包面真窗覆盖 T1–T10、双实例隔离、关窗/延迟输入/重开生命期与旧引擎名无回退反例；AutoOS 桌面宿主 `launch:"ace"` 集成与组合切换在 `auto-os` PLAN-064 HOST/ASSEMBLY 跟踪；
- **ACE Vue（`AUTO_UI_ACE_VUE=1`）**：受上游单文件 widget 车道边界限制（`use prog_util:` 兄弟单元 + `computed` + `bind`），`auto gen` 在严格键下具名返回 `ace.vue-lane-unsupported`（不回落旧道），待上游 Vue 包面车道补齐后复验。

前端端口：`17810`。

共享 StyleKit 已固定在 `vendor/stylekit`，无需相邻 auto-lang 示例目录。

## 主题（PLAN-053 接入）

本产品已接入 AutoUI **官方主题包**正式消费面（2026-11-03，PLAN-053 T-04）：

- `vendor/themes` 为 UI 管理渠道发布的固定版本快照（`themes` 0.2.0，内容
  digest `9fa07742dc68aa5377ae06cb2d966386002063f184c515b6c5dddf8a6bef838e`），
  经 `pac.at` `dep themes` 消费；快照不可二次编辑、非第二权威源。
- 主合同（宿主策略/通知/持久化/拒绝语义）在 **auto-os/PLAN-053**
  （`auto-os` 仓 `docs/plans/053-host-theme-chain-and-calculator-adoption.md`
  与其 canonical specs）：本产品 pac `theme` 键保持缺省 = **follow 宿主**
  （宿主策略完整快照 > 本 `design` 默认 > legacy 回退）；`src/front/app.at`
  `design { theme: "Auto", mode: ... }` 为独立/无宿主环境的默认腿。
- 类目色豁免（运算符 `bg-orange-500`、科学键 `bg-indigo-700`）按 App
  命名空间固定值保留，键位色彩编码不随主题映射。

## 来源与组合

来源提交、路径与文件 hash 见 `SOURCE-IMPORT.json`。首次导入提交保留在 `source-sync` 分支；完整 v0.5 恢复后从该基线导入差异，再与产品开发线合并。

AutoOS 通过 [`apps/011-calculator`](https://github.com/auto-stack/auto-os/tree/v0.6-dev/apps/011-calculator) submodule 固定本仓版本；教学 Demo 保留在来源仓。

已有测试随源导入；端口与平台相关测试需要按本仓配置准备运行环境。安装/启动与双端完整功能验收是不同检查项。

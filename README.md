# auto-calc

计算器，使用 AutoLang / AutoUI 开发的独立应用。

本仓是首批产品源码基线；当前能力以导入版本为准，仓库描述中的产品方向不表示全部已实现。

## 运行

安装对应版本的 `auto` CLI 后，从本仓根执行：

```sh
auto run
auto run -r vm
```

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

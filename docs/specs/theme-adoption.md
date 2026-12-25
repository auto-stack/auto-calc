# 主题采纳合同（theme-adoption）

> 来源：auto-os/PLAN-053（2026-11-03 交付；本仓候选 `a1f38842`）。
> 宿主主合同：auto-os `docs/specs/shell/host-theme-policy-and-delivery.md`；
> OS 组合登记页：auto-os `docs/specs/apps/calculator-theme-adoption.md`。

## 消费形态

- **固定快照**：`vendor/themes` = UI 管理渠道发布的官方主题包快照
  （`themes` 0.2.0，内容 digest
  `9fa07742dc68aa5377ae06cb2d966386002063f184c515b6c5dddf8a6bef838e`，
  per-file sha256 与源包校验同律）。快照不可二次编辑、非第二权威源；
  升级 = UI 发新快照替换 + 本仓重验。
- **pac 声明**：`dep themes { path: "vendor/themes" }`；`theme` 键保持
  缺省 = **follow 宿主**（显式值会以 pac 优先级压过跟随）。
- **源内导入**：`use themes.themes: Auto`——缺此行包主题不入收集链，
  design/follow 候选按 C-11 未注册整帧拒绝（2026-11-03 实测补课）。
- **design 默认**：`design { theme: "Auto", mode: if .dark_mode … }` =
  独立/无宿主环境默认腿；桌面内宿主策略完整快照按 031 full-host 语义
  整体接管。`dark_mode` 模型位由宿主策略派生 mode 回写（458 机制），
  被 rejected 候选的 legacy 翻转不得污染。

## 跟随优先级

宿主策略完整快照（family+mode）> 本 design 默认 > legacy 回退。独立
运行（`auto run -r vm`）在 env `AUTOOS_DESKTOP_CONFIG` 在场时经 400ms
config 轮询跟随宿主策略（与宿主 bus 提交同一验证入口）；env 缺席 =
design 默认。

## 不变量与豁免

- 表达式/Scientific/Programmer 业务、状态、窗口 fit 语义在采纳与换肤
  前后保持（`tests/desktop_mcp.py` 21 检查含三区分用例）。
- 类目色豁免：运算符 `bg-orange-500`、科学键 `bg-indigo-700`（配对
  `text-white`）按 App 命名空间固定值，不随主题映射——键位色彩编码。
- **科学函数求值（PLAN-001 M1 已闭环）**：原 PLAN-053 记录的 `sqrt(9)` 直通缺口已在 M1 递归下降引擎中关闭，现求值为 `3`（见 `tests/acceptance.atd` T8 与 `tests/ace_acceptance.py` `test_t8b_scientific_sqrt_real_eval`）。

## 宿主继承 hold（源自 PLAN-053 review G-1/G-2）

真实 OS 主题事件端到端腿在宿主侧具名 pending（未获验证窗口授权）；
本仓不单独声明该腿。outproc 载体端到端为宿主侧后继闭环条件（载体存在
时重测）。

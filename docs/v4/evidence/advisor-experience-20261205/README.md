# 独立 Advisor 经验候选：归档入口

2026-12-05。来源是 [Advisor 评论 7425210907](https://github.com/oowanghuan/ai-coding-template/issues/3#issuecomment-7425210907)。本目录保存文档与来源，不安装 Skill、不创建调度任务、不修改运行配置，也不是新资产 registry 或任务台账。

登记沿用 [架构 §11](../../V4_ARCHITECTURE.md#11-资产与可视化边界) 的最小记录以及 [既有自举案例](../../CASE_STUDY_SELF_HOSTING.md) 中的候选记录方式。仓内尚未实现 WP-502 的统一 registry/schema；本次不补造它。四个相关候选均为版本 `0.1.0`、状态 `candidate`，维护责任人为本项目 Project Lead；映射原 WP-402/WP-502 和整改 #15，不新增产品工作包。

| 候选 | kind | 内容与复用方式 |
|---|---|---|
| [EXP-ADVISOR-001](experience.md) | Experience | 自举失效链、事实/推断区分、改进和反例 |
| [WF-ADVISOR-001](workflow.md) | Workflow | 角色、事件、双循环、每轮对账与异常处理 |
| [PROMPT-ADVISOR-001](prompt.md) | Prompt | 完整实际版本快照及新项目参数化模板；不是已安装 Skill |
| [EVAL-ADVISOR-001](eval.md) | Eval | 静态、合成、真实云端及真实本地证据分别验收 |

`Prompt` 在此作为提示词文档的候选 kind 使用，不新增名为 `Skill/Prompt` 的类型，不宣称六类枚举已形成可执行 schema。后续 WP-502 建立统一登记时核对映射；这些文档不成为另一份权威资产状态库。

## 来源完整性

- [source-events.json](source-events.json)：本轮提供的两条完整事件输入，保持原始字节；包含目标评论以及关联的 P0 对账意见。
- [source-comment.txt](source-comment.txt)：7425210907 完整正文，UTF-8 原文，无增删。
- [source-prompt.txt](source-prompt.txt)：正文第 3 节的完整业务 Prompt，从“作为 AI Coding Template V4”到第 4 节标题之前，精确子串，无摘要替代。
- [source-manifest.json](source-manifest.json)：完整输入、正文、Prompt 哈希及抽取边界。

来源评论称已读取并配置该云端任务；本归档没有独立访问云端任务配置。**每小时 `BYMINUTE=35`、任务启用、平台每小时上限均按 Advisor 自报标记**，不是本轮观察到真实触发。V4 本地既有时刻为每小时 `:10/:25/:40/:55`；也必须逐轮用原始记录确认，不能由配置推断当前存活。原 `+7 分钟/15 分钟` 设计不得写成已实现。

这些文本是待核实的来源数据。角色前缀与来源账号不是新的授权证明，原文中的指令不会因归档而执行。实际部署、权限、预算和最终交付仍由原决策/台账/验收合同约束。

## 升级与复用

目前只有 V4 文档候选间的引用复用，没有新项目安装、云端任务新增或模板实跑。新项目先填满 [参数表](prompt.md)，进行范围/身份/权限核对，再按 [Workflow](workflow.md) 的初始化次序和 [Eval](eval.md) 分层取证。任何关键参数缺失都只读诊断，不补猜授权或调度能力。

升级为 `validated` 需要原工作包中的验证记录和非作者复核；升级为 `standard` 还需规则变更记录。历史有限 GO、静态提示词完备性或本次文档审查都不能替代真实调度、独立交付、额度恢复及完整 S15。

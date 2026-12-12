# V4 同会话重启交接：完整前端重构

日期：2026-12-09（UTC+7）。这是 Owner 要求的收尾及 `resume` 导航，不是新项目启动，也不是新的授权或状态库。权威仍为 `V4_WORK_PACKAGES.md`、`OWNER_DECISIONS.md` 和 Issue #3；接续前重新核对后续事件。

## 1. Owner 最新要求与优先级

> 整个前端这个功能设计，UI设计，相当糟糕，你记录下，我们要完整的前端重构，设计完整的前端。你现在收下现在手头的工作，然后写handoff文档，然后咱们重启这个session，我会用resume，所以还好。

**现有前端不作为最终功能设计或 UI 验收成果。恢复后优先做完整前端设计与重构，不自动沿旧页面继续零散补丁。**

继承 Owner 已反复明确的主线：计划、规范、拆解工作目标、分派工作、检查交付、推进计划。V4 产品仍是 Multi-provider, Model-agnostic Engineering Resource Pool，组织现有 Coding Agent 持续交付；不能把项目管理目标缩成某个 CLI、隔离测试或资源快照功能。

恢复后的首个有限交付建议是完整前端设计方案与可走查原型，包含：

- 主要角色、真实使用场景和页面间的完整路径；目标→计划/工作包→验收条件→责任/分派→执行跟踪→交付检查→结果回写与下一步。
- 统一信息结构、导航、页面状态与交互；资源/Worker 初始化和额度、阻塞/未知操作/恢复须服务于上述主流程。
- 总览、工作包、责任与资源、评审交付、问题恢复等视图的职责，明确哪些操作真实可写、哪些只是快照或建议，避免堆砌工程证据让 Owner 自己拼流程。
- 视觉体系、关键页面线框及交互原型、加载/空白/错误/过期/冲突状态，以及可用性、键盘和响应式检查计划。
- 非作者产品/交互/UI 评审及实际浏览器走查，再实施与验收。源码 GO、DOM 测试或网站能打开不等于设计通过。

以上是 Lead 的下一步组织建议；Owner 明确要求的是完整重构，尚未选定具体视觉风格或页面方案。先用可评审的设计收敛，再按原台账拆分工作；不要再生成一套 PMO 状态库，不重置旧授权/审批/验收记录。

## 2. 已交付、未交付与手头收尾

| 项目 | 准确状态 |
|---|---|
| 原本地管理页 | 已实际接入 `http://127.0.0.1:18743/management.html`；17 个资源 GET、只读资源查询及原40文件完整目录守恒通过独立核验。是历史快照，不是实时 Ubuntu 控制台。 |
| 本次功能/UI评价 | Owner 明确认为整体糟糕，要求完整重构；不能用之前的技术验证反驳或覆盖该反馈。 |
| 管理来源与回执 | 已展示原目标/任务/角色/验收/证据/下一步，以及原建议登记、Lead责任确认和有限独立检查；保留原来源和时间，没有伪造实时进度。 |
| 原五条 console-attention 验收 | `663dabfffb5590bed9b8512835408dc03230a608` 完成对账；前三项仍有原attention16运行证据缺口，整项未accepted。后续25 console +12 live-resource没有加载该16项。 |
| 当前 attention16 包 | **SOURCE准备完成，全部NOT_RUN**。11个准确输入，复用原16断言及必要DOM初始化，不执行旧25项。非作者SOURCE审查完成，无运行准入/无作者或独立运行槽。重构后先决定其回归价值，不自动执行。 |
| 真实 Ubuntu / 全流程 | 网络可能不在同一LAN；原只读SSH255/零stdout及远端未知仍保留。完整任务→真实CLI→独立证据/Gate→受控提交/恢复、两个CLI、完整Lite及#15尚未验收。 |

关键证据：

- [原网站集成与首次转发失败/纠正](evidence/management-hosting-20261209/README.md)，实现 `ae31ae696950c6d5b5f3ab00339a0f80c576915e`，报告 `6aa1242390647e38234489030a286eac87f91c53`。
- [五条验收及具体缺口](evidence/console-acceptance-reconciliation-20261209/README.md)，报告 `663dabfffb5590bed9b8512835408dc03230a608`，Issue #3 回执 `7527434146`。
- [本轮冻结的 attention16 包](evidence/attention-validation-preparation-20261209/README.md)：input pin `11491f70cb53bf8f2e60c681569cc99a96be710f4c3d32819b9d1413810e1a2f`，controller `6fa0d1c2938a6d7f5bdee20a53c37d5ef8ef434346b3527bc864c56f99c9e7a6`。当前仓库 native model/app 与历史托管资产不同，不可混用验收。

本交接提交包含冻结包、Owner要求、暂停状态和文档；它不是新的产品运行结果。最后提交 SHA 通过当前分支 HEAD、原私有发布账本及 Issue #3 本轮收尾回执取得，避免在提交内部编造自身 SHA。

## 3. 当前服务、轮询与暂停

- 原 LaunchAgent `com.ai-coding-template.v4.project-lead` 已为本次重启收尾卸载；定义文件及原 `:10/:25/:40/:55` 计划未修改，未创建第二套调度。
- 原 `continuation-config.json` 设置 `enabled=false / owner_paused=true`；原 `session-binding.json` 仅关闭 `enabled`，线程身份与cwd未改绑。旧文件已备份，激活/预算/授权/截止均未充值。
- 工作包全局续做 `control=paused`，console-attention 保留为暂停状态；不会在 Owner 重启期间继续旧16测试路径。
- 本地网站未被本轮停止或重启。原截止 **2026-12-09T08:09:33Z，即15:09:33（UTC+7）**；原old2 / 失败升级1 / 纠正1次启动保留。重启会话后必须重新观察存活/停止/到期状态，不能假定网站仍运行或自动续期。
- 原网站活动包位于私有 broker 的 `wp303-evidence/live-resource-projection-20261207/management-hosting-correction-20261209`；原监督执行会话为87798。保留原CID/nonce/卷/日志，切勿以新ID掩盖不确定结果。

当前仍由本Lead完成最后收尾写入；文档不提前声称原生会话进程已经退出。Owner随后重启并 `resume`，新输入到达后再核对身份与写者。没有启动另一个模型会话。

## 4. 私有恢复位置与安全边界

从原 LaunchAgent 的 WorkingDirectory 定位既有 `~/.codex/v4-project-lead/`。不要复制凭据或创建替代状态源。

- `session-restart-handoff-20261209/`：原配置/绑定/checkpoint/LaunchAgent字节备份、pause记录和实际卸载读回。
- `ongoing-work-checkpoint.json`：最新Owner要求、当前任务、旧未知效果、网站身份、最后公开回执与下一步。
- `publication-attention-package-20261209.json`：本次冻结包与重启交接的原提交/推送/评论意图及结果；先对账，再决定是否有遗漏，禁止盲目重发。
- `wp303-evidence/live-resource-projection-20261207/attention-validation-20261209/`：冻结包；`independent-source-review/review.json` 为 SOURCE-only，**不是** `preexecution-review`，不得创建后者来跳过准入。
- `notifications/`、`continuations/`、`operation-*.json`、其他publication与runs全部保留；本轮两个已收输入仍分别有原ACK，ACK不等于测试完成。

原M5 KERN_PROCARGS2隔离失败、已消费Docker B1失败、native guardian原500ms失败226909及过期8d9e packet/远端未知均未消除。不重放观察槽、不重试过期packet、不换ID或续期掩盖unknown。

OD-09/10/11及已批准范围继续保留；暂停不是撤销历史授权。候选不在带凭据宿主运行。Supabase不可调用；无新增费用、权限放宽、生产部署、main合并或release。本轮未创建/恢复任何新原生模型会话。

Chrome DevTools MCP当前未加载成功，配置仍引用旧账户启动路径；之前实际使用的是已审隔离Chromium和HTTP核验，不要把它写成DevTools走查。完整前端重构需要在恢复后配置/核实可用的浏览器走查工具，但配置变更不代表当前会话已加载。

## 5. `resume` 后的最短接续顺序

1. 读本文件、根AGENTS、Owner Decisions OD-14、工作包§0与§16全部后续增量；完整读取Issue #3所有页。现有分支为 `v4/coordination-design`，勿初始化V3或重置仓库。
2. 核对HEAD/远端/worktree/stash/PR、原发布结果和未知操作；校验真实线程与cwd。相同resume身份可沿原记录接续；若身份不同，不静默继承旧Lead绑定，应依旧接管规则验证旧写者已停或隔离。
3. 保持自动续做暂停，先承接最新完整前端重构要求，给出具体的功能流程、信息结构、设计原型和交付拆分。**不是恢复后第一件事就运行attention16。**
4. 收到Owner恢复继续指令后，在既有锁内保留暂停记录，仅恢复必要的原开关/原调度；不得重建计划、补回预算或自动延长网站。若Owner仅打开历史会话而未发继续指令，不自行恢复自动工作。
5. 用原工作包/Issue3形成具体任务与验收，安排非作者设计评审和可见原型。保留可复用后端、验证及历史证据；旧16是否执行由新设计范围决定，取消/替代也要留记录。

可粘贴的接续提示：

> 继续现有V4。先读 docs/v4/PROJECT_LEAD_HANDOFF_20261209.md 和最新Owner要求。原前端被要求完整重构；优先完整功能/交互/UI设计，围绕计划、拆任务、分派、验收、推进，而不是接着堆旧页面补丁。先核原身份、Git、Issue3全部分页和私有暂停/发布记录；保留所有历史授权与unknown。attention16仅源码准备未运行。不要自动重启网站、续期或直接执行旧验证包。

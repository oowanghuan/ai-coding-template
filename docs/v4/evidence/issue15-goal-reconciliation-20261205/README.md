# #15 目标对账候选：仅源码，未部署

依据 #15 评论 7425162845 与 #3 评论 7425167498，有限任务集合耗尽不能作为产品交付完成。
本包从实际安装的 `27562c19…` continuation 复制后修改；poll `0254ed19…` 和
session_delivery `f2e39904…` 副本保持逐字节相同。准确基线见 `baseline.json`。
安装文件、原记录、预算、ACK、LaunchAgent 均未修改。当前执行环境未准入，候选导入、
测试、IPC、部署均为 0；`source-check.json` 的 AST 结果不是行为验收。

## 原权威账本中的可选字段

v2 ready fragment 可增加 `goal_review`，不建立第二个任务或目标状态库：

```json
{
  "version": 1,
  "acceptance_ref": "docs/v4/V4_ACCEPTANCE_PLAN.md",
  "task_basis_sha256": "<由下述规则生成的真实64位小写十六进制>",
  "assessment": "incomplete",
  "evidence_refs": ["<实际目标差距核对证据>"],
  "alternatives_ref": "<已执行的安全替代路径核查记录>",
  "gaps": [{
    "id": "runtime-boundary",
    "wp_id": "WP-303",
    "criterion_ref": "S12-Alpha",
    "kind": "technical",
    "evidence_refs": ["<准确失败或等待证据版本>"],
    "owner_role": "Project Lead",
    "minimum_unblock": "<最小具体解除动作>",
    "owner_decision_required": false,
    "next_check": {"condition": "<实际可观察的条件>", "not_before": null},
    "task_ids": ["<原账本已有任务ID>"]
  }]
}
```

此块仅为字段示例，占位符不是实际证据或可直接部署的账本。
kind 为 technical / authorization / resource / review / decomposition / information；
assessment 为 incomplete / unknown / complete。条件文本不会被解释成命令。
可观察输入仅为现有远端账本事实变化及声明的 UTC 检查时点；本候选不探测机器、
供应商或外部资源是否已经恢复，不把引用/标志当独立工程证明。

task_basis_sha256：items 按 id 排序，每行只保留 id、wp_id、status、state、owner_role、
authorization_ref、authorization_expires_at（缺省 null）、depends_on（排序）、
progress.evidence_refs（先集合去重、再排序，放为 evidence_refs）。
对行数组用 `json.dumps(sort_keys=True,separators=(',',':'),ensure_ascii=False)` 编码为
UTF-8，再做 SHA256。明确不包含 batch_id、HEAD、文档哈希、updated_at、
progress.checkpoint/milestone、blocked_reason 或 next_action。gap 的 minimum_unblock、
next_check.condition 文本也不参与指纹，改写这些说明不能买新槽。责任/分类/验收引用
是语义字段；变更仍须真实事实及准确证据版本，算法不从自然语言自动证明事实变化。

## 确定性判断和有限通知

- 字段缺失、basis 变化、证据不足、待办未覆盖或拆分/信息缺口：
  `decomposition_needed`。缺少机器可读证据不会变成完成或合法等待。
- 目标仍未完成，但所有现有未完成任务均被带证据的阻塞覆盖，责任、解除动作、
  替代路径记录和下次条件明确且尚未到期：`legitimate_wait`，不调用模型。
- 检查时点到期仅形成一次条件转换；持续经过时间、移动同一过期时点均不增加槽。
- complete 必须无缺口、有证据引用且原任务全部 accepted/closed；结果为
  `awaiting_independent_acceptance`、`completion_verified=false`，进入原一次事实去重的
  PMO 对账。此前 `goal_declared_complete` 直接静默的行为按 Advisor 7426116290 修正。
  同事实已经投递则 `stalled`，保留待验收而不重复通知；不是产品完成。
- 普通 Ready 任务保持原优先级及两次无进展保护；本包不重置该保护，也不把一次
  PMO 对账当作任务执行完成。当前没有 Ready 才选择目标对账控制通知。

对账使用原 continuations/intent/queue/ACK 路径，purpose 明确为
`goal_reconciliation`，不是插入任务列表的 Ready 条目。需要现有 OD-10 goal grant
明确覆盖 WP-004、允许的原控制状态、既有会话空闲、无其他待处理队列/未知操作，且满足
原 Owner/额度/冷却检查。每个语义指纹全历史至多一次；ACK、换批次或改 HEAD 不能重发。
没有 goal grant 的旧有限预算不会因此续期。公开 control=completed 只是有限列表完成，
不等于 Owner 停止；仅 `awaiting_independent_acceptance` 可沿原一次去重通知继续对账，
不能开启一般 decomposition。running 保留原路径；paused、blocked、cfg.owner_paused
仍停止。只读 inspect、首次选择及原 queued 恢复使用同一控制判定。
已知 queued 的唯一原行可在准确绑定/授权/指纹仍一致时开始一次；未知 add/start 不重放。

通知要求 PMO 在原账本保留目标差距、关键路径影响、责任、最小解除动作和具体条件，
核查已有授权内安全路径。有实际工作才登记；无路径则记录合法等待。通知自身不批准
候选执行、环境探针、供应商调用、权限/费用/部署、合入或发布，也不重开已处理评论。

## 已核验完整验收的原事件指针（可选，当前未登记）

只有可信前台已经核验 OD-06 原独立上下文、**完整目标工程验收通过且无待满足条件、
无排除项**之后，才能在原 continuation-config 中人工登记可选
`goal_acceptance_receipt`。普通 SOURCE GO、单组件 GO、作者自测、公开 `reviewed=true`
或只有账号/模型名称均不得登记。候选不会从公开评论自动登记，也未修改当前配置。
这是一份 **trusted foreground attestation + unchanged original pointers**，不是
broker 自己重做工程验收或从自然语言证明独立性；错误的可信登记不在此解析器可防御的范围。

精确字段为：version=1、kind=`full_goal_engineering`、subject_sha、scope_sha256、
request/review（各含正整数 comment_id 与原完整正文 body_sha256）、
independence_evidence_ref（前台实际核验的既有独立上下文证据引用）。不新建任务库、
Store 接受状态、签名格式或独立验收标准。原 Issue #3 仍为事件账本。

scope_sha256 使用相同 canonical JSON/UTF-8/SHA256 方法，编码对象包含固定 repository、
acceptance_ref、task_basis_sha256、排序的 goal evidence_refs，以及按任务 id 排序的
criteria 数组（每行 id、wp_id、排序去重的原 acceptance criteria）。完整验收候选的
通知指纹也含此 scope；真实验收条件变化可触发新对账，HEAD/批次/时间仍不能续槽。

每次静默收口前，全分页重读 #3，复用原 poll 的角色/SHA/请求关联协议，核对两条原文
哈希、Owner 账号、Project Lead 请审及 Advisor 评审前缀、先后次序、原请求引用和唯一准确
受审 SHA。subject_sha 必须等于当前远端 HEAD，scope 必须匹配当前完整声明。
因此同一 acceptance_ref 的文件内容变化也会因 Git SHA 变化使旧验收失效；包括纯账本或
证据提交在内，任何后继 HEAD 均不会自动继承验收。缺失、变化或范围不符回到待验。

满足时只报告 `independent_acceptance_recorded`；`completion_verified=true` 的准确含义
是**可信前台登记的完整验收原事件在当前准确范围未变**，并输出此验证来源、原请求/
评审 ID 和受验 SHA。它不是本轮运行验收、自动 Store accepted、部署或合入授权。
当前没有这样的真实登记记录，实际候选不会凭现有非空 evidence_refs 进入此分支。

## 待执行验证

`candidate/test_goal_reconciliation.py.txt` 准备了 31 个 fake IPC 方法：有限 done 非
产品完成、无评论且零 Ready、合法等待、条件到期、语义去重、冷却、证据变化、
Owner/额度/事件优先级、过期任务不续权、原无进展限制、unknown/queued恢复及停用时诊断。
全部 NOT_RUN；其复用的既有测试 fixture 也未在本轮导入。
本次主要分支为首次待验通知、同事实重复轮询不重发、合成可信登记且准确事件后静默；
后者还含 scope、HEAD、原文修改与 source_go 登记类型的反例。合成登记不是实际产品验收。
COMPLETION-R1 追加 completed 首次待验及重复去重、Owner/public 停止、completed
不得启动一般 decomposition 三个方法；均为源码，未运行。

未来回归须显式修订旧 GoalTests 的两个旧语义预期：有限列表全 done 自动 completed、
以及缺少目标对账证据时全部 blocked 永不触发 PMO。新测试覆盖替代行为；旧行为测试
不能被直接计作新候选通过。其他授权、去重、未知结果和旧 v1 限制应继续全量回归。
自然周期唤醒、目标解阻后真实交付、两项连续独立验收、额度恢复、Lite/S15均未验收。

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
- complete 必须无缺口、有证据引用且原任务全部 accepted/closed；结果仍仅为
  `goal_declared_complete`、`completion_verified=false`，不代替真实独立验收。
- 普通 Ready 任务保持原优先级及两次无进展保护；本包不重置该保护，也不把一次
  PMO 对账当作任务执行完成。当前没有 Ready 才选择目标对账控制通知。

对账使用原 continuations/intent/queue/ACK 路径，purpose 明确为
`goal_reconciliation`，不是插入任务列表的 Ready 条目。需要现有 OD-10 goal grant
明确覆盖 WP-004、running 控制、既有会话空闲、无其他待处理队列/未知操作，且满足
原 Owner/额度/冷却检查。每个语义指纹全历史至多一次；ACK、换批次或改 HEAD 不能重发。
没有 goal grant 的旧有限预算不会因此续期。公开 control=completed 不自动唤醒对账。
已知 queued 的唯一原行可在准确绑定/授权/指纹仍一致时开始一次；未知 add/start 不重放。

通知要求 PMO 在原账本保留目标差距、关键路径影响、责任、最小解除动作和具体条件，
核查已有授权内安全路径。有实际工作才登记；无路径则记录合法等待。通知自身不批准
候选执行、环境探针、供应商调用、权限/费用/部署、合入或发布，也不重开已处理评论。

## 待执行验证

`candidate/test_goal_reconciliation.py.txt` 准备了 26 个 fake IPC 方法：有限 done 非
产品完成、无评论且零 Ready、合法等待、条件到期、语义去重、冷却、证据变化、
Owner/额度/事件优先级、过期任务不续权、原无进展限制、unknown/queued恢复及停用时诊断。
全部 NOT_RUN；其复用的既有测试 fixture 也未在本轮导入。

未来回归须显式修订旧 GoalTests 的两个旧语义预期：有限列表全 done 自动 completed、
以及缺少目标对账证据时全部 blocked 永不触发 PMO。新测试覆盖替代行为；旧行为测试
不能被直接计作新候选通过。其他授权、去重、未知结果和旧 v1 限制应继续全量回归。
自然周期唤醒、目标解阻后真实交付、两项连续独立验收、额度恢复、Lite/S15均未验收。

# EXP-ADVISOR-001：用项目自身运行发现协调盲点

| 登记项 | 值 |
|---|---|
| kind / version / status | Experience / 0.1.0 / candidate |
| owner | AI Coding Template V4 Project Lead（维护）；非作者与 Advisor 复核证据 |
| source WP | WP-402、WP-502；关联 #15、WP-303/S15 |
| artifact_ref / digest | 本文件；准确 SHA-256 见既有 [CASE_STUDY 候选登记](../../CASE_STUDY_SELF_HOSTING.md#12月5日独立-advisor-经验资产候选) |
| 适用条件 | 已有唯一任务权威、授权事件台账和独立评审职责的 AI 工程项目 |
| 验证证据 | 以下历史资料及未验项；来源完整性见 [manifest](source-manifest.json) |
| 复用记录 | 本次关联 Workflow/Prompt/Eval；未在新项目实例化 |
| 升级条件 | 在原验证 WP 中完成相关正反场景、非作者复核；规则变更后才可 standard |

## 问题、证据与根因

| 观察 | 来源及证据边界 | 可复用解释 |
|---|---|---|
| 15 次空轮询成功却未推进研发 | [7361995024](https://github.com/oowanghuan/ai-coding-template/issues/3#issuecomment-7361995024)，原案例及台账 §16 已保全；不是本次重跑 | 定时入口运行与任务授权、预算、成果是不同事实 |
| 交接协调和无关联主动意见被选择器漏选 | [7385149648](https://github.com/oowanghuan/ai-coding-template/issues/3#issuecomment-7385149648)，[原案例失效链](../../CASE_STUDY_SELF_HOSTING.md#事实与失效链) | 事件协议是接口，未知类型需要可见诊断；pending=0 不能证明都已处理 |
| 换机代码一致但通知/ACK 和写者状态不同 | [接管回执 7385680250](https://github.com/oowanghuan/ai-coding-template/issues/3#issuecomment-7385680250)，原案例记录本地核对结果 | 交接必须包含原请求、未知效果、通知及唯一写责任；Git 同步不足 |
| 自然任务状态脉冲产生两项有依赖成果 | [handoff](../lite-quality-handoff-20261204/README.md)、[CLI](../lite-quality-cli-20261204/README.md) | 有实际 Store/collector/Gate 正反证据；原脉冲有 busy/其他队列项及 Owner 对话，不能拼成“独立空闲启动、全程无人工干预” |
| 已有 broker 限定 GO，不代表完整产品通过 | [7401398106](https://github.com/oowanghuan/ai-coding-template/issues/3#issuecomment-7401398106)，原台账记录对应准确实现 | 源码审查、部署及实际调度分别取证；限定 GO 不扩展授权 |
| 有限集合耗尽，整体目标仍未完成 | 来源 Advisor 引用 [7413256858](https://github.com/oowanghuan/ai-coding-template/issues/3#issuecomment-7413256858) 的 7 done / 4 blocked；[第二阶段 P0](https://github.com/oowanghuan/ai-coding-template/issues/15#issuecomment-7425162845) | 这是带日期的有限集合观察，不是当前全项目百分比；零 ready 后还须对账最终验收缺口 |
| 原隔离检查不足，换机后候选执行暂停 | [实际环境反例](../console-attention-20261204/README.md)、[B1 失败及清理](../m5-preflight-20261204/README.md) | 不能用多写规范、重复旧测试或降低隔离来绕过真实技术依赖；停止也是有责任和解除条件的状态 |

这些资料支持“读取评论不足以承担交付责任”这一候选解释，不支持“系统已经全自主交付”。既有设计曾包含任务准入，具体失效在运行合同、部署及闭环未完整落实，不能写成项目从未设计任何规则。

## 改进如何互相约束

评论驱动负责接收新决定和评审；任务状态驱动在无新评论时寻找已有授权的可执行工作；目标对账在有限队列结束或全部阻塞时检查验收差距、关键路径和安全可行的后继。第三步不是生成任务的无限循环：没有合法可执行路径时保留阻塞证据、责任人、最小裁定和再检查条件。

独立 Advisor 按 [Workflow](workflow.md) 检查这些责任是否兑现。PMO 仍负责规划和执行；Advisor 的建议、GO 和主动巡检不是派单权或 Owner 批准。重复实例、重复发布、未知操作换 ID 都会破坏该边界。

未来复用的是 [参数化建设方法](prompt.md)，而不是照抄 V4 的分支、Issue、授权编号或 12 月 5 日交期。任何新项目必须重新核对身份、资源、平台能力和实际运行证据。

## 仍待证实

完整新版云端 Prompt 是否按每个要求真实执行、实际小时轮次是否稳定不重复、自然空闲唤醒、两个真实依赖任务无人干预连续交付、真实额度耗尽和有效授权内恢复、完整 Lite/S15，仍需 [Eval](eval.md) 中各自的证据。历史范围受限的组件或合成通过不能补齐它们。

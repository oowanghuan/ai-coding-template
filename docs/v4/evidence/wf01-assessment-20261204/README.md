# WF-01：资源契约与两节点方案评估

受审提案：`0161e874e8b3b06ea341337712445a0d70482032`，对照基线
`bd7393f76120743f2f90d5affe964396cadc8799`。作者Project Lead `/root`；
`/root/native_readiness`只读核实源码事实，`/root/independent_issue15`独立架构复核。

方案落在既有[架构§16](../../V4_ARCHITECTURE.md#16-wf-01共享执行资源契约评估提案未实施)、
[节点规程§7](../../NODE_ONBOARDING.md#7-wf-01两节点最小就绪顺序提案现场未执行)和
[WF-01验收矩阵](../../V4_ACCEPTANCE_PLAN.md#wf-01两节点与资源契约验收提案)。
明确实际Host/Worker/Session/Assignment与Device、执行槽、Browser Profile、Account、
Tool实例的缺口；原子资源占用、身份别名、未知写者、跨项目边界、Runtime/Coding/
业务验收分层、版本迁移及两节点准入均为提案，没有新增Schema或运行接口。

独立初审对 `5939c86bfd5d6a9e24271e174f63490638ed3d72` 提出WF01-R1：旧写者或
写入结果未知时，不能以切换人工模式建立单写。修订明确停止新认领/许可/切主，
只读或人工对账/隔离；确认旧写者失权且unknown结清后才恢复人工/自动调度。
非作者核对准确修订、16个Git输入和14项文档检查后给出**proposal GO**。
原REVISE、修订差异和最终结论见[独立报告](independent/README.md)。

验证仅源码只读对照、文档链接及差异检查，**不是14项运行测试**。11个两节点/资源
验收场景全部not_run；本轮无模型供应商任务、B探针、候选运行、部署或外部业务操作。
方案GO不授予OD-02、新节点范围、账号操作、预算、main合入或发布。

[第三个自然任务投递](natural-pulse.json)：05:55原周期读164条/pending0，所有ID/
正文与前次完整缓存一致，从bd7393f原台账选择唯一Ready的本评估项；05:55:26模型
实际收到后ACK。原记录queued / other queue entries take precedence，不证明
broker精确空闲启动；本轮成果是文档方案，不增加产品代码交付或物理节点验收数量。
ACK保持completed=false，完成记录在原工作包台账，不另建状态库。

本有限评估项完成，后续实施尚未批准/准入；OD-02及两节点具体范围由Owner裁定，
精确原生launcher与停止/恢复边界由Lead及独立Reviewer补证。当前有限队列其余
三项仍blocked，不补造Ready或重置预算维持激活，原轮询继续检查真实状态与新意见。

## 后续 Advisor 静态结论

[7403598144](https://github.com/oowanghuan/ai-coding-template/issues/3#issuecomment-7403598144)
对准确 `0161e874e8b3b06ea341337712445a0d70482032` 给方案限定GO，关闭设计层WF01-R1。
Advisor未执行代码或访问节点；本目录原检查数量和11类not_run不变。原通知实际收到
并ACK后，由[Project Lead回执7403724731](https://github.com/oowanghuan/ai-coding-template/issues/3#issuecomment-7403724731)
完成处理。OD-02、两节点范围与实际执行域准入仍待分别解决，未据此部署或新增复跑。

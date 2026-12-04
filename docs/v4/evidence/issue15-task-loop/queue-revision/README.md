# 独立复跑发现队列编辑缺口及修订提升

Owner批准OD-11后，非作者子代理实际执行了独立源码检查与A01测试。
[首轮独立报告](independent-before/README.md)针对eb15be6：144已有方法通过，
10个新增探针中2失败，发现通知同轮启动只核对队列ID而未核对client ID与正文。
原生queue/update确实允许同一ID修改正文；不是实际生产误启动的观测。

修订准确实现为`0e54bade5e82001127fcd5ff6f80fac43cc6f841`，通知和两处续做start
均在额度及其他读取之后重新核验唯一队列ID、client ID和输入指纹，再复读本地绑定。
独立复跑重新冻结新SHA：**155已有方法、15独立探针、38旧断言、9隔离检查全过**，
14项Git源输入不变，exit0。新增探针覆盖通知/目标续做/旧批次在额度读取期间编辑
队列正文。作者同版本155方法亦通过，原始日志保留。[独立最终GO](independent-final/README.md)
限单写broker和原锁约定下的准确三文件固定提升，不签任意外部队列并发编辑原子性。
原生start没有输入CAS字段，最终读取与start间的跨系统原子性并未实现。

2026-12-04 04:08:51 UTC，Project Lead依据OD-10/11及本次非作者准确源码/工程GO，
在原poll.lock内提升三个固定副本。保全90份历史operation/通知/续做及ACK字节，绑定、
旧预算未变；同锁内完成新→旧→新文件哈希回退核验。[操作证据](fixed-file-promotion.json)
明确这只是固定文件回退，不是运行中崩溃/重启恢复演练。没有手工kick或调用poll。

Advisor7389971928仅签过旧eb15be6；本次不扩大该结论。新版本提升依据为OD-11独立
执行者对新SHA的源码检查和工程复跑GO，另在#3向Advisor提交准确新版本与运行证据。
04:10 UTC首个[新版本自然周期](first-natural-task-inspection.json)读取150条、pending0，
观察到真实工作包ready且激活阻塞为空；因当前Lead会话active而deferred且无队列写入。
这是自然任务检查与忙碌保护，不是无人干预的任务执行/交付。无新评论真实连续交付、
真实额度恢复与完整Lite验收仍待完成。
所有测试为fake RPC，宿主候选导入、真实native/provider调用均0。

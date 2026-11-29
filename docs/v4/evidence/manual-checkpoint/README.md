# WP-302：普通检查点不阻塞同池 Worker

Owner 在重启恢复后指示继续，本轮在既有 OD-09 范围内修复普通 checkpoint
入口的锁竞争。没有重新处理已关闭的 Advisor7248197513；该旧 GO 只覆盖原生
调用终态保全，本次是原先明确未覆盖的 `handoff.checkpoint` 路径。

实现提交：`1165d1eb10c3fc813ff153517d7bcfa8562107a8`。作者运行的隔离测试，
不是非作者执行或独立工程验收。输入绑定见 [SOURCE-BINDING.json](SOURCE-BINDING.json)，
最终汇总见 [SUMMARY.json](SUMMARY.json)。

## 缺陷与改动

旧普通 checkpoint 持有 Store 执行权锁完成 Git 读取及文件复制。在同一 Store
启动另一额度组的固定真实 Python Worker，注入 3.2 秒采集延迟，旧版 Worker
实际被 `authority_check_timeout` 停止：1 项测试失败、退出 1。
记录：[原始反例输出](before/stdout.log)、[断言](before/stderr.log)。没有模型调用。

现为短锁读取相关元数据 → 锁外采集 → 短锁重读、比对后提交。只更新当前工作区、
Assignment、工作包的检查点引用并追加新记录；保留其他 Worker 的心跳、操作和
资源状态。比较包括契约、权限、租约、资源组、启动记录和当前检查点身份，提交
仍按当时时间验证协议；不缓存授权，不放宽 2 秒监督有效期。

同一任务状态变化时拒绝陈旧提交，已生成产物保留供对账。两个并发采集只提交
一个当前引用，另一个冲突并保留产物。该 API 原本没有 operation ID，本次没有
新增自动重试或幂等恢复协议；结果未知时先对账，不能无限自动重做检查点。

## 验证及证据边界

最终新增 9 项针对性测试全部通过：慢采集下独立 Worker 保持 running；文件工作
仍阻塞时真实额度撤权，主进程以 `authority_revoked` 停止（本轮约 0.619 秒，
原测试上限仍 5 秒）；无关心跳/操作不丢失；本 Worker 禁用、契约改变、真实
启动和租期到期拒绝陈旧提交；并发两次采集只发布一个引用；晚到字节不能作为
当前文件或写者停止证据。见 [targeted/stdout.log](targeted/stdout.log)。

首轮 6 项通过后新增反例；中间一次夹具在已持锁时调用再次取锁的 inspect，
被人工中断。改为夹具锁内 `_read` 后最终 9 项通过。中断的源码、输出和
KeyboardInterrupt 结果完整保留在 [fixture-interrupted](fixture-interrupted/result.json)，
不算产品失败或通过。最终回归另跑已有保全、运行监督、Store 接线、手工接管及
prepared 恢复用例，共 75 项通过；与新增 9 项互不重叠，最终合计 84 项，
0 失败/异常/跳过，两组均退出 0；49 份不同输入绑定实现提交。不把中间 6 项
或历史运行累加。

所有候选代码都在原 A01 外层沙盒内执行，沿用固定宿主取证外壳、冻结源码副本、
无凭据环境和网络禁止；每轮 9 项边界检查。取证器使用已核对的 framework Python，
没有导入宿主候选模块。原始证据直接落在既有 Broker 的
`wp302-evidence/manual-checkpoint/`，不只依赖重启会消失的临时目录。
公开脱敏副本及双哈希见 [FILE-MANIFEST.json](FILE-MANIFEST.json)，不是安装包。

本次仅解除普通检查点**采集**持有共享锁的问题。普通 checkpoint 仍可观察正在
写入的工作区，快照不是全文件系统原子视图，不等于最终字节或写者已停止；同任务
心跳/租约变化也会保守冲突。没有启用定期采集服务、实现完整 writer-stop、放行
未知外部效果、恢复真实 CLI 或形成一次有效产品交付。restore、confirm_stopped、
claim-time 文件验证仍有原锁行为，不能宣称所有恢复路径已无阻塞。

自动续做仍累计 7/8、原截止时间已过；本轮是 Owner 前台继续指令，没有自动激活、
供应商任务、新费用、main 合入或发布。独立评审和非作者执行仍待补。

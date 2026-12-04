# WP-302：持久启动前取消的恢复

准确实现：`734be77eed7aabc3dc270a5f78392e9e91b341e4`。实现者`/root/wp302_recovery`，
独立验证者`/root/independent_issue15`，Project Lead负责集成。没有使用同一实现者代签。

原行为：共享启动预留已持久化，但第二次授权检查在Popen前拒绝时只保存泛化unknown，
即使确定没有启动任务进程，也缺少可供恢复控制器核对的可信证据。
现在只有该准确分支写入启动前取消回执；显式CancelledLaunchObserver核对受保护日志、
完整身份和唯一不可重置共享预留，供既有保全/fencing/恢复事务消费。不接受调用者
自报“已停止”，不为Popen异常、旧unknown或主进程退出生成同样证明。

作者专项8方法与完整218方法通过，10项A01检查、112依赖及65源输入冻结核验通过。
[作者源码绑定](author-input-binding.json)绑定准确实现；首次误拦Git的夹具失败保留。
[独立报告](independent/README.md)给出限定GO：完整218+8探针通过；最终聚焦8+9探针
通过，两轮重叠不相加。独立夹具输入失败亦保留。实证原unknown保全、失败写入后恢复、
禁止换ID重启、更高token、tracked/untracked文件恢复及一次逻辑交付，accepted仍false。

本范围仅证明该invocation从未spawn的空执行域。真实CLI启动后的全部写者停止、
外部副作用对账、真实额度恢复与完整Lite仍未验证；没有provider/容器/native IPC调用。
候选执行均在无凭据A01中；普通接入方须明确装配该可信观察器，不默认收养旧记录。

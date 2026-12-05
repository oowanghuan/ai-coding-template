# WP-302：停机确认的文件核验不再占用共享锁

实现提交 `de14c8628b0fb69648c90a07b49da3153538a615`。本轮只修改
`handoff.confirm_stopped`，不是重开普通checkpoint采集或调用终态保全的已关闭
整改，也没有宣称解决restore/claim的全部长锁问题。

## 复现与实现

同Store中，A的真实固定子进程已经退出并有文件检查点，C仍在受监督运行。
给A的最终检查点核验注入3.2秒延迟，旧版持有共享权限锁，C实际因
`authority_check_timeout`停止。[旧版](before/stdout.log)：1反例失败，exit1。

现在短锁固定相关执行权/检查点元数据，锁外验证最终快照与真实工作目录，再短锁
重读并比较相关元数据、重新观察owned进程组后，只合并当前工作区的停机状态。
其他Worker的心跳、操作和额度变化保留。当前Worker禁用、新检查点、新unknown、
并发停机提交等变化拒绝陈旧结果；不会用旧Store副本覆盖最新权威。

原进程组检查、最后字节、Git HEAD、路径/链接/类型校验仍有效。单机合作监督器
必须保持已停工作区没有其他授权写者；权限锁本来就不锁住文件系统，不能由这次
改动推导对恶意同账号文件写入的防护。claim/restore仍会重新核验实际内容。

## 取证结果

[针对性9项](targeted/stdout.log)全部通过，0失败/异常/跳过，exit0：慢核验时C
保持running；C心跳/操作不丢；A禁用、新检查点/unknown阻止陈旧提交；两个并发
确认只提交一个结果；迟到字节被拒；提交前重查进程组。核验仍阻塞时对C真实
额度撤权，主进程约0.328秒停止，`writer_stop_confirmed=false`如实保留，原2秒
监督有效期及5秒测试界限未改变。

[恢复/保全/运行控制回归](regression/stderr.log)84项通过（559.276秒），0失败/异常/跳过，exit0。
与针对性9项不重叠，最终共93项；[SUMMARY](SUMMARY.json)不累计修复前失败轮。
准确输入通过[逐blob绑定](targeted/commit-binding.json)对应实现提交。全部为作者
A01隔离运行，每轮9项边界检查；真实供应商调用0。原始证据在既有broker的
`wp302-evidence/stopped-validation/`，公开脱敏副本与原件指纹分别记录。

## 未包含的能力

[Advisor7301900867](https://github.com/oowanghuan/ai-coding-template/issues/3#issuecomment-7301900867)
已对 `dfe6bebc15e333ebc72c90472e2e815c5203a52b` 给停机核验限定源码GO；未执行候选代码，
非作者执行仍待完成。没有改变操作ID协议；未知提交结果先对账，
不能盲目重试。未建立通用进程树停止证明、周期采集服务、真实供应商接管或完整
Alpha。restore/claim仍有原来的文件工作锁行为；下一轮按风险继续收口。

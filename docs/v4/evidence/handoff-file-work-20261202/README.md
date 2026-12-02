# WP-302：claim / dispatch / restore 文件工作不占共享权限锁

实现提交：36ee99a1d715ff8237ce4dce8b184a3cfadbe0a9。上轮6940b176的broker缩进GO不覆盖本轮产品改动。

## 问题与修复

旧版同Store内已有A的最终文件检查点，C是仍在运行的独立固定子进程。
对claim、dispatch-next及prepare_handoff的文件核验/恢复分别注入3.2秒延迟，
三个反例均使C因authority_check_timeout误停，旧版3项全部失败。

claim和dispatch-next现以短锁读取权威，锁外在分离副本内校验文件及计算认领，
提交前重读完整状态指纹与expected_revision，保留严格CAS冲突语义；同operation
重放已有receipt，不同operation不能双提交。真实时间前进后再校验Worker心跳、
授权及租约；不延长监督器原2秒期限或偷偷续租。无关并发写入会使claim保守冲突，
须读回对账，不能用旧副本覆盖新操作。

restore在prepare之前取得单目标非阻塞文件锁，短锁持久化creating意图后，
将扫描、快照恢复、Git读取、目的文件写入及末次旧目录校验移至共享锁外。
末次短锁重核当前凭据、目标与来源两侧的相关状态及当前时间，只合并目标恢复结果，
保留无关Worker更新。失败保留creating/unknown与恢复成果，不能变prepared，
同operation自动重试仍被拒绝。锁文件永久保留inode，不作为新权威状态源；
只提供单机合作进程互斥，不证明恶意同账号写者或跨机隔离。

## 验证与可复查输入

[专项记录](targeted/stdout.log)：16项通过，0失败/异常/跳过。覆盖三个慢路径、
撤权在文件工作仍阻塞时及时停止、并发claim/重放、同revision篡改、恢复目标互斥
（含实际第二进程flock检查）、相关状态变化、恢复失败保全、心跳和租约随时间失效。
claim/restore期间实际撤权分别约0.275/0.584秒停止主进程；这不是全进程树停止证明。

回归164项Adapter通过；另169项生命周期/本地/恢复用例166通过、3因嵌套Seatbelt限制跳过，0失败/异常。与专项16互不重叠，最终349项中346通过、3跳过。首次回归外壳漏冻结CLI入口及子进程PYTHONPATH，产生4条失败、5条异常记录（含子例）；原始失败轮保留。只修正外壳后完整重跑该组，产品/测试字节未变。

各轮输入、命令、退出码及日志见[SUMMARY](SUMMARY.json)。修复前3失败、初版修复后
3通过与最终16专项不累加。准确源码/测试/Schema/资产通过commit-binding.json逐blob
绑定实现提交；运行时HEAD是先前文档提交，不能只凭HEAD误认受测输入。

本机先将已有冻结依赖112文件逐个对照旧轮原始manifest，未安装或下载依赖；
仅标准库宿主外壳负责冻结与启动，不导入候选。候选在macOS Seatbelt内使用只读T、
可写C、白名单环境，无宿主认证/发布权限及网络；每轮10项边界检查全部成立，
包含拒绝读取其他进程信息。原始记录在原broker持久目录
`wp302-evidence/restore-claim-20261202/`；公开副本替换本机私有绝对路径，
原始文件指纹与脱敏副本指纹分别保存。外壳为作者编排，非独立launcher准入。

## 当前边界

全部为作者隔离fixture实跑，真实供应商调用0。
[Advisor7339912076](https://github.com/oowanghuan/ai-coding-template/issues/3#issuecomment-7339912076)
已对`32752eb0d95a70fb1126940b4505f164b0852fab`给出三慢路径限定独立静态GO，
关闭共享锁误停源码问题；未执行候选，非作者实跑仍待完成。
不证明全部写者停止、unknown外部效果对账、真实双供应商接管或完整Lite Alpha。
不部署broker，不恢复轮询/自动续做，不改变原7/8且已到期的预算，不合main或发布。
下一步继续WP-302全写者停止/unknown与WP-301执行边界；不重复请审本次已关闭意见。

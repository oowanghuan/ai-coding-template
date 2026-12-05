# #15 独立 A01 验证：eb15be6

执行者：`/root/independent_issue15`，非作者独立子代理。Owner明确批准A方案后由
Project Lead分配；本上下文未编写或修改受测实现，也未提交、发布或部署。完整受测
SHA为`eb15be6364f9362e0cd1352c46c918249cff2a5b`，从不可变Git对象冻结14项源码/
测试/任务片段，不使用随后变化的工作树。执行时间及输入哈希见SUMMARY/result。

**结论：REVISE，不建议提升三文件候选。** 作者原有144方法由本上下文实际复跑，
全部通过、0跳过；38项旧断言和9项A01隔离检查通过。独立新增10个探针，8通过、
2失败，无异常/跳过。进程退出1，冻结输入与受测Git对象未变。

阻断缺陷：`session_delivery.py`同轮通知add→start路径只核对队列ID，不核对返回行的
`clientUserMessageId`及输入指纹。探针在add后保持队列ID但替换输入或client ID，
两例均实际观察到`thread/queue/add`一次、`thread/queue/start`一次，队列被消费。
预期应保全queued事件并拒绝启动。下轮通知恢复已有完整检查，续做也有同类检查。
错误位置为受测源码247–252行；失败原件见stderr.log与probes.py。

已读取本机此前生成的0.173.0原生schema：ThreadQueueUpdateParams可按同一
queuedSubmissionId替换input，说明正文变化属于接口允许的情况；client ID变化则是
附加的响应完整性负例。没有调用真实native IPC。建议在公共通知start分支核对原始
client ID与输入指纹，尽量在额度读取后复读队列；原生start没有输入CAS字段，不能
将有限前置复查表述为无条件跨系统原子性。

其余独立探针验证：add后额度读取异常保全并恢复原身份一次；恢复时cwd改绑拒绝；
目标和旧有限批次在额度检查后Owner暂停、绑定文件移除、恢复队列正文变化均不启动。
既有矩阵在本上下文覆盖false/null、入队后额度丢失、恢复原事件一次、三处停用/改绑、
未知start只对账。实际累计调用见write-call-observations，不把多场景计数当真实调用。

A01运行使用新T/C域：默认拒绝，候选仅能写C，不能读宿主私有目录、联网、写T或
借hardlink覆盖受信输入；环境无认证变量，独立HOME/TMPDIR，Python `-I -B -S`。
宿主只执行本上下文审阅的标准库冻结/启动器，不导入候选。报告不签认真实额度变化、
自然周期、生产部署回退、供应商执行或完整Lite。

原始证据持久保全于独立私有目录；公开副本仅替换机器路径。FILE-MANIFEST区分
原始与公开哈希，不能用原始控制文件哈希直接验证脱敏文本。harness.py.txt与
probes.py是审阅材料，不授权在带凭据宿主导入运行。

# 本机连接桥与原请求持久化：源码交付

准确源码：`b7493558cde020ac1ba5ff6f486f4c0d2e660faf`，源码基线
`05370993004ddbcbcce8d67b99c2d9a05eb2dcfd`。本次由Owner前台明确“你抓紧干啊”
恢复研发，在原OD-09/10/11内分文件实施，不计自然无人干预交付。

## 实际交付

- **原请求持久化**：ConsoleBootstrap 持有项目树外固定私有证据目录的生命周期锁，
  将 ConsoleFlow 原输入、尝试事实按版本保存；文件/目录 fsync及回读通过才返回True。
  恢复校验绑定、完整hash链与最新head，拒绝缺序列、未知尾部、链接和不匹配回执。
  fresh不能覆盖历史；fork/关闭实例不能继续调用。没有新增任务/审批PMO权威。
- **受限运输**：ConsoleTransport 固定项目控制器、精确127.0.0.1 origin与Host、
  同源Origin和随机capability的Bearer头；没有CORS或通用RPC。只暴露五个原动作，
  浏览器不能提供actor/root/命令/原批准/pins。严格JSON/重复键/字段与公用投影校验。
- **服务源码**：ConsoleServer仅提供未来准确启动器显式调用的本机绑定API，无自动
  启动/登录/打开页面。请求行2KiB、头总16KiB/64行、正文128KiB；socket读取用绝对
  剩余期限，总读取5秒，不冒充controller处理的硬时限。拒绝TE/CL歧义、压缩body、
  Expect/Upgrade、重复/折叠头；连接关闭，不记录token/请求/内部异常。
- **页面接线**：固定资源装载只为服务版index增加local-bridge.js，并同时将meta
  CSP改self以匹配HTTP CSP；原静态页保持none和未连接。浏览器先清除fragment再
  使用闭包capability，固定同源POST，不带cookies/重定向/重试/浏览器持久存储。
  响应流有大小上限，丢失写响应保留原句柄，先对账，不重发原操作。
- **不混淆未知效果**：内部mutation_possible仅告知包装层是否进入了controller变更，
  不发送给浏览器。取消GET或拒绝请求响应不锁任务；可能变更的响应丢失才限制写入。
  transport未知后的查询保守投影为需对账/不可写，但不修改Store事实。

## 审查与验证范围

后端bootstrap由既有native_readiness实现，transport由wp302_recovery实现，
服务/页面接线由Project Lead实现；independent_issue15非作者只读审查准确源码。
[准确独立报告](independent/REPORT.md)；[作者10文件输入与结构检查](source-check.json)。
早审R1收紧为请求读取总期限及预读header总预算；R2区分真正变更与静态/拒绝响应
丢失。相关旧源码观察/修订轨迹保全，不把静态推断写成运行反例通过。

准备15个bootstrap测试方法、16个transport方法、10个server方法、9个client桥检查；
**全部not_run**。新增wrapper只是调用入口，不另算一组通过数。server测试源包含
真实合成Store→HTTP→草拟/登记→关闭→恢复，但未执行；JS使用fetch/history夹具，
也没有真实浏览器。QuickJS ASCII TextDecoder夹具不验证浏览器Unicode解码。
本轮只有标准库AST/文件hash及Git对象/whitespace检查；候选import、产品Python行为、
JS/JS解析器、浏览器、服务、容器、供应商调用均为0。

## 限制与后继

flock仅约束同机同artifact目录的合作控制器，不排除绕过者、其他目录/机器、恶意
同UID或原生Worker。完整一致历史被恶意替换也不由hash链证明不存在。可信调用方
仍须保护准确代码/资产与证据目录、确认唯一controller并在服务整个生命周期持锁；
原Store CAS和真实执行域的全部写者停止条件仍保留。此处没有部署或安装任何服务。

当前没有运行URL、真实前端联通或完整Lite/S15结果。M5原A01及一次B失败保持；
准确运行域/启动器必须独立准入后才能实际执行。额外B2诊断仅另行准备具体方案，
不属于此源码GO，不沿用已耗尽的一次容器许可。原12月5日18:00 UTC+7目标和12:00
检查点保持实质风险，不能用本源码交付代替可操作完整流程。

原任务台账已登记依赖本桥的“成果/质量只读展示源码”后继，继续绑定原task、operation
和已有export/quality格式，不伪造签名/Store accepted。候选运行阻塞不能扩大为所有
源码工作停止；后继是否eligible以准确源码评审和公开台账为准，不制造进展换脉冲。

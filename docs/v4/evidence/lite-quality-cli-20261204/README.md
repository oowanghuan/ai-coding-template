# WP-303：原请求绑定的质量 CLI

准确实现 `fa97be611f81ac6d9752ddc402f5936ddc40ad0f`。作者
`/root/native_readiness`，非作者 `/root/independent_issue15`，Project Lead集成。
既有 `scripts/v4_lite.py` 新增 `prepare-quality`，复用已验的质量衔接helper，
不修改collector、Gate或Store协议。[使用说明](../../LITE_QUALITY_CLI.md)。

命令要求保留原登记、授权、提交的operation ID及完整payload，重新核对当前Store，
并要求冻结capsule的binding/文档字节与当前交付相同。独立给定oracle及受信调用方
提供的四项pin进入原 `quality-plan/1`；输出不包含独立评审身份或审批。原输入文件
与其评审引用须另行冻结保存，命令不补造授权、签名或Store验收。

作者6项实际CLI方法通过；两条真实临时Store任务分别完成登记/授权/固定合成子进程/
提交释放、CLI export、真实Git capsule、CLI prepare、原collector及A01 Gate。
正确内容passed，内容错误但合法提交的文档failed；另2项原Gate拒绝检查为fixture。
三阶段共30项A01检查、两collector子进程共10项检查通过。85源码输入逐Git blob
绑定准确提交，112依赖固定，输入及authority不变。见[作者记录](author/README.md)。

非作者独立冻结准确提交，6项原测试、6项独立反例通过；再次实跑两条完整CLI链。
正向passed、错误内容failed，另一次required-skip没有启动候选子进程且Gate失败。
9项Gate检查覆盖真实positive/negative/skip及错误pin、未登记run、unknown、
改oracle、旧revision、伪pass；其中数据篡改反例是内存注入，不是实际崩溃恢复。
两次A01各84源码/112依赖、10隔离检查通过，输入不变。
独立新增反例包括过期授权、导出后authority变化、首次helper后authority变化、
链接/非有限JSON、重复CLI及prepare阶段零spawn/零写入。
见[独立结论及原件](independent/README.md)。

Root另逐项核对作者85、非作者两组各84个输入与准确提交Git blob，均一致。
固定collector仍为 `f4ad7874c7dc9415f4dc0d1d26f2d4d095b42ef7580b786152f0886452d9ab6f`。
宿主只运行stdlib编排/保全及该已审collector；候选CLI/helper/Gate只在A01执行。
公开副本的脱敏hash与私有原件hash分列，脱敏路径不能当作原运行可复验的哈希对象。

## 第二个自然任务脉冲

[运行投影](natural-pulse.json)：05:10 UTC原日历轮读取160条/pending0，与04:45
完整缓存逐条ID和正文相同；c45c32d原台账中quality-handoff已done，quality-cli
唯一ready。05:10:13入队，05:13:10模型实际收到后ACK，随后产生本实现和独立验收。
原理由是 `other queue entries take precedence`，没有broker空闲start证明。

两项依赖开发均已有自然状态选择、模型接收、代码和独立组件验收；第二项没有新
GitHub评论触发。期间Owner在本会话询问页面、机器和设计，因此不能把这段观察
称为完全无人交互的空闲实验。Lead未手工kick/poll是操作声明，不是独立OS审计。
ACK的completed=false保留，完成事实写入原工作包台账。#15精确空闲启动、无人
干预持续交付、真实额度恢复及剩余S15仍待验，不能关闭#15或声称完整Lite。

本有限CLI项限定GO并完成；Store仍accepted=false。真实供应商、双CLI、中断后
全部写者停止及真实跨机未验。没有执行B探针、放宽权限、添加费用、合main或发布。

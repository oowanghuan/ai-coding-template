# WP-303：通用文档交付导出

准确实现`9c10b0296610a7bb12e601c0139e5dbf4cb54756`，作者`/root/native_readiness`，
独立验证者`/root/independent_issue15`，Project Lead集成。新增framework/lite/delivery.py
及scripts/v4_lite.py export-delivery，替代首任务到取证链只能消费硬编码旧样例的缺口。

调用者提供原登记、授权、提交请求和operation ID；导出核验既有Store的intent hash、
当前grant、任务定义、执行令牌、已释放assignment、提交及实际文件字节，返回已有
worker-delivery-binding/1和交付字节。不创建新状态权威，不签认、不启动供应商、不改
Store验收状态。当前范围限已完成的合成文档任务，external/native不自动准入。

作者A01 8方法通过，10隔离检查、76输入绑定准确实现，见[输入绑定](author/commit-binding.json)。
[非作者报告](independent/README.md)给出限定GO：原8方法+新增12探针通过，10隔离检查、
76 Git对象源输入、112依赖不变，exit0。实际CLI导出被现有make_quality_subject消费，
生成独立真实Git capsule；它不是执行collector/Gate或获得独立工程签认。

独立实证了快照限度：最后一次artifact观察之后活文件仍可被另一个写者改变，导出
保留正确的原提交字节；因此这是协作式观察，不是OS写封闭或返回时活文件未变保证。
独立collector必须冻结返回字节与binding，再使用独立指定的验收预期，不能从提交
内容反向生成“正确答案”。通用quality-plan/Gate衔接是下一个真实待开发切片。

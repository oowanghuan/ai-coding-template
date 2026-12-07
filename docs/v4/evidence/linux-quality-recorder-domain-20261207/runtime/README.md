# 固定编排与输出路由：20项独立实测

准确候选源 `9929efb1d264992f75299426b965f380d6430e14` 不变，冻结时HEAD为
`ef6a2e9e807b8d166a198ff59940a0e362d00787`。作者轮次由Project Lead运行；
非作者 `/root/independent_issue15` 先核对作者结果，再独立运行预留槽。
**两轮各20/20，零失败、错误、跳过或意外结果**，不是40种不同测试。

| 轮次 | UTC 实际时间 | 结果 | 原journal SHA256 |
|---|---|---|---|
| author | 03:15:32.132799–03:15:34.050599 | 20/20，原资源清理通过 | `df68a0be5c010cc13f419f240531682d70632a4d4b1dd79599913ac6538f480f` |
| independent | 03:16:34.993709–03:16:36.714198 | 20/20，原资源清理通过 | `ddd4e48f8a7487031b4a5cf628a783bf6f0e21ebdbc0e784e8e27d862a1e73af` |

12项编排检查使用模拟进程、daemon与时钟；8项路由检查实际调用既有collector的
exclusive/fsync文件写入函数，覆盖顺序、重复、第三路径拒绝和部分失败保留。
候选真实子进程尝试为0。没有执行bootstrap、recorder CLI、checker、case容器、
collector完整管线或Gate，也没有访问原网站或卷。

每轮实际47项预检通过，118个既有缓存依赖文件及版本核对一致，10个冻结输入未变。
此套方法只依赖stdlib，118项核对不表示这些包全部被导入。运行环境为Linux/aarch64、
Python3.12.3，UID/GID65534；Docker原始配置确认readonly、network-none、无host挂载/端口、
cap-drop ALL、no-new-privileges，1CPU/512MiB/64PID。原哨兵拒写的errno为EACCES，
不能单靠这个errno归因于readonly；容器配置及其余观察分开保留。

每轮20个外层daemon步骤均有返回，40份原始stdout/stderr保全。原seed始终未启动，
测试容器停止且PID0；容器/seed删除响应、派生镜像Deleted响应与原身份一致，内层临时文件
清理也通过，无unknown。该结论来自保留的有限观察，不是永久不存在的承诺。

## 准确绑定与原件

- Controller：`ec8e4c19ca11090f5332c372bf055f4cac5282bff61fe008d565fabe89ca6d77`
- 10输入manifest：`c9389b37773e4551f993ee8881eb7349f16e16668891638f0174a23f38b9c1f2`
- [执行前独立审查](independent-review/REPORT.md)在任何候选导入之前完成。
- [作者原始结果](author-run/12.stdout.log)与[非作者报告](independent-final/REPORT.md)保留方法级结果、原始输出和清理证据。
- 作者公开文件为原字节；非作者公开副本仅脱敏账户home前缀，[原/公开哈希映射](independent-final/RAW-PUBLIC-HASHES.json)明确区分。临时测试夹具已清理，不冒称可复用的真实Store/recorder回执。

没有安装、拉镜像、改变权限、host promote、调用供应商或启动新模型会话。原失败M5/B1、
此前64/65失败与65项修订验证均保持原状态，没有重跑或改写。

## 下一有限项

[准确bootstrap运行意向](NEXT-BOOTSTRAP-INTENT.json)固定原run/case、22输入、controller/helper哈希
及11个输出。它是不可激活的准备记录，runtime-review/config pins仍为空。
后继必须先检查原phase/T/journal是否未用、有无unknown，并独立审核准确宿主控制器副本与隔离边界。
之后仅一次bootstrap真实生成Linux capsule/Git对象和Python观察，外部复核原始输出及清理。
不得进入prepare的900秒窗口、真实recorder/checker/case或生成最终plan/trust；本20项通过不替代该准入。

[03:10自然脉冲](pulse/README.md)在243条评论未变时选中本项；模型ACK后产生实际双轮验证。
broker仍为busy/queued/no start，完整工程交付、额度恢复和Lite/S15未验，#15继续开放。

# WP-302 原保全回执绑定修正（2026-12-03，新加坡）

处理[Advisor7350762138](https://github.com/oowanghuan/ai-coding-template/issues/3#issuecomment-7350762138)
对`a2c66959492748e27d37984dda4233ba0e6b6811`的REVISE。
实现`6e21843d5838e0515cd845dc4b08a54cd455f34b`，新版本独立复核待回，非作者执行待补。
完整受审交付`f9e3490f7516895f3169b3eb00bb147496b06918`的整改/复核请求为
[7352599043](https://github.com/oowanghuan/ai-coding-template/issues/3#issuecomment-7352599043)。
此链接回填不改变受审代码和冻结测试输入。

反例在A01隔离中复现：先保全得到A，再用普通checkpoint生成事项不同的B。
旧恢复入口只要求保全集合非空，B虽没有原保全回执仍能通过，测试1项失败。
这是实际作者复现；Advisor原结论为独立静态推断，未独立执行。

修正首次观察之前的资格校验：当前指针必须唯一匹配一份原保全回执，逐项检查
invocation、selection、保全operation ID、checkpoint ID、路径、manifest摘要和pins；
同时核对原Store的唯一已提交provider-checkpoint记录。清单里的completed/remaining/
evidence_refs必须符合原保全intent。观察请求绑定选定保全operation和完整回执摘要，
提交前再次核对原记录，避免文件工作期间被替换。普通B不能替代A；重新生成的合法
保全可以成为新的恢复来源，旧快照保留。普通checkpoint功能与历史回执重读未删除。

| 运行 | 结果 | 范围 |
|---|---|---|
| before | 1失败 | A/B替换反例，失败原件保留，不计入通过数 |
| targeted | 7通过 | 普通B拒绝且observer未调用、unknown/Store不变；合法新保全；8个字段错配；缺提交；事项替换；提交期间历史变化；重复回执 |
| regression | 36通过 | 原恢复16、保全11、并发9；包括更高fence接管、一次交付、接管后重读、丢回执、慢采集与同池撤权 |

最终不重叠共**43项通过，0失败/异常/跳过**。上轮365项未在本轮全部重跑，不累加。
每轮10项A01隔离检查通过；候选仅在冻结的无凭证隔离环境运行，无宿主候选导入、
网络/发布权或真实供应商调用。112依赖逐文件对照原冻结副本。两份最终
commit-binding逐Git blob绑定上述实现SHA，运行时旧HEAD不代替实际测试输入。

[SUMMARY.json](SUMMARY.json)列出准确运行与计数，各目录保留外壳、启动清单、
完整输出、输入指纹和脱敏前后清单；before另存准确旧产品模块及新反例字节。
仅脱敏仓库与新旧HOME绝对路径，私有原件在原broker的
`wp302-evidence/preservation-receipt-20261203/`。此次为前台读取Issue115条接收评审，
不是后台通知，不写通知ACK；原自动预算/轮询与历史journal保持。

此修复不提供真实停机观察器，不放开有副作用/其他unknown的任务，不证明真实
供应商恢复或Lite Alpha；原生launcher准入、外部效果幂等对账和非作者工程验收仍待完成。

# 既有broker两文件升级：待Owner批准

这是一份可审部署清单，不是已获授权记录。原通知服务已经恢复，无需等待本批准。
新候选实现`11ba560c0d8b1eb56bf31aed99eee4cd9ecad305`，扩大了两个明确建议角色的
通知识别并保留已关闭journal原字节；合入6940b176范围的已有解析/恢复保护修订。
候选始终在A01内测试，宿主生产仍是旧版。独立静态评审和Owner批准都是部署前置。

## 精确内容

| 文件 | 当前生产SHA256 | 拟部署SHA256 |
|---|---|---|
| `poll.py` | `1a864763d010c9452caab186d653e276ab1797e8d417f30140afac32b8a5e514` | `46fae678c88a20157861a7a534cb0e4c951544ef61b66abd5d3f82bb94783666` |
| `continuation.py` | `cbceee49b729f89730de517e69df3211e6bf559eb5dd5bf77ef6a7521caaebc8` | `a890cd51ce468c5f0823481d5472f08f03478e9b5df6179f63c5ace885e1bdef` |

`session_delivery.py`不更换，继续固定
`6b272a3663488ec38085406ceae88162f0642847f54309314c896665fea329b2`。
不改当前绑定、LaunchAgent分钟、权限、GitHub写入端点、认证或自动预算。
continuation修订使已真实ACK的旧绑定历史保留原字节且继续计总预算；缺ACK仍阻断。
配置仍disabled/owner_paused、原期限过期、有效剩余0；没有另行预算批准不得启用。

## 验证与限制

作者隔离修前95方法6失败；修后95全通过，另38旧断言，9项A01检查。124条公开历史
回放pending/orphan/unclassified均0，10输入逐blob绑定实现。非作者工程复跑另附
独立报告；它只证明假API/native隔离fixture，不替代真实自然周期或空闲唤醒。
旧6940b176静态GO仍只针对原对象；新11ba560范围另行请求Advisor精确复核。

## 经批准后实施与回退

1. 核对Owner批准的精确SHA/哈希、Advisor意见、当前线程/write_owner及全部新Issue。
   任何在途POST/native unknown先按原ID核对，不能为了部署丢弃或重放。
2. 仅卸载本V4原label并确认poll进程退出，避免Python在取得poll.lock前导入到混合
   文件版本；不触及Agent Runtime/其他Session。若现有poll未完成，等其明确结束，
   不杀掉可能已产生外部效果的操作。
3. 在原poll.lock内保全现有生产两文件、绑定/配置和全部journal/ACK的清单。将准确
   Git blob复制到仓外固定staging，逐文件校验上述哈希；使用原子替换安装两文件。
   写既有broker下deployment记录，记录批准/评审引用与before/after。不能指向仓内
   活动源码，不能顺带替换通知桥或升级其他依赖。
4. 保留当前minute调度，bootstrap同label，RunAtLoad=false。不手工poll造自然验收。
   下一次自然周期核对运行hash、意见选择、真实native投递/ACK、回执和预算disabled。
5. 若校验失败则停止升级；若安装后出现错误，先仅卸载同label、保留失败与在途记录，
   在同lock内恢复旧两文件原字节并读回hash。**不回滚journal/ACK/绑定到旧快照**，
   防止遗失已经发生的副作用。核对未知结果后再加载原服务，原预算保持关闭。

请求Owner最小裁定：是否允许在新候选精确Advisor复核通过、当前机非作者A01证据
完整后，按本清单升级同一个V4 broker的上述两文件？不包含真实Worker准入、研发预算
续期、合main、发布、额外费用或其他主机部署。

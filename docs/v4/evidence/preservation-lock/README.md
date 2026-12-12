# WP-302：保全期间其他 Worker 的并发与撤权

回应 [Advisor 7245430626](https://github.com/oowanghuan/ai-coding-template/issues/3#issuecomment-7245430626)
对 `f3dd6702792855d06f7ce8467df1710fa5a4b32c` 的 REVISE。实现提交：`71b1b66ccaa9a975fec43500d5fc9ef5f2170a9e`。
本轮由 Owner“继续”启动；工作期间收到控制入口评审通知，实际 ACK 见
[broker-observation.json](broker-observation.json)，不是新增授权或任务完成凭据。

## 已复现与修复

旧实现持有 Store 授权锁执行 Git/文件采集，重放时也持锁核验文件。同一 Store 的
另一额度组 Worker 已启动后，分别注入 3.2 秒采集/重读延迟，均因
`authority_check_timeout` 被停止。[before/stdout.log](before/stdout.log) 与
[before/stderr.log](before/stderr.log)：136 项中 134 通过、2 失败、退出 1；这是失败复现，
不是验收通过。旧测试在保全后才启动另一个任务，不能证明并发无影响。

修复采用三步：短锁读取相关元数据 → 锁外采集/验证实际文件 → 短锁重读、比对并合并
当前任务的差量。相关执行权、契约、资源、工作区或回执变化时拒绝陈旧提交，保留
未知状态和已生成产物；其他任务的心跳、操作与检查点不被旧副本覆盖。同一操作并发
只形成一个 Store 回执，冲突者保留产物，明确重读返回胜出回执。

仅移出文件操作的第一版仍未通过。诊断发现每次快照校验都重复编译相同 Schema，
授权检查约 1.7 秒、持锁等待进一步耗尽原 2 秒监督有效期。现按精确 Schema 内容
缓存至多四个已编译校验器，每次仍读取并严格解析 Schema、校验当前数据、检查当时
租期与授权。定义改变重新编译，非法定义仍拒绝；不缓存授权结论。诊断修复后提交锁
约 0.077 秒、授权检查约 1.08–1.29 秒，仅为该机器该次观察，不是性能 SLA。
[前诊断](profile/stdout.log) / [后诊断](profile-after/stdout.log)。

## 最终验证

三组互不重叠：32 项针对性回归 + 114 项其余 Adapter 回归 + 34 项既有协议回归，
共 **180 项通过，0 失败/异常/跳过**，三组均退出 0。其中 Adapter 146 = 原 134 +
新增并发 9 + Schema 缓存 3；协议 34 为受影响核心的既有用例。每组 9 项隔离检查
通过，共 47 份不同输入绑定实现提交（Adapter 两组各 45，协议组另增加 2）。
[32 项日志](final-targeted/stdout.log) / [114 项日志](final-regression/stdout.log) /
[34 项日志](protocol/stdout.log)。

同 Store 独立 Worker 在慢采集与慢重读期间保持 running；两条路径中文件工作仍被
阻塞时，真实写入额度撤权并观察到 owned 主进程以 `authority_revoked` 停止，具体
时延见最终 stdout 的 `preservation_revocation`。没有放宽 2 秒监督有效期或原有
5 秒测试界限。另测契约变化、Owner 禁用、并发相同操作、无关心跳保留、晚到字节、
Schema 变更/非法 Schema/缓存上限/租期新鲜度。候选执行始终位于 A01 T/C 隔离内。

已有 stuck-guard 用例的计时起点修正为真实运行期检查阻塞时，而非开始启动前的
授权/Git准备；断言仍为实际 `authority_check_timeout` 且停止小于 5 秒。测试原版、
失败的中间运行和修正版都可核对，未降低运行监督期限。

## 不隐藏的中间结果

| 运行 | 结果 | 用途 |
|---|---|---|
| before | 136：134 pass / 2 fail | 原版并发失败复现 |
| targeted-timeout | 600 秒截止、退出 −15、outcome unknown | 首次分组未完成，不计通过 |
| concurrency-initial | 9：5 pass / 4 fail | 只缩短锁范围仍不足 |
| contracts-initial | 77 pass | 中间代码回归，不替代最终版本 |
| runtime-initial | 600 秒截止、退出 −15、outcome unknown | 含旧计时断言失败行；未形成最终结果，不计通过 |
| profile | 1 fail | 定位重复校验编译与锁时间 |
| git-timing | 1 pass | Git 启动路径诊断；未据此改变执行路径或环境 |
| cache-initial | 12：11 pass / 1 fail | 9 项并发全过；缓存测试误查错误名称/过期时点，修正测试后重跑 |
| profile-after | 1 pass | 修复后测时，仅诊断 |

各目录保存 launch/result、完整 stdout/stderr、实际 wrapper、沙盒规则与宿主外壳。
[SUMMARY.json](SUMMARY.json) 可机器读取，[TEST-MEMBERSHIP.json](TEST-MEMBERSHIP.json)
列出方法，不将失败/诊断/重跑与最终总数相加。两个中间超时没有延长 600 秒上限。
两个超时 stderr 在未完成的 unittest 状态行末保留原有空格；不为格式检查改写
证据字节。源码和说明文件的 whitespace 检查单独通过。

测试启动时 Git HEAD 仍为 `72e2cdb1249d77b55e6637f0254e05fedb950460`，修复尚未提交；
因此不是声称在该旧 SHA 上通过。实际冻结输入逐字节与上述实现提交绑定，见
[SOURCE-BINDING.json](SOURCE-BINDING.json)。原始输入与冻结副本前后不变；与最终实现
不同的中间源码作为 `.txt` 保留。协议组另增加两个冻结输入及沙盒内的冻结依赖路径，
其余外壳只改变测试选择；[HARNESS-BOUNDARY.json](HARNESS-BOUNDARY.json) 记录差异。
[FILE-MANIFEST.json](FILE-MANIFEST.json) 区分仓外原件哈希与路径脱敏后公开哈希；
原件留存在仓外，未把私有路径或身份提交到公开仓。

## 结论范围

这是作者运行的真实固定 Python 子进程、Git/Store/文件系统与合成授权/额度状态；
原生模型调用 0。请求 Advisor 复核本次修复，原 REVISE 尚未由作者自行关闭。
临时保全仍为 recovery_ready=false、writer_stop_confirmed=false、engineering_accepted=false。
文件核验是观察，不是原子快照或全部写者停止证明。原手动 checkpoint/restore 路径
未改变锁范围，不在本次并发结论内。非作者复跑、真实 CLI 接活、全部写者停止、
未知外部效果对账、接管至一次逻辑交付、自然额度恢复及完整 Lite Alpha 仍待验。

同时接受 [Advisor 7246187830](https://github.com/oowanghuan/ai-coding-template/issues/3#issuecomment-7246187830)
在原 SHA `72e2cdb1249d77b55e6637f0254e05fedb950460` 上对控制入口的限定源码 GO。
输出断连仅指已观察到的响应写入失败；仅关闭输出读端且输入保持打开时不能保证
即时察觉。源码与证据说明已按此收窄；该 GO 不扩展到完整运行验收。

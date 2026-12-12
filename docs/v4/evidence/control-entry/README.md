# 本地 Worker 控制入口

OD-09 / WP-303 有限项 `worker-control-entry`。实现提交
`6f0037a49db75aba4c9b2e771270722e1e18380b`，作者隔离实测 **134 项全过**
（9 新增入口测试 + 原 125），0 失败/异常/跳过、退出 0；9 项隔离检查通过，
43 份冻结输入逐 blob 绑定实现提交。独立复核待补，真实模型调用 0。

## 交付行为

`framework/adapters/control.py` 将受信程序预绑定的固定工厂、Store 授权和
保全协议接成同一 JSON-lines 入口：inspect、dry-run、start、status、stop、
result、checkpoint。核心入口无供应商名称分支，也没有任意模块/程序加载选项。
请求不能携带执行参数、环境、凭证、模型、工作目录、授权或边界回调。

dry-run 只观察当前准入，不写任务状态或预留执行权；start 重新检查。单独调用
模块时默认 unconfigured，不会发现或启动本机 CLI。受信程序必须先明确绑定
固定工厂及实际边界检查器；本次测试 bootstrap 不能当作生产部署配置。

持续的控制进程保有监督器；EOF、请求上限或输出断连会停止其拥有的主进程。
不按名称/PID 搜索或终止其他进程，不释放 Assignment，不清除未知操作。
Provider 字节按 base64 返回，JSON 响应不直接输出终端控制字符。重复或丢失
响应按原操作 ID 对账，不自动换 ID 重试。控制进程的退出码不是任务验收结论。

## 实际运行记录

[SUMMARY](SUMMARY.json)、[完整日志](final/stderr.log)、[运行观察](final/stdout.log)、
[命令与响应](artifact/transcript.json)、[固定测试驱动](artifact/fixed-driver.py.txt)。
这些记录来自真实 A01 内的控制进程、固定 Python Worker、临时 Git/Store；
认证、授权、时钟和额度数据为测试夹具，未启动 Claude Code/Codex 模型会话。

9 项入口测试覆盖：

- inspect/dry-run 无状态或调用日志写入，绑定后的请求副本不随调用者修改。
- 拒绝额外执行配置、未知任务别名、重复 JSON 键及超过 64 KiB 的输入。
- preflight 后额度失效，dry-run 转为不可用，start 拒绝且没有启动记录。
- 实际流式 inspect → dry-run → start → status → result → checkpoint；同一
  start/checkpoint 重试返回原记录，实际工作文件只写一次。
- EOF、单请求预算结束和输出管道失败均停止拥有的主进程。
- 默认未配置的独立入口拒绝启动。

保全继承上一批限制：`recovery_ready=false`、`writer_stop_confirmed=false`、
`engineering_accepted=false`。保存快照不构成真实任务接管。退出时清理也不等于
自动生成最终检查点或证明全部后代写者已停止。机器休眠、控制器被强制终止及
未知外部效果仍须对账。此入口不是持续宿主服务，没有加入安装或自动登录流程。

## 可复核性和后续

本轮一次完整运行，134 包含原 125，不跨轮累加。[SOURCE-BINDING](SOURCE-BINDING.json)
区分测试启动 HEAD 与当时未提交源码；所有输入与实现提交一致，源码及冻结副本
前后均未改变。[FILE-MANIFEST](FILE-MANIFEST.json) 保存 9 份原始/公开双哈希，
公开件仅替换本地绝对路径，原件保留在仓外。外壳、权限和隔离策略未调整。

[自然投递记录](continuation-observation.json)：20:25 UTC 后台读到 81 条评论、
pending=0，投递登记项；20:25:38 UTC 当前会话实际 ACK。累计第 7 次、当前批
第 3 次，未扩充预算或新建模型会话。投递和 ACK 不是产品完成或持续在线证据。

本有限项 done 仅表示控制入口及上述固定进程链已交付，本入口仍待独立复核。
发布前新评审7245429896限定GO关闭原SHA上的监督初始化整改；7245430626要求
修订上游保全的共享锁范围。已核对源码：慢采集/重读在Store授权锁内，可能让
同项目其他运行中Worker的2秒监督有效期耗尽。本轮没有实测该并发风险，原有
独立任务是在保全后才启动；不能据134通过宣称并发保全合格。

原WP-302有限项因此重开ready，下一动作是并发复现及按证据修订，既有预算不变，
没有新增工作包或自报REVISE关闭。生产边界检查器、真实供应商任务、全部写者
停止/未知效果对账、安全接管至一次交付和完整Lite Alpha仍待验；既有OD-09授权
没有被撤销，亦未扩大部署、费用、main合入或发布范围。

## 后续限定源码 GO

[Advisor7246187830](https://github.com/oowanghuan/ai-coding-template/issues/3#issuecomment-7246187830)
对受审SHA `72e2cdb1249d77b55e6637f0254e05fedb950460` 给出限定GO，仅限单机
受信程序已绑定任务后的控制入口源码。断连结论限于实际观察到输入EOF、请求
上限或写响应时报错；仅输出读端关闭而输入仍开着时，阻塞读输入不能保证即时
察觉。失败用例是在写启动响应时注入BrokenPipeError，未验证空闲断连监测。
本结论不关闭保全并发REVISE，不代替非作者复跑、真实CLI或完整Alpha验收。

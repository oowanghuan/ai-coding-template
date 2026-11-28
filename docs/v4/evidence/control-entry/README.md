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

本有限项 done 仅表示控制入口及上述固定进程链已交付。已登记批次的三个有限项
均已提交，不增加新 ready 项来获取脉冲。监督初始化修复、保全集成及本入口仍
分别待独立复核。生产边界检查器、真实供应商任务、全部写者停止/未知效果对账、
安全接管至一次交付和完整 Lite Alpha 仍待验；既有 OD-09 授权没有被撤销，也不
因本批完成而自动扩充部署、费用、main 合入或发布范围。

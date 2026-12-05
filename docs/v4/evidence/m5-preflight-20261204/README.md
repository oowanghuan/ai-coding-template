# M5：Owner批准的B单次环境探针

Owner在明确的一次性B请求后回复“批准探针”。2026-12-04 06:58:30–06:58:38 UTC
通过已独立预审的准确私有固定入口实际执行，**环境未准入**。

- controller SHA256 `38335333af5c200593e88bf3bfa04effd59bbf9d962c280ff14bdfb466d7d890`；
  probe `96cd8c89843c157c3456c4ada181da2561df996a6f9de281f4d34b4b4e583485`，逐blob匹配
  原`b1830c1f336a478b7d085bb8b866d7ff1c964097`，未在宿主运行仓内候选副本。
- 原固定Python digest仅pull一次，create/start/remove各一次。实际inspect确认非root、
  cap-drop ALL、no-new-privileges、network none、只读root/输入、1CPU/256MiB/pids64；
  没有HOME、凭据、工作仓库、Docker socket或端口挂载。
- 12项检查11项true，`only_loopback_interface=false`；独立的嵌套namespace诊断为
  `return_code=-1, errno=1`。attach及最终容器ExitCode均2，`environment_probe_passed=false`。
  [原探针stdout](run/008.stdout.log)保留失败JSON；原控制器只在exit0解析probe_result，
  因而journal中该字段为null，并不表示原日志缺失。
- 删前同一CID确认Running=false、Restarting=false、ExitCode=2；对准确已停止CID的
  rm退出0。没有未知写入、第二次启动、重试、额外容器、提权或真实供应商调用。
  [原执行journal](run/execution.json)与[Lead工具退出观察](run/lead-exec-observation.json)
  分开记录；后者不是独立进程监控。

[独立只读复核](independent/REPORT.md)核对准确源、24份原日志、12次CLI调用、
CID/标签及有效边界和终态，结论仍为NOT ADMITTED；没有再执行一次容器来“验证”。
[清单](FILE-MANIFEST.json)保留raw/public哈希，原件留在私有原路径。

## 失败能说明与不能说明的事

原接口检查只比较`/sys/class/net`名称，未输出实际名称。因此目前不能确定是假设
不适配还是网络视图问题；一次外连拒绝也不能证明全部网络边界。另一个namespace
EPERM是独立未过条件，即使解释了接口检查，也不能把本次变成native准入。

只读[后续诊断提案](../native-boundary-20261203/network-diagnostic-proposal.json)与
[30行观察源码](../native-boundary-20261203/network-diagnostic.py.txt)已准备，仅比较
sysfs/proc/socket视图、namespace inode和有限挂载信息；未执行、尚无追加授权，
准确固定launcher也未完成。提案GO不是运行许可。旧失败及原journal不得覆写、
换operation重试或继承成新的容器授权。

本次是单次环境前提检查，不是通用候选测试环境、真实CLI、全部写者停止、浏览器
完整用户流程或Lite验收。M5原macOS边界的独立环境读取反例见
[监管页运行器证据](../console-attention-20261204/README.md)。

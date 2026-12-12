# 原生完成链合同验证：保留首轮失败，修订后双轮通过

本次验证源码 `d284ea9da92a6299ee4778a19f64cea8805a4f78`，继续原 `wp303-native-first-delivery`。

| 轮次 | 结果 | 说明 |
|---|---|---|
| R1 作者，`11fa7d0` | 140 项：103 通过、37 错误 | 旧夹具使用 `/usr/bin/python3` 符号链接，被产品已有 regular-file 校验拒绝；保留原失败，未使用该包 independent 槽 |
| R2 作者，`d284ea9` | 140/140，0 失败、错误、跳过 | 09:56:49.530616–09:57:06.103518 UTC |
| R2 非作者，`d284ea9` | 140/140，0 失败、错误、跳过 | 09:58:01.057269–09:58:17.463208 UTC |

140 个不同方法由 77 项新增模拟合同、39 项原进程回归和 24 项原 native-flow 回归组成。作者与非作者运行同一集合，不累计为 280 个不同用例。新增 cgroup、fork、signal、bwrap、CLI 效果使用显式模拟；39 项旧回归允许隔离域内固定 Python 子进程，Git 与合成 Store 夹具真实操作。没有真实 Ubuntu Worker、模型、cgroup、bwrap checker 或网站运行。

Advisor 7477743072 指出的汇总反例已包含在同一套验证中：前五项通过、末项明确失败时 observed 5/6；末项缺少可核验终态时 incomplete 5/6。报告和逐项原始记录一致，engineering_accepted 仍为 false。

R1 的 37 项错误为 Invocation 23、RuntimeControl 9、SupervisorInitialization 5，均止于原二进制校验位置；不是这些回归主体已通过。保留的完整 traceback 条目为 20 条、24 KiB，原截断标志为 true；37 项错误位置均保留。修订仅涉及四个测试文件，使用已预检解释器的真实 regular 路径，并同步 argv、pin 键、篡改反例和注入判断；产品校验、用例选择和断言均未放宽。

两次 R2 运行分别通过 47 项预检、118 份缓存依赖核对，63 个输入保持不变。每轮 20 条 Docker 操作均返回、40 份原输出哈希可核验；临时夹具和子进程清理通过，原 case 已停止、seed 从未启动，原两个 CID 和派生镜像取得删除成功返回。没有另做删除后 absence inspect，不扩大这一清理结论。R1 的已知失败、清理记录与未用独立槽保持原样。

- [R1 独立故障与清理核对](r1/independent-failure/REPORT.md)
- [四个夹具修订的独立源码审查](r1/fixture-revision-independent/REPORT.md)
- [R2 准确执行前审查](r2/independent-review/REPORT.md)
- [R2 独立实际复跑](r2/independent-run/REPORT.md)

R1、R2 各有 `RAW-PUBLIC-HASHES.json`，区分私有原始字节与仅账户路径脱敏的公开副本。源输入由各自 `SOURCE-BINDING.json` 指向准确 Git；原 tar 与全部源副本留存私有目录，未重写原证据。

本结论只覆盖上述隔离合同与固定进程夹具。真实域防逃逸、全部写者停止、原检查点/产物可信封存、受控提交和页面首单仍待完成。下一步补原调用到固定 checker 八份输入的捕获接线，限制根产物 64 KiB，沿既有 Store/恢复/提交机制保留原授权、身份和 unknown；不将 passed、主进程退出或未经证实的停止标志作为提交许可。

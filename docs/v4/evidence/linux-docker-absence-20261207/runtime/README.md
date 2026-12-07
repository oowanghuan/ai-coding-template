# Docker absence 修订：89项双轮实测

准确源码 `c5448078c19cfb6d09a6bccf04642a6ac3292d34`，作者与非作者各 **89/89通过**，
零失败、错误、跳过或未知效果。两轮是同一组89方法，不是178种测试。

| 轮次 | UTC实际起止 | 结果 | 原journal SHA256 |
|---|---|---|---|
| 作者 | 05:36:02.414446–05:36:09.894755 | 89/89，内外清理确认 | `67294c8bd3df0628e2a83e03e9ff7bc6ae3c07dd141a8c6b35c028644421d088` |
| 非作者 | 05:37:20.344206–05:37:27.770814 | 89/89，内外清理确认 | `5d8fad1af7af73e3579b717231cad89e389c646b5d5ef9f464fab763b8f5ce02` |

24新增=16外层协议方法+8产品producer/consumer方法，65原回归测试文件逐字保留。
五个显式测试类按原方法清单加载，排除导入类重复发现。方法结果见[作者原始输出](author-run/12.stdout.log)
及[独立报告](independent-final/REPORT.md)。

每轮47项实际预检、118项缓存依赖及23个冻结输入均通过核对；没有安装或拉镜像。
准确预执行审查先于候选导入，见[independent-review/REPORT.md](independent-review/REPORT.md)。
Linux/aarch64、Python3.12.3、UID/GID65534，readonly/network-none、无宿主挂载/凭据/端口，
cap-drop ALL/no-new-privileges和1CPU/512MiB/64PID限制均由本轮实际记录核对。
原固定地址拒连预检得到ENETUNREACH，不能说从未尝试socket连接。
这些是本机隔离容器的观察，不是 Ubuntu worker 主机的准入或运行证据。

实际执行的是owned临时Git/file、producer/collector/Gate API配合synthetic records/FakeDaemon；
5项helper仅执行准确finally AST配fake依赖，不是完整main。没有实际候选Docker调用、
recorder CLI、checker/case、bootstrap、原网站或卷，也没有Store签认。

每轮20个外层daemon步骤、40份原始streams有返回；原nonce/CID、未启动seed、
测试进程停止/PID0、原ID删除返回和派生镜像Deleted逐项核对。内外清理确认、无unknown。
沿用控制器未做删除后的absence inspect，不把mock成功说成新的真实absence观察。
临时合成夹具已清理，不充作真实执行记录或可复用授权。

公开副本仅替换账户home前缀，原/公开哈希分别保存在
[作者映射](AUTHOR-RAW-PUBLIC-MAP.json)、[非作者映射](independent-final/RAW-PUBLIC-HASHES.json)
及[准备包映射](prepared/PUBLIC-FILE-MANIFEST.json)。prepared目录保持执行前快照，
NOT_RUN描述属于该时点；本目录RESULTS/原日志记录后续真实运行。

下一步是修订bootstrap准备包的独立检查与准确运行准入。旧bb80/cde包BLOCK仍有效，
其原证据、未使用执行身份及prepare窗口不变；89方法通过不自动准入真实bootstrap。

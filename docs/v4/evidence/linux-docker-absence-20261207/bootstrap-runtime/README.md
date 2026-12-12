# 原槽首次 bootstrap：实际构建与独立核对通过

准确修订源 `c5448078c19cfb6d09a6bccf04642a6ac3292d34`，在非作者准确边界审查、
独占复制及落盘复核之后，原bootstrap槽只执行一次。
UTC **06:02:09.327832–06:02:11.841477**，exit0，原operation无unknown。
见[实际结果](RESULTS.json)和[独立复核](independent-final/REPORT.md)。

| 实际产物/记录 | 结果 |
|---|---|
| 原T输出 | 恰11份，匹配内层receipt、helper原件及host operation哈希 |
| Git capsule commit | `9601927ae1e90c2692bbad974072498873d1f388` |
| Git tree | `20c964dada5de966b306a16923851af73196975c` |
| Python | 容器中实读Python3.12.3，二进制SHA256 `c86f21d0da9290ece2d7d49a3f7ed52aed59cb029abdf0ea25c79634f6cbe960` |
| 原operation SHA256 | `d7f04376decd2644aab17ae6e04e03691aa4db9ca291138ce3be3520e6b2a315` |
| 原helper journal SHA256 | `2a064f8743de6b26b897e633a51fc84ded233f7ee60845ab50c062cf4604ce0a` |

独立用stdlib从三份原文件重建Git blob/tree/commit身份，核对六条builder Git命令与一条tree读取，
以及原artifact、binding、独立oracle和固定checker字节。checker只生成，未运行。
Python哈希/版本来自准确容器harness实读；非作者核对原输出，没有另启容器或导出二进制复测。
这些是本机固定隔离容器结果，不是Ubuntu worker准入。

23个实际daemon步骤、46份原始streams及2份上层streams均保留。
seed从未启动，候选exit0/PID0，原两CID与派生镜像已删除。
**步骤16/19/22首次实际验证修订后的不存在响应**：rc1、准确stdout空数组换行、完整当前错误行和原身份。
这与此前89项模拟诊断明确区分；没有unknown或第二次bootstrap。

执行前独立审查见[independent/control-review.json](independent/control-review.json)，
落盘复核见[independent/POSTCOPY.json](independent/POSTCOPY.json)。
固定25文件+空Docker配置和17目录的43项独占安装操作有原记录，未改原cde/bb80/864/c0f0证据包。
真实边界包括network-none、nonroot、readonly、无host挂载/端口/凭据，固定CPU/内存/PID及tmpfs；
全部22输入和安装源码未变。独立GO仅针对这一次bootstrap。

11份输出保留在原T，供后续单独评审使用。历史capture/authority仍是历史合成材料，
没有恢复为当前Store授权。未部署recorder，未生成preparation/final-registration/plan/trust，
原900秒窗口未开始。真实checker/case canary、recorder、Gate与Store签认尚未进行。

[RAW-PUBLIC-HASHES.json](RAW-PUBLIC-HASHES.json)分别记录私有原件和公开副本摘要；
仅账户home前缀脱敏。活动配置/日志的公开副本是审查证据，不能作为替代运行包。
原执行journal、ACK和配置留在既有私有目录，没有重置或建立另一套项目账本。

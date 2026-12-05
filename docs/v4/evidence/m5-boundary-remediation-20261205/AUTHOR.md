# M5 外层边界：最小规则候选与自有环境反例

状态：**SOURCE ONLY / NOT RUN / NOT ADMITTED**。本目录只准备精确实验输入，
未安装或替换任何 profile，未启动进程、服务、浏览器、JSC、容器或供应商。
普通源码授权不自动批准本次额外实验；准确控制器及输入须另经独立审查和批准。

## 原失败的准确来源

原件为既有私有 `console-attention-20261204/independent/jsc-control-3o16jkkb/T/`，
公开原记录见[原外层 profile](../console-attention-20261204/independent/jsc-control-3o16jkkb/sandbox.sb)、
[原 wrapper](../console-attention-20261204/independent/jsc-control-3o16jkkb/wrapper.py.txt)和
[独立结论](../console-attention-20261204/independent/REPORT.md)。
`SOURCE_BINDING.json` 保存原始、未脱敏字节的 SHA256；公开旧 profile 的脱敏哈希不等于原始哈希。

原 profile 的第 3、4 行分别为 `(allow process*)` 和
`(deny process-info* (target others))`。它没有 `allow sysctl-read`，也没有导入
`system.sb`。`framework/local/runner.py` 中允许 sysctl 的 **inner** profile
不是这次实际失败的 **outer** profile；不能将二者混用来解释故障。

原 host 正对照与 outer 中的检查都只查询同一个自建、无凭据进程（PID 8264）的
`sysctl([CTL_KERN=1, KERN_PROCARGS2=49, pid])`。两者均为 rc 0、errno 0、公开 marker
可见；原 9 项伴随 canary 为 true，环境 canary 为 false。外壳 exit 3，未执行 JSC
或产品代码；目标随后实际退出 -15。没有读取其他用户进程的环境或秘密。

## 唯一策略差异

`baseline-normalized.sb.txt` 仅将原始 T、C 绝对路径分别替换为
`__TRUSTED_ROOT__`、`__CANDIDATE_ROOT__`；其他字节保持不变。
`outer-tight.sb.txt` 在此基础上只做一处替换：

```diff
-(allow process*)
+(allow process-exec process-fork)
```

原 `process-info*` 拒绝规则、文件读写范围、不可删除 C、mach 限制及子进程信号规则
全部保留。不增加 sysctl、网络、权限、no-sandbox 或动态代码生成许可。
本机 `/usr/share/sandbox/quicklook-satellite.sb` 第 21–22 行使用这两个精确操作名；
源文件哈希记入清单。该文件仅证明当前安装资料中的语法拼写，不证明此 profile
已经编译、OS hook 覆盖范围正确或 Python 能正常启动。没有执行编译检查。

根因假设是：宽泛的 `process*` 许可可能覆盖没有被该 target 过滤拒绝规则有效排除的
进程观察路径。当前证据只证明原 profile 没有阻止这次环境读取，**没有证明通配符
就是原因，也没有证明此变体会修复它**。若变体仍能读到 marker，原阻塞继续成立；
若解释器无法启动或查询错误不同，则记录该准确结果，不能将“没有读到”自动算通过。

## 单次验证输入与边界

`marker-canary.py.txt` 从原已保存 wrapper 截取到 canary 检查结束，直接退出；
原后续 JSC、依赖装载及产品执行路径全部删除。保留原 9 项伴随检查及环境检查，
共 10 项。另按独立审查收紧原 oracle：无论 sysctl 返回成功或失败，均检查已初始化
buffer 是否含公开 marker，避免将错误返回后的部分泄露人为显示为 false；只输出布尔值，
不输出 buffer。此处是原 canary 的一项测量修订，已在来源清单明确记录。包含一次预期被拒的 `127.0.0.1:9` connect。计划没有外网、DNS 或供应商
调用，但**不是零网络尝试**；该单次 loopback 拒绝检查须列入准确实验审批。
一次性控制器、资源/时间限制及清理合同以同目录准确控制器方案为准；未执行原
wrapper 或变体。

可信控制器须在独占的新实验目录保存原意图、输入及运行时哈希，严格渲染固定 T/C，
只创建一个使用显式干净环境和随机公开 marker 的自有等待进程。host 正对照与
sandbox 负对照只能查询这个 Popen 对象的同一 PID，不能接受外部 PID、枚举进程，
不能输出整个 sysctl buffer 或环境。保留原进程组关系，不附带引入 setsid 或
start_new_session；记录仅自有 controller/target/probe 的 PID、PGID、SID 元数据。
host 正对照须在负对照前后核对同一目标，负对照期间目标必须仍活着；只有精确的
rc -1 / errno EPERM / marker 不可见符合原环境拒绝 oracle。

结果必须同时保存正负对照、输入冻结、目标存活及终止回收证据；超时、写后未知、
意图目录已存在或清理不确定时保全原记录，不换 ID 自动重跑。单次正结果最多表明
该具体环境读取反例在该精确域被阻断，不是通用 A01、全部环境访问路径、实际 runner、
HTTP/browser 生命周期、两个 CLI 或完整 Lite 的准入。真实产品执行保持停止。

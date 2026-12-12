# 原调用捕获：65项实际隔离验证

源码仍为 `a5ae964cd7af8b5df3806b71ee7ceee89b2c3d55`，本轮不修改产品实现。
非作者准确输入/控制器/运行域审查后，作者及非作者各执行一次，均 **65/65通过，失败/错误/跳过为0**。
这是同一组65项的两次运行，不是130个不同测试。旧140项原始失败与复跑证据保持不变。

| 选择范围 | 数量 | 实际观察 |
|---|---:|---|
| 新增捕获、日志顺序、Bootstrap历史 | 26 | 固定八输入、64KiB边界、原回执/raw/checkpoint绑定、漂移拒绝、先intent后effects、失败落账、partial/unknown不采用、完整重放及历史降级拒绝 |
| 原native-flow两个显式类 | 24 | 合成原生调用的登记/授权/执行接线回归 |
| 原ConsoleBootstrapTests | 15 | 原Store/请求/恢复及自有fork/lock夹具 |

六个显式类，不重复发现被导入的夹具测试类。54份Git文件加五份运行输入共59份冻结输入，
每轮47项预检、118份缓存依赖校验通过，输入前后未变。真实效果仅为测试容器内自有临时
Git/Store/checkpoint/export、固定Python子进程及原fork/lock夹具。原生来源与launcher关联是
显式合成夹具；checker只调用八输入解析器，没有运行checker main/Popen或真实Ubuntu调用。

[运行前独立审查](preexecution-review/REPORT.md)限定准确的缓存镜像及控制器。
边界实际核对为network-none、无宿主挂载/端口/凭据、65534:65534、readonly root、
dropALL/no-new-privileges、1CPU/512MiB/64PID、128MiB tmpfs及180秒attach上限。
没有安装、拉镜像、SSH、provider、cgroup/bwrap操作、浏览器或网站启动。

| 原运行 | UTC区间 | 原journal SHA-256 |
|---|---|---|
| 作者 | 14:18:01.572027–14:18:07.450338 | `cad7000aece831cf1076c3eb7c6403b207fc070819c5828da4af5ba85680a6b7` |
| 独立 | 14:19:09.576163–14:19:15.048631 | `d4d7956034990abdfda147f20f8f39cc7cd126911dd1779e9a598d4290f44fb9` |

每轮20个daemon步骤均returned/rc0，40份原stdout/stderr逐份核对摘要。内层夹具/子进程清理完成，
原seed从未启动，原case退出且PID0，原容器与派生镜像删除返回成功。
**清理依据为停止inspect和删除返回，不含删除后的独立absence查询。**
[独立结果报告](independent-run/REPORT.md)保留准确结论和限制。

`package/`中的PREPARED_NOT_RUN及pending描述是运行前冻结快照，不回写历史文件；
实际结果见两个run目录。54份源码通过Git SHA和SOURCE-BINDING绑定，不重复存储；
tar原件及所有原始字节在既有私有证据目录留存。公开副本仅替换账户home前缀；
PUBLIC-PROJECTION及独立RAW-PUBLIC-HASHES分别记录原始/公开摘要。

14:10 UTC自然轮询读取271条评论、pending0，原任务续做入队；原会话实际收到后于
14:10:39.689348 ACK并完成本轮工作。原记录为“thread busy after add; no start”，
不声称启动了新会话。自然投递、模型ACK与本轮限定交付分别有证据；不据此关闭#15/S15。

原任务仍ready/in_progress。下一步在同一任务准备准确原生准入包：固定BASE及原记录只读
核对源码、准确Store locator、执行/检查器及全写者停止canary清单。当前尚无真实native Store
locator和该BASE未使用的证据，不扫描猜测，不换身份，不复用旧Linux900秒窗口。
真实首单、受保护checker、全域停止后更高fence原字节handoff/controlled submit、Gate和网站验收仍待完成。

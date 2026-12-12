# 原生任务的可信捕获接线

源码 `a5ae964cd7af8b5df3806b71ee7ceee89b2c3d55` 继续原
`wp303-native-first-delivery`。本页保留源码审查时的准备状态；后续
[准确隔离验证](runtime/README.md)已完成作者及非作者各65/65通过。

`NativeConsoleApp` 的可信入口经原Bootstrap进入原执行记录，先持久保存捕获意图，
再调用已有 `preserve_invocation`。新增 `NativeCaptureBridge` 将原调用、Store回执、
检查点和根产物连接到既有checker的固定八输入。原bootstrap仍为唯一操作记录来源，
原claim/start/launch不替换；没有增加浏览器路由或第二个Store。

导出保留原stdout/stderr、invocation/config/review/stdin/reservation、claim/start及保全回执、
域记录和完整检查点树。根 `expense_summary.py` 限64KiB，oracle沿用原独立固定字节。
捕获前后核对原证据；完整重放只复核留存字节，部分导出、落账失败或未知结果不能
通过换ID、采用现有文件或重复保全变成成功。恢复读取也拒绝后续合法哈希记录清空或替换既有捕获历史。

[准确清单](SOURCE-MANIFEST.json)固定五个文件和26项准备测试：16项捕获、9项日志顺序、
1项Bootstrap历史恢复。**源码审查时全部NOT_RUN**。当时只做静态语法、文件摘要和原API核对。
未来测试包含自有临时Git/Store及固定Python子进程，原生来源部分显式模拟；checker只调用输入解析器。
环境变量测试开关不构成准入。

[非作者审查](independent/REPORT.md)给出准确五文件限定SOURCE GO。审查过程中修正了
第二次读取未重绑原意图、导出根与控制根重叠、结果落账失败后内存回放三个问题，
并补实际持久形状及历史回退反例。先前25项准备版本和初审记录保留于 `superseded/`；
独立最终报告的原始摘要不因后续commit绑定而改写。

捕获保持provisional，writer-stop/recovery/checker/submitted/engineering-accepted均为false；
`collect-native`仍拒绝。评审文件哈希只绑定字节，不认证评审者或运行域。
后续26项加39项原回归已在准确审查的隔离域完成作者与独立复跑，原SOURCE清单不回写。
真实Ubuntu首单、全域停止/封存、checker、受控handoff/submit、Gate和S12/S15仍待验。

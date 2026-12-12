# 原生网站服务接线与首次部署依赖

同一 `wp303-native-first-delivery` 的继续执行。产品源码 `be4cff21fa4a9eccb5eebcb119da2e8ee4f99064` 将固定 user-service 的原代际、布局和网站启动串入现有 Store、launcher 与 ProcessExecutor；测试修订 `33f110abe381834a8a1811ebd4677e196faaf8db` 只修夹具 PID。未部署网站、运行供应商或真实 checker，未作 Store 工程验收。

## 实际验证

| 原运行 | 结果 | 解释 |
|---|---|---|
| R1 作者 | 135 通过，2 错误 | 容器 harness 为 PID 1，夹具误把它当宿主服务 MainPID；产品的 `main_pid > 1` 拒绝符合预期 |
| R2 作者 | 137/137 通过，零错误、失败、跳过 | 只把夹具改为显式 synthetic PID 4242；同步 membership、属性和断言，没有放松产品检查 |
| R2 独立复跑 | 同一 137/137 全部通过 | 21 项新增、116 项明确选定的 v1/停止/capture/reader/bootstrap/console 回归，12 类唯一方法，无导入类重复发现 |

每轮均通过 47 项环境预检、核对 118 份缓存依赖和 77 份输入；原始40条 stdout/stderr流、20步外层调用和清理记录各保留一份。R1 attach 返回1，其余19步返回0；R2各20步均返回0。输入未变化，原容器停止观察与移除响应、内外清理均保全，没有额外声称 post-delete absence。R1独立槽未用；未覆盖原失败或重新使用旧槽。

实际执行包含自有临时 Git/Store/固定 Python fixture；systemd、cgroup、服务代际、checker 子进程及 HTTP 是明确替身。不能由此推断真实 Ubuntu 服务或 checker 已准入。

## 产品边界

`open_native_user_service_console` 在受信外部 manager 启动的原固定服务内，记录布局 intent、创建 supervisor leaf、核对原 MainPID/startticks/bootID/InvocationID，再复用原 native console。显式 v2 保留四份 service 原件与12份 child 原件；旧 v1 app.slice 语义不变。capture/checker/结果读取器显式接受相同版本，拒绝降级混用。

服务计划的96 PID/2560 MiB/900秒上限没有被旧32 PID/512 MiB/50秒探针准入。服务期限也不会延长原任务授权。服务关闭只停止接收网页请求；真正的工具隔离、全部候选写者停止与独立恢复观察仍待实际验证。

独立审查曾把历史容器 UID 65534 误推为 checker 产品要求，已保留原报告并追加勘误。`expense_checker.run` 只要求非 root；新固定 Ubuntu 启动器可以使用现有普通用户，仍须证明文件、进程和网络隔离。

## Ubuntu 只读依赖观察

在精确独立审查后，16:25:42 UTC 一次固定 SSH 只读结束，exit0、stdout2826字节、stderr0。固定系统目录下观察到 jsonschema、jsonschema_specifications、referencing、rpds、attr、attrs、typing_extensions.py，以及一个 CPython3.14/x86_64 rpds 扩展。Python3.14.4 的原二进制 pin 不变。

没有导入依赖、安装、写入或启动服务。文件存在不代表版本兼容、完整依赖哈希或成功安装。原 native BASE/installation 仍是本次 `absent_unverified`；首次部署必须保留实际原安装回执和 Store ID。读取脚本 R1 的父目录保护缺口在执行前修正，原未执行版本与 REVISE 留存。

## 继续同一交付

完成固定真实 CLI 工具入口探针、独立 checker 启动器、原安装与 worker 绑定、原任务执行/停止/受控交付及真实浏览器流程。无模型 Responses fixture 只能证明观察到的实际工具路径，不能冒充供应商任务或未观察的生产模型目录等价。所有新源码/准备测试仍各自等待准确审查与运行；#15、Lite、S12/S15 和完整网站尚未验收。

- [源码审查](source/independent/r1/REPORT.md)
- [原失败与最窄修复](runtime/r1/independent-failure/REPORT.md)
- [R2 准确运行前审查](runtime/r2/independent-review/REPORT.md)
- [R2 独立结果](runtime/r2/independent-final/REPORT.md)
- [实际只读依赖结果](dependency-read/independent-result/REPORT.md)
- [原件映射](PUBLIC-PROJECTION.json)及[公开文件清单](FILE-MANIFEST.json)

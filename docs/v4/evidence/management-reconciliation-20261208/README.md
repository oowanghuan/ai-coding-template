# 原任务提案与较新账本对账验证（2026-12-08）

源码：`27f4e6ca0b370b9cd570d0ec995ba246445c64b2`。

原管理页新增“对照较新账本”：保留提案原任务和来源，展示来源推进、关键冲突与无法核对的区别，并逐项对照当前责任角色、原验收条件及建议改动。建议不改变原责任或授权。可查看供 Lead 核对的登记文本；本页没有提交、应用或签认入口。

作者及独立原槽各通过 **18 项新增 Node + 7 组受影响真实 Chromium**，共 25 个唯一用例，不是两轮相加的 50 项。未重复原模型24项、提案15项及总览8组完整套件。

7 组浏览器观察涵盖原提案精确下载、真实旧→较新冻结来源对照、授权冲突、当前来源缺失、当前来源过期、恶意文本纯数据、修改输入/清除使旧比较失效。真实对账组还验证当前角色/每条原验收/建议补充、未认领声明及320px无横溢。截图是独立轮实际页面。

## 来源与准确证据

旧来源 `c301581c9e6b91974a39ac11ef4f1ab5e020bbd8`；较新来源 `a195d31c38643442f8e2b401e41068d8be291f49`。两份输入逐字来自各自 Git ready片段，完整账本哈希独立核对。它们仍是固定快照，页面未实时查询 GitHub，也不证明当前写入权限。

- `SOURCE-MANIFEST.json`、`INPUT-MANIFEST.json`：准确源码与14项执行输入。
- `source-review.json`、`execution-review.json`、`independent-result-review.json`：产品非作者审查、外部harness/controller交叉审查、两轮实际结果核验。
- `author.stdout.log`、`independent.stdout.log`：原始测试输出，含完整观察、下载字节、登记文本及截图编码。
- `author-registration-preview.txt`、`independent-registration-preview.txt`：各轮实际118693字节的待核对预览，从原输出逐字提取；不是已登记记录。
- `reconciliation-preview.jpg`：实际1280×1000页面，当前记录与建议分离、原文折叠。
- `browser-validation.py`、`container-preflight.py`、`suite-contract.json`：准确测试文件，不单独构成宿主执行许可。
- `LINEAGE.json`：r1冻结与最后展示完善交叉，r1保留且从未执行，r2重新准确审查后才运行。

原缓存隔离容器的实际边界为网络none、无宿主挂载/端口/凭据、非root、只读根和输入、512MiB内存/256PID/1CPU。Chromium内层sandbox关闭，外层容器是本次边界。两轮各39项预检通过，输入不变，浏览器/子进程/临时文件清理；原容器停止/删除、派生镜像删除有原始记录。独立核对全部80份原stdout/stderr哈希，公开只选测试attach原输出；含宿主路径的运行journal仍保留私有。结果输出上界512KiB，实际各264644字节，未截断。

`FILE-MANIFEST.json` 记录其余文件；复制的原证据与私有原件字节一致，无凭据或网页capability。

## 尚未完成

这是登记前预览，不是原Markdown/Issue3已登记。Lead仍须核对当前完整账本与既有决定，再沿原权威完成登记；实际责任确认、交付检查、结果回写和计划推进闭环仍未完成。没有创建第二PMO或用synthetic Store替代本项目。原运行HTTP网站/原卷/窗口未改，native任务及原失败/未知保持；本次不是Alpha、总体验收或#15关闭依据。

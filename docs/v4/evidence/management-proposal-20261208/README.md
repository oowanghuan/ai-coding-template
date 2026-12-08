# 原任务计划调整提案验证（2026-12-08）

源码：`f13104a6cc92ea27647c2280ebcea07c16d87e70`。

管理页现在可从原任务填写目标贡献、责任建议和可选验收补充，预览并下载待 Lead 核对的 JSON 提案。输入变更或清除会使旧草稿失效。导出保留原任务与来源，状态明确为 `draft / not_submitted`；它没有登记、分派、授权或验收效力。

作者与独立复跑各通过 **15 项 Node 合同测试 + 10 组真实 Chromium 测试**（8 组受影响总览回归、2 组提案旅程），共 25 个唯一用例，不能把两轮相加称为 50 项。未重复执行未变的原模型 24 项。

实际浏览器验证了原任务选择、可读预览、精确下载字节、原来源/任务保留、修改输入后拒绝导出旧草稿，以及清除；截图为本轮独立复跑的真实提案预览，不是设计图。原始 stdout 内保留每项结果、下载内容、截图编码及边界观察。

两轮使用准确评审的既有缓存隔离容器：网络 none、无宿主挂载/端口/凭据、非 root、只读根、512 MiB 内存、256 PID、1 CPU；Chromium 内层 sandbox 关闭，外层容器是本次边界。每轮 39 项预检实际通过；输入未变，子进程与自有临时目录清理，原容器确认停止后删除，派生镜像删除。独立评审逐一核对私有原始 80 个 stdout/stderr 文件与原 journal 哈希。公开仅选择测试 attach 的原始输出；其他宿主路径/运行日志仍保存在原私有证据中。

## 证据

- `SOURCE-MANIFEST.json`：准确产品输入；`INPUT-MANIFEST.json`：完整 13 项执行输入及哈希。
- `source-review.json` 与 `execution-review.json`：非产品作者源码审查、外部 harness/controller 的交叉独立审查。
- `independent-result-review.json` 与 `RESULT.json`：两轮原结果、身份、哈希及限定结论。
- `author.stdout.log`、`independent.stdout.log`：原始测试输出；`author-proposal.json`、`independent-proposal.json` 为其中实际下载字节，不是已登记提案。
- `proposal-preview.jpg`：独立轮真实 1280×1000 提案预览。
- `browser-validation.py`、`container-preflight.py`、`suite-contract.json`：准确测试原件；这些文件不单独构成宿主执行许可。

`FILE-MANIFEST.json` 记录本目录所有其他文件的哈希。复制的原证据无需脱敏变换，字节与私有原件一致；公共生成的摘要也不含账号私有路径、登录凭据或网页 capability。

## 仍未完成

这里只交付独立静态管理入口的提案步骤，没有升级当前运行的 HTTP 网站、改动原 Store 或延长服务/任务授权。快照仍为 `c301581c9e6b91974a39ac11ef4f1ab5e020bbd8`，来源只是固定输入声明；正式登记前 Lead 必须核对当前唯一账本和既有决定。随后真实登记、责任分派、交付检查与计划推进尚未闭环。原 M5/B1、native guardian 失败与未知记录保持；本次不是 V4 总体验收或 #15 关闭依据。

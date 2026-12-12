# WP-301：重启后 Codex 0.172.0 准入差异

Owner 要求继续 OD-09 工作后完成的作者只读核查；本轮模型调用、真实供应商任务、
新会话和权限调整均为 0。旧 0.169.0 实测保留，不把升级本身认定为边界修复。

已区分 npm launcher 与实际原生二进制指纹，见
[安装元数据](installed-metadata.json)。官方精确 tag 的四份源码通过 GitHub 插件
读取，再补 Contents API 原字节及 Git blob 校验，见
[来源清单](source-comparison-verified.json)。tag 同名不是安装二进制构建证明；
没有采集私人配置或认证原件，未得到实际 effective toolset。

| 核查对象 | 当前观察及执行影响 |
|---|---|
| Seatbelt base policy | [0.172.0 源码](https://github.com/openai/codex/blob/rust-v0.172.0/codex-rs/sandboxing/src/seatbelt_base_policy.sbpl)仍有 same-sandbox process-info 规则。新原字节补一个尾换行即匹配旧证据哈希：不能把规范化差异当安全改动。没有重新执行旧 KERN_PROCARGS2 探针，不声称已在新二进制复现漏洞或修复 |
| sandbox-state | [CLI 源码](https://github.com/openai/codex/blob/rust-v0.172.0/codex-rs/cli/src/debug_sandbox.rs)把 External 转成本地 read-only；readable-root 与 disable-network 修改文件/网络配置。未在此解析路径发现任意 SBPL / process-info deny 输入，不把 opaque JSON 当成自定义政策接口 |
| 权限 Profile | [当前字段](https://github.com/openai/codex/blob/rust-v0.172.0/codex-rs/config/src/permissions_toml.rs)包含 filesystem/network/credentials；CredentialPermissionsToml 当前为空结构。不能因存在 credentials 字段就推断进程信息或凭据隔离已成立 |
| 关闭 shell | [工具注册](https://github.com/openai/codex/blob/rust-v0.172.0/codex-rs/core/src/tools/spec_plan.rs)的 shell 分支依赖 ShellTool/model shell type；apply_patch 另按模型能力注册。关闭 shell 仍不足以证明 text-only；不表示 patch 无自身权限检查 |
| Claude 2.1.332 | 当前 help 明确 safe-mode 保留管理策略/managed plugin hooks；bare 改为 API key/helper 认证，不能当现有订阅 OAuth 的无成本等价替代。没有据此改用 API key、搬移 token 或新开会话 |

Claude 的工具参数说明参考[官方 CLI 文档](https://code.claude.com/docs/en/cli-reference)；
具体版本差异以本机 2.1.332 help 指纹为准，不据通用手册宣称实测认证有效。
历史最小环境遗漏 USER 的认证误报已关闭，本轮没有把它重新列为账号阻塞。

## 下一次真正可执行的准入条件

1. 命令路线先提出支持同层进程信息隔离的具体入口/环境变化，给独立评审者精确
   launcher、policy、argv、环境键和二进制/配置哈希；审核后只运行自有标记探针，
   同时保留文件、网络和凭据负例。当前四份源码没有提供这项新依据，不重复旧探针。
2. text-only 路线需证实实际工具全集与 managed/hooks/skills/MCP/扩展闭包；仅
   `--tools ""`、safe-mode、禁 shell 或提示词都不能代替完整证据。没有事实基础
   时不把候选 launcher 标成可投产，也不让模型调用成为补齐证明的隐式授权。
3. 边界成立后，按已批准 OD-09 使用合法现有 CLI 账号完成首任务与真实 receipt；
   不需要重新批准 OD-09。独立预审仍是具体执行前提，自动续做预算仍已到期。

本轮没有找到可立即安全运行的双供应商生产入口。作为并行工程进展，已经转向
WP-302 普通检查点阻塞同池 Worker 的实证修复；原生阻塞不影响该已授权工作。
原始帮助/源码捕获保存在既有 Broker 的 `wp301-evidence/native-0172/`，不发布
私人路径、账号信息或完整第三方源码。

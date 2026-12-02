# WP-301 Mac mini 原生边界核查证据

结论和最小裁定范围见[准入检查](../../NATIVE_LAUNCHER_ADMISSION_20261203.md)。
本目录不是PMO状态库。2026-12-03新加坡前台只读核查；候选测试、真实模型调用、
认证操作、容器创建/启动、部署与费用变化均为0。

- `metadata.json`：7个version/help命令全部exit0，逐项时间/argv/原输出SHA256。
  Codex实际native另见`codex-native.json`；npm launcher和native不可混为一个指纹。
- `docker-server.json`：明确本机Unix socket的只读version exit0；不使用默认远端context。
- `local-base-images.json`：只读image list exit0，仅公开官方library基础镜像匹配为空，
  不公开其他镜像名字，不借用其他项目的容器或镜像。
- `docker-sandbox-help.json`：额外help实测exit1，旧子命令已移除，不抹成成功。
- `help-observations.json`：准确版本help的有限语义摘要，原全文留私有证据目录。
- `linux-source-index.json`：官方精确tag两个文件的Git blob与本地SHA256均核对；
  第三方源码原文留私有目录，不发布完整源码，不冒充Linux安装版构建证明。
- `image-metadata.json`：官方Docker Hub只读tag元数据；实际镜像下载为false。
- `launcher-proposal.json`、`probe.py.txt`：**not_run**的精确有限探针提案，待执行前
  独立审查和环境授权。只做源码AST解析，没有测试通过计数；资源上限与停止流程
  必须由受审宿主编排实际实施，不能只靠Docker参数声称host timeout/output bound已生效。

公开文件把个人HOME路径替换为占位符；原stdout/stderr指纹对应私有原件而非脱敏
摘要。私有原件保存在既有broker `wp301-evidence/native-boundary-20261203/`。
没有复制认证、改变Session绑定、改全局CLI配置或进行provider auth状态读取。

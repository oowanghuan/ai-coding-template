# WP-301 Mac mini 原生边界核查证据

结论和最小裁定范围见[准入检查](../../NATIVE_LAUNCHER_ADMISSION_20261203.md)。
本目录不是PMO状态库。2026-12-03新加坡前台只读核查及A01内fake Docker测试；真实模型调用、
认证操作、真实容器创建/启动、部署与费用变化均为0。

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
- `launcher-proposal.json`、`probe.py.txt`：真实Linux探针**not_run**，待精确独立审查和
  Owner环境授权；probe的只读结论使用mountinfo的ro选项，非root写拒绝仅为辅助。
- `host_preflight.py.txt`、`test_host_preflight.py.txt`：供审阅的一次性stdlib编排与fake测试。
  固定本机Docker二进制/socket、空config、digest、probe、原意图、ID/标签/有效配置核查，
  daemon builtin seccomp、合计有界输出、有限停止对账、保存后移除准确停止对象。
  60秒只指attach观察，不保证宿主故障时容器绝对寿命；停止未知必须blocked保留。
- `host-fixture-result.json`及`host-fixture-*.txt`：作者最终A01轮18测试、9canary通过。
  候选仅在冻结T/可写C的无凭证无网络域中导入；fake Docker调用不是真实Docker证明。
  HEAD元数据不代替新工作树源码绑定，准确输入SHA256见result及launcher manifest。
- `independent/`：非作者先复现2项缺陷，再在相同反例中验证修订关闭；最终18现有方法、
  8独立方法和9canary通过，另覆盖未知对象最小inspect投影。结果只覆盖固定无凭证
  preflight，不代表Docker环境实测或native准入；真实Go模板解析也仍待准许后观察。

公开文件把个人HOME路径替换为占位符；原stdout/stderr指纹对应私有原件而非脱敏
摘要。私有原件保存在既有broker `wp301-evidence/native-boundary-20261203/`。
没有复制认证、改变Session绑定、改全局CLI配置或进行provider auth状态读取。

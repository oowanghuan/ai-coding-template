/* Only the bundled, revision-pinned public excerpt is supported here. */
(async () => {
  'use strict';
  const byId = id => document.getElementById(id);
  const snapshot = globalThis.V4_DELIVERY_SNAPSHOT;
  if (!snapshot || !globalThis.V4Management || !globalThis.V4DeliveryFacts || !globalThis.crypto?.subtle) return;
  // Capture immutable JSON bytes before the asynchronous check.
  const encoded = JSON.stringify(snapshot);
  const digest = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(encoded));
  const actual = Array.from(new Uint8Array(digest), n => n.toString(16).padStart(2, '0')).join('');
  if (actual !== 'eb3b7ae190f7419f72601a1b96d97b5b184d16974d29bea622e536fbe98596eb') return;
  const {ledgerText, metadata} = JSON.parse(encoded);
  const model = V4Management.parseLedger(ledgerText, {...metadata, now:new Date().toISOString()});
  if (!model.valid || !model.readOnly || model.executionAuthorized || model.goal.assessment !== 'incomplete') return;
  const facts = V4DeliveryFacts.fromLedger(model);
  V4DeliveryFacts.render(byId('facts'),facts);

  const summaries = {
    'wp303-console-attention':['前端交付与验收','核对本版原型，分开真实项目与模拟操作。'],
    'issue15-natural-delivery':['无人干预的连续交付','原 31 项已离线通过。仍需自然空闲唤醒、连续交付和实际额度恢复证据。'],
    'wp302-stopped-observer':['停止旧写者','需验证所有写者已停止，才可进行真实接管。'],
    'wp303-native-first-delivery':['真实 Worker 首单','旧站已退出 255，窗口已过。先查原节点与未决操作。'],
    'wp303-linux-quality-prepare-case-runtime':['Linux 质量检查','核对原失败和纳秒时间戳，不能重试旧操作。']
  };
  const labels = {ready:'当时可推进',blocked:'受阻',done:'局部完成',unknown:'当前状态待核'};
  // Plain-language impact and follow-up for the pinned ledger slice above.
  const followup = {
    'wp303-console-attention':[
      '只读页面可继续修订。原三条缺证，不能据此验收真实交付。',
      '核对六类数据判断，按修订版检查缺失和冲突提示，再独立复核。'],
    'issue15-natural-delivery':[
      '同一任务的增量无法证明两项真实依赖任务能连续交付。',
      '核对自然轮询、独立验收和后继记录。真实额度恢复需另取证，不主动耗尽额度。'],
    'wp302-stopped-observer':[
      '未确认原写者全部停止，不能安全切换执行方。',
      '先核对原写者与未知操作。待隔离边界通过独立检查，再验证停止条件。'],
    'wp303-native-first-delivery':[
      '原节点安装和旧操作结果待核，首个原生任务与双供应商执行无法放行。',
      '先确认原节点身份，再只读核对原写者、安装与操作回执。未知操作不重试，过期站点不重启。'],
    'wp303-linux-quality-prepare-case-runtime':[
      '时间戳解析失败，检查器尚未启动。当前缺少可采信的独立质量结论。',
      '核对原失败记录与清理证据，另审时间戳兼容修订。原操作不重试。']
  };
  const add = (parent,tag,text) => {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    parent.append(node);
    return node;
  };
  function row(parent,task,compact) {
    const [title,description] = summaries[task.id] || [task.id,task.progress.milestone];
    const details = add(parent,'details');
    details.dataset.task = task.id;
    const summary = add(details,'summary',title);
    add(summary,'small',[task.wpId, task.owner, labels[task.status]].join(' · '));
    const next = followup[task.id];
    if (next) {
      add(summary,'span',next[0]).className = 'impact';
      add(details,'p',(task.owner || '责任角色未知')+'　·　'+next[1]).className = 'next-owner';
    }
    add(details,'p',description);
    add(details,'b','原检查点 · 未决操作数量未知');
    add(details,'code',task.progress.checkpoint);
    add(details,'p','先只读核对原记录和回执，结果未知时不重试。');
    if (task.blockedReason) {
      add(details,'b','阻塞记录');
      add(details,'p',task.blockedReason);
    }
    add(details,'b','原账本中的下一步');
    add(details,'p',task.nextAction);
    if (compact) return;
    add(details,'b','验收标准');
    const criteria = add(details,'ul');
    task.acceptance.forEach(line => add(criteria,'li',line));
    add(details,'b','该版本的进展记录');
    add(details,'p',task.progress.milestone);
    if (task.dependencies.length) add(details,'p','依赖　'+task.dependencies.map(d => d.id).join('、'));
    const links = task.evidence.slice(-4);
    const clipped = links.length < task.evidence.length;
    add(details,'b','证据引用 · 显示 '+links.length+' / '+task.evidence.length+
      (clipped?'（仅列末尾四条，已截断）':''));
    const refs = add(details,'ul');
    for (const ref of links) {
      const link = add(add(refs,'li'),'a',ref.label);
      link.href = ref.href;
      link.rel = 'noreferrer';
    }
    if (clipped) {
      const all = add(details,'a','到原账本核对全部引用 ↗');
      all.href = model.provenance.sourceUrl;
      all.rel = 'noreferrer';
    }
  }
  // This ordered mapping only applies to the exact ledger bytes checked above.
  // Keep the reviewed subject distinct from the commit containing its report.
  const original = model.tasks.find(t => t.id === 'wp303-console-attention');
  const history = '6aa1242390647e38234489030a286eac87f91c53';
  const demo = '60da56b649c42d81d098e3c821ffb9ffc491a8b5';
  const submission = '083f091be5d593c8fe3f6e0261b949bcae8d0fa7';
  const evidence = '../../docs/v4/evidence/';
  const historicalReview = evidence+'console-acceptance-reconciliation-20261209/INDEPENDENT-REVIEW.json';
  const demoReview = evidence+'od14-resume-20261212/ui-review.json';
  const criteria = [
    {
      title:'缺失信息与隐私保护', status:'缺少实测', subject:history,
      artifact:evidence+'console-attention-20261204/README.md', label:'原关注事项设计与源码记录',
      verdict:'历史独立复核仅确认资源接口的未知值处理与字段限制。原关注事项未验收。',
      gap:'仍需核对缺失、矛盾的资源信息，以及对象内容隐藏和列表上限。'
    },
    {
      title:'导入、更换与清空工作区', status:'缺少实测', subject:history,
      artifact:evidence+'live-resource-projection-20261207/runtime/reviews/final/REPORT.md', label:'临时 Store 与导入检查报告',
      verdict:'历史独立复核确认临时 Store 投影和部分导入测试通过，未覆盖关注事项的完整路径。',
      gap:'缺少任务和检查点直达、失败导入保留原值、更换后关闭旧详情、清空与四种阻塞详情的验证。'
    },
    {
      title:'独立复核与边界场景', status:'缺少独立实测', subject:history,
      artifact:evidence+'live-resource-projection-20261207/runtime/input-revisions/r1/node-resource-adapter.cjs.txt', label:'原测试选择器',
      verdict:'历史独立复核发现后续运行没有选中原关注事项的 16 项检查。只有相关组件的局部结论。',
      gap:'缺少原场景执行回执与布局验证。新页面的浏览器结果不能填补这项空白。'
    },
    {
      title:'从项目目标追溯到责任与成果', status:'限只读视图', subject:history,
      artifact:evidence+'management-console-20261208/RESULT.json', label:'原管理视图交付记录',
      verdict:'历史独立复核确认管理视图能展示来源、责任、标准、证据和后续动作，未把任务数量当作项目完成率。',
      gap:'目标拆解的完整性、真实分派和管理写回仍未证明。'
    },
    {
      title:'过期、冲突与操作权限', status:'限管理视图', subject:history,
      artifact:evidence+'management-console-20261208/independent-result-review.json', label:'管理视图边界测试',
      verdict:'历史独立复核覆盖管理视图的缺失、过期、冲突与权限保留。只读展示不产生执行授权。',
      gap:'原关注事项的缺失字段仍待核实。不能据此验收完整工作包或 Lite Alpha。'
    },
    {
      title:'找到本轮成果并复现', status:'限离线说明', subject:submission,
      artifact:'../../docs/v4/prototype/README.md', label:'原型与复现步骤', review:demoReview,
      verdict:'Advisor 在 #3 评论 7649316516 确认原总览入口与可观察标准。非作者浏览器报告只检查该提交引用的模拟原型。',
      gap:'单项费用和用量未知。未获 Owner 设计签认，也没有可据此放行的真实执行。'
    },
    {
      title:'退回 A 后检查 B 是否继续等待', status:'限模拟走查', subject:demo,
      artifact:'../../docs/v4/prototype/index.html', label:'送审的离线原型', review:demoReview,
      verdict:'非作者在 Chromium 完成六组检查。退回时 B 等待，核对修订版并模拟回写后 B 可安排，未自动分派。',
      gap:'固定情景无法判定任意自定义标准。真实资源、交付检查和回写仍待验证。'
    },
    {
      title:'同一目标下的并行交付与重排', status:'限团队模拟', subject:'5f0307a7184ef8fddde9bcc9c22ab83ccb6da660',
      artifact:'../../docs/v4/prototype/team.html', label:'团队走查原型', review:evidence+'od14-resume-20261212/team-review.json',
      verdict:'非作者走查门店自提样例。看板和甘特在 22 个状态点一致。A 两次退回期间，B 等待，C 可独立验收。',
      gap:'仅演练固定路径。真实角色身份、交期、成本、签认和工程交付仍待核实。'
    }
  ];
  if (original?.acceptance.length !== criteria.length) return;
  // Ordered like the independent report's coverage_finding.attention_cases.
  // These describe the proposed checks, never their execution status.
  const choices = {retain:'保留', replace:'替换', inapplicable:'本页不适用'};
  const projection = [
    ['retain','字段缺失','暂停、预算、一致性、阻塞和未决操作缺失时应显示未知，不能推断为零或已解除。'],
    ['retain','类型异常','类型错误和缺失一样不能证明安全。暂停、一致性和未决操作不做真假值转换。'],
    ['retain','对象型阻塞','只呈现可核实的数量和未知提示。不得展开私有字段、凭据引用或原始诊断。'],
    ['retain','资源记录矛盾','可用标记不能抵消认证、授权或额度冲突。并列展示事实，不据此派单。'],
    ['replace','长列表与总数','旧样例的 80 条记录、两类各限 20 条和关注列表限 50 条属于旧视图。新列表需分别标明总数、展示数与截断，空记录也不证明已解除。'],
    ['retain','检查点未决操作','只展示可靠的数量。隐藏操作意图和对账内容，不能据此重试。']
  ];
  const interaction = [
    ['replace','导入后显示问题','改查固定来源加载后的项目与任务摘要。预算、暂停和一致性必须有来源，仅露出安全的阻塞原因。'],
    ['replace','任务与检查点直达','改由工作包展开定位关联详情，核对版本和标识。未提供的检查点应标未知，不能跳到其他记录。'],
    ['inapplicable','导入失败','本页无文件导入。以后开放导入时，失败应提示原因并保留上一次已核实快照。'],
    ['replace','更换版本','本页不在原位换包。改查打开缺失或被替换的快照时拒绝显示，不能沿用旧详情或授权。'],
    ['retain','阻塞字段缺失','摘要和详情都应标为未知，不能显示零项。'],
    ['retain','阻塞字段类型错误','对象不能当成空列表。摘要和详情都应保留未知。'],
    ['retain','阻塞列表为空','两处均应显示无记录，并说明没有记录不能证明无阻塞。'],
    ['retain','存在阻塞记录','摘要数量应与详情一致。详情只展示允许显示的原因，便于核对修订。'],
    ['inapplicable','清空工作区','固定快照没有清空入口。以后支持清空时，需同时移除旧摘要与详情，空态不得授予执行权。'],
    ['replace','演示与真实来源','旧演示的 3 项关注和 1 个可用资源仅适用于原样例。改查模拟标识可见，模拟计数不进入真实工作包。']
  ];
  const handoffs = [
    {
      gap:'资源接口的测试不能证明关注事项能安全处理未知值。',
      correction:'补齐关注事项的字段判定与展示限制。区分未知和零，隐藏私有内容，保留冲突事实。',
      required:'修订提交、六个场景的输入摘要与实际输出对照、非作者对隐私和边界的检查记录。',
      cases:projection, start:1, label:'数据场景'
    },
    {
      gap:'历史 Store 测试没有覆盖关注事项的切换、直达与完整阻塞详情。',
      correction:'按送审版本关联摘要与详情。标明来源切换失败，确保旧详情不残留，并区分四种阻塞记录。',
      required:'修订提交、可复现的交互步骤、各状态的浏览器记录和未覆盖路径说明。导入与清空仍需单独验收。',
      cases:interaction, start:7, label:'交互场景'
    },
    {
      gap:'原选择器没有运行这 16 项。缺少独立边界验证和原布局记录。',
      correction:'把前两项的场景逐一关联到修订版检查，列明替换依据与未覆盖项。由非作者核对版本和测试选择。',
      required:'准确提交、实际选中清单、隔离运行回执、桌面与窄屏观察、逐项非作者结论。未运行项保留未验证。'
    }
  ];
  function showHandoff(parent,item,plan) {
    const panel = add(parent,'aside');
    panel.className = 'handoff';
    panel.setAttribute('aria-label',item.title+'的只读退回说明');
    add(panel,'h3','只读退回说明');
    add(panel,'span','未发送 · 未派单');
    const fields = add(panel,'dl');
    for (const [key,label,value] of [
      ['gap','缺证原因',plan.gap],
      ['version','受影响版本',item.subject],
      ['owner','协调责任',original.owner || '未知'],
      ['correction','最小修订',plan.correction],
      ['required','复核材料',plan.required],
      ['unknown','尚未确认','实际修订人、修订版本和完成时间均未知。']
    ]) {
      add(fields,'dt',label);
      add(fields,'dd',value).className = key;
    }
    if (!plan.cases) return;
    const mapping = add(panel,'details');
    mapping.className = 'mapping';
    add(mapping,'summary',plan.cases.length+' 个'+plan.label+'如何处理');
    add(mapping,'em','按原用例顺序列出设计判断。原项均未运行。');
    const list = add(mapping,'ol');
    list.start = plan.start;
    plan.cases.forEach(([choice,name,reason],i) => {
      const line = add(list,'li');
      line.dataset.case = String(plan.start+i);
      line.dataset.choice = choice;
      add(line,'b',choices[choice]);
      add(line,'span',name);
      add(line,'div',reason);
    });
  }
  function link(parent,kind,label,href) {
    const a = add(parent,'a',label);
    a.className = kind;
    a.href = href;
  }
  const entries = criteria.map((item,index) => {
    const details = add(byId('criteria'),'details');
    details.dataset.criterion = String(index+1);
    const summary = add(details,'summary');
    add(summary,'span',(index+1)+'　'+item.title);
    add(summary,'small',item.status);
    const body = add(details,'div');
    add(body,'b','标准原文');
    add(body,'p',original.acceptance[index]).lang = 'en';
    add(body,'b','独立结论');
    add(body,'p',item.verdict);
    add(body,'b','尚待验证');
    add(body,'p',item.gap);
    add(body,'code','送审版本 '+item.subject);
    if (item.subject === submission) add(body,'code','原型版本 '+demo);
    link(body,'artifact',item.label,item.artifact);
    link(body,'verdict',item.review ? '原型独立报告' : '原五项独立报告',item.review || historicalReview);
    if (handoffs[index]) showHandoff(details,item,handoffs[index]);
    return details;
  });
  function filterInspection() {
    const gaps = byId('gaps-only').checked;
    entries.forEach((entry,index) => { entry.hidden = gaps && index >= 3; });
    byId('inspection-count').textContent = gaps ? '显示原验收缺证的 3 项。其他项目仍有范围限制。' : '显示原验收 5 项与 OD-14 新增 3 项。';
  }
  byId('gaps-only').addEventListener('change',filterInspection);
  filterInspection();
  const source = byId('source');
  add(source,'b',model.provenance.freshness === 'stale' ? '快照已过期 · 仅可查历史' : '固定快照 · 无实时连接');
  add(source,'time','观察于 '+metadata.observedAt.slice(0,16).replace('T',' ')+' UTC').dateTime = metadata.observedAt;
  add(source,'code',metadata.revision);
  const filter = byId('filter');
  const rows = model.tasks.slice().sort((a,b) => Number(b.declaredStatus==='ready')-Number(a.declaredStatus==='ready'));
  function render() {
    const visible = rows.filter(t => filter.value === 'all' ||
      (filter.value === 'open' ? t.status !== 'done' : t.status === filter.value));
    const list = byId('list');
    list.replaceChildren();
    byId('count').textContent = '显示 '+visible.length+' 条，原任务片段共 '+rows.length+' 条。';
    visible.forEach(t => row(list,t,false));
  }
  filter.addEventListener('change',render);
  render();
  rows.filter(t => t.status === 'blocked').forEach(t => row(byId('blocked'),t,true));
  byId('error').hidden = true;
  byId('content').hidden = false;
})().catch(() => {
  document.getElementById('content').hidden = true;
  document.getElementById('error').hidden = false;
});

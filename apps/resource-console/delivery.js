/* Only the bundled, revision-pinned public excerpt is supported here. */
(async () => {
  'use strict';
  const byId = id => document.getElementById(id);
  const snapshot = globalThis.V4_DELIVERY_SNAPSHOT;
  if (!snapshot || !globalThis.V4Management || !globalThis.V4DeliveryFacts ||
      !globalThis.V4ManagementProposal || !globalThis.V4DeliveryPreview || !globalThis.crypto?.subtle) return;
  // Capture immutable JSON bytes before the asynchronous check.
  const encoded = JSON.stringify(snapshot);
  const digest = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(encoded));
  const actual = Array.from(new Uint8Array(digest), n => n.toString(16).padStart(2, '0')).join('');
  if (actual !== 'ddfa21124a2434b30683a4fcbb269a68cbf6f94a3062ffd11c4fb29e8000fea6') return;
  const {ledgerText, metadata, requirements} = JSON.parse(encoded);
  const model = V4Management.parseLedger(ledgerText, {...metadata, now:new Date().toISOString()});
  if (!model.valid || !model.readOnly || model.executionAuthorized || model.goal.assessment !== 'incomplete') return;
  // The original ledger remains usable even if the later comparison source is missing.
  const later = await globalThis.V4DeliveryImpact?.capture(metadata);
  // A later evidence record can explain events without advancing the original plan.
  const progress = await globalThis.V4DeliveryProgress?.capture(metadata);
  const facts = V4DeliveryFacts.fromLedger(model);
  V4DeliveryFacts.render(byId('facts'),facts);

  const titles = new Map([
    ['issue15-exact-candidate','核验自动续做程序的安装与回退'],
    ['wp303-document-export','导出交付文档'],
    ['wp303-quality-handoff','移交独立检查所需的成果'],
    ['wp303-quality-cli','通过命令行提交质量检查'],
    ['wp303-console-bridge-source','连接工作台与本地任务接口'],
    ['wp004-goal-reconciliation-source','对照目标找出未完成的工作'],
    ['wp303-bridge-deadline-source','为本地接口设置等待上限'],
    ['wp303-bridge16-node-validation','检查本地接口的超时处理'],
    ['wp303-browser-registration-runtime','验证浏览器登记任务的流程'],
    ['wp303-browser-finite-approval','验证限时批准及到期拒绝'],
    ['wp303-worker-setup-preflight-source','定义执行节点接入前的检查'],
    ['wp303-worker-setup-preflight-validation','验证执行节点的接入检查'],
    ['wp303-linux-synthetic-execution-source','准备 Linux 模拟任务执行路径'],
    ['wp303-assembled-console-browser','走查组装后的交付工作台'],
    ['wp303-live-resources-validation','检查工作台中的资源状态展示'],
    ['wp303-linux-quality-capsule-source','封装 Linux 质量检查输入'],
    ['wp303-linux-quality-capsule-validation','验证 Linux 质量检查输入'],
    ['wp303-linux-quality-receipt-source','定义 Linux 质量检查回执'],
    ['wp303-linux-quality-receipt-validation','核验 Linux 质量检查回执'],
    ['wp303-linux-quality-recorder-source','设计质量检查记录流程'],
    ['wp303-linux-quality-recorder-validation','验证质量检查记录流程'],
    ['wp303-linux-quality-recorder-domain-preparation','准备隔离的检查记录环境'],
    ['wp303-linux-quality-domain-contract-validation','核对记录环境的输入和输出'],
    ['wp303-linux-quality-bootstrap-runtime','验证质量检查环境的初始化'],
    ['wp303-linux-docker-absence-source','修正容器环境缺失时的判断'],
    ['wp303-linux-docker-absence-validation','验证容器环境缺失时的反馈'],
    ['wp303-linux-quality-prepare-case-admission-preparation','准备质量检查样例的准入材料'],
    ['wp303-console-attention','前端交付与验收'],
    ['issue15-natural-delivery','无人干预的连续交付'],
    ['wp302-stopped-observer','停止旧写者'],
    ['wp303-native-first-delivery','真实 Worker 首单'],
    ['wp303-linux-quality-prepare-case-runtime','Linux 质量检查']
  ]);
  const labels = {ready:'当时可推进',blocked:'受阻',done:'局部完成',unknown:'当前状态待核'};
  // Plain-language impact and follow-up for the pinned ledger slice above.
  const followup = {
    'wp303-console-attention':[
      '只读页面可继续修订。原三条缺证，不能据此验收真实交付。',
      '计划页和资源模拟各有独立结论。核对计划建议、需求版本和原有验收缺口。'],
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
  const button = (parent,text,onClick) => {
    const control = add(parent,'button',text);
    control.type = 'button';
    control.addEventListener('click',onClick);
    return control;
  };
  const title = task => titles.get(task.id) || task.id;
  const namedGap = new Map([
    ['goal-task-loop','连续交付与自动续做'],
    ['sealed-recovery','执行中断后的安全恢复'],
    ['native-lite-delivery','双供应商原生交付'],
    ['console-behavior','交付工作台行为']
  ]);

  // Identity is the task id within this exact ledger, never its WP number or checkpoint.
  const tasks = new Map(model.tasks.map(t => [t.id,t]));
  const work = byId('work');
  const filter = byId('filter');
  const trail = [];
  let origin = null;
  let discardDraft;
  function clearWork() {
    discardDraft?.();
    discardDraft = undefined;
    work.hidden = true;
    work.replaceChildren();
    delete work.dataset.task;
    trail.length = 0;
    origin = null;
  }
  function currentSource() {
    // A different bundle needs a fresh integrity check. Never reuse its predecessor's view.
    try {
      if (globalThis.V4_DELIVERY_SNAPSHOT === snapshot && JSON.stringify(snapshot) === encoded) {
        progress?.check();
        return true;
      }
    } catch { /* Treat unreadable data as unavailable. */ }
    clearWork();
    byId('content').hidden = true;
    byId('content').replaceChildren();
    byId('error').hidden = false;
    byId('error').focus();
    return false;
  }
  function matches(task) {
    return filter.value === 'all' || (filter.value === 'open' ? task.status !== 'done' : task.status === filter.value);
  }
  function row(parent,task) {
    const item = add(parent,'article');
    item.dataset.task = task.id;
    const open = button(item,undefined,() => {
      if (!currentSource()) return;
      clearWork();
      origin = {parent,id:task.id,filter:filter.value,gap:selectedGap};
      showTask(task);
    });
    open.className = 'open-work';
    open.setAttribute('aria-controls','work');
    if (parent===decisions) return open;
    add(open,'small',[task.wpId,task.owner,labels[task.status]].join(' · '));
    add(open,'b',title(task));
    add(open,'code',task.id).className = 'row-id';
    if (followup[task.id]) add(open,'span',followup[task.id][0]).className = 'impact';
  }
  function focusWork() {
    if (!currentSource()) return;
    byId('work-title').focus({preventScroll:true});
    work.scrollIntoView({block:'start'});
  }
  function syncSelection() {
    const task = tasks.get(work.dataset.task);
    const note = byId('selection');
    note.replaceChildren();
    for (const control of document.querySelectorAll('.open-work')) {
      if (control.parentElement.dataset.task === task?.id) control.setAttribute('aria-current','true');
      else control.removeAttribute('aria-current');
    }
    if (!task) return;
    const outside = !matches(task);
    const message = outside ? '当前筛选未包含此项，仍保留详情。' : '已在当前列表中标记。';
    byId('work-scope').textContent = message;
    byId('work-reveal').hidden = !outside;
    button(note,'↑ '+title(task),focusWork);
    add(note,'span',message);
  }
  function closeWork() {
    if (!currentSource()) return;
    const start = origin;
    clearWork();
    filter.value = start.filter;
    renderPlan(start.gap);
    render();
    const row = Array.from(start.parent.children).find(el => el.dataset.task === start.id);
    (row?.querySelector('button') || start.parent.closest('section')).focus();
  }
  function evidenceList(parent,task) {
    const area = add(parent,'div');
    area.className = 'evidence';
    const total = task.evidence.length;
    add(area,'h3','工作包证据 · '+total+' 条引用');
    add(area,'p',total ? '按原账本顺序列出。文件链接固定到账本版本，无法打开时按缺证处理。' : '未登记证据，验收结果未知。');
    let previous;
    if (total>4) {
      previous = add(area,'details');
      add(previous,'summary','另有 '+(total-4)+' 条较早引用，展开查看');
    }
    task.evidence.forEach((ref,i) => {
      const a = add(i<total-4 ? previous : area,'a',ref.label);
      a.href = ref.href;
      a.rel = 'noreferrer';
    });
  }
  function showTask(task) {
    discardDraft?.();
    work.replaceChildren();
    work.dataset.task = task.id;
    const nav = add(work,'div');
    nav.className = 'line';
    const parent = trail[trail.length-1];
    if (parent) {
      button(nav,'← 返回 '+title(parent.task),() => {
        if (!currentSource()) return;
        trail.pop();
        filter.value = parent.filter;
        render();
        showTask(parent.task);
      }).id = 'work-back';
    }
    button(nav,origin.parent===decisions?'返回交付计划':'返回工作包列表',closeWork).id = 'work-close';
    add(work,'strong','原计划 / Lite Alpha · '+task.wpId+' · '+labels[task.status]);
    const heading = add(work,'h2',title(task));
    heading.id = 'work-title';
    heading.tabIndex = -1;
    add(work,'code',task.id).className = 'task-id';
    add(work,'span').id = 'work-scope';
    button(work,'在全部任务中显示',() => {
      if (!currentSource()) return;
      filter.value = 'all';
      render();
      byId('list').querySelector('[aria-current=true]').focus();
    }).id = 'work-reveal';

    progress?.show({work,task,add,button,currentSource,criteria,handoffs});
    discardDraft = V4DeliveryPreview.mount({
      work, task, title:title(task), metadata, ledgerText, requirements,
      add, button, currentSource, later, model, taskTitle:title, namedGap
    });

    const columns = add(work,'div');
    columns.className = 'work-columns';
    const plan = add(columns,'div');
    const proof = add(columns,'div');
    const next = followup[task.id];
    const action = add(plan,'div');
    action.className = 'next-owner';
    add(action,'b',(task.owner || '责任角色未知')+' · '+(task.status==='done'?'原任务记录':'原计划下一步')).className = 'responsible';
    if (next) {
      add(action,'p',next[0]);
      add(action,'div',next[1]);
    } else add(action,'p',task.nextAction || '未知');
    add(plan,'h3','前置任务');
    if (!task.dependencies.length) add(plan,'p','未登记直接依赖。仍须核对受阻原因及验收条件。');
    for (const dep of task.dependencies) {
      const target = tasks.get(dep.id);
      if (!target) {
        add(plan,'p','依赖记录缺失，状态未知。');
        continue;
      }
      const go = button(plan,title(target)+' · '+labels[dep.status]+' →',() => {
        if (!currentSource()) return;
        trail.push({task,filter:filter.value});
        showTask(target);
      });
      go.className = 'dependency';
      go.dataset.id = dep.id;
    }
    add(plan,'h3','关联的验收缺口');
    const gaps = model.gaps.filter(gap => gap.taskIds.includes(task.id));
    if (!gaps.length) add(plan,'p','未登记关联缺口，无法据此判定通过。');
    for (const gap of gaps) {
      const area = add(plan,'details');
      area.dataset.id = gap.id;
      area.className = 'gap';
      const summary = add(area,'summary',namedGap.get(gap.id) || gap.id);
      add(summary,'small',gap.criterion);
      add(area,'b',(gap.owner || '责任角色未知')+' · 最小解除动作');
      add(area,'p',gap.minimumUnblock || '未知').lang = 'en';
      add(area,'b','下次复查条件');
      add(area,'p',gap.nextCheck?.condition || '未知').lang = 'en';
      if (gap.nextCheck?.notBefore) add(area,'time',gap.nextCheck.notBefore);
    }
    const record = add(plan,'details');
    add(record,'summary','原始记录与下一步');
    if (task.blockedReason) add(record,'p',task.blockedReason).lang = 'en';
    add(record,'p',task.progress.milestone).lang = 'en';
    const sourceAction = add(record,'p',task.nextAction || '未知');
    sourceAction.className = 'next-action';
    sourceAction.lang = 'en';

    add(proof,'h3','原计划检查点');
    const sha = task.progress.checkpoint;
    add(proof,'code',typeof sha==='string' && /^[0-9a-f]{40}$/.test(sha) ? sha : '未知').className = 'checkpoint';
    add(proof,'p','未决操作记录数未知。先只读核对原检查点、日志及回执，未核清前不重试。');
    add(proof,'h3','验收标准 · '+task.acceptance.length+' 项');
    const standards = add(proof,'ol');
    standards.className = 'acceptance';
    standards.lang = 'en';
    task.acceptance.forEach(line => add(standards,'li',line));
    if (task.id==='wp303-console-attention') add(proof,'a','核对前端逐项结论与退回说明 ↓').href = '#inspection';
    evidenceList(proof,task);
    const ledger = add(work,'a','查看原账本 · '+metadata.revision);
    ledger.href = model.provenance.sourceUrl;
    ledger.rel = 'noreferrer';
    work.hidden = false;
    syncSelection();
    focusWork();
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
      artifact:'https://github.com/oowanghuan/ai-coding-template/blob/5f0307a7184ef8fddde9bcc9c22ab83ccb6da660/docs/v4/prototype/team.html',
      label:'原版团队演练源码 · 5f0307a ↗',
      review:'https://github.com/oowanghuan/ai-coding-template/blob/4effb8737f43719d4ac7e34975230fc6c5f65d21/docs/v4/evidence/od14-resume-20261212/team-review.json',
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
    a.rel = 'noreferrer';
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
    if (!currentSource()) return;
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
  const rows = model.tasks.slice().sort((a,b) => Number(b.declaredStatus==='ready')-Number(a.declaredStatus==='ready'));
  function render() {
    if (!currentSource()) return;
    const visible = rows.filter(matches);
    const list = byId('list');
    list.replaceChildren();
    byId('count').textContent = '显示 '+visible.length+' 条，原任务片段共 '+rows.length+' 条。';
    visible.forEach(t => row(list,t));
    syncSelection();
  }
  filter.addEventListener('change',render);
  // Scope and display copy belong to the single, integrity-checked public revision.
  const directions = new Map([
    ['wp303-console-attention',['产品与前端','对照两版资源演练，预览计划建议，核对验收差异。']],
    ['issue15-natural-delivery',['项目协调','核对自然唤醒、两项依赖交付和真实额度恢复记录。']],
    ['wp302-stopped-observer',['执行恢复','确认所有原写者停止，核对结果未知的操作。']],
    ['wp303-native-first-delivery',['资源与执行','只读核对原节点、安装和回执，保留双 CLI 验收缺口。']],
    ['wp303-linux-quality-prepare-case-runtime',['质量检查','核对时间戳失败与清理证据，再审兼容修订。']]
  ]);
  const stageNotes = new Map([
    ['goal-task-loop','连续工作需要独立交付与实际恢复证据，收到通知只能证明收件。'],
    ['sealed-recovery','执行方切换前须查清旧写者和未知操作。Team Beta 的扩展条件另验。'],
    ['native-lite-delivery','原生样例有局部结果，双供应商首单、独立检查和 Lite 低风险路径仍待验证。'],
    ['console-behavior','前端可核对计划和证据。首单和 Linux 质量检查各有自己的阻塞，共同缺口不要求串行执行。']
  ]);
  const goalLink = (node,ref) => {
    node.href = ref.href;
    node.rel = 'noreferrer';
  };
  byId('goal-name').textContent = model.goal.title;
  goalLink(byId('charter'),model.references.charter);
  goalLink(byId('stage-proof'),model.goal.acceptanceRef);
  goalLink(byId('goal-ledger'),model.references.ledger);
  const pending = rows.filter(t => t.declaredStatus!=='done');
  const affectedBy = task => rows.filter(other => other.dependencies.some(dep => dep.id===task.id));
  const blocked = pending.filter(t => t.declaredStatus==='blocked');
  const waitingOnBlocked = rows.filter(t => t.dependencies.some(dep => blocked.some(b => b.id===dep.id)));
  const picker = byId('gap-pick');
  const decisions = byId('decisions');
  let selectedGap = 'all';

  function decision(task) {
    const open = row(decisions,task);
    const [direction,check] = directions.get(task.id);
    const label = add(open,'span',direction);
    label.className = 'workstream';
    const status = add(label,'span',labels[task.status]);
    status.className = 'state '+task.status;
    add(open,'b',title(task));
    add(open,'span',followup[task.id][0]).className = 'impact';
    const next = add(open,'span');
    next.className = 'plan-next';
    add(next,'strong',task.owner || '责任角色未知').className = 'checker';
    if (!progress?.cue(next,task,add)) add(next,'span',check);
    const links = add(open,'span');
    links.className = 'relations';
    const deps = task.dependencies.map(d => title(tasks.get(d.id))+'（'+labels[d.status]+'）');
    const downstream = affectedBy(task).map(title);
    add(links,'span',deps.length ? '前置 · '+deps.join('、') : '未登记直接前置').className = 'prereqs';
    add(links,'span',downstream.length ? '直接下游 · '+downstream.join('、') : '未登记直接下游').className = 'affected';
  }

  function renderPlan(choice) {
    progress?.check();
    selectedGap = choice;
    const gap = model.gaps.find(g => g.id===choice);
    const visible = gap ? pending.filter(t => gap.taskIds.includes(t.id)) : pending;
    for (const button of picker.children) {
      button.setAttribute('aria-pressed',String(button.dataset.gap===choice));
    }
    byId('decision-count').textContent = (gap ? namedGap.get(gap.id) : '全部交付')+' · '+visible.length+' 项未完成';
    byId('impact-note').textContent = gap ? stageNotes.get(gap.id) :
      (waitingOnBlocked.length ? '已有任务直接依赖受阻项。' : '本版未登记直接依赖这 '+blocked.length+' 项受阻交付的下游任务。')+
      '阻塞仍影响验收。共用缺口不代表前后依赖。';
    const scope = byId('gap-info');
    scope.replaceChildren();
    if (gap) {
      add(scope,'span',gap.criterion).className = 'criterion';
      add(scope,'b','复查 · '+gap.owner).className = 'gap-owner';
      const record = add(scope,'details');
      add(record,'summary','查看复查条件与证据依据');
      add(record,'p',gap.nextCheck.condition).className = 'gap-condition';
      const last = gap.evidence[gap.evidence.length-1];
      if (last) {
        const link = add(record,'a','原账本末条引用 · '+last.label);
        link.className = 'gap-evidence';
        goalLink(link,last);
        add(record,'p','这里只列 1 / '+gap.evidence.length+' 条缺口引用。验收范围以原文为准。');
      } else add(record,'p','未登记证据引用。');
    }
    decisions.replaceChildren();
    visible.forEach(decision);
    syncSelection();
  }
  for (const gap of [null,...model.gaps]) {
    const key = gap ? gap.id : 'all';
    const choose = button(picker,gap ? namedGap.get(key) : '全部交付',() => {
      if (currentSource()) renderPlan(key);
    });
    choose.dataset.gap = key;
    choose.setAttribute('aria-controls','gap-info decisions');
    const count = gap ? pending.filter(t => gap.taskIds.includes(t.id)).length : pending.length;
    add(choose,'span',String(count));
  }
  renderPlan('all');
  render();
  window.addEventListener('pagehide',() => discardDraft?.());
  window.addEventListener('pageshow',currentSource);
  if (!currentSource()) return;
  byId('error').hidden = true;
  byId('content').hidden = false;
})().catch(() => {
  document.getElementById('content').hidden = true;
  document.getElementById('error').hidden = false;
});

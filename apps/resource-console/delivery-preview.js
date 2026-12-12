/* Read-only UI for the single, verified ledger and requirement excerpt in delivery.js. */
(function (global) {
  'use strict';
  const repo = 'https://github.com/oowanghuan/ai-coding-template';
  const kinds = new Map([
    ['new', ['新增需求', '可以单独验证，保留原来的验收条件。']],
    ['defect', ['原验收缺陷', '指出哪一条原标准未达到，补上可复现的检查。']],
    ['scope', ['范围变更', '说明拟改动的边界。由 Owner 裁定后才能调整约定。']]
  ]);

  function mount({work,task,title,metadata,ledgerText,requirements,add,button,currentSource,
                  later,model,taskTitle,namedGap}) {
    const area = add(work,'div');
    area.className = 'revision';
    const active = () => area.isConnected && work.dataset.task===task.id && currentSource();
    const bar = add(area,'div');
    bar.className = 'revision-bar';
    const open = button(bar,'预览计划建议',() => {
      if (!active()) return;
      panel.hidden = false;
      open.hidden = true;
      open.setAttribute('aria-expanded','true');
      kind.focus();
    });
    open.id = 'revision-open';
    open.setAttribute('aria-controls','revision-panel');
    open.setAttribute('aria-expanded','false');
    add(bar,'span','以原计划为基准，可对照新版。只在本页预览，未保存或分派。');
    const panel = add(area,'div');
    panel.id = 'revision-panel';
    panel.hidden = true;
    add(panel,'h3','为「'+title+'」提出修订');
    add(panel,'p','建议仅限快照观察后 24 小时内预览。切换任务、证据版本或离开页面会清空。请勿输入敏感信息。');
    const chooser = add(panel,'div');
    chooser.className = 'revision-kind';
    const kind = add(chooser,'select');
    kind.id = 'revision-kind';
    kind.setAttribute('aria-label','建议类型');
    for (const [key,[label]] of kinds) add(kind,'option',label).value = key;
    const meaning = add(chooser,'span',kinds.get(kind.value)[1]);
    const inputs = add(panel,'div');
    inputs.className = 'preview-grid';
    function field(id,label,example,max) {
      const box = add(inputs,'label',label);
      const control = add(box,'textarea');
      control.id = id;
      control.rows = 3;
      control.maxLength = max;
      control.autocomplete = 'off';
      control.spellcheck = false;
      control.placeholder = example;
      control.required = true;
      return control;
    }
    const goal = field('contribution','对项目目标的贡献','解决谁的问题，改善哪一步交付？',2048);
    const role = field('suggestion','建议责任与分工','由哪个角色处理，谁独立检查？',512);
    const check = field('criterion','补充一条可检验的标准','在什么条件下，做什么、应看到什么？',1024);
    const error = add(panel,'p');
    error.id = 'revision-error';
    error.setAttribute('role','alert');
    const actions = add(panel,'div');
    actions.className = 'revision-bar';
    const preview = button(actions,'对照原计划',compare);
    preview.id = 'revision-preview';
    button(actions,'取消并清空',() => {
      if (!active()) return;
      discard();
      open.focus();
    }).id = 'revision-cancel';
    const result = add(panel,'div');
    result.id = 'revision-result';
    result.tabIndex = -1;
    result.hidden = true;
    let disposeImpact;

    function invalidate() {
      disposeImpact?.();
      disposeImpact = undefined;
      result.hidden = true;
      result.replaceChildren();
      error.textContent = '';
      meaning.textContent = kinds.get(kind.value)?.[1] || '';
    }
    function discard() {
      goal.value = role.value = check.value = '';
      kind.selectedIndex = 0;
      invalidate();
      panel.hidden = true;
      open.hidden = false;
      open.setAttribute('aria-expanded','false');
    }
    function edit(event) {
      // Nested breakdown fields edit a separate, provisional plan.
      if ([kind,goal,role,check].includes(event.target) && active()) invalidate();
    }
    panel.addEventListener('input',edit);
    panel.addEventListener('change',edit);
    function compare() {
      if (panel.hidden || !active()) return;
      invalidate();
      const classify = kinds.get(kind.value);
      const criterion = check.value.trim();
      if (!classify || !goal.value.trim() || !role.value.trim() || !criterion) {
        error.textContent = '请选好类型并填写贡献、分工和可观察的通过条件。';
        return;
      }
      const condensed = text => text.trim().replace(/\s+/g,' ');
      if (task.acceptance.some(line => condensed(line)===condensed(criterion))) {
        error.textContent = '这条标准已在原计划中。请补充不同的检查条件。';
        return;
      }
      let draft;
      try {
        draft = V4ManagementProposal.createDraft(
          {ledgerText,metadata:{...metadata,now:new Date().toISOString()}},
          {taskId:task.id,goalContribution:goal.value,responsibilitySuggestion:role.value,
           acceptanceAdditions:[criterion]}
        );
      } catch (e) {
        error.textContent = e.code==='stale_snapshot' ? '快照已过期。请保留历史查看，核对更新的账本后再建议。'
          : '无法核实输入或快照。请检查内容与版本。';
        return;
      }
      const {subject,proposed} = draft;
      if (subject.sourceRevision!==metadata.revision || subject.ledgerSha256!==metadata.ledgerSha256 ||
          subject.taskId!==task.id || draft.status!=='draft' || draft.registered || draft.assigned ||
          draft.accepted || draft.executionAuthorized || draft.authorityWritten || draft.providerLive) {
        error.textContent = '建议与原任务或只读边界不符。';
        return;
      }
      add(result,'h3',classify[0]+' · 仅预览，未登记');
      add(result,'code',subject.wpId+' / '+subject.taskId+' · '+subject.sourceRevision);
      add(result,'b','原任务范围 · '+title+' · '+subject.originalTask.dependencies.length+' 项登记前置');
      const diff = add(result,'div');
      diff.className = 'preview-grid';
      function pair(label,oldValue,newValue) {
        const cell = add(diff,'div');
        add(cell,'b',label);
        add(cell,'small','账本原文');
        add(cell,'div',oldValue);
        add(cell,'small','本次建议');
        add(cell,'strong',newValue);
      }
      const original = subject.originalTask;
      pair('目标贡献','未单列，具体贡献未知',proposed.goalContribution);
      pair('责任分工',(original.ownerRole || '未知')+' · 执行人未知',proposed.responsibilitySuggestion);
      pair('验收条件','保留原 '+original.acceptance.length+' 项',proposed.acceptanceAdditions[0]);
      if (global.V4DeliveryImpact) {
        const originalKind = kind.value;
        function validDraft() {
          if (!active()) return false;
          const age = Date.now()-Date.parse(metadata.observedAt);
          const stale = !Number.isFinite(age) || age<0 || age>86400000;
          if (!stale && kind.value===originalKind && goal.value.trim()===proposed.goalContribution &&
              role.value.trim()===proposed.responsibilitySuggestion &&
              check.value.trim()===proposed.acceptanceAdditions[0]) return true;
          invalidate();
          error.textContent = stale ? '原快照已过期或时间不可核实，无法继续拆解。' : '原建议已变化，请重新对照。';
          error.tabIndex = -1;
          error.focus();
          return false;
        }
        disposeImpact = V4DeliveryImpact.attach({result,draft,kind:originalKind,original:{ledgerText,metadata},
          model,taskTitle,namedGap,later,active:validDraft,add,button});
      } else {
        add(result,'p','无法核对新版影响。原建议仅供查看。');
      }
      const scope = add(result,'details');
      add(scope,'summary','展开原任务安排和全部验收标准');
      add(scope,'p',original.nextAction || '原任务安排未知').lang = 'en';
      const list = add(scope,'ol');
      list.lang = 'en';
      original.acceptance.forEach(item => add(list,'li',item));
      add(result,'p','下一步由 Project Lead 核对原标准、条件能否实测和所需裁定。人员、交期与费用未确认。');
      result.hidden = false;
      result.focus({preventScroll:true});
      result.scrollIntoView({block:'nearest'});
    }
    const trace = requirements.resource_trace;
    if (task.id===trace.delivery.task_id) {
      historyView({work,task,metadata,requirements,add,button,active,discard});
    }
    return discard;
  }

  function historyView({work,task,metadata,requirements,add,button,active,discard}) {
    const trace = requirements.resource_trace;
    const prior = trace.prior_context;
    const goal = requirements.distinct_goal_plan;
    const versions = new Map([
      ['current',['资源反查',trace.delivery]],
      ['prior',['原版演练',prior.evidence]],
      ['goal',['另项 · 项目计划',goal.delivery]]
    ]);
    const section = add(work,'div');
    section.id = 'requirement';
    add(section,'h3','需求与成果');
    const switcher = add(section,'div');
    switcher.className = 'version-switch';
    switcher.setAttribute('role','group');
    switcher.setAttribute('aria-label','选择同包的成果版本');
    const page = add(section,'div');
    page.id = 'version-result';
    function link(parent,label,url) {
      const a = add(parent,'a',label+' ↗');
      a.href = url;
      a.rel = 'noreferrer';
    }
    const issue = (parent,label,event) => link(parent,label+' '+event.comment,event.url);
    const evidence = (parent,label,ref) => link(parent,label,repo+'/blob/'+ref.revision+'/'+ref.file);
    for (const [key,[label,item]] of versions) {
      const tab = button(switcher,label+' · '+item.implementation.slice(0,7),() => {
        if (!active() || page.dataset.version===key) return;
        discard();
        select(key);
      });
      tab.dataset.version = key;
      tab.setAttribute('aria-controls',page.id);
    }
    function select(key) {
      const item = versions.get(key)[1];
      const plan = key==='goal';
      const baseline = key==='prior';
      for (const tab of switcher.children) tab.setAttribute('aria-pressed',String(tab.dataset.version===key));
      page.dataset.version = key;
      page.replaceChildren();
      const intro = add(page,'div');
      intro.className = 'version-intro';
      const request = add(intro,'div');
      add(request,'b',plan ? '同包另一项交付 · 固定计划' : '新增需求 · 角色与执行资源');
      add(request,'p',plan ? 'Owner 从真实目标查看哪些交付可推进、哪些缺证，再返回原入口。' :
        trace.users.join('、')+' · '+trace.goal);
      if (plan) {
        issue(request,'计划来源',goal.origin);
        evidence(request,'原计划依据',item.source_evidence);
      } else {
        issue(request,'原反馈',trace.feedback);
        issue(request,'Lead 采纳',trace.lead_adoption);
        if (baseline) issue(request,'此前的演练请求',prior.feedback);
      }
      const pass = add(request,'ul');
      const criteria = plan ? ['区分直接依赖与共用缺口。','用原任务 ID 返回相同筛选和焦点。'] : trace.acceptance;
      criteria.forEach(line => add(pass,'li',line));
      const observation = add(intro,'div');
      observation.className = 'observed';
      observation.setAttribute('role','status');
      add(observation,'b',plan ? '只读计划 · 单独评审' : baseline ? '旧版基线 · 模拟' : '新版结果 · 模拟');
      add(observation,'p',item.observed);
      add(observation,'div',baseline ? prior.applicability : item.limits);
      if (!plan) add(observation,'div','演练没有发生真实接管。');
      const findings = add(page,'div');
      findings.className = 'preview-grid';
      const independent = add(findings,'div');
      add(independent,'b','独立检查');
      add(independent,'p','仅通过本版走查');
      evidence(independent,'非作者报告',item.independent.evidence);
      const advisor = add(findings,'div');
      add(advisor,'b','Advisor · 限定 GO');
      add(advisor,'p',item.advisor.scope);
      issue(advisor,'静态核对',item.advisor.review);
      const owner = add(findings,'div');
      add(owner,'b','Owner 验收');
      add(owner,'p','未知 · 无本版签认证据');
      add(owner,'span','实际 Worker 未知');
      const details = add(page,'details');
      details.id = 'execution';
      add(details,'summary','查看实施、检查记录与准确版本');
      details.addEventListener('toggle',() => {
        if (details.open && details.isConnected) active();
      });
      add(details,'code',task.wpId+' / '+item.task_id);
      add(details,'p',item.action);
      add(details,'p','Project Lead 负责组织与请审。执行人没有公开绑定，模拟身份不参与归属。');
      issue(details,'Lead 责任确认',requirements.lead_responsibility);
      if (item.lead_receipt) evidence(details,'Lead 收件记录',item.lead_receipt);
      if (plan) {
        add(details,'p','计划页原账本 '+item.source_ledger+'。初稿未执行，修订链接文案后再走查。');
        link(details,'初稿 '+item.earlier_source.implementation,repo+'/commit/'+item.earlier_source.implementation);
        evidence(details,'初稿检查',item.earlier_source.source_review);
      }
      add(details,'code','实现 '+item.implementation);
      for (const file of Object.keys(item.files)) {
        link(details,file.split('/').pop(),repo+'/blob/'+item.implementation+'/'+file);
      }
      add(details,'code','受审 '+item.subject);
      link(details,'PR #'+item.pr,repo+'/pull/'+item.pr);
      link(details,'受审提交',repo+'/commit/'+item.subject);
      issue(details,'本版请审',item.request);
      evidence(details,'源码检查',item.source_review);
      evidence(details,'双轮记录',item.checks);
      const runs = add(details,'ul');
      for (const run of item.runs) {
        const label = run.role==='author' ? '作者' : '非作者';
        add(runs,'li',label+' · '+run.action+' · '+run.preflight+' 项预检、'+run.groups+
          ' 组检查、'+run.layouts+' 处布局 · '+(run.result==='passed'?'通过':'结果未知'));
      }
      add(details,'p','独立检查 · '+item.independent.reviewer);
      add(details,'code',item.independent.decision);
      if (baseline) add(details,'p',item.limits);
      issue(details,'需求追溯建议',requirements.request);
      link(details,'分版证据原文',repo+'/blob/'+metadata.revision+
        '/docs/v4/evidence/od14-resume-20261212/requirement-events.json');
    }
    select('current');
  }
  global.V4DeliveryPreview = Object.freeze({mount});
})(globalThis);

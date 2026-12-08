(function () {
  'use strict';
  const $ = id => document.getElementById(id);
  const labels = {ready:'可推进',blocked:'受阻塞',done:'局部已完成',unknown:'信息待核对'};
  const titles = {'wp303-console-attention':'管理工作台：目标、责任与交付总览',
    'wp303-native-first-delivery':'真实 Worker 的首次完整交付',
    'issue15-natural-delivery':'无需新评论的持续交付',
    'wp302-stopped-observer':'中断后的写者停止与安全恢复'};
  const text = value => typeof value === 'string' && value.trim() ? value : '未记录';
  const joined = values => Array.isArray(values) && values.length ? values.map(text).join('\n') : '未记录';
  function el(tag, value, cls) {
    const node = document.createElement(tag);
    if (value !== undefined) node.textContent = String(value);
    if (cls) node.className = cls;
    return node;
  }
  function field(dl, name, value) { dl.append(el('dt', name), el('dd', text(value))); }
  function safeLink(label, href) {
    if (typeof href !== 'string') return el('span', text(label));
    try {
      const url = new URL(href);
      if (url.origin !== 'https://github.com' || !url.pathname.startsWith('/oowanghuan/ai-coding-template/') || url.username || url.password) throw new Error('source');
      const a = el('a', text(label)); a.href = url.href; a.target = '_blank'; a.rel = 'noopener noreferrer'; return a;
    } catch (_) { return el('span', text(label) + '（未提供可信来源链接）'); }
  }
  function evidenceLinks(container, entries) {
    container.replaceChildren();
    if (!Array.isArray(entries) || !entries.length) {container.append(el('p','未记录原始证据；不能据此判定验收通过。','muted'));return;}
    container.append(el('p','原记录引用（此页面未核验原件或独立验收）：','muted'));
    entries.forEach(ref => container.append(safeLink(ref.label || ref.path, ref.href)));
  }
  function showTask(task) {
    $('management-detail-title').textContent = titles[task.id] || task.id;
    const dl = $('management-detail-fields'); dl.replaceChildren();
    field(dl,'原任务 / 工作包',task.id + ' / ' + task.wpId);
    field(dl,'状态记录',labels[task.status] + ' · canonical: ' + text(task.state) + ' · 原投影: ' + text(task.declaredStatus));
    field(dl,'责任角色',task.owner);
    field(dl,'上位目标来源','未记录任务到上位目标的明确引用，待 Project Lead 补齐；工作包编号和验收缺口编号不能替代目标关联。');
    field(dl,'关联验收缺口',joined(task.gapIds || task.goalIds));
    field(dl,'授权来源',text(task.authorization.reference) + '\n到期：' + (task.authorization.expiresAt === null ? '未指定；不代表无限执行权' : text(task.authorization.expiresAt)) + '\n有效性仍须执行前核对');
    field(dl,'依赖',task.dependencies.length ? task.dependencies.map(d => d.id + ' · ' + (labels[d.status] || '待核对')).join('\n') : '原记录没有声明依赖；不证明不存在外部阻塞');
    field(dl,'验收条件',joined(task.acceptance));
    field(dl,'已报告进展',task.progress.milestone);
    field(dl,'原检查点',task.progress.checkpoint);
    field(dl,'阻塞',task.blockedReason || '原字段为空；不等于运行条件已满足');
    field(dl,'下一步',task.nextAction);
    field(dl,'信息待核对',task.issues.length ? task.issues.map(i => i.message).join('\n') : '本页字段检查未发现问题；不是工程验收');
    evidenceLinks($('management-detail-links'),task.evidence);
    $('management-detail').showModal();
  }
  function renderTasks(view) {
    const query = $('management-search').value.trim().toLocaleLowerCase();
    const filter = $('management-filter').value;
    const tasks = view.tasks.filter(t => (filter === 'all' || t.status === filter) && [t.id,t.wpId,t.owner,t.nextAction,titles[t.id]].filter(Boolean).join(' ').toLocaleLowerCase().includes(query));
    $('management-task-count').textContent = tasks.length + ' 条 / 已登记 ' + view.tasks.length + ' 条';
    $('management-no-tasks').hidden = tasks.length !== 0;
    const cards = $('management-tasks'); cards.replaceChildren();
    tasks.forEach(task => {
      const card = el('article',undefined,'card'); card.dataset.taskId = task.id;
      const head = el('div',undefined,'card-head'); head.append(el('span',task.wpId + ' / ' + task.id,'card-id'),el('span',labels[task.status] || '信息待核对','chip ' + (task.status === 'ready' ? 'running' : task.status === 'blocked' ? 'warn' : 'neutral')));
      const meta = el('div',undefined,'management-task-meta'); meta.append(el('span','责任角色：' + text(task.owner)),el('span','授权引用：' + text(task.authorization.reference)));
      card.append(head,el('h3',titles[task.id] || task.id),meta);
      if (task.status === 'blocked') card.append(el('p','阻塞：' + text(task.blockedReason)));
      const next = text(task.nextAction);
      card.append(el('p',next.length > 220 ? next.slice(0,220) + '…（完整下一步见详情）' : next,'management-next'));
      card.append(el('p','目标关联未补齐 · 当前片段的验收缺口映射不等于上位目标来源','management-relation'));
      if (task.issues.length) card.append(el('p',task.issues.map(i=>i.message).join('；'),'management-relation'));
      const button = el('button','查看责任、验收与证据','button secondary'); button.type = 'button'; button.addEventListener('click',()=>showTask(task));card.append(button);cards.append(card);
    });
  }
  function render(view) {
    if (!view.ok) throw new Error(view.issues.map(i=>i.message).join('；') || '账本无法解析');
    $('management-project').textContent = view.project;
    $('management-goal-title').textContent = view.goal.title;
    $('management-stage').textContent = view.stage.label;
    $('management-assessment').textContent = view.goal.assessment === 'incomplete' ? '完整产品尚未验收' : '总体结论需核对原验收证据';
    const notices = $('management-warnings'); notices.replaceChildren();
    const freshness = view.provenance.freshness;
    notices.append(el('p',freshness === 'stale' ? '快照已超过 24 小时，当前状态可能已变化。请核对原账本，不能据此启动任务。' : '这是冻结时刻的公开账本，当前进展可能已变化；不是实时运行状态。'));
    view.issues.filter(issue=>!issue.taskId).forEach(issue=>notices.append(el('p',issue.message)));
    const taskIssues = view.tasks.filter(task=>task.issues.length);
    if (taskIssues.length) notices.append(el('p',taskIssues.length+' 条任务记录含待核对事项，具体原因见各任务详情。'));
    const counts = $('management-counts');counts.replaceChildren();
    [['ready','可推进'],['blocked','受阻塞'],['done','局部已完成'],['unknown','信息待核对']].forEach(([key,label])=>{const card=el('article');card.append(el('span',label),el('strong',view.counts[key]),el('small','仅限已登记任务片段'));counts.append(card);});
    renderTasks(view);
    const gaps = $('management-gaps');gaps.replaceChildren();
    if (!view.gaps.length) gaps.append(el('p','缺少总体验收差距记录，不能视为目标完成。','empty'));
    view.gaps.forEach(gap=>{const card=el('article',undefined,'card');card.append(el('span',gap.wpId + ' / ' + gap.id,'card-id'),el('h3',gap.criterion),el('p','责任：' + text(gap.owner)),el('p','解除条件：' + text(gap.minimumUnblock)),el('p','下一检查：' + text(gap.nextCheck && gap.nextCheck.condition),'management-next'),el('p','检查时间下限：' + (gap.nextCheck && gap.nextCheck.notBefore || '未指定，以原条件变化为准')),el('p','Owner 裁定：' + (gap.ownerDecisionRequired === true ? '原记录要求裁定' : gap.ownerDecisionRequired === false ? '原记录无需重复批准' : '未记录')));gaps.append(card);});
    const source = view.provenance;const dl=$('management-provenance');dl.replaceChildren();
    field(dl,'项目',source.project);field(dl,'来源类型','V4 项目任务账本；不是产品 Store，也不是合成演示');
    field(dl,'冻结版本',source.revision);field(dl,'观察时间',source.observedAt);field(dl,'原文 SHA256',source.ledgerSha256);
    field(dl,'投影范围','原账本 continuation-ready 片段及 goal_review；未覆盖全部历史工作包，不推算整体完成率');
    const links = $('management-source-links');links.replaceChildren();
    const base='https://github.com/oowanghuan/ai-coding-template/';
    [['原任务账本',source.sourceUrl],['产品目标',base+'blob/'+source.revision+'/docs/v4/V4_CHARTER.md'],['验收计划',base+'blob/'+source.revision+'/docs/v4/V4_ACCEPTANCE_PLAN.md'],['评审与决定',base+'issues/3'],['目标连续性整改',base+'issues/16']].forEach(([name,href])=>{const a=safeLink(name,href);a.className='button secondary';links.append(a);});
    $('management-content').hidden=false;
  }
  try {
    const snapshot=globalThis.V4_MANAGEMENT_SNAPSHOT;
    if (!snapshot || !globalThis.V4Management) throw new Error('缺少冻结的账本或解析组件，未显示任何成功状态。');
    const view=globalThis.V4Management.parseLedger(snapshot.ledgerText,{...snapshot.metadata,now:new Date().toISOString()});
    render(view);
    $('management-search').addEventListener('input',()=>renderTasks(view));
    $('management-filter').addEventListener('change',()=>renderTasks(view));
    $('management-close').addEventListener('click',()=>$('management-detail').close());
  } catch (error) {
    $('management-content').hidden=true;const box=$('management-error');box.hidden=false;box.textContent='无法展示项目计划：'+error.message+' 请核对原账本。';
  }
})();

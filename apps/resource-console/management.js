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
  let receiptGeneration=0,receiptHandoffs=null,receiptContext=null;
  function clearReceipt(message) {
    receiptHandoffs=null;receiptContext=null;$('receipt-content').hidden=true;
    $('receipt-fields').replaceChildren();$('receipt-links').replaceChildren();
    $('receipt-followup').hidden=true;
    for(const id of ['receipt-followup-fields','receipt-followup-links','receipt-followup-coverage'])$(id).replaceChildren();
    for(const id of ['receipt-followup-status','receipt-followup-source','receipt-followup-next'])$(id).textContent='';
    $('receipt-handoff').hidden=true;$('receipt-handoff').textContent='';
    $('receipt-responsibility').disabled=true;$('receipt-delivery').disabled=true;
    $('receipt-status').textContent=message;delete $('receipt-status').dataset.status;
    $('receipt-handoff-status').textContent='以下是原历史准备文本；实际处理以独立回执为准，查看不会再次提交。';
  }
  async function showReceipt(task) {
    const generation=++receiptGeneration,snapshot=globalThis.V4_MANAGEMENT_SNAPSHOT;
    const raw=globalThis.V4_MANAGEMENT_RECEIPT_RAW,serial=JSON.stringify(snapshot);
    clearReceipt('正在核对原任务的固定历史回执；尚未显示登记结果。');
    try {
      if(!globalThis.V4ManagementReceipt)throw Error('receipt_component_missing');
      const result=await globalThis.V4ManagementReceipt.inspect(raw,{snapshot,taskId:task.id,now:new Date().toISOString()});
      if(generation!==receiptGeneration)return;
      if(snapshot!==globalThis.V4_MANAGEMENT_SNAPSHOT || serial!==JSON.stringify(globalThis.V4_MANAGEMENT_SNAPSHOT) || raw!==globalThis.V4_MANAGEMENT_RECEIPT_RAW){clearReceipt('来源在核对期间变化，请关闭后重新选择任务；没有采用旧回执。');return;}
      const statuses={recorded_advice:'历史建议已登记；后续责任确认与独立有限检查已记录，整体任务仍未验收',wrong_task:'本任务没有随包核对的登记回执；不能借用其他任务的记录',missing_receipt:'缺少随包原回执，不能判断登记结果',partial_receipt:'原回执材料不完整，请由 Lead 核对原记录',conflicting_receipt:'回执与固定原件不一致，未采用',unverifiable_receipt:'回执或校验组件不可用，未显示登记成功',unverifiable_source:'当前来源无法核对，未将历史回执套用到该来源',conflicting_source:'当前来源已变化或冲突，请由 Lead 对账；未自动迁移旧建议',stale_source:'当前冻结来源已过期，请先核对最新账本；不据此推进处理'};
      if(!result || !Object.hasOwn(statuses,result.status) || result.readOnly!==true || ['assigned','accepted','executionAuthorized','authorityWritten','live'].some(k=>result[k]!==false))throw Error('receipt_result_invalid');
      $('receipt-status').textContent=statuses[result.status];$('receipt-status').dataset.status=result.status;
      if(result.status!=='recorded_advice')return;
      const d=result.details,fields=$('receipt-fields');
      field(fields,'已记录的目标贡献',d.goalAdvice);field(fields,'已记录的职责建议',d.responsibilityAdvice);
      field(fields,'原提案来源',d.proposalSource);field(fields,'历史登记提交',d.registeredCommit);field(fields,'当前冻结来源（已推进）',d.currentSource);
      field(fields,'原回执观察时间',d.observedAt);field(fields,'当前快照观察时间',d.currentObservedAt);
      field(fields,'原责任角色',d.ownerRole+'；角色记录不等于实际人员已认领');field(fields,'原验收标准',joined(d.acceptance));
      field(fields,'提案 / 选择 SHA256',d.proposalSha256+'\n'+d.selectionSha256);field(fields,'原评审 / 登记正文 SHA256',d.reviewBodySha256+'\n'+d.commentBodySha256);
      d.links.forEach(ref=>$('receipt-links').append(safeLink(ref.label,ref.href)));
      const f=result.followup;
      if(!f || f.status!=='recorded_historical_followup' || f.readOnly!==true || f.sourceNewerThanSnapshot!==true || ['assigned','accepted','executionAuthorized','authorityWritten','live'].some(k=>f[k]!==false))throw Error('followup_result_invalid');
      $('receipt-followup-status').textContent='后续历史责任确认已记录；独立有限检查 GO（整体未验收）';
      $('receipt-followup-source').textContent='本次处理依据 '+f.sourceRevision+' 晚于上方冻结快照 '+f.snapshotRevision+'；这是随后记录的历史处理，不会刷新快照、改变任务状态或证明实时远端状态。';
      const followupFields=$('receipt-followup-fields');
      field(followupFields,'实际承担者 / 原角色',f.leadIdentity+' / '+f.leadRole);
      field(followupFields,'责任确认',f.leadConclusion);field(followupFields,'独立有限检查',f.deliveryConclusion);
      field(followupFields,'确认 / 检查时间',f.confirmedAt+'\n'+f.checkedAt);
      field(followupFields,'原发布观察 / 独立读回时间',f.observedAt+'\n'+f.reviewedAt);
      field(followupFields,'实际记录提交',f.recordCommit);field(followupFields,'本次检查的历史页面源码',f.presentationSource);
      field(followupFields,'Lead 确认 / 独立检查 SHA256',f.hashes.lead+'\n'+f.hashes.delivery);
      f.links.forEach(ref=>$('receipt-followup-links').append(safeLink(ref.label,ref.href)));
      const conclusions={GO_WITHIN_FIXED_RECEIPT_SLICE:'仅本次固定回执范围通过',NOT_ASSESSED_BY_THIS_SLICE:'本次未评估',GO_FOR_EXACT_SOURCE_AND_ENUMERATED_CASES_ONLY:'仅准确源码与已列测试通过',GO_FOR_SELECTED_ORIGINAL_TASK_RECEIPT_VIEW:'仅所选原任务回执视图通过',GO_FOR_FIXED_INPUT_FAILURE_AND_PENDING_HANDOFF_BEHAVIOR:'仅固定输入拒绝与历史待处理材料行为通过'};
      f.acceptanceCoverage.forEach(row=>{
        const section=el('section',undefined,'receipt-panel');section.append(el('h5',row.index+'. '+row.criterion),el('p',conclusions[row.conclusion] || '结论待核对'));
        section.append(el('p','已观察：'));const observed=el('ul');row.observed.forEach(value=>observed.append(el('li',value)));section.append(observed);
        section.append(el('p','尚未证明：'));const pending=el('ul');row.notEstablished.forEach(value=>pending.append(el('li',value)));section.append(pending);
        $('receipt-followup-coverage').append(section);
      });
      $('receipt-followup-next').textContent=f.nextAction;$('receipt-followup').hidden=false;
      receiptHandoffs=result.handoffs;receiptContext={snapshot,serial,raw};$('receipt-content').hidden=false;
      $('receipt-responsibility').disabled=false;$('receipt-delivery').disabled=false;
    } catch (_) {if(generation===receiptGeneration)clearReceipt('回执组件或原始材料无法核对；没有显示登记成功，也没有修改任务。');}
  }
  function closeDetail(){receiptGeneration++;clearReceipt('尚未核对随包回执。');$('management-detail').close();}
  function showTask(task) {
    $('management-propose-task').dataset.taskId = task.id;
    $('management-propose-task').disabled = task.status === 'unknown';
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
    showReceipt(task);
    $('management-detail').showModal();
  }
  function proposalForm(view, snapshot) {
    const select = $('proposal-task');
    view.tasks.forEach(task => {
      const option = el('option',task.wpId+' · '+(titles[task.id] || task.id));
      option.value=task.id;option.disabled=task.status==='unknown';select.append(option);
    });
    let draft = null;
    function clearComparison() {
      $('proposal-comparison').hidden=true;$('proposal-comparison-status').textContent='';
      delete $('proposal-comparison-status').dataset.outcome;
      ['proposal-comparison-source','proposal-comparison-issues','proposal-comparison-diffs','proposal-suggested-changes'].forEach(id=>$(id).replaceChildren());
      $('proposal-changes-title').hidden=true;$('proposal-suggested-changes').hidden=true;
      $('proposal-registration-preview').hidden=true;$('proposal-registration-preview').open=false;
      $('proposal-registration-text').textContent='';
    }
    function invalidate(message) {
      draft=null;$('proposal-raw').hidden=true;$('proposal-raw').open=false;$('proposal-result').textContent='';
      $('proposal-preview').hidden=true;$('proposal-preview').replaceChildren();
      $('proposal-download').disabled=true;$('proposal-message').textContent=message;
      $('proposal-reconcile').disabled=true;clearComparison();
    }
    $('management-proposal-form').addEventListener('input',()=>invalidate('草稿已变更，请重新预览；原提案不能继续导出。'));
    select.addEventListener('change',()=>invalidate('已更换原任务，请核对目标和责任建议，再重新预览。'));
    $('management-propose-task').addEventListener('click',()=>{
      select.value=$('management-propose-task').dataset.taskId;
      invalidate('已选中原任务。填写建议并预览，不会改变该任务的登记状态。');
      closeDetail();$('management-proposal-panel').scrollIntoView();$('proposal-goal').focus();
    });
    $('management-proposal-form').addEventListener('submit',event=>{
      event.preventDefault();invalidate('正在核对原任务与来源。');
      try {
        if (!globalThis.V4ManagementProposal) throw new Error('提案组件未加载；原任务未修改。');
        const input={taskId:select.value,goalContribution:$('proposal-goal').value,
          responsibilitySuggestion:$('proposal-responsibility').value,
          acceptanceAdditions:$('proposal-acceptance').value.split(/\r?\n/).map(s=>s.trim()).filter(Boolean)};
        draft=globalThis.V4ManagementProposal.createDraft({ledgerText:snapshot.ledgerText,metadata:{...snapshot.metadata,now:new Date().toISOString()}},input);
        $('proposal-result').textContent=JSON.stringify(draft,null,2);$('proposal-raw').hidden=false;$('proposal-download').disabled=false;
        $('proposal-reconcile').disabled=false;
        const preview=$('proposal-preview');field(preview,'原任务',draft.subject.taskId);
        field(preview,'目标贡献建议',draft.proposed.goalContribution);field(preview,'责任建议',draft.proposed.responsibilitySuggestion);
        field(preview,'验收补充',draft.proposed.acceptanceAdditions.length?joined(draft.proposed.acceptanceAdditions):'未增加条件，原验收标准保持不变');
        field(preview,'提案状态','待核对，尚未提交或登记；没有分派任务或签认验收');preview.hidden=false;
        $('proposal-message').textContent='待核对提案已生成，尚未提交、登记、分派或验收。Lead 核对原来源后才能更新原账本。';
      } catch(error) {
        const reasons={invalid_input:'请核对目标与责任建议的长度，以及最多8项、每项不超过1024字的验收补充',invalid_snapshot:'原项目、版本或来源存在缺失或冲突',stale_snapshot:'原快照已过时，须先核对最新账本',unknown_task:'原任务或必要字段无法确认',source_unavailable:'来源组件未加载'};
        invalidate('无法生成提案：'+(reasons[error.code] || '提案组件不可用')+'；原任务未修改。');
      }
    });
    $('proposal-clear').addEventListener('click',()=>{$('management-proposal-form').reset();invalidate('草稿已清除；没有任务或授权被修改。');});
    $('proposal-reconcile').addEventListener('click',()=>{
      clearComparison();if (!draft) return;
      $('proposal-comparison').hidden=false;
      const outcomes={reviewable_preview:'字段未发现冲突，仍须 Lead 核对后登记',source_advanced:'账本版本已推进：保留差异，不能自动套用旧提案',conflict:'原任务或来源存在冲突：须先处理差异',unverifiable:'缺少可核对的来源或来源已过时',invalid_proposal:'提案与原来源不一致，不能用于登记'};
      const reasons={proposal_not_bounded_json:'提案格式或大小超出可核对范围',comparison_context_invalid:'检查时间或来源输入无效',proposal_time_invalid:'提案时间无效或晚于检查时间',source_api_unavailable:'来源组件未加载',original_proposal_mismatch:'提案与原任务、来源或建议不一致',original_proposal_unverifiable:'原提案无法从原始来源重新核对',current_observation_older_than_original:'对照来源早于提案原来源，不能据此判断最新状态',current_source_or_task_unverifiable:'较新来源或任务缺失、过期或存在未知字段',source_identity_inconsistent:'同一来源标识对应不同内容，需核对原件',original_task_or_authority_changed:'原任务或授权的关键字段已变化',source_advanced_requires_lead_reconciliation:'来源已推进，请按显示的差异核对，不会自动迁移旧建议',same_supplied_source_and_task:'两份来源与任务字段一致；这不是实时权威核验',preview_size_limit:'差异超出单次预览大小，请由 Lead 核对原始记录'};
      try {
        if (!globalThis.V4ManagementReconcile) throw new Error('missing_component');
        const result=globalThis.V4ManagementReconcile.preview(draft,{originalSnapshot:snapshot,currentSnapshot:globalThis.V4_MANAGEMENT_CURRENT_SNAPSHOT,now:new Date().toISOString()});
        if (!result || !Object.hasOwn(outcomes,result.outcome) || result.readOnly!==true || ['registered','assigned','accepted','executionAuthorized','authorityWritten','providerLive'].some(key=>result[key]!==false)) throw new Error('invalid_result');
        $('proposal-comparison-status').textContent=outcomes[result.outcome];$('proposal-comparison-status').dataset.outcome=result.outcome;
        const dl=$('proposal-comparison-source');
        for (const [key,name] of [['original','提案原来源'],['current','本次对照来源']]) {
          const source=result.source && result.source[key];
          field(dl,name+'版本',source && source.revision);field(dl,name+'观察时间',source && source.observedAt);
          field(dl,name+'原文 SHA256',source && source.ledgerSha256);
        }
        field(dl,'来源核实范围','随包冻结的公开来源声明；本页未实时查询 GitHub，也未证明当前写入权限');
        const issues=$('proposal-comparison-issues');
        (result.reasonCodes || []).forEach(code=>issues.append(el('p',reasons[code] || '存在待核对记录，详见差异；未变更任何任务')));
        const fieldNames={id:'任务标识',wpId:'工作包',status:'原投影状态',state:'任务生命周期',ownerRole:'责任角色',authorization:'原授权',dependencies:'依赖',acceptance:'原验收标准',nextAction:'下一步',blockedReason:'阻塞记录',updatedAt:'任务更新时间',progress:'进展与证据',effectiveStatus:'可用状态',authorizationCondition:'授权条件',batch_id:'原批次',scope_ref:'原范围',authorization_ref:'原批准引用',control:'计划运行状态',expires_at:'原期限',activation_budget:'原激活预算',goal_review:'总体目标与验收缺口',ledgerSha256:'原文 SHA256',revision:'来源版本'};
        const diffs=$('proposal-comparison-diffs');
        for (const diff of result.differences || []) {
          const name=fieldNames[diff.field.replace(/^(task|plan|source)\./,'')] || '待核对字段';
          const detail=el('details');detail.append(el('summary',name+(diff.critical?' · 关键冲突':' · 已变化')));
          const fields=el('dl');field(fields,'提案原记录',typeof diff.before==='string'?diff.before:JSON.stringify(diff.before,null,2));
          field(fields,'对照记录',typeof diff.current==='string'?diff.current:JSON.stringify(diff.current,null,2));
          detail.append(fields);diffs.append(detail);
        }
        if (result.proposedChanges) {
          const changes=result.proposedChanges,preview=$('proposal-suggested-changes');
          field(preview,'目标关联原记录','原任务未登记明确的上位目标关联；下面只是目标贡献建议');
          field(preview,'目标贡献建议',changes.goalContribution.proposedAdvice);
          field(preview,'对照账本责任角色',changes.responsibility.currentRole);
          field(preview,'责任安排建议',changes.responsibility.proposedAdvice+'\n建议不修改原责任角色，也不代表人员已认领。');
          field(preview,'对照账本原验收条件',joined(changes.acceptance.current));
          field(preview,'建议补充条件',changes.acceptance.additions.length?joined(changes.acceptance.additions):'无补充，保留原验收条件');
          $('proposal-changes-title').hidden=false;preview.hidden=false;
        }
        if (result.drafts && typeof result.drafts.markdown==='string' && result.drafts.markdown) {
          $('proposal-registration-text').textContent=result.drafts.markdown+'\n\n'+result.drafts.issue3;
          $('proposal-registration-preview').hidden=false;
        }
      } catch (_) {
        clearComparison();$('proposal-comparison').hidden=false;
        $('proposal-comparison-status').textContent='对账组件或来源不可用；原任务未修改，也未生成登记结果。';
        $('proposal-comparison-status').dataset.outcome='unverifiable';
      }
    });
    $('proposal-download').addEventListener('click',()=>{
      if (!draft) return;
      const blob=new Blob([JSON.stringify(draft,null,2)+'\n'],{type:'application/json'});
      const url=URL.createObjectURL(blob);const link=document.createElement('a');
      link.href=url;link.download='v4-management-proposal.json';link.click();
      setTimeout(()=>URL.revokeObjectURL(url),0);
      $('proposal-message').textContent='已请求下载待核对提案；下载不代表已提交或登记，原任务状态不变。';
    });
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
    proposalForm(view,snapshot);
    $('management-search').addEventListener('input',()=>renderTasks(view));
    $('management-filter').addEventListener('change',()=>renderTasks(view));
    $('management-close').addEventListener('click',closeDetail);
    $('management-detail').addEventListener('cancel',()=>{receiptGeneration++;clearReceipt('尚未核对随包回执。');});
    for(const [id,kind] of [['receipt-responsibility','responsibility'],['receipt-delivery','delivery']]){
      $(id).addEventListener('click',()=>{
        if(!receiptHandoffs || !receiptContext)return;
        const c=receiptContext,at=Date.parse(c.snapshot.metadata.observedAt),now=Date.now();
        if(c.snapshot!==globalThis.V4_MANAGEMENT_SNAPSHOT || c.serial!==JSON.stringify(globalThis.V4_MANAGEMENT_SNAPSHOT) || c.raw!==globalThis.V4_MANAGEMENT_RECEIPT_RAW || !Number.isFinite(at) || now<at || now-at>86400000){
          receiptGeneration++;clearReceipt('来源已变化或过期，请关闭后重新核对；未生成处理材料。');return;
        }
        $('receipt-handoff').textContent=receiptHandoffs[kind];$('receipt-handoff').hidden=false;
        $('receipt-handoff-status').textContent='原历史准备材料已展示；不是本次处理回执，也没有再次提交、分派或签认。';
      });
    }
  } catch (error) {
    $('management-content').hidden=true;const box=$('management-error');box.hidden=false;box.textContent='无法展示项目计划：'+error.message+' 请核对原账本。';
  }
})();

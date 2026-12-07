(function () {
  'use strict';
  const $=id=>document.getElementById(id);
  let view=null, tab='workers', generation=0, sourceMode='empty', liveBinding=null;
  function el(tag, content, className) {
    const node=document.createElement(tag);
    if(content!==undefined) node.textContent=String(content);
    if(className) node.className=className;
    return node;
  }
  function badge(label,status) {return el('span',label,'chip '+({available:'good',running:'running',quota_limited:'warn',recovering:'warn',authentication_required:'bad'}[status]||'neutral'));}
  function date(value) {if(!value||!Number.isFinite(Date.parse(value))) return '未知';return new Date(value).toLocaleString('zh-CN',{hour12:false});}
  function display(values) {return values.length ? values.join('、') : '无记录';}
  function detail(title, fields) {
    $('detail-title').textContent=title;
    const dl=el('dl');
    fields.forEach(([name,value])=>{dl.append(el('dt',name),el('dd',value));});
    $('detail-body').replaceChildren(dl);$('detail').showModal();
  }
  function workerDetail(w) {
    if(view.limitedProjection){detail(w.id,[['记录状态',w.label],['工具 / 模型',w.tool+' / '+w.model],
      ['模型供应商',w.provider],['机器',w.host],['责任角色',display(w.roles)],['能力',display(w.capabilities)],
      ['认证 / 授权',[w.authenticated,w.authorized].map(v=>v===null?'未知':v?'已记录有效':'未记录有效').join(' / ')],
      ['额度记录',w.limited===null?'未知':w.limited?'受限':'未记录限制'],['当前工作包',display(w.tasks)],
      ['展示范围','只读展示字段；未提供心跳、凭据或写者停止证明，不判断执行准入。']]);return;}
    detail(w.id,[['记录状态',w.label],['工具 / 模型',w.tool+' / '+w.model],['模型供应商',w.provider],
      ['接入引用',w.providerRef],['机器',w.host],['责任角色',display(w.roles)],['能力',display(w.capabilities)],['资源模式',w.mode],
      ['额度组',w.quotaGroup],['恢复时间',date(w.retryAt)],['最近心跳',date(w.heartbeat)],
      ['认证 / 授权',[w.authenticated,w.authorized].map(v=>v===null?'未知':v?'已记录有效':'未记录有效').join(' / ')],
      ['写者停止',w.stopConfirmed?'快照记录已确认；本页不授予接管':'未确认，不能据此接管'],
      ['当前工作包',display(w.tasks)],['原因',w.reason]]);
  }
  function blockerSummary(w) {
    if(w.blockerCount===null)return '阻塞记录：未知';
    return '阻塞记录：'+(w.blockerCount?w.blockerCount+' 项'+(w.blockersKnown?'':'（格式需核对）'):'无记录（不证明无阻塞）');
  }
  function checkpointSummary(c) {return '未决操作：'+(c.unknown===null?'未知':c.unknown+' 项'+(c.unknownKnown?'':'（信息或格式未知）'));}
  function taskDetail(w) {
    if(view.limitedProjection){detail(w.id,[['目标',w.title],['状态',w.label],['执行 Worker',w.worker],
      ['阻塞',blockerSummary(w)+(w.blockers.length?'\n'+display(w.blockers):'')+(w.blockerCount>20?'\n仅显示前 20 项。':'')],
      ['展示范围','此投影不包含原证据、签认或审批；交付质量请查看原任务面板。提交和导出不代表验收。']]);return;}
    detail(w.id,[['目标',w.title],['状态 / 风险',w.label+' / '+w.risk],['代码基线',w.baseline],['检查点',w.checkpoint],
      ['证据引用',display(w.evidence)],['阻塞',blockerSummary(w)+(w.blockers.length?'\n'+display(w.blockers):'')+(w.blockerCount>20?'\n仅显示前 20 项；其余请核对原记录。':'')],
      ['签认对象',w.milestones.map(m=>m.id+'：'+m.status+' / '+m.sha).join('\n')||'无记录'],
      ['验收边界','本页展示原记录；提交、评审、合入和工程验收分别判断，不互相替代。']]);
  }
  function checkpointDetail(c) {
    if(view.limitedProjection){detail(c.id,[['工作包',c.task],['未决操作',checkpointSummary(c)],
      ['展示范围','仅显示原记录计数；未返回未知操作内容和宿主路径。须在原受信控制器核对恢复，不据此接管。']]);return;}
    detail(c.id,[['工作包',c.task],['代码基线',c.baseline],['成果位置',display(c.locations)],['剩余工作',display(c.remaining)],
      ['未决操作',checkpointSummary(c)+'；操作内容不在此页展开，请核对原受信记录。'],['证据引用',display(c.evidence)],
      ['恢复前提','先核对实际 Git、原执行权、全部写者和未明外部操作。该页面不执行恢复或释放认领。']]);
  }
  function attention() {
    $('attention-project').replaceChildren();$('attention-items').replaceChildren();
    view.attention.project.forEach(p=>{
      const card=el('article',undefined,'attention-fact');card.append(el('h3',p.label),el('p',p.value));$('attention-project').append(card);
    });
    $('attention-summary').textContent='共 '+view.attention.total+' 个资源、任务或检查点来源需核对。'+
      (view.attention.total>50?'仅展示前 50 个来源；请结合资源、工作包和恢复页面核对其余原记录。':'')+
      '这些是快照事实，不是派单判断；无阻塞或问题记录不证明没有阻塞。';
    view.attention.items.forEach(item=>{
      const card=el('article',undefined,'attention-item');card.dataset.kind=item.kind;card.dataset.id=item.id;
      card.append(el('h3',item.id+' · '+item.summary));
      item.records.forEach(value=>card.append(el('p',value)));
      if(item.kind==='task'&&view.tasks.find(w=>w.id===item.id).blockerCount>20)card.append(el('p','仅展示前 20 项阻塞；其余请核对原记录。'));
      card.append(el('p',item.hint,'muted'));
      const button=el('button',{worker:'查看资源',task:'查看工作包',checkpoint:'查看恢复记录'}[item.kind],'button secondary');
      button.setAttribute('aria-label',button.textContent+' '+item.id);
      button.addEventListener('click',()=>{
        if(item.kind==='worker'){showTab('workers');workerDetail(view.workers.find(w=>w.id===item.id));}
        if(item.kind==='task'){showTab('tasks');taskDetail(view.tasks.find(w=>w.id===item.id));}
        if(item.kind==='checkpoint'){showTab('recovery');checkpointDetail(view.checkpoints.find(c=>c.id===item.id));}
      });
      card.append(button);$('attention-items').append(card);
    });
  }
  function workers() {
    const selected=V4View.select(view,$('search').value,$('status-filter').value);
    $('worker-count').textContent=selected.length+' / '+view.workers.length+' 个资源';
    $('worker-rows').replaceChildren();$('no-workers').hidden=selected.length!==0;
    selected.forEach(w=>{
      const tr=el('tr'),identity=el('td',w.id),tool=el('td',w.tool),state=el('td');
      identity.append(el('small',display(w.capabilities)));tool.append(el('small',w.provider));
      state.append(badge(w.label,w.status));const action=el('td'),button=el('button','查看','button secondary');
      button.setAttribute('aria-label','查看 '+w.id+' 详情');button.addEventListener('click',()=>workerDetail(w));action.append(button);
      tr.append(identity,tool,state,el('td',w.host),el('td',display(w.tasks)),action);$('worker-rows').append(tr);
    });
  }
  function showTab(next) {
    tab=next;
    document.querySelectorAll('[data-tab]').forEach(button=>{
      const selected=button.dataset.tab===tab;button.classList.toggle('active',selected);
      if(selected)button.setAttribute('aria-current','page');else button.removeAttribute('aria-current');
    });
    const separate=['about','task-flow'].includes(tab);
    ['workers','tasks','recovery','about','task-flow'].forEach(id=>{$('panel-'+id).hidden=id!==tab || (!view&&!['about','task-flow'].includes(id));});
    $('loaded').hidden=!view || separate;$('empty').hidden=!!view||separate;
    $('page-title').textContent={workers:'研发资源池',tasks:'工作包',recovery:'检查点与恢复',about:'项目接入','task-flow':'首个研发任务'}[tab];
  }
  function render(next,mode,filename) {
    sourceMode=mode;view=next;$('project-name').textContent=view.project;$('clear-button').hidden=false;$('clear-button').textContent='清除数据';
    $('source-badge').textContent=mode==='live'?(view.source==='native_task'?'本机项目 · 原生任务只读观测':'本机项目 · 合成场景只读观测'):mode==='demo'?'演示数据 · 合成场景':'已导入 · 只读快照';
    $('source-badge').className='chip '+(mode==='demo'?'warn':'neutral');
    $('source-text').textContent=(mode==='live'?'同一任务控制器的资源记录；不证明在线或执行准入。':mode==='demo'?'不代表本机在线资源。':filename+' · ')+
      '观测时间：'+date(view.observedAt)+' · 状态版本：'+(view.revision===null?'未知':view.revision)+
      (mode==='live'?' · 操作后刷新，也可手动刷新':' · 不自动刷新')+(view.consistencyCount?' · 控制器报告 '+view.consistencyCount+' 项一致性问题':'')+
      (view.paused?' · 项目已暂停':'')+(view.budget!=='available'?' · 项目预算：'+view.budget:'');
    $('count-total').textContent=view.workers.length;
    $('count-providers').textContent=new Set(view.workers.map(w=>w.provider).filter(p=>p!=='未提供')).size+' 个已知模型供应商';
    $('count-available').textContent=view.workers.filter(w=>w.status==='available').length;
    $('count-running').textContent=view.workers.filter(w=>w.status==='running').length;
    $('count-attention').textContent=view.workers.filter(w=>!['available','running'].includes(w.status)).length;
    attention();
    $('search').value='';$('status-filter').value='all';workers();
    $('quota-groups').replaceChildren();
    view.groups.forEach(g=>{
      const card=el('article',undefined,'quota');card.append(el('h3',g.id),badge(g.limited===null?'额度未知':g.limited?'额度受限':'未记录限制',g.limited?'quota_limited':'unknown'),
        el('p',display(g.members)),el('p','供应商恢复时间：'+date(g.retryAt)));
      $('quota-groups').append(card);
    });
    if(!view.groups.length)$('quota-groups').append(el('p','未提供额度组记录。','muted'));
    $('task-cards').replaceChildren();
    view.tasks.forEach(w=>{
      const card=el('article',undefined,'card'),head=el('div',undefined,'card-head'),title=el('div');
      title.append(el('span',w.id,'card-id'),el('h3',w.title));head.append(title,badge(w.label,'unknown'));
      card.append(head,el('p','责任角色：'+w.role+' · 执行 Worker：'+w.worker),el('p','依赖：'+display(w.dependencies)),
        el('p',blockerSummary(w),'task-blockers'));
      const milestones=el('div',undefined,'milestones');w.milestones.forEach(m=>milestones.append(badge(m.id+' · '+m.status,'unknown')));card.append(milestones);
      const button=el('button','查看交付与证据','button secondary');button.addEventListener('click',()=>taskDetail(w));
      card.append(button);$('task-cards').append(card);
    });
    if(!view.tasks.length)$('task-cards').append(el('p','没有工作包记录。','empty'));
    $('checkpoint-cards').replaceChildren();
    view.checkpoints.forEach(c=>{
      const card=el('article',undefined,'card'),head=el('div',undefined,'card-head');head.append(el('h3',c.id),badge(c.unknown===null?'未决记录未知':c.unknown?'有未决记录':'需核对执行权',c.unknown?'quota_limited':'unknown'));
      card.append(head,el('p',c.task+' · '+date(c.created)),el('p','原记录的下一步（非本页指令）：'+display(c.next)),el('p',checkpointSummary(c)+' · 快照本身不证明可接管'));
      const button=el('button','查看恢复记录','button secondary');button.addEventListener('click',()=>checkpointDetail(c));
      card.append(button);$('checkpoint-cards').append(card);
    });
    if(!view.checkpoints.length)$('checkpoint-cards').append(el('p','没有检查点记录。','empty'));
    $('message').hidden=true;if($('detail').open)$('detail').close();showTab(tab);
  }
  function demo() {generation++;sourceMode='demo';$('snapshot-file').value='';render(V4View.project(V4Demo),'demo','');}
  Object.entries(V4View.states).forEach(([id,label])=>{const option=el('option',label);option.value=id;$('status-filter').append(option);});
  $('search').addEventListener('input',()=>{if(view)workers();});$('status-filter').addEventListener('change',()=>{if(view)workers();});
  document.querySelectorAll('[data-tab]').forEach(button=>button.addEventListener('click',()=>showTab(button.dataset.tab)));
  $('demo-button').addEventListener('click',demo);$('empty-demo').addEventListener('click',demo);
  $('close-detail').addEventListener('click',()=>$('detail').close());
  $('clear-button').addEventListener('click',()=>{
    generation++;sourceMode='manual';view=null;$('snapshot-file').value='';$('clear-button').hidden=true;$('clear-button').textContent='清除数据';$('project-name').textContent='未连接项目';
    $('source-badge').textContent='未加载数据';$('source-badge').className='chip neutral';$('source-text').textContent='数据已清除，请重新导入或查看演示。';
    ['worker-rows','quota-groups','task-cards','checkpoint-cards','detail-body','attention-project','attention-items'].forEach(id=>$(id).replaceChildren());$('attention-summary').textContent='';$('detail-title').textContent='资源详情';
    if($('detail').open)$('detail').close();$('message').hidden=true;showTab('workers');
  });
  $('snapshot-file').addEventListener('change',async event=>{
    const file=event.target.files[0];if(!file)return;sourceMode='import';const current=++generation;
    try {
      if(file.size>2*1024*1024)throw Error('文件不能超过 2 MiB');
      $('clear-button').hidden=false;$('clear-button').textContent=view?'取消导入并清除':'取消导入';
      const input=JSON.parse(await file.text());if(current!==generation)return;
      const next=V4View.project(input);render(next,'import',file.name);
    } catch(error) {
      if(current!==generation)return;
      $('message').textContent='导入失败：'+(error instanceof SyntaxError?'不是有效 JSON':String(error.message).slice(0,180))+(view?'。仍显示上一份快照。':'');$('message').hidden=false;
    } finally {
      if(current===generation){$('snapshot-file').value='';$('clear-button').hidden=!view;$('clear-button').textContent='清除数据';}
    }
  });
  async function refreshLive(explicit=false) {
    if(!liveBinding||(!explicit&&!['empty','live'].includes(sourceMode)))return;
    sourceMode='live';const current=++generation,binding=liveBinding;
    $('live-refresh').textContent='刷新本机项目';
    try{
      const input=await binding.send('resource-status',{});
      if(current!==generation||sourceMode!=='live'||binding!==liveBinding)return;
      const next=V4View.live(input,binding.project,binding.source);
      render(next,'live','');
    }catch(error){
      if(current!==generation||sourceMode!=='live'||binding!==liveBinding)return;
      $('source-badge').textContent='本机读取失败 · 观测未更新';
      $('message').textContent='未取得同一项目的可核验资源记录；保留上一次显示，可手动刷新。任务操作结果请查看原任务记录。';
      $('message').hidden=false;
    }
  }
  $('live-refresh').addEventListener('click',()=>refreshLive(true));
  globalThis.V4Resources=Object.freeze({
    bindTrustedAdapter:async(send,project,source='synthetic_fixture')=>{
      if(liveBinding||typeof send!=='function'||typeof project!=='string'||!project||!['synthetic_fixture','native_task'].includes(source))throw Error('resource binding unavailable');
      liveBinding={send,project,source};$('live-refresh').hidden=false;
      await refreshLive(false);
    },
    afterAction:project=>{if(liveBinding&&project===liveBinding.project)return refreshLive(false);}
  });
  showTab('workers');
})();

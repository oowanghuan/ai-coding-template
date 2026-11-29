(function () {
  'use strict';
  const $=id=>document.getElementById(id);
  let view=null, tab='workers', generation=0;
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
    detail(w.id,[['记录状态',w.label],['工具 / 模型',w.tool+' / '+w.model],['模型供应商',w.provider],
      ['接入引用',w.providerRef],['机器',w.host],['责任角色',display(w.roles)],['能力',display(w.capabilities)],['资源模式',w.mode],
      ['额度组',w.quotaGroup],['恢复时间',date(w.retryAt)],['最近心跳',date(w.heartbeat)],
      ['认证 / 授权',[w.authenticated,w.authorized].map(v=>v===null?'未知':v?'已记录有效':'未记录有效').join(' / ')],
      ['写者停止',w.stopConfirmed?'快照记录已确认；本页不授予接管':'未确认，不能据此接管'],
      ['当前工作包',display(w.tasks)],['原因',w.reason]]);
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
    ['workers','tasks','recovery','about'].forEach(id=>{$('panel-'+id).hidden=id!==tab || (!view&&id!=='about');});
    $('loaded').hidden=!view || tab==='about';$('empty').hidden=!!view||tab==='about';
    $('page-title').textContent={workers:'研发资源池',tasks:'工作包',recovery:'检查点与恢复',about:'项目接入'}[tab];
  }
  function render(next,mode,filename) {
    view=next;$('project-name').textContent=view.project;$('clear-button').hidden=false;$('clear-button').textContent='清除数据';
    $('source-badge').textContent=mode==='demo'?'演示数据 · 合成场景':'已导入 · 只读快照';
    $('source-badge').className='chip '+(mode==='demo'?'warn':'neutral');
    const errors=view.consistencyErrors;
    $('source-text').textContent=(mode==='demo'?'不代表本机在线资源。':filename+' · ')+
      '观测时间：'+date(view.observedAt)+' · 状态版本：'+(view.revision===null?'未知':view.revision)+
      ' · 不自动刷新'+(errors&&errors.length?' · 控制器报告 '+errors.length+' 项一致性问题':'')+
      (view.paused?' · 项目已暂停':'')+(view.budget!=='available'?' · 项目预算：'+view.budget:'');
    $('count-total').textContent=view.workers.length;
    $('count-providers').textContent=new Set(view.workers.map(w=>w.provider).filter(p=>p!=='未提供')).size+' 个已知模型供应商';
    $('count-available').textContent=view.workers.filter(w=>w.status==='available').length;
    $('count-running').textContent=view.workers.filter(w=>w.status==='running').length;
    $('count-attention').textContent=view.workers.filter(w=>!['available','running'].includes(w.status)).length;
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
      card.append(head,el('p','责任角色：'+w.role+' · 执行 Worker：'+w.worker),el('p','依赖：'+display(w.dependencies)));
      const milestones=el('div',undefined,'milestones');w.milestones.forEach(m=>milestones.append(badge(m.id+' · '+m.status,'unknown')));card.append(milestones);
      const button=el('button','查看交付与证据','button secondary');button.addEventListener('click',()=>detail(w.id,[['目标',w.title],['状态 / 风险',w.label+' / '+w.risk],['代码基线',w.baseline],['检查点',w.checkpoint],['证据引用',display(w.evidence)],['阻塞',display(w.blockers)],['签认对象',w.milestones.map(m=>m.id+'：'+m.status+' / '+m.sha).join('\n')||'无记录'],['验收边界','本页展示原记录；提交、评审、合入和工程验收分别判断，不互相替代。']]));
      card.append(button);$('task-cards').append(card);
    });
    if(!view.tasks.length)$('task-cards').append(el('p','没有工作包记录。','empty'));
    $('checkpoint-cards').replaceChildren();
    view.checkpoints.forEach(c=>{
      const card=el('article',undefined,'card'),head=el('div',undefined,'card-head');head.append(el('h3',c.id),badge(c.unknown?'有未决操作':'需核对执行权',c.unknown?'quota_limited':'unknown'));
      card.append(head,el('p',c.task+' · '+date(c.created)),el('p','下一步：'+display(c.next)),el('p','未决操作：'+c.unknown+' · 快照本身不证明可接管'));
      const button=el('button','查看恢复记录','button secondary');button.addEventListener('click',()=>detail(c.id,[['工作包',c.task],['代码基线',c.baseline],['成果位置',display(c.locations)],['剩余工作',display(c.remaining)],['证据引用',display(c.evidence)],['恢复前提','先核对实际 Git、原执行权、全部写者和未明外部操作。该页面不执行恢复或释放认领。']]));
      card.append(button);$('checkpoint-cards').append(card);
    });
    if(!view.checkpoints.length)$('checkpoint-cards').append(el('p','没有检查点记录。','empty'));
    $('message').hidden=true;if($('detail').open)$('detail').close();showTab(tab);
  }
  function demo() {generation++;$('snapshot-file').value='';render(V4View.project(V4Demo),'demo','');}
  Object.entries(V4View.states).forEach(([id,label])=>{const option=el('option',label);option.value=id;$('status-filter').append(option);});
  $('search').addEventListener('input',()=>{if(view)workers();});$('status-filter').addEventListener('change',()=>{if(view)workers();});
  document.querySelectorAll('[data-tab]').forEach(button=>button.addEventListener('click',()=>showTab(button.dataset.tab)));
  $('demo-button').addEventListener('click',demo);$('empty-demo').addEventListener('click',demo);
  $('close-detail').addEventListener('click',()=>$('detail').close());
  $('clear-button').addEventListener('click',()=>{
    generation++;view=null;$('snapshot-file').value='';$('clear-button').hidden=true;$('clear-button').textContent='清除数据';$('project-name').textContent='未连接项目';
    $('source-badge').textContent='未加载数据';$('source-badge').className='chip neutral';$('source-text').textContent='数据已清除，请重新导入或查看演示。';
    ['worker-rows','quota-groups','task-cards','checkpoint-cards','detail-body'].forEach(id=>$(id).replaceChildren());$('detail-title').textContent='资源详情';
    if($('detail').open)$('detail').close();$('message').hidden=true;showTab('workers');
  });
  $('snapshot-file').addEventListener('change',async event=>{
    const file=event.target.files[0];if(!file)return;const current=++generation;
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
  showTab('workers');
})();

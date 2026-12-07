/* Read-only projection of the existing local Store. Never grants execution. */
(function (root) {
  'use strict';
  const states = {
    available: '可用', running: '执行中', quota_limited: '额度受限',
    suspended: '已暂停', offline: '离线', recovering: '恢复中',
    authentication_required: '待认证', disabled: '已禁用', unknown: '未知'
  };
  const taskStates = {planned:'已规划',ready:'就绪',in_progress:'执行中',paused:'已暂停',
    submitted:'已提交',completed:'已完成',cancelled:'已取消'};
  const object = value => value !== null && typeof value === 'object' && !Array.isArray(value);
  const own = (value, key) => object(value) && Object.prototype.hasOwnProperty.call(value, key) ? value[key] : undefined;
  const text = value => typeof value === 'string' ? value.slice(0, 512) : '未提供';
  const list = value => Array.isArray(value) ? value : [];
  const validText = value => typeof value==='string' && value.trim().length>0;
  function records(value) {
    if(!Array.isArray(value))return {items:[],count:null,known:false};
    return {items:value.slice(0,20).map(x=>validText(x)?text(x):object(x)?'非协议阻塞记录（对象），请核对原快照':'非协议阻塞记录，内容未知'),
      count:value.length,known:value.every(validText)};
  }
  function attention(view) {
    const project=[
      {label:'项目暂停记录',value:view.paused===null?'未知':view.paused?'已暂停':'未记录暂停'},
      {label:'项目预算记录',value:({available:'记录为可用',exhausted:'已耗尽',unknown:'未知'})[view.budget]},
      {label:'控制器一致性检查',value:view.consistencyCount===null?'未知（未提供检查结果）':
        view.consistencyCount+' 项记录'+(view.consistencyKnown?'':'（格式未知，需核对）')}
    ];
    const items=[];let total=0;
    function add(kind,id,summary,values,hint){total++;if(items.length<50)items.push({kind,id,summary,records:values,hint});}
    view.workers.forEach(w=>{
      const values=[];
      if(!['available','running'].includes(w.status))values.push('记录状态：'+w.label);
      if(w.authenticated!==true)values.push('认证记录：'+(w.authenticated===null?'未知':'未记录有效'));
      if(w.authorized!==true)values.push('授权记录：'+(w.authorized===null?'未知':'未记录有效'));
      if(w.limited!==false)values.push('额度组记录：'+(w.limited===null?'未知':'受限'));
      if(values.length)add('worker',w.id,'资源记录需核对',values,'请核对原控制器与实际资源；本页不判断准入。');
    });
    view.tasks.forEach(w=>{
      if(w.blockerCount!==0||!w.blockersKnown)add('task',w.id,'工作包阻塞记录',
        w.blockerCount===null?['阻塞记录：未知']:['原记录 '+w.blockerCount+' 项'+(w.blockersKnown?'':'；格式需核对'),...w.blockers],
        '请核对任务原记录与未解决事项；未记录阻塞不证明可以派单。');
    });
    view.checkpoints.forEach(c=>{
      if(c.unknown!==0||!c.unknownKnown)add('checkpoint',c.id,'检查点未决操作记录',
        ['工作包：'+c.task,'未决操作：'+(c.unknown===null?'未知':c.unknown+' 项'+(c.unknownKnown?'':'；信息或格式未知'))],
        '请在原受信记录核对未知效果、执行权与全部写者；本页不确认可接管。');
    });
    return {project,items,total};
  }
  function rows(value, name) {
    if (!Array.isArray(value) || value.length > 5000) throw Error(name + ' 列表缺失或超出上限');
    const seen = new Set();
    for (const row of value) {
      if (!object(row) || typeof row.id !== 'string' || !row.id || seen.has(row.id)) throw Error(name + ' 标识无效或重复');
      seen.add(row.id);
    }
    return value;
  }
  function project(input) {
    const wrapped = object(input) && object(input.state);
    const state = wrapped ? input.state : input;
    if (!object(state) || state.format !== 'local-state/1' || !object(state.snapshot)) throw Error('请选择 local-state/1 状态文件或 Store.inspect 输出');
    const s = state.snapshot;
    if (!object(s.project) || !['0.1','0.2'].includes(s.schema_version)) throw Error('不支持的项目协议版本');
    const workers = rows(s.workers, 'Worker'), tasks = rows(s.work_packages, '工作包');
    const assignments = rows(s.assignments, 'Assignment'), checkpoints = rows(s.checkpoints, '检查点');
    const providers = new Map(rows(s.providers, '供应商').map(p => [p.id,p]));
    const runtime = object(state.worker_runtime) ? state.worker_runtime : {};
    if (state.worker_runtime && runtime.format !== 'worker-runtime/1') throw Error('不支持的 Worker 运行态版本');
    const active = assignments.filter(a => ['active','reserved'].includes(a.state));
    const workerViews = workers.map(w => {
      const member = own(runtime.workers,w.id) || {}, resource = object(member.resource) ? member.resource : {};
      const provider = providers.get(w.provider_ref) || {};
      const status = typeof member.status==='string' && own(states,member.status) ? member.status : 'unknown';
      const group = own(runtime.groups,member.quota_group) || {};
      return {id:w.id,status,label:states[status],tool:text(resource.agent_tool || provider.adapter),
        provider:text(resource.model_provider),providerRef:text(w.provider_ref),model:text(resource.model),host:text(w.host_ref),
        quotaGroup:text(member.quota_group),limited:typeof group.limited==='boolean' ? group.limited : null,
        retryAt:typeof group.retry_at==='string' ? group.retry_at : null,
        capabilities:list(w.capabilities).map(text),roles:list(w.role_refs).map(text),mode:text(member.mode),
        tasks:active.filter(a=>a.worker_ref===w.id).map(a=>text(a.wp_ref)),
        heartbeat:typeof member.heartbeat_at==='string' ? member.heartbeat_at : null,
        authenticated:typeof member.authenticated==='boolean' ? member.authenticated : null,
        authorized:typeof member.authorized==='boolean' ? member.authorized : null,
        stopConfirmed:member.stop_confirmed===true,reason:text(member.reason || group.reason)};
    });
    const taskViews = tasks.map(w => {const blockers=records(w.blocking_conditions);return ({id:w.id,title:text(w.title),state:text(w.state),
      label:own(taskStates,w.state) || text(w.state),risk:text(w.risk),role:text(w.accountable_role),
      worker:text((assignments.find(a=>a.id===w.assignment_ref)||{}).worker_ref),
      dependencies:list(w.dependencies).map(d=>typeof d==='string'?d:text(d.wp_ref)),
      baseline:text(w.baseline_sha),evidence:list(w.evidence_refs).map(text),
      milestones:Object.entries(object(w.milestones)?w.milestones:{}).map(([id,m])=>({id,status:text(own(m,'status')),sha:text(own(m,'subject_sha'))})),
      checkpoint:text(w.checkpoint_ref),blockers:blockers.items,blockerCount:blockers.count,blockersKnown:blockers.known});});
    const cpViews = checkpoints.map(c => ({id:c.id,task:text(c.wp_ref),created:text(c.created_at),
      baseline:text(c.baseline_sha),next:list(c.next_actions).map(text),remaining:list(c.remaining).map(text),
      evidence:list(c.evidence_refs).map(text),unknown:Array.isArray(c.unknown_operations)?c.unknown_operations.length:null,
      unknownKnown:Array.isArray(c.unknown_operations)&&c.unknown_operations.every(x=>object(x)&&['id','intent','reconciliation'].every(k=>validText(own(x,k)))),
      locations:list(c.uncommitted).map(x=>text(x.location))}));
    const groups = new Map();
    workerViews.forEach(w => {if(w.quotaGroup!=='未提供') groups.set(w.quotaGroup,{id:w.quotaGroup,limited:w.limited,retryAt:w.retryAt,
      members:workerViews.filter(x=>x.quotaGroup===w.quotaGroup).map(x=>x.id)});});
    const errors=wrapped?input.consistency_errors:undefined;
    const view={project:text(s.project.id),profile:text(s.project.profile),backend:text(s.project.state_backend),
      revision:Number.isSafeInteger(state.revision)?state.revision:null,observedAt:wrapped&&typeof input.observed_at==='string'?input.observed_at:null,
      // Diagnostic messages may embed sensitive rejected values. Project only
      // their count/shape, never controller error payloads into this UI.
      consistencyErrors:Array.isArray(errors)?errors.slice(0,20).map(()=>'控制器问题记录（内容未展开）'):null,
      consistencyCount:Array.isArray(errors)?errors.length:null,consistencyKnown:Array.isArray(errors)&&errors.every(validText),
      paused:typeof s.project.paused==='boolean'?s.project.paused:null,
      budget:typeof s.project.budget==='string'&&['available','exhausted','unknown'].includes(s.project.budget)?s.project.budget:'unknown',
      workers:workerViews,tasks:taskViews,checkpoints:cpViews,
      groups:Array.from(groups.values()),authority:'snapshot_only',executionAuthorized:false};
    view.attention=attention(view);return view;
  }
  function live(input,projectId,expectedSource='synthetic_fixture') {
    function ok(value){if(!value)throw Error('本机资源投影无效');}
    function exact(value,keys){ok(object(value)&&Object.keys(value).sort().join('|')===keys.split(' ').sort().join('|'));}
    function string(value,nullable=false){ok(nullable&&value===null||typeof value==='string'&&value.length>0&&value.length<=512&&!/[\u0000-\u001f\ud800-\udfff]/u.test(value));}
    function count(value){ok(value===null||Number.isSafeInteger(value)&&value>=0);}
    function tri(value){ok(value===null||typeof value==='boolean');}
    function texts(value,max=128){ok(Array.isArray(value)&&value.length<=max);value.forEach(v=>string(v));}
    function bounded(value){ok(Array.isArray(value)&&value.length<=128);rows(value,'本机投影');return value;}
    exact(input,'format source project_id revision observed_at paused budget consistency_error_count workers tasks checkpoints read_only execution_authorized');
    ok(['synthetic_fixture','native_task'].includes(expectedSource)&&input.source===expectedSource&&
      input.format==='lite-console-resources/1'&&input.read_only===true&&input.execution_authorized===false);
    string(input.project_id);ok(input.project_id===projectId);count(input.revision);ok(input.revision!==null);string(input.observed_at);
    tri(input.paused);ok(['available','exhausted','unknown'].includes(input.budget));count(input.consistency_error_count);
    const shown=v=>v===null?'未提供':v;
    const workers=bounded(input.workers).map(w=>{
      exact(w,'id status tool model provider host roles capabilities authenticated authorized limited tasks');string(w.id);
      ok(typeof w.status==='string'&&Object.prototype.hasOwnProperty.call(states,w.status));
      ['tool','model','provider','host'].forEach(k=>string(w[k],true));['roles','capabilities','tasks'].forEach(k=>texts(w[k]));
      ['authenticated','authorized','limited'].forEach(k=>tri(w[k]));
      return {id:w.id,status:w.status,label:states[w.status],tool:shown(w.tool),model:shown(w.model),provider:shown(w.provider),host:shown(w.host),
        roles:w.roles.slice(),capabilities:w.capabilities.slice(),tasks:w.tasks.slice(),authenticated:w.authenticated,authorized:w.authorized,limited:w.limited,
        providerRef:'未提供',mode:'未提供',quotaGroup:'未提供',retryAt:null,heartbeat:null,stopConfirmed:false,reason:'未提供'};
    });
    const tasks=bounded(input.tasks).map(t=>{
      exact(t,'id title state worker blocker_count blockers_known blockers');string(t.id);string(t.title,true);string(t.worker,true);
      ok(typeof t.state==='string'&&(Object.prototype.hasOwnProperty.call(taskStates,t.state)||t.state==='unknown'));
      count(t.blocker_count);ok(typeof t.blockers_known==='boolean');texts(t.blockers,20);
      ok(t.blocker_count===null?!t.blockers_known&&t.blockers.length===0:t.blockers.length<=t.blocker_count);
      return {id:t.id,title:shown(t.title),state:t.state,label:taskStates[t.state]||'未知',worker:shown(t.worker),
        blockerCount:t.blocker_count,blockersKnown:t.blockers_known,blockers:t.blockers.slice(),risk:'未提供',role:'未提供',
        dependencies:[],baseline:'未提供',evidence:[],checkpoint:'未提供',milestones:[]};
    });
    const checkpoints=bounded(input.checkpoints).map(c=>{
      exact(c,'id task unknown_count');string(c.id);string(c.task,true);count(c.unknown_count);
      return {id:c.id,task:shown(c.task),unknown:c.unknown_count,unknownKnown:c.unknown_count!==null,created:null,
        baseline:'未提供',next:[],remaining:[],evidence:[],locations:[]};
    });
    const view={source:input.source,project:input.project_id,profile:'未提供',backend:'未提供',revision:input.revision,observedAt:input.observed_at,
      paused:input.paused,budget:input.budget,consistencyCount:input.consistency_error_count,consistencyKnown:input.consistency_error_count!==null,
      consistencyErrors:input.consistency_error_count===null?null:[],workers,tasks,checkpoints,groups:[],authority:'observation_only',limitedProjection:true,executionAuthorized:false};
    view.attention=attention(view);return view;
  }
  function select(view, query, status) {
    const q=String(query||'').trim().toLowerCase();
    return view.workers.filter(w=>(!status||status==='all'||w.status===status) &&
      [w.id,w.tool,w.provider,w.model,w.host,...w.capabilities].join(' ').toLowerCase().includes(q));
  }
  root.V4View = Object.freeze({project,live,select,states,taskStates});
})(globalThis);

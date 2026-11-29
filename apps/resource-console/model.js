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
    const taskViews = tasks.map(w => ({id:w.id,title:text(w.title),state:text(w.state),
      label:own(taskStates,w.state) || text(w.state),risk:text(w.risk),role:text(w.accountable_role),
      worker:text((assignments.find(a=>a.id===w.assignment_ref)||{}).worker_ref),
      dependencies:list(w.dependencies).map(d=>typeof d==='string'?d:text(d.wp_ref)),
      baseline:text(w.baseline_sha),evidence:list(w.evidence_refs).map(text),
      milestones:Object.entries(object(w.milestones)?w.milestones:{}).map(([id,m])=>({id,status:text(own(m,'status')),sha:text(own(m,'subject_sha'))})),
      checkpoint:text(w.checkpoint_ref),blockers:list(w.blocking_conditions).map(text)}));
    const cpViews = checkpoints.map(c => ({id:c.id,task:text(c.wp_ref),created:text(c.created_at),
      baseline:text(c.baseline_sha),next:list(c.next_actions).map(text),remaining:list(c.remaining).map(text),
      evidence:list(c.evidence_refs).map(text),unknown:list(c.unknown_operations).length,
      locations:list(c.uncommitted).map(x=>text(x.location))}));
    const groups = new Map();
    workerViews.forEach(w => {if(w.quotaGroup!=='未提供') groups.set(w.quotaGroup,{id:w.quotaGroup,limited:w.limited,retryAt:w.retryAt,
      members:workerViews.filter(x=>x.quotaGroup===w.quotaGroup).map(x=>x.id)});});
    return {project:text(s.project.id),profile:text(s.project.profile),backend:text(s.project.state_backend),
      revision:Number.isSafeInteger(state.revision)?state.revision:null,observedAt:wrapped&&typeof input.observed_at==='string'?input.observed_at:null,
      consistencyErrors:wrapped?list(input.consistency_errors).map(text):null,
      paused:s.project.paused===true,budget:text(s.project.budget),workers:workerViews,tasks:taskViews,checkpoints:cpViews,
      groups:Array.from(groups.values()),authority:'snapshot_only',executionAuthorized:false};
  }
  function select(view, query, status) {
    const q=String(query||'').trim().toLowerCase();
    return view.workers.filter(w=>(!status||status==='all'||w.status===status) &&
      [w.id,w.tool,w.provider,w.model,w.host,...w.capabilities].join(' ').toLowerCase().includes(q));
  }
  root.V4View = Object.freeze({project,select,states,taskStates});
})(globalThis);

/* Read-only projection of the public V4 work ledger. No Store or execution authority. */
(function (global) {
  'use strict';
  const PROJECT='oowanghuan/ai-coding-template';
  const START='<!-- v4-continuation-ready:v1 -->', END='<!-- /v4-continuation-ready -->';
  const STATES=['planned','ready','in_progress','submitted','in_review','accepted','closed','blocked','paused','cancelled'];
  const ID=/^[a-z0-9][a-z0-9-]{0,127}$/;
  const HASH=/^[0-9a-f]{64}$/;
  const REF_PREFIX='https://github.com/'+PROJECT+'/blob/';
  const FIXED_REFS={charter:'docs/v4/V4_CHARTER.md',acceptance:'docs/v4/V4_ACCEPTANCE_PLAN.md',decisions:'docs/v4/OWNER_DECISIONS.md',ledger:'docs/v4/V4_WORK_PACKAGES.md'};
  const ROLES=[
    {role:'Owner',responsibility:'确定目标、范围和需要裁定的业务选择',principal:null},
    {role:'Project Lead',responsibility:'拆分目标、安排责任、对账进度并推进交付',principal:null},
    {role:'Worker',responsibility:'在已授权任务和资源范围内产生可验收成果',principal:null},
    {role:'Reviewer',responsibility:'独立核对准确成果、验收标准及证据',principal:null}
  ];
  function object(v){return v!==null&&typeof v==='object'&&!Array.isArray(v);}
  function text(v,max=16384){return typeof v==='string'&&v.trim().length>0&&v.length<=max&&!/[\u0000-\u0008\u000b\u000c\u000e-\u001f]/.test(v);}
  function list(v,max=256){return Array.isArray(v)&&v.length<=max;}
  function keys(v,allowed){return object(v)&&Object.keys(v).every(k=>allowed.includes(k));}
  function instant(v){
    if(typeof v!=='string')return null;
    const m=/^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})(?:\.(\d{1,9}))?(Z|[+-]\d{2}:\d{2})$/.exec(v);
    if(!m)return null;
    const y=+m[1],month=+m[2],day=+m[3];
    if(y<2000||y>2200||month<1||month>12||day<1||day>new Date(Date.UTC(y,month,0)).getUTCDate()||+m[4]>23||+m[5]>59||+m[6]>59)return null;
    if(m[8]!=='Z'&&(+m[8].slice(1,3)>14||+m[8].slice(4)>59||(+m[8].slice(1,3)===14&&+m[8].slice(4)!==0)))return null;
    const result=Date.parse(v.replace(/\.(\d{3})\d+/,'.$1'));
    return Number.isFinite(result)?result:null;
  }
  // JSON.parse alone loses duplicate keys. This bounded scanner rejects them
  // (including escaped duplicates) before using JSON.parse for scalar tokens.
  function uniqueJson(source){
    let at=0,nodes=0;
    function fail(){throw Error('invalid_or_duplicate_json');}
    function space(){while(/[\t\r\n ]/.test(source[at]||'!'))at++;}
    function string(){
      const begin=at++;let escaped=false;
      for(;at<source.length;at++){
        const c=source[at];
        if(!escaped&&c==='"'){at++;return JSON.parse(source.slice(begin,at));}
        if(!escaped&&c==='\\'){escaped=true;continue;}
        if(c.charCodeAt(0)<32)fail();escaped=false;
      }
      fail();
    }
    function value(depth){
      if(depth>24||++nodes>30000)fail();space();const c=source[at];
      if(c==='"')return string();
      if(c==='{'){
        at++;space();const out=Object.create(null),seen=new Set();
        if(source[at]==='}'){at++;return out;}
        while(true){
          space();if(source[at]!=='"')fail();const key=string();
          if(seen.has(key)||['__proto__','constructor','prototype'].includes(key))fail();seen.add(key);
          space();if(source[at++]!==':')fail();out[key]=value(depth+1);space();
          const next=source[at++];if(next==='}')return out;if(next!==',')fail();
        }
      }
      if(c==='['){
        at++;space();const out=[];if(source[at]===']'){at++;return out;}
        while(true){out.push(value(depth+1));space();const next=source[at++];if(next===']')return out;if(next!==',')fail();}
      }
      const match=/^(?:true|false|null|-?(?:0|[1-9]\d*)(?:\.\d+)?(?:[eE][+-]?\d+)?)/.exec(source.slice(at));
      if(!match)fail();at+=match[0].length;const result=JSON.parse(match[0]);
      if(typeof result==='number'&&!Number.isFinite(result))fail();return result;
    }
    const result=value(0);space();if(at!==source.length)fail();return result;
  }
  function parseLedger(markdown,metadata){
    const issues=[];
    function issue(code,message,severity='error',taskId=null){const row={code,message,severity};if(taskId!==null)row.taskId=taskId;issues.push(row);return row;}
    const meta=object(metadata)?metadata:{};
    const revision=typeof meta.revision==='string'&&/^[0-9a-f]{40}$/.test(meta.revision)?meta.revision:null;
    const observed=instant(meta.observedAt),now=meta.now===undefined?null:instant(meta.now);
    const sourceUrl=revision?REF_PREFIX+revision+'/'+FIXED_REFS.ledger:null;
    const provenance={source:'public_work_ledger',live:false,revision,observedAt:observed===null?null:meta.observedAt,project:PROJECT,
      sourceUrl,ledgerSha256:typeof meta.ledgerSha256==='string'&&HASH.test(meta.ledgerSha256)?meta.ledgerSha256:null,excerpt:meta.excerpt===true,freshness:'not_checked',
      metadataClaimVerified:false,taskBasisVerification:'not_performed',evidenceReferencesVerified:false};
    let sourceValid=true;
    if(!revision||meta.project!==PROJECT||observed===null||meta.sourceUrl!==sourceUrl||
       (meta.ledgerSha256!==undefined&&(typeof meta.ledgerSha256!=='string'||!HASH.test(meta.ledgerSha256)))||
       (meta.excerpt!==undefined&&typeof meta.excerpt!=='boolean')||
       (meta.now!==undefined&&now===null)){
      issue('invalid_provenance','来源项目、完整版本、观察时间或固定账本链接无效。');sourceValid=false;
    }
    if(now!==null&&observed!==null){
      if(now<observed){provenance.freshness='conflict';issue('future_observation','来源观察时间晚于本次检查时间。');sourceValid=false;}
      else if(now-observed>86400000){provenance.freshness='stale';issue('stale_snapshot','此快照距本次检查超过 24 小时；不能代表当前就绪状态。','warning');}
      else provenance.freshness='recent_snapshot';
    }else issue('freshness_not_checked','未提供本次检查时间；不能确认快照是否仍为当前版本。','warning');
    issue('references_not_verified','这是公开账本的只读投影；来源元数据、任务基准摘要与证据引用尚未独立核验，不是实时执行或签认证明。','warning');
    function reference(path){
      if(typeof path!=='string'||path.length>2048)return null;
      if(/^(?:docs|framework|apps|tests|scripts|schemas|adapters|templates)\//.test(path)&&!/[\\%\s?\u0000-\u001f]/.test(path)&&
         path.split('#').length<=2&&path.split('#')[0].split('/').every(p=>p&&p!=='.'&&p!=='..')&&
         /^[\p{L}\p{N}_./#-]+$/u.test(path))return {label:path,path,href:revision?REF_PREFIX+revision+'/'+encodeURI(path):null};
      if(/^https:\/\/github\.com\/oowanghuan\/ai-coding-template\/issues\/(3|15|16)(?:#issuecomment-\d+)?$/.test(path))return {label:path,path,href:path};
      return null;
    }
    const references=Object.fromEntries(Object.entries(FIXED_REFS).map(([k,v])=>[k,reference(v)]));
    function evidence(values,where,id){
      if(!list(values)){issue('missing_evidence',where+'缺少证据引用列表。','error',id);return [];}
      const out=[];
      for(const v of values){const ref=reference(v);if(ref)out.push(ref);else issue('unsafe_evidence',where+'包含无效或不允许的证据地址。','error',id);}
      if(!out.length)issue('evidence_gap',where+'尚无已登记证据引用。','warning',id);
      return out;
    }
    const result={ok:false,valid:false,readOnly:true,executionAuthorized:false,project:PROJECT,goal:{title:'Build AI-native Engineering Organizations',assessment:'unknown',overallPercent:null,acceptanceRef:references.acceptance},
      stage:{id:'lite-alpha',label:'Lite Alpha 验收范围（非自动推断的完成阶段）',assessment:'unknown',source:'fixed_acceptance_reference',reference:references.acceptance},
      counts:{total:0,ready:0,blocked:0,done:0,unknown:0,scope:'declared_tasks_only'},tasks:[],gaps:[],provenance,issues,roles:ROLES.map(r=>({...r})),references};
    function abort(code,message){issue(code,message);return result;}
    if(typeof markdown!=='string'||markdown.length>2*1024*1024)return abort('invalid_document','账本文本缺失或超过读取上限。');
    if(markdown.split(START).length!==2||markdown.split(END).length!==2)return abort('fragment_count','必须恰好存在一个当前 ready 片段；归档片段不作为当前状态。');
    const start=markdown.indexOf(START)+START.length,end=markdown.indexOf(END);
    if(end<start)return abort('fragment_order','当前片段边界顺序无效。');
    const fenced=/^\s*```json\s*([\s\S]*?)\s*```\s*$/.exec(markdown.slice(start,end));
    if(!fenced)return abort('fragment_fence','当前片段必须是唯一 JSON 代码块。');
    let plan;try{plan=uniqueJson(fenced[1]);}catch(_){return abort('invalid_json','JSON 无效、字段重复或嵌套超限。');}
    const planKeys=['version','batch_id','scope_ref','authorization_ref','control','expires_at','activation_budget','items','goal_review'];
    if(!keys(plan,planKeys)||plan.version!==2||typeof plan.batch_id!=='string'||!ID.test(plan.batch_id)||plan.scope_ref!=='OD-09+OD-10'||
       plan.authorization_ref!=='owner-20261203-issue15-lite'||!['running','paused','blocked','completed'].includes(plan.control)||
       plan.activation_budget!==null||!(plan.expires_at===null||instant(plan.expires_at)!==null))return abort('plan_schema','当前批次、版本、授权或控制字段不符合原 V4 账本。');
    if(!Array.isArray(plan.items)||plan.items.length!==32)return abort('task_count','当前投影要求原 32 项任务；数量变化必须明确核对，不能静默丢弃。');
    const ids=new Set();
    for(const item of plan.items){if(!object(item)||typeof item.id!=='string'||!ID.test(item.id)||ids.has(item.id))return abort('duplicate_or_invalid_task','任务身份无效或重复。');ids.add(item.id);}
    const TASK_KEYS=['id','wp_id','status','state','owner_role','authorization_ref','authorization_expires_at','depends_on','next_action','acceptance','updated_at','blocked_reason','progress'];
    const assessedAt=now===null?observed:now;
    result.tasks=plan.items.map(item=>{
      const before=issues.length,id=item.id;
      function require(ok,code,message){if(!ok)issue(code,message,'error',id);}
      require(keys(item,TASK_KEYS)&&Object.keys(item).length===TASK_KEYS.length,'task_fields','任务字段缺失或出现未识别字段。');
      require(['WP-004','WP-301','WP-302','WP-303'].includes(item.wp_id),'work_package','工作包不在当前已登记范围。');
      require(['ready','blocked','done'].includes(item.status),'task_status','任务投影状态未知。');
      require(STATES.includes(item.state),'task_state','任务生命周期状态未知。');
      require(item.status!=='ready'||['ready','in_progress'].includes(item.state),'ready_state_conflict','就绪声明与生命周期冲突。');
      require(item.status!=='done'||['accepted','closed'].includes(item.state),'done_state_conflict','局部完成须具有原 accepted/closed 状态。');
      require(text(item.owner_role,256),'missing_owner','责任角色缺失；不能从当前账户推断执行者。');
      require(['OD-09','OD-10'].includes(item.authorization_ref)&&(item.wp_id!=='WP-004'||item.authorization_ref==='OD-10'),'missing_authorization','原授权引用缺失或不在本批次范围。');
      require(item.authorization_expires_at===null||instant(item.authorization_expires_at)!==null,'authorization_time','授权期限缺失或无效。');
      require(text(item.next_action),'missing_next_action','下一步动作缺失。');
      require(list(item.acceptance)&&item.acceptance.length>0&&item.acceptance.every(v=>text(v)),'missing_acceptance','验收标准缺失或无效。');
      require(instant(item.updated_at)!==null,'task_time','任务更新时间无效。');
      if(observed!==null&&instant(item.updated_at)!==null)require(instant(item.updated_at)<=observed,'task_from_future','任务更新时间晚于来源观察时间。');
      require(typeof item.blocked_reason==='string'&&(item.status!=='blocked'||text(item.blocked_reason)),'missing_blocker','阻塞任务必须保留阻塞原因。');
      const deps=list(item.depends_on,32)&&item.depends_on.every(v=>typeof v==='string'&&ID.test(v));
      require(deps&&new Set(item.depends_on).size===item.depends_on.length&&item.depends_on.every(v=>ids.has(v)&&v!==id),'invalid_dependency','任务依赖缺失、重复或指向未知/自身任务。');
      const progress=keys(item.progress,['checkpoint','milestone','evidence_refs'])?item.progress:{};
      require(text(progress.checkpoint,256)&&text(progress.milestone),'missing_progress','原检查点或成果里程碑缺失。');
      const refs=evidence(progress.evidence_refs,'任务 '+id,id);
      const expiry=instant(item.authorization_expires_at);
      const condition=item.authorization_expires_at===null?'no_expiry_declared':expiry===null||assessedAt===null?'unknown':expiry<=assessedAt?'expired':'within_declared_window';
      const taskIssues=issues.slice(before);
      let status=taskIssues.some(v=>v.severity==='error')||!sourceValid?'unknown':item.status;
      if(status==='ready'&&(condition==='expired'||plan.control!=='running'||(instant(plan.expires_at)!==null&&instant(plan.expires_at)<=assessedAt))){status='blocked';taskIssues.push(issue('task_not_activatable','原授权期限或批次控制不允许将此项显示为当前就绪。','warning',id));}
      if(status==='ready'&&provenance.freshness!=='recent_snapshot'){status='unknown';taskIssues.push(issue('ready_freshness_unknown','快照未确认当前新鲜度；保留原 ready 声明，但不推断当前可执行。','warning',id));}
      return {id,wpId:typeof item.wp_id==='string'?item.wp_id:null,status,declaredStatus:typeof item.status==='string'?item.status:null,
        state:STATES.includes(item.state)?item.state:'unknown',owner:text(item.owner_role,256)?item.owner_role:null,ownerIdentity:null,
        authorization:{reference:text(item.authorization_ref,256)?item.authorization_ref:null,expiresAt:item.authorization_expires_at===null||expiry!==null?item.authorization_expires_at:null,condition},
        dependencies:deps?item.depends_on.map(id=>({id,status:'unknown'})):[],acceptance:list(item.acceptance)?item.acceptance.filter(v=>text(v)):[],
        nextAction:text(item.next_action)?item.next_action:null,blockedReason:text(item.blocked_reason)?item.blocked_reason:null,updatedAt:instant(item.updated_at)!==null?item.updated_at:null,
        progress:{checkpoint:text(progress.checkpoint,256)?progress.checkpoint:null,milestone:text(progress.milestone)?progress.milestone:null,evidence:refs},evidence:refs,gapIds:[],goalContribution:{status:'not_recorded',goalReference:null},issues:taskIssues};
    });
    const byId=new Map(result.tasks.map(t=>[t.id,t]));
    const visiting=new Set(),visited=new Set(),cycles=new Set();
    function visit(id,trail){if(visiting.has(id)){trail.slice(trail.indexOf(id)).forEach(x=>cycles.add(x));return;}if(visited.has(id))return;visiting.add(id);const t=byId.get(id);if(t)for(const d of t.dependencies)if(byId.has(d.id))visit(d.id,trail.concat(id));visiting.delete(id);visited.add(id);}
    result.tasks.forEach(t=>visit(t.id,[]));
    for(const id of cycles){const t=byId.get(id);t.status='unknown';t.issues.push(issue('dependency_cycle','原任务存在循环依赖。','error',id));}
    // Propagate unavailable prerequisites; never turn a blocked/unknown task ready.
    for(let pass=0;pass<32;pass++)for(const t of result.tasks)if(t.status==='ready'&&t.dependencies.some(d=>byId.get(d.id)?.status!=='done')){t.status='blocked';t.issues.push(issue('dependency_not_done','原依赖尚未完成或不可确认。','warning',t.id));}
    result.tasks.forEach(t=>t.dependencies.forEach(d=>{d.status=byId.get(d.id)?.status||'unknown';}));
    const goal=plan.goal_review,goalIssueStart=issues.length;
    if(!keys(goal,['version','acceptance_ref','task_basis_sha256','assessment','evidence_refs','alternatives_ref','gaps'])||Object.keys(goal).length!==7||goal.version!==1||
       goal.acceptance_ref!==FIXED_REFS.acceptance||typeof goal.task_basis_sha256!=='string'||!HASH.test(goal.task_basis_sha256)||
       !['incomplete','complete'].includes(goal.assessment)||!list(goal.gaps,32))issue('missing_goal_review','总目标对账缺失或无效，不能由任务完成数代替。');
    else{
      result.goal.assessment=goal.assessment;result.stage.assessment=goal.assessment;
      result.goal.evidence=evidence(goal.evidence_refs,'总目标',null);result.goal.alternativesRef=reference(goal.alternatives_ref);
      if(!result.goal.alternativesRef)issue('invalid_alternatives_ref','目标替代路径引用缺失或不安全。');
      const seen=new Set();
      for(const gap of goal.gaps){
        if(!object(gap)||typeof gap.id!=='string'||!ID.test(gap.id)||seen.has(gap.id)){issue('invalid_gap_id','目标缺口身份无效或重复。');continue;}seen.add(gap.id);
        const valid=keys(gap,['id','wp_id','criterion_ref','kind','evidence_refs','owner_role','minimum_unblock','owner_decision_required','next_check','task_ids'])&&
          text(gap.wp_id,32)&&text(gap.criterion_ref,512)&&text(gap.kind,64)&&text(gap.owner_role,256)&&text(gap.minimum_unblock)&&
          typeof gap.owner_decision_required==='boolean'&&keys(gap.next_check,['condition','not_before'])&&text(gap.next_check.condition)&&
          (gap.next_check.not_before===null||instant(gap.next_check.not_before)!==null)&&list(gap.task_ids,32)&&gap.task_ids.length>0&&new Set(gap.task_ids).size===gap.task_ids.length&&gap.task_ids.every(id=>ids.has(id));
        if(!valid)issue('incomplete_gap','目标缺口 '+gap.id+' 的责任、关联任务或解除条件不完整。');
        const taskIds=list(gap.task_ids,32)?gap.task_ids.filter(id=>ids.has(id)):[];
        taskIds.forEach(id=>byId.get(id).gapIds.push(gap.id));
        result.gaps.push({id:gap.id,wpId:text(gap.wp_id,32)?gap.wp_id:null,criterion:text(gap.criterion_ref,512)?gap.criterion_ref:null,
          kind:text(gap.kind,64)?gap.kind:null,owner:text(gap.owner_role,256)?gap.owner_role:null,minimumUnblock:text(gap.minimum_unblock)?gap.minimum_unblock:null,
          nextCheck:object(gap.next_check)?{condition:text(gap.next_check.condition)?gap.next_check.condition:null,notBefore:instant(gap.next_check.not_before)!==null?gap.next_check.not_before:null}:null,
          ownerDecisionRequired:typeof gap.owner_decision_required==='boolean'?gap.owner_decision_required:null,taskIds,evidence:evidence(gap.evidence_refs,'缺口 '+gap.id,null),valid});
      }
      if(goal.assessment==='complete'&&(goal.gaps.length>0||result.tasks.some(t=>t.status!=='done'))){result.goal.assessment='unknown';result.stage.assessment='unknown';issue('goal_completion_conflict','目标完成声明与未解决缺口或任务状态冲突。');}
      if(goal.assessment==='incomplete'&&!goal.gaps.length)issue('goal_gaps_missing','目标尚未完成，但没有登记具体缺口。');
    }
    if(issues.slice(goalIssueStart).some(v=>v.severity==='error')){result.goal.assessment='unknown';result.stage.assessment='unknown';}
    if(plan.control==='completed'&&result.tasks.some(t=>t.status!=='done'))issue('batch_completion_conflict','批次完成声明掩盖了未完成任务。');
    if(result.goal.assessment==='unknown')for(const t of result.tasks)if(t.status==='ready'){t.status='unknown';t.issues.push(issue('goal_review_unavailable','总目标对账不可确认；不将任务推断为当前就绪。','warning',t.id));}
    result.tasks.forEach(t=>t.dependencies.forEach(d=>{d.status=byId.get(d.id)?.status||'unknown';}));
    result.tasks.forEach(t=>{result.counts.total++;result.counts[t.status]++;if(!t.gapIds.length)t.issues.push(issue('gap_mapping_missing','任务尚未关联当前验收缺口；独立上位目标引用未登记，不从缺口关系推断。','warning',t.id));});
    result.valid=!issues.some(v=>v.severity==='error');
    // ok means the document/provenance is readable, not every task is valid.
    // Keep malformed rows visibly unknown instead of blanking the valid rows.
    result.ok=sourceValid;return result;
  }
  global.V4Management=Object.freeze({parseLedger});
})(globalThis);

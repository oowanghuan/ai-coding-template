/* Source-only adapter. No transport is installed by this page. */
(function () {
  'use strict';
  const clone=value=>JSON.parse(JSON.stringify(value));
  function requireValue(ok){if(!ok)throw Error('flow protocol rejected');}
  function text(value,max=2048){requireValue(typeof value==='string'&&value.length>0&&value.length<=max);return value;}
  function list(value,max=16){requireValue(Array.isArray(value)&&value.length>0&&value.length<=max);return value.map(v=>text(v));}
  function paths(value){
    const result=list(value);
    requireValue(new Set(result).size===result.length);
    result.forEach(p=>{const parts=p.split('/');
      requireValue(p.length<=240&&/^docs\/[A-Za-z0-9][A-Za-z0-9._/-]*\.(?:md|txt|rst)$/.test(p)&&
        parts.every(part=>part!==''&&part!=='.'&&part!=='..'&&!part.startsWith('.'))&&
        !['agents.md','claude.md','skill.md','bootstrap.md'].includes(parts[parts.length-1].toLowerCase()));
    });
    requireValue(JSON.stringify(result)===JSON.stringify(result.slice().sort()));return result;
  }
  function exact(value,keys){requireValue(value&&typeof value==='object'&&!Array.isArray(value)&&Object.keys(value).sort().join('|')===keys.slice().sort().join('|'));}
  function base(value){requireValue(value&&value.format==='lite-console-flow/1'&&value.source==='synthetic_fixture');text(value.project_id,256);}
  function status(value,binding){
    base(value);requireValue(value.project_id===binding.project_id);
    requireValue(typeof value.handle==='string'&&/^[0-9a-f]{32}$/.test(value.handle));
    text(value.wp_id,256);text(value.goal);paths(value.allowed_paths);
    requireValue(value.allowed_paths.every(p=>binding.allowed_paths.includes(p)));
    exact(value.acceptance,['positive','negative']);list(value.acceptance.positive);list(value.acceptance.negative);
    const r=value.registration,a=value.authorization;
    requireValue(r&&a&&['absent','committed'].includes(r.status)&&['absent','committed'].includes(a.receipt_status));
    text(r.operation_id,128);requireValue(typeof a.input_available==='boolean');
    if(a.operation_id!==null)text(a.operation_id,128);
    for(const field of ['current_state','expires_at'])if(a[field]!==null)text(a[field],128);
    if(value.task_state!==null)text(value.task_state,128);
    requireValue(Number.isSafeInteger(value.revision)&&value.revision>=0&&Number.isSafeInteger(value.consistency_error_count)&&value.consistency_error_count>=0);
    requireValue(typeof value.reconciliation_required==='boolean'&&['none','register','authorize'].includes(value.writable_phase));
    requireValue(value.execution_admission==='not_checked'&&value.worker_execution_supported===false);
    requireValue(a.input_available===(a.operation_id!==null));
    requireValue(a.receipt_status!=='committed'||(r.status==='committed'&&a.input_available));
    requireValue(value.writable_phase!=='register'||(r.status==='absent'&&a.receipt_status==='absent'));
    requireValue(value.writable_phase!=='authorize'||(r.status==='committed'&&a.input_available&&a.receipt_status==='absent'));
    requireValue(!(value.reconciliation_required||value.consistency_error_count)||value.writable_phase==='none');
    // Explicit projection: no arbitrary backend diagnostics or authorization payload.
    return {handle:value.handle,project_id:value.project_id,wp_id:value.wp_id,goal:value.goal,
      allowed_paths:value.allowed_paths.slice(),acceptance:clone(value.acceptance),
      registration:{operation_id:r.operation_id,status:r.status},
      authorization:{input_available:a.input_available,operation_id:a.operation_id,receipt_status:a.receipt_status,current_state:a.current_state,expires_at:a.expires_at},
      task_state:value.task_state,revision:value.revision,consistency_error_count:value.consistency_error_count,
      reconciliation_required:value.reconciliation_required,writable_phase:value.writable_phase};
  }
  function sameAcceptance(previous,next){
    // Object member order is immaterial; each criterion array stays ordered.
    return ['positive','negative'].every(key=>
      previous[key].length===next[key].length&&previous[key].every((value,index)=>value===next[key][index]));
  }
  function unchanged(previous,next){
    requireValue(next&&next.revision>=previous.revision);
    for(const key of ['handle','project_id','wp_id','goal','allowed_paths'])
      requireValue(JSON.stringify(previous[key])===JSON.stringify(next[key]));
    requireValue(sameAcceptance(previous.acceptance,next.acceptance));
    requireValue(previous.registration.operation_id===next.registration.operation_id);
    requireValue(previous.registration.status!=='committed'||next.registration.status==='committed');
    if(previous.authorization.operation_id!==null)requireValue(previous.authorization.operation_id===next.authorization.operation_id);
    requireValue(previous.authorization.receipt_status!=='committed'||next.authorization.receipt_status==='committed');
  }
  const qualityStages=['export','capsule','plan','collector','gate'];
  const qualityReasons=['artifact_not_provided','binding_checks_only','independent_acceptance_not_verified',
    'caller_pin_missing','binding_dependency_missing','collector_outcome_unknown','collector_source_not_unchanged','gate_not_rerun'];
  function qualityView(value,flow){
    exact(value,['format','source','project_id','wp_id','registration_operation_id','submit_operation_id',
      'task_revision','store_task_state','stages','counts','engineering_acceptance','authority_written','provider_live']);
    requireValue(value.format==='lite-console-quality/1'&&value.source==='synthetic_fixture'&&
      value.project_id===flow.project_id&&value.wp_id===flow.wp_id&&
      value.registration_operation_id===flow.registration.operation_id&&
      value.engineering_acceptance==='not_verified'&&value.authority_written===false&&value.provider_live===false);
    requireValue(Number.isSafeInteger(value.task_revision)&&value.task_revision>=0);
    text(value.store_task_state,128);if(value.submit_operation_id!==null)text(value.submit_operation_id,128);
    exact(value.stages,qualityStages);
    for(const stage of Object.values(value.stages)){
      exact(stage,['state','reported_status','verified','reasons']);
      requireValue(['missing','unverified','recorded','unknown'].includes(stage.state)&&stage.verified===false);
      requireValue([null,'exported','captured','prepared','complete','unknown','passed','failed','unverifiable'].includes(stage.reported_status));
      requireValue(Array.isArray(stage.reasons)&&stage.reasons.length>0&&stage.reasons.length<=16&&stage.reasons.every(x=>qualityReasons.includes(x)));
    }
    if(value.counts!==null){exact(value.counts,['passed','failed','skipped','not_run']);
      requireValue(Object.values(value.counts).every(x=>Number.isSafeInteger(x)&&x>=0));}
    return clone(value);
  }
  function executionView(value,flow){
    exact(value,['format','source','project_id','handle','wp_id','configured','stage','reconciliation_required',
      'invocation_available','can_execute','delivery','engineering_accepted','provider_live','execution_admission']);
    requireValue(value.format==='lite-console-execution/1'&&value.source==='synthetic_fixture'&&
      value.project_id===flow.project_id&&value.handle===flow.handle&&value.wp_id===flow.wp_id&&
      value.engineering_accepted===false&&value.provider_live===false&&value.execution_admission==='not_asserted');
    requireValue(['not_configured','ready','claimed','prepared','ran','submitted','released','exported','blocked'].includes(value.stage));
    for(const key of ['configured','reconciliation_required','invocation_available','can_execute'])requireValue(typeof value[key]==='boolean');
    exact(value.delivery,['submitted','exported','sha256']);
    requireValue(typeof value.delivery.submitted==='boolean'&&typeof value.delivery.exported==='boolean');
    requireValue(value.delivery.sha256===null||(typeof value.delivery.sha256==='string'&&/^[0-9a-f]{64}$/.test(value.delivery.sha256)));
    requireValue(!value.delivery.exported||value.delivery.submitted);
    requireValue(!value.delivery.submitted||value.delivery.sha256!==null);
    requireValue(value.stage!=='exported'||value.delivery.exported);
    requireValue(!value.can_execute||(value.configured&&value.invocation_available&&!value.reconciliation_required));
    requireValue(!value.can_execute||!['not_configured','blocked','exported'].includes(value.stage));
    return clone(value);
  }
  function createClient(send,onChange=()=>{}){
    requireValue(typeof send==='function'&&typeof onChange==='function');
    let binding=null,flow=null,busy=false,dirty=false,uncertain=false,started=false,uncertainAction=null,readVerified=false;
    let message='尚未核对可信控制器。';
    let quality=null,qualityMessage='请先登记任务并核对原操作。';
    let execution=null,executionMessage='执行入口尚未配置；不会启动任务。';
    function snapshot(){
      const locked=!readVerified||uncertain||!!(flow&&(flow.reconciliation_required||flow.consistency_error_count));
      const editable=!!binding&&!locked&&(!flow||(flow.registration.status==='absent'&&!flow.authorization.input_available));
      return clone({binding,flow,busy,dirty,uncertain,message,quality,qualityMessage,execution,executionMessage,
        canReadExecution:!!flow&&!busy&&!dirty,
        canExecute:!!execution&&execution.can_execute&&readVerified&&!busy&&!dirty&&!locked&&
          !!flow&&flow.authorization.receipt_status==='committed'&&flow.authorization.current_state==='granted',
        canQuality:!!flow&&readVerified&&!busy&&!dirty&&flow.registration.status==='committed',editable:editable&&!busy,
        canPreview:editable&&!busy,canRegister:!busy&&!locked&&!dirty&&!!flow&&flow.writable_phase==='register',
        canAuthorize:!busy&&!locked&&!dirty&&!!flow&&flow.writable_phase==='authorize',canRefresh:started&&!busy});
    }
    function notify(){
      try{onChange(snapshot());return true;}catch(error){
        uncertain=true;message='显示更新失败；操作状态须由可信控制器核对。';return false;
      }
    }
    async function request(action,payload){
      requireValue(!busy);busy=true;message='正在核对原请求，请等待结果。';
      quality=null;qualityMessage='任务记录正在变化或重新核对，请重新读取质量记录。';
      execution=null;executionMessage='请重新读取执行状态；登记和批准本身不启动任务。';
      if(!notify()){busy=false;return snapshot();}
      try{
        const response=await send(action,clone(payload));
        if(action==='describe'){
          base(response);requireValue(response.worker_execution===false);paths(response.allowed_paths);
          const next={project_id:response.project_id,allowed_paths:response.allowed_paths.slice()};
          if(binding)requireValue(JSON.stringify(next)===JSON.stringify(binding));
          const recovered=response.flow===null?null:status(response.flow,next);
          requireValue(response.handle===(recovered?recovered.handle:null));
          if(flow&&uncertainAction!=='draft')unchanged(flow,recovered);
          binding=next;flow=recovered;
        }else{
          const next=status(response,binding);
          if(action!=='draft'){requireValue(flow);unchanged(flow,next);}
          if(action==='draft'){
            requireValue(next.goal===payload.goal&&JSON.stringify(next.allowed_paths)===JSON.stringify(payload.allowed_paths)&&sameAcceptance(next.acceptance,payload.acceptance));
            requireValue(next.registration.status==='absent');
          }
          flow=next;
        }
        readVerified=true;
        if(action==='draft')dirty=false;
        message=uncertain?'已读取原操作；此前结果曾未知，本页面保持只读，等待可信控制器核对。':
          flow&&flow.reconciliation_required?'原操作需要核对，禁止继续写入。':'已读取控制器记录；登记与批准回执均不证明执行准入。';
      }catch(error){
        readVerified=false;
        // Even a draft can have preserved a new handle before its response was lost.
        // Never replace a failed mutation with a new request or expose raw errors.
        if(['draft','register','authorize'].includes(action)){uncertain=true;uncertainAction=action;}
        message='未取得可核验结果。请核对原操作；不会自动重试或创建新任务。';
      }finally{busy=false;notify();}
      return snapshot();
    }
    async function readQuality(){
      requireValue(snapshot().canQuality);busy=true;quality=null;qualityMessage='正在读取本任务的质量记录。';
      if(!notify()){busy=false;return snapshot();}
      try{
        // Read only. Failure neither retries a mutation nor clears its latch.
        quality=qualityView(await send('quality-status',{handle:flow.handle}),flow);
        qualityMessage='已读取关联记录；独立工程验收未核验。';
      }catch(error){quality=null;qualityMessage='质量记录缺失、已变化或无法核对。请由可信控制器检查原记录，不会重新执行任务。';}
      finally{busy=false;notify();}
      return snapshot();
    }
    async function executionRequest(run){
      requireValue(run?snapshot().canExecute:snapshot().canReadExecution);
      busy=true;execution=null;executionMessage=run?'正在运行固定合成任务，请勿重复提交。':'正在读取原执行记录。';
      if(run){quality=null;qualityMessage='执行结果尚待核对，请稍后重新读取质量记录。';}
      if(!notify()){busy=false;return snapshot();}
      try{
        const value=await send(run?'execute-fixture':'execution-status',run?{handle:flow.handle,confirm:true}:{handle:flow.handle});
        execution=executionView(value,flow);
        if(run){readVerified=false;message='已收到执行记录。请核对原操作以刷新任务与授权状态，再读取质量记录。';}
        executionMessage=execution.reconciliation_required?'原执行存在未确定结果，请由可信控制器核对；不会自动重试。':
          execution.stage==='not_configured'?'执行入口尚未配置；不会启动任务。':
          execution.delivery.exported?'已有导出记录；工程验收尚未核验。':
          '已读取原执行记录；是否允许实际运行由可信执行入口再次检查。';
      }catch(error){
        if(run){uncertain=true;uncertainAction='execute-fixture';readVerified=false;
          message='执行请求结果未知。保留原任务句柄，请核对原操作；不会再次发起执行。';}
        execution=null;executionMessage='未取得可核对的原执行结果，请检查原记录；不会自动重新执行。';
      }finally{busy=false;notify();}
      return snapshot();
    }
    return Object.freeze({snapshot,
      connect:()=>{requireValue(!started);started=true;return request('describe',{});},
      edit:()=>{requireValue(snapshot().editable);dirty=true;message='内容已修改，请重新预览后再登记。';notify();},
      preview:input=>{
        requireValue(snapshot().canPreview);exact(input,['goal','allowed_paths','acceptance']);
        text(input.goal);list(input.allowed_paths);requireValue(new Set(input.allowed_paths).size===input.allowed_paths.length&&input.allowed_paths.every(p=>binding.allowed_paths.includes(p)));
        exact(input.acceptance,['positive','negative']);list(input.acceptance.positive);list(input.acceptance.negative);
        const normalized={goal:input.goal.trim(),allowed_paths:input.allowed_paths.slice().sort(),acceptance:{}};
        requireValue(normalized.goal.length>0&&!normalized.goal.includes('\0'));
        for(const key of ['positive','negative']){
          normalized.acceptance[key]=input.acceptance[key].map(x=>x.trim());
          requireValue(normalized.acceptance[key].every(x=>x.length>0&&!x.includes('\0'))&&new Set(normalized.acceptance[key]).size===normalized.acceptance[key].length);
        }
        return request('draft',normalized);
      },
      register:()=>{requireValue(snapshot().canRegister);return request('register',{handle:flow.handle,confirm:true});},
      authorize:()=>{requireValue(snapshot().canAuthorize);return request('authorize',{handle:flow.handle,confirm:true});},
      readQuality,
      readExecution:()=>executionRequest(false),
      executeFixture:()=>executionRequest(true),
      refresh:()=>{requireValue(snapshot().canRefresh);return request(flow&&uncertainAction!=='draft'?'status':'describe',flow&&uncertainAction!=='draft'?{handle:flow.handle}:{});}
    });
  }
  let bound=false;
  function bindTrustedAdapter(send){
    // A future reviewed bootstrap supplies a fixed callback; no URL, actor, path,
    // approval or shell fields can be bound through the form. This is NOT auth.
    requireValue(!bound&&typeof send==='function');bound=true;
    const $=id=>document.getElementById(id);
    let displayedHandle=null,pathsInstalled=false;
    function node(tag,value){const el=document.createElement(tag);el.textContent=String(value);return el;}
    function render(s){
      $('flow-connection').textContent=s.binding?'操作项目：'+s.binding.project_id+'（可信控制器指定的合成项目；与导入快照无关）':'可信控制器尚未返回有效绑定。';
      if(s.binding&&!pathsInstalled){
        $('flow-paths').replaceChildren(...s.binding.allowed_paths.map(p=>{const option=node('option',p);option.value=p;return option;}));pathsInstalled=true;
      }
      if(s.flow&&displayedHandle!==s.flow.handle){
        $('flow-goal').value=s.flow.goal;$('flow-positive').value=s.flow.acceptance.positive.join('\n');$('flow-negative').value=s.flow.acceptance.negative.join('\n');
        Array.from($('flow-paths').options).forEach(o=>{o.selected=s.flow.allowed_paths.includes(o.value);});displayedHandle=s.flow.handle;
      }
      $('flow-inputs').disabled=!s.editable;$('flow-preview').disabled=!s.canPreview;
      $('flow-register').disabled=!s.canRegister;$('flow-authorize').disabled=!s.canAuthorize;$('flow-refresh').disabled=!s.canRefresh;
      $('flow-message').textContent=s.message;$('flow-result').replaceChildren();
      $('flow-execution-refresh').disabled=!s.canReadExecution;$('flow-execute').disabled=!s.canExecute;
      $('flow-execution-message').textContent=s.executionMessage;$('flow-execution-result').replaceChildren();
      if(s.execution){const e=s.execution;
        const stages={not_configured:'未配置执行入口',ready:'等待执行请求',claimed:'已认领',prepared:'工作目录已准备',
          ran:'已记录运行结束',submitted:'已提交成果',released:'已释放认领',exported:'已导出成果记录',blocked:'需要核对或解除阻塞'};
        [['任务',e.wp_id],['原执行阶段',stages[e.stage]],['结果需核对',e.reconciliation_required?'是':'未报告未知结果'],
          ['成果提交',e.delivery.submitted?'有提交记录':'未观察到'],['成果导出',e.delivery.exported?'有导出记录':'未观察到'],
          ['成果指纹',e.delivery.sha256||'未观察到'],['工程验收','未验收；合成任务不调用模型供应商']]
          .forEach(([key,value])=>$('flow-execution-result').append(node('dt',key),node('dd',value)));
      }
      $('flow-quality-refresh').disabled=!s.canQuality;
      $('flow-quality-message').textContent=s.qualityMessage;$('flow-quality-result').replaceChildren();
      if(s.quality){const q=s.quality;
        const rows=[['任务',q.wp_id],['登记原操作',q.registration_operation_id],['提交原操作',q.submit_operation_id||'未观察到'],
          ['Store 记录状态',q.store_task_state],['工程验收','未独立核验']];
        const names={export:'成果导出',capsule:'固定成果副本',plan:'质量计划',collector:'检查结果',gate:'验收门禁报告'};
        const states={missing:'未提供',unverified:'关联资料不完整或未核验',recorded:'已记录关联资料（未核验）',unknown:'结果未知'};
        const reported={exported:'已导出',captured:'已保全',prepared:'已准备',complete:'已完成',unknown:'未知',passed:'通过',failed:'失败',unverifiable:'不可核验'};
        const reasons={artifact_not_provided:'未提供原资料',binding_checks_only:'仅核对记录关联',independent_acceptance_not_verified:'未独立验收',
          caller_pin_missing:'缺少可信字节指纹',binding_dependency_missing:'关联资料缺失',collector_outcome_unknown:'检查结果未知',
          collector_source_not_unchanged:'无法确认检查期间源码不变',gate_not_rerun:'未重新运行验收门禁'};
        qualityStages.forEach(key=>{const v=q.stages[key];rows.push([names[key],states[v.state]+
          (v.reported_status===null?'':'；报告记载：'+reported[v.reported_status]+'（未独立核验）')+'；'+v.reasons.map(x=>reasons[x]).join('；')]);});
        rows.push(['报告中的检查计数',q.counts===null?'未取得可关联计数':
          '通过 '+q.counts.passed+' / 失败 '+q.counts.failed+' / 跳过 '+q.counts.skipped+' / 未运行 '+q.counts.not_run+'（报告记录，未复跑）']);
        rows.forEach(([key,value])=>$('flow-quality-result').append(node('dt',key),node('dd',value)));
      }
      if(s.flow){const f=s.flow;[
        ['任务',f.wp_id],['Store 修订',f.revision],['任务记录状态',f.task_state||'尚未登记'],
        ['登记原操作',f.registration.operation_id],['登记回执',f.registration.status==='committed'?'已记录提交':'未观察到提交'],
        ['批准原操作',f.authorization.operation_id||'控制器未提供'],
        ['批准回执',f.authorization.receipt_status==='committed'?'已记录提交':'未观察到提交'],
        ['授权记录状态',f.authorization.current_state||'未观察到'],['记录的到期时间',f.authorization.expires_at||'未观察到'],
        ['需核对的一致性问题',f.consistency_error_count],['执行边界','登记和批准本身不启动 Worker；执行状态须另行核对']
      ].forEach(([key,value])=>{$('flow-result').append(node('dt',key),node('dd',value));});}
    }
    const client=createClient(send,render);
    async function act(fn){try{await fn();}catch(error){$('flow-message').textContent='无法确认本次操作结果，请核对原操作；不要重复发起。';}}
    $('flow-form').addEventListener('submit',event=>{event.preventDefault();return act(()=>client.preview({
      goal:$('flow-goal').value.trim(),allowed_paths:Array.from($('flow-paths').selectedOptions).map(o=>o.value),
      acceptance:{positive:$('flow-positive').value.split('\n').map(x=>x.trim()).filter(Boolean),negative:$('flow-negative').value.split('\n').map(x=>x.trim()).filter(Boolean)}
    }));});
    ['flow-goal','flow-paths','flow-positive','flow-negative'].forEach(id=>$(id).addEventListener('input',()=>act(()=>client.edit())));
    $('flow-register').addEventListener('click',()=>act(()=>client.register()));
    $('flow-authorize').addEventListener('click',()=>act(()=>client.authorize()));
    $('flow-refresh').addEventListener('click',()=>act(()=>client.refresh()));
    $('flow-quality-refresh').addEventListener('click',()=>act(()=>client.readQuality()));
    $('flow-execution-refresh').addEventListener('click',()=>act(()=>client.readExecution()));
    $('flow-execute').addEventListener('click',()=>act(()=>client.executeFixture()));
    return client.connect();
  }
  globalThis.V4TaskFlow=Object.freeze({createClient,bindTrustedAdapter});
})();

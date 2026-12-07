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
  const nativeProfile='ubuntu-expense-summary/1';
  const nativePaths=['README.md','expense_summary.py','tests/test_expense_summary.py'];
  function nativeSource(value){return value&&value.source==='native_task';}
  function taskPaths(value,source){
    if(source==='native_task'){
      requireValue(JSON.stringify(value)===JSON.stringify(nativePaths));return value.slice();
    }
    return paths(value);
  }
  function base(value){
    requireValue(value&&value.format==='lite-console-flow/1'&&['synthetic_fixture','native_task'].includes(value.source));
    requireValue(nativeSource(value)?value.task_profile===nativeProfile:value.task_profile===undefined);
    text(value.project_id,256);
  }
  function status(value,binding){
    base(value);requireValue(value.project_id===binding.project_id&&value.source===binding.source);
    requireValue(!nativeSource(value)||value.task_profile===binding.task_profile);
    requireValue(typeof value.handle==='string'&&/^[0-9a-f]{32}$/.test(value.handle));
    text(value.wp_id,256);text(value.goal);taskPaths(value.allowed_paths,value.source);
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
    if(nativeSource(value))requireValue(value.goal===binding.fixed_request.goal&&sameAcceptance(value.acceptance,binding.fixed_request.acceptance));
    // Explicit projection: no arbitrary backend diagnostics or authorization payload.
    return {source:value.source,task_profile:nativeSource(value)?nativeProfile:null,handle:value.handle,project_id:value.project_id,wp_id:value.wp_id,goal:value.goal,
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
    for(const key of ['source','task_profile','handle','project_id','wp_id','goal','allowed_paths'])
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
  function nativeView(value,flow){
    exact(value,['format','source','task_profile','project_id','handle','wp_id','configured','stage',
      'can_execute','can_collect','reconciliation_required','invocation_available','execution_admission','operation_id',
      'process','delivery','checks','engineering_accepted']);
    requireValue(value.format==='lite-console-native/1'&&value.source==='native_task'&&flow.source==='native_task'&&
      value.task_profile===nativeProfile&&value.project_id===flow.project_id&&value.handle===flow.handle&&value.wp_id===flow.wp_id&&
      value.engineering_accepted===false&&value.execution_admission==='not_asserted');
    requireValue(['not_configured','ready','running','result_available','check_ready','checking','completion_ready','observed','submitted','failed','blocked'].includes(value.stage));
    if(value.operation_id!==null)text(value.operation_id,128);
    requireValue(!value.configured||value.operation_id!==null);
    requireValue(value.stage!=='not_configured'||value.operation_id===null);
    for(const key of ['configured','can_execute','can_collect','reconciliation_required','invocation_available'])requireValue(typeof value[key]==='boolean');
    exact(value.process,['state','exit_code']);
    requireValue(['not_started','running','exited','unknown','failed'].includes(value.process.state));
    requireValue(value.process.exit_code===null||Number.isSafeInteger(value.process.exit_code));
    exact(value.delivery,['artifact','observed','submitted','sha256']);
    requireValue(value.delivery.artifact==='expense_summary.py'&&typeof value.delivery.observed==='boolean'&&typeof value.delivery.submitted==='boolean');
    requireValue(value.delivery.sha256===null||(typeof value.delivery.sha256==='string'&&/^[0-9a-f]{64}$/.test(value.delivery.sha256)));
    requireValue(!value.delivery.submitted||value.delivery.observed);
    requireValue(value.delivery.observed===(value.delivery.sha256!==null));
    requireValue(value.stage!=='submitted'||value.delivery.submitted);
    exact(value.checks,['status','passed','total']);
    requireValue(['missing','passed','failed','unverified'].includes(value.checks.status));
    requireValue(Number.isSafeInteger(value.checks.passed)&&Number.isSafeInteger(value.checks.total)&&
      value.checks.passed>=0&&[0,6].includes(value.checks.total)&&value.checks.total>=value.checks.passed);
    requireValue(value.checks.status!=='passed'||(value.checks.total===6&&value.checks.passed===6));
    requireValue(value.checks.status!=='missing'||(value.checks.total===0&&value.checks.passed===0));
    requireValue(value.checks.status!=='failed'||(value.checks.total===6&&value.checks.passed<6));
    const completionReady=value.stage==='completion_ready'&&value.reconciliation_required===true&&
      value.process.state==='exited'&&value.process.exit_code===0&&value.checks.status==='passed'&&
      value.checks.passed===6&&value.checks.total===6&&value.delivery.observed&&!value.delivery.submitted&&!value.can_execute;
    requireValue(value.stage!=='completion_ready'||completionReady);
    const checkReady=value.stage==='check_ready'&&value.reconciliation_required===true&&
      value.process.state==='exited'&&value.process.exit_code===0&&value.checks.status==='missing'&&
      value.checks.passed===0&&value.checks.total===0&&!value.delivery.submitted&&!value.can_execute;
    requireValue(value.stage!=='check_ready'||checkReady);
    requireValue(value.stage!=='checking'||(value.process.state==='exited'&&value.process.exit_code===0&&
      value.reconciliation_required&&!value.can_execute&&!value.can_collect&&!value.delivery.submitted&&
      value.checks.status==='missing'&&value.checks.passed===0&&value.checks.total===0));
    requireValue(!(value.can_execute||value.can_collect)||(value.configured&&value.invocation_available&&(!value.reconciliation_required||completionReady||checkReady)));
    requireValue(!value.can_execute||(value.stage==='ready'&&value.process.state==='not_started'&&!value.delivery.observed));
    requireValue(!value.can_collect||['running','result_available','check_ready','completion_ready','observed'].includes(value.stage));
    requireValue(value.process.state!=='unknown'||(!value.can_execute&&!value.can_collect&&value.reconciliation_required));
    return clone(value);
  }
  function createClient(send,onChange=()=>{}){
    requireValue(typeof send==='function'&&typeof onChange==='function');
    let binding=null,flow=null,busy=false,dirty=false,uncertain=false,started=false,uncertainAction=null,readVerified=false;
    let message='尚未核对可信控制器。';
    let quality=null,qualityMessage='请先登记任务并核对原操作。';
    let execution=null,executionMessage='执行入口尚未配置；不会启动任务。';
    let nativeOperation=null,nativeHandle=null,nativeObserved=null,nativeExecuteRequested=false;
    let native=null,nativeMessage='尚未读取原生执行配置；不会发起任务。';
    function snapshot(){
      const locked=!readVerified||uncertain||!!(flow&&(flow.reconciliation_required||flow.consistency_error_count));
      const draftable=!!binding&&!locked&&(!flow||(flow.registration.status==='absent'&&!flow.authorization.input_available));
      const editable=draftable&&binding.source==='synthetic_fixture';
      return clone({binding,flow,busy,dirty,uncertain,message,quality,qualityMessage,execution,executionMessage,native,nativeMessage,
        canReadNative:!!flow&&flow.source==='native_task'&&!busy&&!dirty,
        canExecuteNative:!!native&&native.can_execute&&!nativeExecuteRequested&&readVerified&&!busy&&!dirty&&!locked&&
          !!flow&&flow.authorization.receipt_status==='committed'&&flow.authorization.current_state==='granted'&&
          Number.isFinite(Date.parse(flow.authorization.expires_at))&&Date.parse(flow.authorization.expires_at)>Date.now(),
        canCollectNative:!!native&&native.can_collect&&readVerified&&!busy&&!dirty&&!locked&&!!flow&&flow.registration.status==='committed'&&
          (!['check_ready','completion_ready'].includes(native.stage)||(flow.authorization.current_state==='granted'&&
           Number.isFinite(Date.parse(flow.authorization.expires_at))&&Date.parse(flow.authorization.expires_at)>Date.now())),
        canReadExecution:!!flow&&flow.source==='synthetic_fixture'&&!busy&&!dirty,
        canExecute:!!execution&&execution.can_execute&&readVerified&&!busy&&!dirty&&!locked&&
          !!flow&&flow.authorization.receipt_status==='committed'&&flow.authorization.current_state==='granted',
        canQuality:!!flow&&flow.source==='synthetic_fixture'&&readVerified&&!busy&&!dirty&&flow.registration.status==='committed',editable:editable&&!busy,
        canPreview:draftable&&!busy,canRegister:!busy&&!locked&&!dirty&&!!flow&&flow.writable_phase==='register',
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
      native=null;nativeMessage='请重新读取原生执行记录；任务登记与批准不代表已经执行。';
      execution=null;executionMessage='请重新读取执行状态；登记和批准本身不启动任务。';
      if(!notify()){busy=false;return snapshot();}
      try{
        const response=await send(action,clone(payload));
        if(action==='describe'){
          base(response);requireValue(response.worker_execution===false);taskPaths(response.allowed_paths,response.source);
          const next={project_id:response.project_id,source:response.source,task_profile:nativeSource(response)?nativeProfile:null,
            allowed_paths:response.allowed_paths.slice()};
          if(nativeSource(response)){
            exact(response.fixed_request,['goal','allowed_paths','acceptance']);
            text(response.fixed_request.goal);taskPaths(response.fixed_request.allowed_paths,'native_task');
            exact(response.fixed_request.acceptance,['positive','negative']);
            list(response.fixed_request.acceptance.positive);list(response.fixed_request.acceptance.negative);
            next.fixed_request={goal:response.fixed_request.goal,allowed_paths:response.fixed_request.allowed_paths.slice(),
              acceptance:{positive:response.fixed_request.acceptance.positive.slice(),negative:response.fixed_request.acceptance.negative.slice()}};
          }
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
    async function nativeRequest(action){
      const write=action!=='native-status';
      requireValue(action==='native-status'?snapshot().canReadNative:action==='execute-native'?snapshot().canExecuteNative:snapshot().canCollectNative);
      busy=true;native=null;
      nativeMessage=action==='execute-native'?'正在提交原生任务的原执行请求；请勿重复派发。':
        action==='collect-native'?'正在核对原执行结果和产物；不会重新启动任务。':'正在读取原生任务的原记录。';
      if(!notify()){busy=false;return snapshot();}
      try{
        if(action==='execute-native')nativeExecuteRequested=true;
        const next=nativeView(await send(action,write?{handle:flow.handle,confirm:true}:{handle:flow.handle}),flow);
        if(nativeHandle===flow.handle&&nativeOperation!==null)requireValue(next.operation_id===nativeOperation);
        if(nativeHandle===flow.handle&&nativeObserved){
          requireValue(nativeObserved.process.state==='not_started'||next.process.state!=='not_started');
          if(nativeObserved.process.state==='exited')requireValue(next.process.state==='exited'&&next.process.exit_code===nativeObserved.process.exit_code);
          if(nativeObserved.delivery.observed)requireValue(next.delivery.observed&&next.delivery.sha256===nativeObserved.delivery.sha256);
          requireValue(!nativeObserved.delivery.submitted||next.delivery.submitted);
        }
        if(next.process.state!=='not_started'||next.delivery.observed)nativeExecuteRequested=true;
        nativeHandle=flow.handle;nativeOperation=next.operation_id;nativeObserved=clone(next);native=next;
        if(write){readVerified=false;message='已收到原生操作记录；请核对原任务，再继续读取结果。';}
        nativeMessage=native.stage==='checking'?'正在检查已回收的产物，请稍后刷新；不会重新启动编程任务。':
          native.stage==='check_ready'?'编程进程已结束，可以开始回收与检查产物；尚未提交或验收。':
          native.stage==='completion_ready'?'检查记录已齐，可请求核对原执行并提交产物；尚未证明停止或完成工程验收。':native.reconciliation_required?'存在未确定结果，请由可信控制器核对原操作；不会自动重试。':
          native.stage==='not_configured'?'原生执行入口未配置，页面不能启动 Ubuntu 任务。':
          native.delivery.submitted?'已记录产物提交；外部检查与工程验收仍分别核对。':
          native.delivery.observed?'已记录产物回收；尚不代表工程验收完成。':'已读取原生执行记录；不会自动派发或回收。';
      }catch(error){
        if(write){uncertain=true;uncertainAction=action;readVerified=false;
          message='原生操作结果未知。保留原任务和操作；只读刷新不会解除重复执行限制。';}
        native=null;nativeMessage='未取得可核对的原生记录。请核对原操作；不会自动重发、重新执行或代替外部检查。';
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
        if(binding.source==='native_task')requireValue(normalized.goal===binding.fixed_request.goal&&
          JSON.stringify(normalized.allowed_paths)===JSON.stringify(binding.fixed_request.allowed_paths)&&sameAcceptance(normalized.acceptance,binding.fixed_request.acceptance));
        return request('draft',normalized);
      },
      register:()=>{requireValue(snapshot().canRegister);return request('register',{handle:flow.handle,confirm:true});},
      authorize:()=>{requireValue(snapshot().canAuthorize);return request('authorize',{handle:flow.handle,confirm:true});},
      readQuality,
      readExecution:()=>executionRequest(false),
      executeFixture:()=>executionRequest(true),
      readNative:()=>nativeRequest('native-status'),
      executeNative:()=>nativeRequest('execute-native'),
      collectNative:()=>nativeRequest('collect-native'),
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
      $('flow-connection').textContent=s.binding?'操作项目：'+s.binding.project_id+(s.binding.source==='native_task'?'（Ubuntu 编程任务）':'（可信控制器指定的合成项目）')+'；与导入快照无关。':'可信控制器尚未返回有效绑定。';
      if(s.binding&&!pathsInstalled){
        $('flow-paths').replaceChildren(...s.binding.allowed_paths.map(p=>{const option=node('option',p);option.value=p;return option;}));pathsInstalled=true;
      }
      if(s.binding&&s.binding.source==='native_task'&&!s.flow){
        const fixed=s.binding.fixed_request;
        $('flow-goal').value=fixed.goal;$('flow-positive').value=fixed.acceptance.positive.join('\n');$('flow-negative').value=fixed.acceptance.negative.join('\n');
        Array.from($('flow-paths').options).forEach(o=>{o.selected=fixed.allowed_paths.includes(o.value);});
      }
      if(s.flow&&displayedHandle!==s.flow.handle){
        $('flow-goal').value=s.flow.goal;$('flow-positive').value=s.flow.acceptance.positive.join('\n');$('flow-negative').value=s.flow.acceptance.negative.join('\n');
        Array.from($('flow-paths').options).forEach(o=>{o.selected=s.flow.allowed_paths.includes(o.value);});displayedHandle=s.flow.handle;
      }
      $('flow-inputs').disabled=!s.editable;$('flow-preview').disabled=!s.canPreview;
      $('flow-register').disabled=!s.canRegister;$('flow-authorize').disabled=!s.canAuthorize;$('flow-refresh').disabled=!s.canRefresh;
      $('flow-message').textContent=s.message;$('flow-result').replaceChildren();
      for(const id of ['flow-fixture-section','flow-quality-section'])if($(id))$(id).hidden=!!s.binding&&s.binding.source==='native_task';
      $('flow-execution-refresh').hidden=!!s.binding&&s.binding.source==='native_task';$('flow-execute').hidden=!!s.binding&&s.binding.source==='native_task';
      $('flow-execution-refresh').disabled=!s.canReadExecution;$('flow-execute').disabled=!s.canExecute;
      $('flow-execution-message').textContent=s.binding&&s.binding.source==='native_task'?'当前是原生任务，合成示例入口不适用。':s.executionMessage;$('flow-execution-result').replaceChildren();
      if(s.execution){const e=s.execution;
        const stages={not_configured:'未配置执行入口',ready:'等待执行请求',claimed:'已认领',prepared:'工作目录已准备',
          ran:'已记录运行结束',submitted:'已提交成果',released:'已释放认领',exported:'已导出成果记录',blocked:'需要核对或解除阻塞'};
        [['任务',e.wp_id],['原执行阶段',stages[e.stage]],['结果需核对',e.reconciliation_required?'是':'未报告未知结果'],
          ['成果提交',e.delivery.submitted?'有提交记录':'未观察到'],['成果导出',e.delivery.exported?'有导出记录':'未观察到'],
          ['成果指纹',e.delivery.sha256||'未观察到'],['工程验收','未验收；合成任务不调用模型供应商']]
          .forEach(([key,value])=>$('flow-execution-result').append(node('dt',key),node('dd',value)));
      }
      if($('flow-native-refresh')){
        $('flow-native-refresh').disabled=!s.canReadNative;$('flow-native-execute').disabled=!s.canExecuteNative;
        $('flow-native-collect').disabled=!s.canCollectNative;
        $('flow-native-collect').textContent=s.native?.stage==='completion_ready'?'核对并提交产物':
          s.native?.stage==='check_ready'?'回收并检查产物':'查看结果与产物';
        $('flow-native-message').textContent=s.binding&&s.binding.source!=='native_task'?
          '当前绑定为合成任务；未建立原生任务执行权限。':s.nativeMessage;
        $('flow-native-result').replaceChildren();
        if(s.native){const n=s.native;
          const stage={not_configured:'未配置',ready:'等待明确确认',running:'执行记录为运行中',result_available:'原结果可读取',check_ready:'可回收并检查产物',checking:'正在检查产物',completion_ready:'可开始核对并提交',
            observed:'已观察原结果',submitted:'已记录产物提交',failed:'原记录报告失败',blocked:'原操作需核对'};
          const process={not_started:'未记录启动',running:'记录为运行中',exited:'已记录进程退出',unknown:'未知',failed:'记录失败'};
          const checks={missing:'未提供',passed:'外部记录报告通过（非工程验收）',failed:'外部记录报告失败',unverified:'未核验'};
          [['任务来源','原生任务 · Ubuntu'],['任务',n.wp_id],['原执行操作',n.operation_id||'未提供'],['执行阶段',stage[n.stage]],
            ['进程记录',process[n.process.state]],['原退出码',n.process.exit_code===null?'未观察到':n.process.exit_code],
            ['产物',n.delivery.artifact],['产物回收',n.delivery.observed?'已记录回收':'未观察到'],
            ['产物提交',n.delivery.submitted?'已记录提交':'未观察到'],['产物指纹',n.delivery.sha256||'未观察到'],
            ['外部检查',checks[n.checks.status]],['外部报告计数',n.checks.passed+' / '+n.checks.total],
            ['未决结果',n.reconciliation_required?'需要原控制器对账':'未报告未决结果'],['工程验收','尚未独立验收']]
            .forEach(([key,value])=>$('flow-native-result').append(node('dt',key),node('dd',value)));
        }
      }
      $('flow-quality-refresh').disabled=!s.canQuality;
      $('flow-quality-message').textContent=s.binding&&s.binding.source==='native_task'?'此处为合成文档质量资料；原生任务的外部检查记录在独立区域展示。':s.qualityMessage;$('flow-quality-result').replaceChildren();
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
    if($('flow-native-refresh')){
      $('flow-native-refresh').addEventListener('click',()=>act(()=>client.readNative()));
      $('flow-native-execute').addEventListener('click',()=>act(()=>client.executeNative()));
      $('flow-native-collect').addEventListener('click',()=>act(()=>client.collectNative()));
    }
    return client.connect();
  }
  globalThis.V4TaskFlow=Object.freeze({createClient,bindTrustedAdapter});
})();

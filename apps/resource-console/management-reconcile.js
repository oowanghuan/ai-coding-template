/* Pure reconciliation PREVIEW for the existing V4 Markdown ledger. Never applies advice. */
(function(global){
  'use strict';
  const PROJECT='oowanghuan/ai-coding-template';
  const LEDGER='docs/v4/V4_WORK_PACKAGES.md';
  const BEGIN='<!-- v4-continuation-ready:v1 -->',END='<!-- /v4-continuation-ready -->';
  const FLAGS={readOnly:true,status:'preview_only',submissionStatus:'not_submitted',registered:false,assigned:false,accepted:false,executionAuthorized:false,authorityWritten:false,providerLive:false};
  function fail(){throw Error('invalid_data');}
  function object(v){return v!==null&&typeof v==='object'&&!Array.isArray(v);}
  function utf8Length(s){let size=0;for(const c of s){const n=c.codePointAt(0);size+=n<=127?1:n<=2047?2:n<=65535?3:4;}return size;}
  // Copy only bounded JSON data. Reject getters, symbols, custom prototypes,
  // sparse/extended arrays and nonfinite numbers before using any source field.
  function data(input,limit){
    let nodes=0;const active=new Set();
    function copy(v,depth){
      if(depth>20||++nodes>16000)fail();
      if(v===null||typeof v==='boolean')return v;
      if(typeof v==='string'){if(v.length>524288)fail();return v;}
      if(typeof v==='number'){if(!Number.isFinite(v))fail();return v;}
      if(typeof v!=='object'||active.has(v))fail();
      const proto=Object.getPrototypeOf(v),array=Array.isArray(v);
      if(!array&&proto!==null&&Object.getPrototypeOf(proto)!==null)fail();
      const keys=Reflect.ownKeys(v);if(keys.some(k=>typeof k!=='string'))fail();
      active.add(v);let out;
      if(array){
        const length=Object.getOwnPropertyDescriptor(v,'length');
        if(!length||!Object.hasOwn(length,'value')||length.value>256||keys.length!==length.value+1)fail();
        out=[];for(let i=0;i<length.value;i++){const d=Object.getOwnPropertyDescriptor(v,String(i));if(!d||!Object.hasOwn(d,'value')||!d.enumerable)fail();out.push(copy(d.value,depth+1));}
      }else{
        out={};for(const key of keys.sort()){
          if(['__proto__','constructor','prototype'].includes(key))fail();
          const d=Object.getOwnPropertyDescriptor(v,key);if(!d||!Object.hasOwn(d,'value')||!d.enumerable)fail();
          out[key]=copy(d.value,depth+1);
        }
      }
      active.delete(v);return out;
    }
    const result=copy(input,0);if(utf8Length(JSON.stringify(result))>limit)fail();return result;
  }
  function canonical(v){if(Array.isArray(v))return '['+v.map(canonical).join(',')+']';if(object(v))return '{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}';return JSON.stringify(v);}
  function equal(a,b){return canonical(a)===canonical(b);}
  function instant(v){
    if(typeof v!=='string')return null;
    const m=/^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})(?:\.(\d{1,9}))?(Z|[+-]\d{2}:\d{2})$/.exec(v);
    if(!m)return null;const y=+m[1],month=+m[2],day=+m[3];
    if(y<2000||y>2200||month<1||month>12||day<1||day>new Date(Date.UTC(y,month,0)).getUTCDate()||+m[4]>23||+m[5]>59||+m[6]>59)return null;
    if(m[8]!=='Z'&&(+m[8].slice(1,3)>14||+m[8].slice(4)>59||(+m[8].slice(1,3)===14&&+m[8].slice(4)!==0)))return null;
    const n=Date.parse(v.replace(/\.(\d{3})\d+/,'.$1'));return Number.isFinite(n)?n:null;
  }
  function snapshot(raw,at){
    const s=data(raw,540672);
    if(!object(s)||Object.keys(s).some(k=>!['ledgerText','metadata'].includes(k))||typeof s.ledgerText!=='string'||utf8Length(s.ledgerText)>524288||!object(s.metadata)||s.metadata.project!==PROJECT)fail();
    s.metadata.now=at;return s;
  }
  function plan(s){return JSON.parse(s.ledgerText.split(BEGIN)[1].split(END)[0].trim().replace(/^```json\s*/,'').replace(/\s*```$/,''));}
  function provenance(s){return {revision:s.metadata.revision,ledgerSha256:s.metadata.ledgerSha256,observedAt:s.metadata.observedAt,sourceUrl:s.metadata.sourceUrl};}
  function input(p){return {taskId:p.subject.taskId,goalContribution:p.proposed.goalContribution,responsibilitySuggestion:p.proposed.responsibilitySuggestion,acceptanceAdditions:p.proposed.acceptanceAdditions};}
  function quoted(value){return JSON.stringify(value,null,2).replace(/[<>&`\u2028\u2029]/g,c=>'\\u'+c.charCodeAt(0).toString(16).padStart(4,'0')).split('\n').map(line=>'    '+line).join('\n');}
  function emptyResult(){return {format:'v4-management-reconciliation/1',...FLAGS,outcome:'invalid_proposal',reasonCodes:[],taskId:null,source:{original:null,current:null,verification:'supplied_snapshots_not_live_verified'},differences:[],suggestions:null,proposedChanges:null,drafts:{markdown:null,issue3:null}};}
  function preview(rawProposal,rawOptions){
    const result=emptyResult();
    function stop(outcome,code){result.outcome=outcome;result.reasonCodes.push(code);return result;}
    let p,options,original,current,originalView,currentView,reconstructed,currentDraft,beforePlan,currentPlan;
    try{p=data(rawProposal,65536);}catch(_){return stop('invalid_proposal','proposal_not_bounded_json');}
    try{
      // Validate the options envelope without invoking accessors. Copy snapshots separately.
      if(!object(rawOptions)||Reflect.ownKeys(rawOptions).length!==3||Reflect.ownKeys(rawOptions).some(k=>!['originalSnapshot','currentSnapshot','now'].includes(k)))fail();
      options={};for(const key of ['originalSnapshot','currentSnapshot','now']){const d=Object.getOwnPropertyDescriptor(rawOptions,key);if(!d||!Object.hasOwn(d,'value'))fail();options[key]=d.value;}
      if(instant(options.now)===null)fail();
    }catch(_){return stop('unverifiable','comparison_context_invalid');}
    if(!object(p)||instant(p.preparedAt)===null||instant(p.preparedAt)>instant(options.now))return stop('invalid_proposal','proposal_time_invalid');
    if(!global.V4Management||!global.V4ManagementProposal)return stop('unverifiable','source_api_unavailable');
    try{
      original=snapshot(options.originalSnapshot,p.preparedAt);
      reconstructed=global.V4ManagementProposal.createDraft(original,input(p));
      if(!equal(reconstructed,p))return stop('invalid_proposal','original_proposal_mismatch');
      originalView=global.V4Management.parseLedger(original.ledgerText,original.metadata);beforePlan=plan(original);
    }catch(_){return stop('invalid_proposal','original_proposal_unverifiable');}
    result.taskId=p.subject.taskId;result.source.original=provenance(original);
    try{
      current=snapshot(options.currentSnapshot,options.now);
      currentView=global.V4Management.parseLedger(current.ledgerText,current.metadata);
      if(instant(current.metadata.observedAt)===null||!currentView.ok||currentView.provenance.freshness!=='recent_snapshot'||currentView.goal.assessment==='unknown'||currentView.issues.some(i=>i.severity==='error'&&!i.taskId))fail();
      if(instant(current.metadata.observedAt)<instant(original.metadata.observedAt))return stop('unverifiable','current_observation_older_than_original');
      currentDraft=global.V4ManagementProposal.createDraft(current,input(p));currentPlan=plan(current);
    }catch(_){return stop('unverifiable','current_source_or_task_unverifiable');}
    result.source.current=provenance(current);
    const before=p.subject.originalTask,after=currentDraft.subject.originalTask;
    function difference(field,a,b,critical){if(!equal(a,b))result.differences.push({field,before:a,current:b,proposed:null,critical});}
    const critical=['id','wpId','status','state','ownerRole','authorization','dependencies','acceptance','blockedReason'];
    for(const field of Object.keys(before))difference('task.'+field,before[field],after[field],critical.includes(field));
    for(const field of ['batch_id','scope_ref','authorization_ref','control','expires_at','activation_budget'])difference('plan.'+field,beforePlan[field],currentPlan[field],true);
    difference('plan.goal_review',beforePlan.goal_review,currentPlan.goal_review,false);
    const beforeEffective=originalView.tasks.find(t=>t.id===result.taskId),afterEffective=currentView.tasks.find(t=>t.id===result.taskId);
    difference('task.effectiveStatus',beforeEffective.status,afterEffective.status,true);
    difference('task.authorizationCondition',beforeEffective.authorization.condition,afterEffective.authorization.condition,true);
    difference('source.revision',original.metadata.revision,current.metadata.revision,false);
    difference('source.ledgerSha256',original.metadata.ledgerSha256,current.metadata.ledgerSha256,false);
    const sameRevision=original.metadata.revision===current.metadata.revision;
    const sameHash=original.metadata.ledgerSha256===current.metadata.ledgerSha256;
    const sameText=original.ledgerText===current.ledgerText;
    // These are consistency checks, not proof that a supplied full-ledger hash is genuine.
    if((sameRevision&&(!sameHash||!sameText))||(sameHash&&!sameText)){
      result.outcome='conflict';result.reasonCodes.push('source_identity_inconsistent');
    }else if(result.differences.some(row=>row.critical)){
      result.outcome='conflict';result.reasonCodes.push('original_task_or_authority_changed');
    }else if(!sameRevision||!sameHash||!sameText||result.differences.length){
      result.outcome='source_advanced';result.reasonCodes.push('source_advanced_requires_lead_reconciliation');
    }else{result.outcome='reviewable_preview';result.reasonCodes.push('same_supplied_source_and_task');}
    result.suggestions={...p.proposed,goalReference:p.goalReference};
    result.proposedChanges={
      goalContribution:{current:null,currentMeaning:'no_authoritative_goal_link_recorded',proposedAdvice:p.proposed.goalContribution,registered:false},
      responsibility:{currentRole:after.ownerRole,proposedAdvice:p.proposed.responsibilitySuggestion,assignment:false},
      acceptance:{current:after.acceptance.slice(),additions:p.proposed.acceptanceAdditions.slice(),accepted:false}
    };
    const review={notice:'待 Project Lead 对账的建议预览；未提交、未登记、未分派、未授权、未验收。不得直接应用。',
      project:PROJECT,taskId:result.taskId,source:result.source,outcome:result.outcome,reasonCodes:result.reasonCodes,
      originalTask:before,currentTask:after,differences:result.differences,suggestions:result.suggestions,proposedChanges:result.proposedChanges,
      destination:{taskLedger:LEDGER,eventLedger:'https://github.com/'+PROJECT+'/issues/3'},
      nextAction:'Lead 核对当前 Git/完整原账本/原决定及事件历史，再选择变更沿原 Markdown 和 Issue #3 登记。责任建议不是 actor/owner_role 变更；验收补充不是验收通过。'};
    const body=quoted(review);
    result.drafts.markdown='待核对的原任务建议（仅预览，不是账本已登记记录）\n\n'+body;
    result.drafts.issue3='待核对的 Issue #3 内容预览（未发表；不是已处理回执）\n\n'+body;
    if(utf8Length(JSON.stringify(result))>262144){const limited=emptyResult();limited.outcome='unverifiable';limited.reasonCodes=['preview_size_limit'];return limited;}
    return result;
  }
  global.V4ManagementReconcile=Object.freeze({preview});
})(globalThis);

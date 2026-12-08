/* Prepared Node stdlib tests; execute only in the reviewed offline candidate domain. */
'use strict';
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),assert=require('node:assert/strict'),crypto=require('node:crypto');
const root=path.resolve(__dirname,'../..');
const files=Object.fromEntries(['model','proposal','snapshot'].map(name=>[name,path.join(root,'apps/resource-console/management-'+name+'.js')]));
function bytes(file){const s=fs.lstatSync(file);assert(s.isFile()&&!s.isSymbolicLink()&&s.size<=1024*1024);return fs.readFileSync(file,'utf8');}
const effects={fetch:0,storage:0},sandbox={fetch:()=>{effects.fetch++;throw Error('forbidden network');}};
Object.defineProperty(sandbox,'localStorage',{get(){effects.storage++;throw Error('forbidden storage');}});
const context=vm.createContext(sandbox);
for(const file of Object.values(files))vm.runInContext(bytes(file),context,{timeout:1000,filename:file});
const api=context.V4ManagementProposal,snapshot=context.V4_MANAGEMENT_SNAPSHOT;
const clone=value=>JSON.parse(JSON.stringify(value));
const BEGIN='<!-- v4-continuation-ready:v1 -->',END='<!-- /v4-continuation-ready -->';
function plan(s=snapshot){return JSON.parse(s.ledgerText.split(BEGIN)[1].split(END)[0].trim().replace(/^```json\s*/,'').replace(/\s*```$/,''));}
function source(){const s=clone(snapshot);s.metadata.now=s.metadata.observedAt;return s;}
function replace(s,p){s.ledgerText=BEGIN+'\n```json\n'+JSON.stringify(p)+'\n```\n'+END;return s;}
function input(){return {taskId:'wp303-console-attention',goalContribution:'将完整研发组织目标关联到当前管理用户旅程，局部只读页面不代表闭环交付。',responsibilitySuggestion:'建议 Project Lead 对账目标与责任，Reviewer 独立核对准确来源和成果；不指定执行账号。',acceptanceAdditions:['局部任务 done 不转换为总体完成率。','来源变化时先对账原任务，不将旧提案直接登记。']};}
function reject(fn,code){assert.throws(fn,error=>error&&error.code===code);}
const cases=[];
function test(name,fn){try{fn();cases.push({name,passed:true});}catch(error){cases.push({name,passed:false,error:error.message,stack:String(error.stack).slice(0,4096)});}}
test('real_existing_task_draft_preserves_source_and_original_definition',()=>{
  const s=source(),draft=api.createDraft(s,input()),original=plan(s).items.find(t=>t.id===input().taskId);
  assert.equal(draft.subject.taskId,original.id);assert.equal(draft.subject.wpId,original.wp_id);
  assert.equal(draft.subject.sourceRevision,s.metadata.revision);assert.equal(draft.subject.ledgerSha256,s.metadata.ledgerSha256);
  assert.equal(draft.subject.sourceUrl,s.metadata.sourceUrl);assert.equal(draft.subject.originalTask.state,original.state);
  assert.equal(draft.subject.originalTask.ownerRole,original.owner_role);assert.deepEqual(Array.from(draft.subject.originalTask.acceptance),original.acceptance);
  assert.equal(draft.subject.originalTask.nextAction,original.next_action);assert.equal(draft.subject.originalTask.progress.checkpoint,original.progress.checkpoint);
});
test('draft_and_export_never_claim_registration_assignment_acceptance_or_permission',()=>{
  const d=api.createDraft(source(),input());assert.equal(d.format,'v4-management-proposal/1');assert.equal(d.status,'draft');assert.equal(d.submissionStatus,'not_submitted');
  for(const key of ['registered','assigned','accepted','executionAuthorized','authorityWritten','providerLive'])assert.equal(d[key],false);
  assert.equal(d.registration.status,'not_submitted');assert.equal(d.registration.mode,'lead_review_existing_task');
  for(const key of ['actor','assignment','signature','decision','operationId','command','store'])assert.equal(Object.hasOwn(d,key),false);
});
test('goal_link_is_fixed_same_revision_advice_not_an_authoritative_goal_write',()=>{
  const d=api.createDraft(source(),input());assert.equal(d.goalReference.path,'docs/v4/V4_CHARTER.md');assert.equal(d.goalReference.revision,d.subject.sourceRevision);
  assert.equal(d.goalReference.relationship,'proposed_not_registered');assert.equal(d.goalReference.kind,'proposed_document_reference');
  assert.equal(d.registration.taskLedger,'docs/v4/V4_WORK_PACKAGES.md');assert.equal(d.registration.eventLedger,'https://github.com/oowanghuan/ai-coding-template/issues/3');
});
test('input_cannot_override_source_actor_path_command_approval_or_status',()=>{
  for(const key of ['actor','sourceRevision','project','path','command','approval','signature','registered','assigned','status','goalReference']){
    const v=input();v[key]='attempted override';reject(()=>api.createDraft(source(),v),'invalid_input');
  }
});
test('only_existing_task_can_be_selected_no_new_wp_or_synthetic_project',()=>{
  const v=input();v.taskId='new-task';reject(()=>api.createDraft(source(),v),'unknown_task');
  const s=source();s.metadata.project='local-synthetic-console';reject(()=>api.createDraft(s,input()),'invalid_snapshot');
});
test('explicit_time_and_original_source_hash_are_required',()=>{
  for(const key of ['now','ledgerSha256']){const s=source();delete s.metadata[key];reject(()=>api.createDraft(s,input()),'invalid_snapshot');}
  const s=source();s.metadata.ledgerSha256=['a'.repeat(64)];reject(()=>api.createDraft(s,input()),'invalid_snapshot');
});
test('stale_snapshot_refuses_a_new_draft_without_renewing_source',()=>{
  const s=source();s.metadata.now=new Date(Date.parse(s.metadata.observedAt)+86400001).toISOString();const before=JSON.stringify(s);
  reject(()=>api.createDraft(s,input()),'stale_snapshot');assert.equal(JSON.stringify(s),before);
});
test('future_observation_revision_url_mismatch_and_duplicate_source_refuse',()=>{
  let s=source();s.metadata.now='2001-01-01T00:00:00Z';reject(()=>api.createDraft(s,input()),'invalid_snapshot');
  s=source();s.metadata.revision='a'.repeat(40);reject(()=>api.createDraft(s,input()),'invalid_snapshot');
  s=source();s.ledgerText+='\n'+s.ledgerText;reject(()=>api.createDraft(s,input()),'invalid_snapshot');
});
test('unknown_or_malformed_selected_task_cannot_become_a_proposal',()=>{
  for(const key of ['owner_role','acceptance','next_action']){const s=source(),p=plan(s);delete p.items.find(t=>t.id===input().taskId)[key];replace(s,p);reject(()=>api.createDraft(s,input()),'unknown_task');}
});
test('missing_goal_review_does_not_supply_a_fake_goal_basis',()=>{
  const s=source(),p=plan(s);delete p.goal_review;replace(s,p);reject(()=>api.createDraft(s,input()),'invalid_snapshot');
});
test('blocked_and_completed_existing_tasks_keep_original_status_in_advice',()=>{
  const s=source(),p=plan(s);
  for(const state of ['blocked','done']){const original=p.items.find(t=>t.status===state),v=input();v.taskId=original.id;const d=api.createDraft(s,v);assert.equal(d.subject.originalTask.status,state);assert.equal(d.status,'draft');assert.equal(d.assigned,false);}
});
test('acceptance_additions_do_not_overwrite_original_acceptance',()=>{
  const s=source(),v=input(),before=JSON.stringify([s,v]),d=api.createDraft(s,v);assert.deepEqual(Array.from(d.proposed.acceptanceAdditions),v.acceptanceAdditions);
  d.proposed.acceptanceAdditions.push('only returned copy');d.subject.originalTask.acceptance.push('only returned copy');
  assert.equal(JSON.stringify([s,v]),before);assert.equal(api.createDraft(s,v).proposed.acceptanceAdditions.length,2);
  const empty=input();empty.acceptanceAdditions=[];const noAdditions=api.createDraft(s,empty);assert.equal(noAdditions.proposed.acceptanceAdditions.length,0);assert.deepEqual(Array.from(noAdditions.subject.originalTask.acceptance),plan(s).items.find(t=>t.id===empty.taskId).acceptance);assert.equal(noAdditions.accepted,false);
});
test('empty_duplicate_oversized_and_nontext_advice_are_refused',()=>{
  for(const [key,value] of [['goalContribution',' '],['responsibilitySuggestion','x'.repeat(513)],['goalContribution',[]],['acceptanceAdditions',Array(9).fill('criterion')],['acceptanceAdditions',['same',' same ']],['acceptanceAdditions',[true]],['acceptanceAdditions',Array(1)],['acceptanceAdditions',['x'.repeat(1025)]]]){
    const v=input();v[key]=value;reject(()=>api.createDraft(source(),v),'invalid_input');
  }
});
test('html_like_advice_remains_plain_text_without_network_or_storage',()=>{
  const v=input();v.responsibilitySuggestion='<img src=x onerror="globalThis.bad=true">';const d=api.createDraft(source(),v);
  assert.equal(d.proposed.responsibilitySuggestion,v.responsibilitySuggestion);assert.equal(context.bad,undefined);assert.deepEqual(effects,{fetch:0,storage:0});
});
test('repeat_same_input_is_deterministic_and_does_not_create_operation_ids',()=>{
  const s=source(),v=input();assert.equal(JSON.stringify(api.createDraft(s,v)),JSON.stringify(api.createDraft(s,v)));assert.equal(Object.hasOwn(api.createDraft(s,v),'id'),false);
});
const receipt={format:'v4-management-proposal-tests/1',count:cases.length,passed:cases.filter(c=>c.passed).length,failed:cases.filter(c=>!c.passed).length,cases,effects,
  sourceHashes:Object.fromEntries(Object.entries(files).map(([k,f])=>[k,crypto.createHash('sha256').update(fs.readFileSync(f)).digest('hex')]))};
console.log(JSON.stringify(receipt));process.exitCode=receipt.failed?1:0;

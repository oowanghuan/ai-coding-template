/* Prepared Node stdlib contract tests. Run only in an independently reviewed offline input domain. */
'use strict';
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const root=path.resolve(__dirname,'../..');
const files={model:path.join(root,'apps/resource-console/management-model.js'),snapshot:path.join(root,'apps/resource-console/management-snapshot.js')};
function bounded(file){const info=fs.lstatSync(file);assert(info.isFile()&&!info.isSymbolicLink()&&info.size<=1024*1024);return fs.readFileSync(file,'utf8');}
const modelSource=bounded(files.model),snapshotSource=bounded(files.snapshot);
const calls={fetch:0,storage:0};
const sandbox={fetch:()=>{calls.fetch++;throw Error('network forbidden');}};
Object.defineProperty(sandbox,'localStorage',{get(){calls.storage++;throw Error('storage forbidden');}});
const context=vm.createContext(sandbox);
vm.runInContext(modelSource,context,{timeout:1000,filename:files.model});
vm.runInContext(snapshotSource,context,{timeout:1000,filename:files.snapshot});
const api=context.V4Management,snapshot=context.V4_MANAGEMENT_SNAPSHOT;
assert(api&&typeof api.parseLedger==='function'&&snapshot&&typeof snapshot.ledgerText==='string');
const BEGIN='<!-- v4-continuation-ready:v1 -->',END='<!-- /v4-continuation-ready -->';
const original=JSON.parse(snapshot.ledgerText.split(BEGIN)[1].split(END)[0].trim().replace(/^```json\s*/,'').replace(/\s*```$/,''));
const clone=v=>JSON.parse(JSON.stringify(v));
function markdown(plan){return BEGIN+'\n```json\n'+JSON.stringify(plan)+'\n```\n'+END;}
function metadata(extra={}){return {...clone(snapshot.metadata),now:snapshot.metadata.observedAt,...extra};}
function parse(plan=clone(original),meta=metadata()){return api.parseLedger(markdown(plan),meta);}
function issue(result,code){return result.issues.some(i=>i.code===code);}
const readyId=original.items.find(t=>t.status==='ready').id;
function selected(result,id=readyId){return result.tasks.find(t=>t.id===id);}
const cases=[];
function test(name,fn){try{fn();cases.push({name,passed:true});}catch(error){cases.push({name,passed:false,error:error.message,stack:String(error.stack).slice(0,4096)});}}
test('real_snapshot_has_32_tasks_four_gaps_and_no_product_percentage',()=>{
  const r=parse();assert.equal(r.ok,true);assert.equal(r.tasks.length,32);assert.equal(r.gaps.length,4);
  assert.equal(r.counts.done,27);assert.equal(r.counts.ready,1);assert.equal(r.counts.blocked,4);assert.equal(r.counts.unknown,0);
  assert.equal(r.counts.scope,'declared_tasks_only');assert.equal(r.goal.overallPercent,null);assert.equal(r.goal.assessment,'incomplete');
  assert.equal(r.provenance.source,'public_work_ledger');assert.equal(r.provenance.live,false);
});
test('original_responsibility_acceptance_progress_and_gap_mapping_preserved',()=>{
  const r=parse(),task=selected(r),raw=original.items.find(t=>t.id===readyId);
  assert.equal(task.owner,raw.owner_role);assert.equal(task.ownerIdentity,null);assert.equal(task.authorization.reference,raw.authorization_ref);
  assert.deepEqual(Array.from(task.acceptance),raw.acceptance);assert.equal(task.nextAction,raw.next_action);assert.equal(task.progress.milestone,raw.progress.milestone);
  assert(task.gapIds.includes('console-behavior'));assert.equal(task.goalContribution.status,'not_recorded');assert.equal(task.goalContribution.goalReference,null);assert(task.evidence.every(ref=>ref.href.startsWith('https://github.com/oowanghuan/ai-coding-template/')));
  const p=clone(original);p.goal_review.gaps.forEach(g=>{g.task_ids=g.task_ids.filter(id=>id!==readyId);});const absent=selected(parse(p));assert.equal(absent.gapIds.length,0);assert.equal(absent.goalContribution.goalReference,null);assert(absent.issues.some(i=>i.code==='gap_mapping_missing'));
});
test('role_names_are_not_fabricated_person_or_worker_assignments',()=>{
  const r=parse();assert(r.roles.every(x=>x.principal===null));assert(r.tasks.every(x=>x.ownerIdentity===null));
});
test('all_declared_tasks_done_never_implies_product_complete',()=>{
  const plan=clone(original);plan.items.forEach(t=>{t.status='done';t.state='accepted';});plan.control='completed';
  const r=parse(plan);assert.equal(r.counts.done,32);assert.equal(r.goal.assessment,'incomplete');assert.equal(r.goal.overallPercent,null);assert.equal(r.gaps.length,4);
});
test('missing_or_duplicate_current_fragment_is_not_silently_selected',()=>{
  for(const raw of ['# no fragment',snapshot.ledgerText+'\n'+snapshot.ledgerText]){
    const r=api.parseLedger(raw,metadata());assert.equal(r.ok,false);assert.equal(r.tasks.length,0);assert(issue(r,'fragment_count'));
  }
});
test('archived_fragment_is_ignored_but_second_current_fragment_is_rejected',()=>{
  const archived='<!-- v4-continuation-ready-archived:old -->\n```json\n{}\n```\n<!-- /v4-continuation-ready-archived -->\n';
  assert.equal(api.parseLedger(archived+snapshot.ledgerText,metadata()).tasks.length,32);
});
test('duplicate_json_keys_including_escaped_aliases_are_rejected',()=>{
  for(const pair of ['"version":2,"version":2','"version":2,"\\u0076ersion":2']){
    const raw=markdown(original).replace('"version":2',pair);const r=api.parseLedger(raw,metadata());assert.equal(r.ok,false);assert(issue(r,'invalid_json'));
  }
});
test('prototype_keys_and_nonfinite_json_never_enter_projection',()=>{
  for(const raw of [markdown(original).replace('"version":2','"__proto__":{},"version":2'),markdown(original).replace('"version":2','"version":1e999')])assert(issue(api.parseLedger(raw,metadata()),'invalid_json'));
});
test('wrong_task_count_and_duplicate_task_identity_reject_the_batch',()=>{
  for(const change of [p=>p.items.pop(),p=>{p.items[1].id=p.items[0].id;}]){const p=clone(original);change(p);const r=parse(p);assert.equal(r.ok,false);assert.equal(r.tasks.length,0);}
});
test('unknown_status_or_canonical_state_never_becomes_ready',()=>{
  for(const [key,value] of [['status','future_status'],['status',['ready']],['state','implemented'],['state','accepted']]){
    const p=clone(original);p.items.find(t=>t.id===readyId)[key]=value;assert.equal(selected(parse(p)).status,'unknown');
  }
});
test('done_without_original_accepted_or_closed_is_unknown',()=>{
  const p=clone(original),t=p.items.find(t=>t.status==='done');t.state='submitted';const r=parse(p);assert.equal(selected(r,t.id).status,'unknown');assert(issue(r,'done_state_conflict'));
});
test('missing_owner_authorization_acceptance_or_next_action_is_visible_unknown',()=>{
  for(const key of ['owner_role','authorization_ref','acceptance','next_action','progress']){
    const p=clone(original);delete p.items.find(t=>t.id===readyId)[key];const r=parse(p);assert.equal(selected(r).status,'unknown');assert.equal(r.ok,true);assert.equal(r.valid,false);
  }
});
test('missing_blocker_does_not_hide_blocked_task_uncertainty',()=>{
  const p=clone(original),t=p.items.find(t=>t.status==='blocked');t.blocked_reason='';const r=parse(p);assert.equal(selected(r,t.id).status,'unknown');assert(issue(r,'missing_blocker'));
});
test('unknown_self_duplicate_and_cyclic_dependencies_fail_closed',()=>{
  for(const deps of [['missing-task'],[readyId],[original.items[0].id,original.items[0].id]]){
    const p=clone(original);p.items.find(t=>t.id===readyId).depends_on=deps;assert.equal(selected(parse(p)).status,'unknown');
  }
  const p=clone(original),a=p.items.find(t=>t.id===readyId),b=p.items[0];a.depends_on=[b.id];b.depends_on=[a.id];const r=parse(p);assert(issue(r,'dependency_cycle'));assert.equal(selected(r).status,'unknown');
});
test('ready_task_with_unfinished_dependency_remains_blocked',()=>{
  const p=clone(original);p.items.find(t=>t.id===readyId).depends_on=[p.items.find(t=>t.status==='blocked').id];const r=parse(p);assert.equal(selected(r).status,'blocked');assert(issue(r,'dependency_not_done'));
});
test('missing_goal_review_and_invalid_gap_links_preserve_goal_unknown',()=>{
  const p=clone(original);delete p.goal_review;let r=parse(p);assert.equal(r.goal.assessment,'unknown');assert.equal(selected(r).status,'unknown');
  const q=clone(original);q.goal_review.gaps[0].task_ids=['missing'];r=parse(q);assert(issue(r,'incomplete_gap'));assert.equal(r.goal.assessment,'unknown');
});
test('conflicting_goal_completion_and_duplicate_gaps_are_explicit',()=>{
  const p=clone(original);p.goal_review.assessment='complete';let r=parse(p);assert(issue(r,'goal_completion_conflict'));assert.equal(r.goal.assessment,'unknown');
  p.goal_review.assessment='incomplete';p.goal_review.gaps.push(clone(p.goal_review.gaps[0]));r=parse(p);assert(issue(r,'invalid_gap_id'));
});
test('stale_missing_check_time_and_future_observation_cannot_assert_ready',()=>{
  const r=parse(original,metadata({now:new Date(Date.parse(snapshot.metadata.observedAt)+86400001).toISOString()}));assert.equal(r.provenance.freshness,'stale');assert.equal(selected(r).status,'unknown');
  const meta=metadata();delete meta.now;assert.equal(selected(parse(original,meta)).status,'unknown');
  assert(issue(parse(original,metadata({now:'2001-01-01T00:00:00Z'})),'future_observation'));
});
test('expired_original_authority_or_paused_control_does_not_renew',()=>{
  const p=clone(original),t=p.items.find(t=>t.id===readyId);t.authorization_expires_at='2020-01-01T00:00:00Z';let r=parse(p);assert.equal(selected(r).status,'blocked');assert.equal(selected(r).authorization.condition,'expired');
  const q=clone(original);q.control='paused';r=parse(q);assert.equal(selected(r).status,'blocked');
});
test('wrong_project_revision_url_and_metadata_type_are_rejected',()=>{
  for(const extra of [{project:'synthetic-project'},{revision:'main'},{sourceUrl:'javascript:alert(1)'},{ledgerSha256:['a'.repeat(64)]},{observedAt:'2026-02-30T00:00:00Z'}]){
    const r=parse(original,metadata(extra));assert(issue(r,'invalid_provenance'));assert.equal(selected(r).status,'unknown');
  }
});
test('unsafe_evidence_urls_and_traversal_are_not_linked',()=>{
  for(const ref of ['javascript:alert(1)','https://example.com/evil','docs/../secret','docs/%2e%2e/secret']){
    const p=clone(original);p.items.find(t=>t.id===readyId).progress.evidence_refs=[ref];const r=parse(p);assert(issue(r,'unsafe_evidence'));assert.equal(selected(r).evidence.length,0);assert.equal(selected(r).status,'unknown');
  }
});
test('missing_evidence_is_reported_without_invented_pass_count',()=>{
  const p=clone(original);p.items.find(t=>t.id===readyId).progress.evidence_refs=[];const r=parse(p);assert(issue(r,'evidence_gap'));assert.equal(selected(r).evidence.length,0);assert.equal(r.goal.overallPercent,null);
});
test('text_is_preserved_as_text_and_does_not_run_or_fetch',()=>{
  const p=clone(original);p.items.find(t=>t.id===readyId).next_action='<img src=x onerror="globalThis.injected=true">';const r=parse(p);assert.equal(selected(r).nextAction,p.items.find(t=>t.id===readyId).next_action);assert.equal(context.injected,undefined);assert.deepEqual(calls,{fetch:0,storage:0});
});
test('same_source_projection_is_deterministic_and_does_not_mutate_input',()=>{
  const p=clone(original),m=metadata(),before=JSON.stringify([p,m]);assert.equal(JSON.stringify(parse(p,m)),JSON.stringify(parse(p,m)));assert.equal(JSON.stringify([p,m]),before);
});
const receipt={format:'v4-management-model-tests/1',count:cases.length,passed:cases.filter(c=>c.passed).length,failed:cases.filter(c=>!c.passed).length,cases,
  sourceHashes:Object.fromEntries(Object.entries(files).map(([key,file])=>[key,crypto.createHash('sha256').update(fs.readFileSync(file)).digest('hex')])),effects:calls};
console.log(JSON.stringify(receipt));process.exitCode=receipt.failed?1:0;

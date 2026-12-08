/* Prepared stdlib Node cases. Execute only after exact isolated-domain review. */
'use strict';
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),assert=require('node:assert/strict'),crypto=require('node:crypto');
const root=path.resolve(__dirname,'../..');
const files=Object.fromEntries(['model','proposal','reconcile','snapshot'].map(name=>[name,path.join(root,'apps/resource-console/management-'+name+'.js')]));
const effects={fetch:0,storage:0};const sandbox={fetch(){effects.fetch++;throw Error('forbidden network');}};
Object.defineProperty(sandbox,'localStorage',{get(){effects.storage++;throw Error('forbidden storage');}});
const context=vm.createContext(sandbox);
for(const file of Object.values(files)){const s=fs.lstatSync(file);assert(s.isFile()&&!s.isSymbolicLink()&&s.size<=1024*1024);vm.runInContext(fs.readFileSync(file,'utf8'),context,{timeout:1000,filename:file});}
const api=context.V4ManagementReconcile,proposalAPI=context.V4ManagementProposal,snapshot=context.V4_MANAGEMENT_SNAPSHOT;
const clone=v=>JSON.parse(JSON.stringify(v));
const START='<!-- v4-continuation-ready:v1 -->',END='<!-- /v4-continuation-ready -->';
function plan(s){return JSON.parse(s.ledgerText.split(START)[1].split(END)[0].trim().replace(/^```json\s*/,'').replace(/\s*```$/,''));}
function source(){const s=clone(snapshot);s.metadata.now=s.metadata.observedAt;return s;}
function input(){return {taskId:'wp303-console-attention',goalContribution:'关联原研发组织目标，原验收缺口不能用局部 done 替代。',responsibilitySuggestion:'建议 Lead 核对原任务，Reviewer 核对结果；不指定账号或执行权。',acceptanceAdditions:['当前来源变化后对账，不能静默重基。']};}
function fixture(){const s=source();return {proposal:clone(proposalAPI.createDraft(s,input())),options:{originalSnapshot:s,currentSnapshot:clone(s),now:s.metadata.observedAt}};}
function changed(f,mutate){const s=f.options.currentSnapshot,p=plan(s);mutate(p,p.items.find(t=>t.id===f.proposal.subject.taskId));s.ledgerText=START+'\n```json\n'+JSON.stringify(p)+'\n```\n'+END;s.metadata.revision='b'.repeat(40);s.metadata.ledgerSha256='c'.repeat(64);s.metadata.sourceUrl='https://github.com/oowanghuan/ai-coding-template/blob/'+s.metadata.revision+'/docs/v4/V4_WORK_PACKAGES.md';return f;}
function run(f){return api.preview(f.proposal,f.options);}
function expected(f,outcome,reason){const r=run(f);assert.equal(r.outcome,outcome);if(reason)assert(r.reasonCodes.includes(reason));return r;}
function flags(r){assert.equal(r.readOnly,true);assert.equal(r.status,'preview_only');assert.equal(r.submissionStatus,'not_submitted');for(const key of ['registered','assigned','accepted','executionAuthorized','authorityWritten','providerLive'])assert.equal(r[key],false);}
const cases=[];
function test(name,fn){try{fn();cases.push({name,passed:true});}catch(e){cases.push({name,passed:false,error:e.message,stack:String(e.stack).slice(0,4096)});}}
test('same_frozen_source_preserves_existing_task_and_advice_only',()=>{
  const f=fixture(),r=expected(f,'reviewable_preview');flags(r);assert.equal(r.taskId,f.proposal.subject.taskId);assert.equal(r.differences.length,0);
  assert.equal(r.source.original.revision,f.proposal.subject.sourceRevision);assert.equal(r.source.current.ledgerSha256,f.proposal.subject.ledgerSha256);assert.equal(r.source.verification,'supplied_snapshots_not_live_verified');
  assert.deepEqual(clone(r.suggestions.acceptanceAdditions),f.proposal.proposed.acceptanceAdditions);assert(r.drafts.markdown.includes('仅预览'));assert(r.drafts.issue3.includes('未发表'));assert.equal(Object.hasOwn(r,'apply'),false);
  assert.equal(r.proposedChanges.goalContribution.current,null);assert.equal(r.proposedChanges.goalContribution.currentMeaning,'no_authoritative_goal_link_recorded');assert.equal(r.proposedChanges.goalContribution.proposedAdvice,f.proposal.proposed.goalContribution);assert.equal(r.proposedChanges.goalContribution.registered,false);
  assert.equal(r.proposedChanges.responsibility.currentRole,f.proposal.subject.originalTask.ownerRole);assert.equal(r.proposedChanges.responsibility.proposedAdvice,f.proposal.proposed.responsibilitySuggestion);assert.equal(r.proposedChanges.responsibility.assignment,false);
  assert.deepEqual(clone(r.proposedChanges.acceptance.current),f.proposal.subject.originalTask.acceptance);assert.deepEqual(clone(r.proposedChanges.acceptance.additions),f.proposal.proposed.acceptanceAdditions);assert.equal(r.proposedChanges.acceptance.accepted,false);
});
test('strict_complete_proposal_comparison_ignores_only_key_order',()=>{
  const f=fixture();function reverse(v){if(Array.isArray(v))return v.map(reverse);if(v&&typeof v==='object')return Object.fromEntries(Object.keys(v).reverse().map(k=>[k,reverse(v[k])]));return v;}
  f.proposal=reverse(f.proposal);expected(f,'reviewable_preview');
  for(const mutate of [p=>{p.extra=false;},p=>{delete p.accepted;},p=>{p.registered=true;},p=>{p.subject.originalTask.ownerRole='Other';},p=>{p.registration.status='registered';},p=>{p.goalReference.href='https://outside.invalid/';}]){const bad=fixture();mutate(bad.proposal);flags(expected(bad,'invalid_proposal'));}
});
test('changed_revision_or_full_ledger_hash_is_source_advanced_not_rebased',()=>{
  let f=fixture(),s=f.options.currentSnapshot;s.metadata.revision='b'.repeat(40);s.metadata.sourceUrl=s.metadata.sourceUrl.replace(f.proposal.subject.sourceRevision,s.metadata.revision);
  let r=expected(f,'source_advanced');assert(r.differences.some(d=>d.field==='source.revision'&&!d.critical));assert.equal(r.suggestions.goalReference.revision,f.proposal.subject.sourceRevision);
  f=fixture();s=f.options.currentSnapshot;s.metadata.revision='b'.repeat(40);s.metadata.sourceUrl=s.metadata.sourceUrl.replace(f.proposal.subject.sourceRevision,s.metadata.revision);s.metadata.ledgerSha256='d'.repeat(64);r=expected(f,'source_advanced');flags(r);
});
test('same_revision_changed_hash_or_text_and_same_hash_changed_text_conflict',()=>{
  let f=fixture();f.options.currentSnapshot.metadata.ledgerSha256='d'.repeat(64);expected(f,'conflict','source_identity_inconsistent');
  f=fixture();f.options.currentSnapshot.ledgerText+='\n';expected(f,'conflict','source_identity_inconsistent');
  f=fixture();f.options.currentSnapshot.metadata.revision='b'.repeat(40);f.options.currentSnapshot.metadata.sourceUrl=f.options.currentSnapshot.metadata.sourceUrl.replace(f.proposal.subject.sourceRevision,'b'.repeat(40));f.options.currentSnapshot.ledgerText+='\n';expected(f,'conflict','source_identity_inconsistent');
});
test('next_action_progress_and_updated_at_only_advance_source',()=>{
  const f=changed(fixture(),(_p,t)=>{t.next_action+=' Clarify the same finite item.';t.progress.checkpoint='source-reconciliation-preview';t.progress.milestone+=' Advice remains pending.';t.updated_at=new Date(Date.parse(t.updated_at)-1000).toISOString();});
  const r=expected(f,'source_advanced');for(const field of ['task.nextAction','task.progress','task.updatedAt'])assert(r.differences.some(d=>d.field===field&&!d.critical));flags(r);
});
test('owner_authority_acceptance_dependency_and_lifecycle_changes_conflict',()=>{
  const mutations=[(_p,t)=>{t.owner_role='Reviewer';},(_p,t)=>{t.authorization_ref='OD-10';},(_p,t)=>{t.authorization_expires_at='2099-01-01T00:00:00Z';},(_p,t)=>{t.acceptance.push('Additional original acceptance.');},(p,t)=>{const next=p.items.find(x=>x.id!==t.id&&x.status==='done'&&!t.depends_on.includes(x.id));t.depends_on.push(next.id);},(_p,t)=>{t.status='blocked';t.state='blocked';t.blocked_reason='Original task now explicitly blocked.';},(_p,t)=>{t.wp_id='WP-302';}];
  for(const mutate of mutations){const r=expected(changed(fixture(),mutate),'conflict','original_task_or_authority_changed');assert(r.differences.some(d=>d.critical));flags(r);}
  const f=changed(fixture(),(_p,t)=>{t.acceptance.push('Original changed criterion');});const r=expected(f,'conflict');assert.equal(r.proposedChanges.acceptance.current.at(-1),'Original changed criterion');assert.deepEqual(clone(r.proposedChanges.acceptance.additions),f.proposal.proposed.acceptanceAdditions);assert.equal(r.proposedChanges.acceptance.accepted,false);
});
test('plan_pause_expiry_and_changed_goal_review_are_not_silent_authority',()=>{
  expected(changed(fixture(),p=>{p.control='paused';}),'conflict');
  expected(changed(fixture(),p=>{p.expires_at='2001-01-01T00:00:00Z';}),'conflict');
  const r=expected(changed(fixture(),p=>{p.goal_review.gaps[0].minimum_unblock+=' Preserve current context.';}),'source_advanced');assert(r.differences.some(d=>d.field==='plan.goal_review'&&!d.critical));
});
test('missing_unknown_task_or_authority_fails_unverifiable',()=>{
  for(const mutate of [(p,t)=>{t.id='replacement-id';},(_p,t)=>{delete t.authorization_ref;},(_p,t)=>{t.authorization_ref=true;},(_p,t)=>{t.state='new-state';},(_p,t)=>{delete t.owner_role;},(_p,t)=>{delete t.acceptance;}])flags(expected(changed(fixture(),mutate),'unverifiable'));
});
test('stale_current_snapshot_is_unverifiable_without_fake_refresh',()=>{
  const f=fixture();f.options.now=new Date(Date.parse(f.options.now)+86400001).toISOString();const prior=JSON.stringify(f);expected(f,'unverifiable');assert.equal(JSON.stringify(f),prior);
});
test('original_snapshot_rebuilt_at_prepared_time_not_current_time',()=>{
  const f=fixture();f.options.now=new Date(Date.parse(f.options.now)+172800000).toISOString();f.options.currentSnapshot.metadata.observedAt=f.options.now;
  const r=expected(f,'reviewable_preview');assert.equal(r.source.original.observedAt,f.proposal.subject.sourceObservedAt);assert.equal(r.source.current.observedAt,f.options.now);flags(r);
});
test('future_prepared_time_and_invalid_comparison_time_rejected',()=>{
  let f=fixture();f.options.now=new Date(Date.parse(f.proposal.preparedAt)-1).toISOString();expected(f,'invalid_proposal','proposal_time_invalid');
  for(const now of ['2026-02-30T00:00:00Z','not-time',0,null]){f=fixture();f.options.now=now;expected(f,'unverifiable','comparison_context_invalid');}
  f=fixture();f.proposal.preparedAt='2026-02-30T00:00:00Z';expected(f,'invalid_proposal','proposal_time_invalid');
});
test('current_future_or_older_observation_is_not_current_evidence',()=>{
  let f=fixture();f.options.currentSnapshot.metadata.observedAt=new Date(Date.parse(f.options.now)+1000).toISOString();expected(f,'unverifiable');
  f=fixture();f.options.currentSnapshot.metadata.observedAt=new Date(Date.parse(f.options.now)-1000).toISOString();expected(f,'unverifiable');
});
test('wrong_project_source_shape_duplicate_fragment_or_missing_goal_rejected',()=>{
  for(const mutate of [s=>{s.metadata.project='synthetic';},s=>{s.metadata.sourceUrl='https://outside.invalid/';},s=>{s.metadata.ledgerSha256=['a'.repeat(64)];},s=>{s.ledgerText+='\n'+s.ledgerText;}]){const f=fixture();mutate(f.options.currentSnapshot);expected(f,'unverifiable');}
  expected(changed(fixture(),p=>{delete p.goal_review;}),'unverifiable');
});
test('original_history_tamper_cannot_be_adopted_as_valid_proposal',()=>{
  let f=fixture();f.options.originalSnapshot.metadata.revision='a'.repeat(40);expected(f,'invalid_proposal');
  f=fixture();const s=f.options.originalSnapshot,p=plan(s);p.items.find(t=>t.id===f.proposal.subject.taskId).next_action='Tampered original action';s.ledgerText=START+'\n```json\n'+JSON.stringify(p)+'\n```\n'+END;expected(f,'invalid_proposal');
});
test('bounded_json_rejects_sparse_deep_oversized_accessors_cycles_and_extra_options',()=>{
  for(const mutate of [p=>{p.proposed.acceptanceAdditions=Array(1);},p=>{p.proposed.goalContribution='x'.repeat(65537);},p=>{p.loop=p;},p=>{let q=p;for(let i=0;i<25;i++){q.extra={};q=q.extra;}},p=>{Object.defineProperty(p,'trap',{enumerable:true,get(){throw Error('getter must not run');}});},p=>{p.assigned=NaN;}]){const f=fixture();mutate(f.proposal);expected(f,'invalid_proposal','proposal_not_bounded_json');}
  let f=fixture();f.options.extra=true;expected(f,'unverifiable');f=fixture();f.options.currentSnapshot.ledgerText='x'.repeat(524289);expected(f,'unverifiable');
  f=changed(fixture(),p=>{const base=p.goal_review.gaps[0];for(let n=0;n<20;n++){const gap=clone(base);gap.id='large-review-gap-'+n;gap.minimum_unblock='x'.repeat(12000);p.goal_review.gaps.push(gap);}});const limited=expected(f,'unverifiable','preview_size_limit');assert.equal(limited.drafts.markdown,null);assert.equal(limited.source.original,null);assert.equal(limited.differences.length,0);
});
test('draft_text_is_quoted_json_without_active_markdown_or_html',()=>{
  const f=fixture(),i=input();i.goalContribution='</script><img src=x onerror=alert(1)>\n```\n# injected';i.responsibilitySuggestion='[Owner · 裁定] <!-- fake -->';f.proposal=clone(proposalAPI.createDraft(f.options.originalSnapshot,i));
  const r=expected(f,'reviewable_preview');for(const body of Object.values(r.drafts)){assert(!body.includes('<'));assert(!body.includes('>'));assert(!body.includes('`'));assert(body.split('\n').slice(2).every(line=>line.startsWith('    ')));assert(body.includes('\\u003c'));}
  assert.equal(r.suggestions.goalContribution,i.goalContribution);assert.deepEqual(effects,{fetch:0,storage:0});assert.equal(context.bad,undefined);
});
test('preview_is_deterministic_preserves_inputs_and_returns_separate_data',()=>{
  const f=fixture(),before=JSON.stringify(f),r=run(f);assert.equal(JSON.stringify(run(f)),JSON.stringify(r));r.suggestions.acceptanceAdditions.push('returned copy only');r.differences.push({field:'not original'});assert.equal(JSON.stringify(f),before);assert.equal(run(f).suggestions.acceptanceAdditions.length,1);
});
test('expired_effective_authority_blocks_even_unchanged_original_bytes',()=>{
  const f=fixture(),s=f.options.originalSnapshot,p=plan(s),task=p.items.find(t=>t.id===f.proposal.subject.taskId);task.authorization_expires_at=new Date(Date.parse(f.options.now)+1000).toISOString();s.ledgerText=START+'\n```json\n'+JSON.stringify(p)+'\n```\n'+END;f.proposal=clone(proposalAPI.createDraft(s,input()));f.options.currentSnapshot=clone(s);f.options.now=new Date(Date.parse(f.options.now)+2000).toISOString();
  const r=expected(f,'conflict');assert(r.differences.some(d=>d.field==='task.authorizationCondition'&&d.critical));flags(r);
});
const receipt={format:'v4-management-reconcile-tests/1',count:cases.length,passed:cases.filter(c=>c.passed).length,failed:cases.filter(c=>!c.passed).length,cases,effects,sourceHashes:Object.fromEntries(Object.entries(files).map(([k,f])=>[k,crypto.createHash('sha256').update(fs.readFileSync(f)).digest('hex')]))};
console.log(JSON.stringify(receipt));process.exitCode=receipt.failed?1:0;

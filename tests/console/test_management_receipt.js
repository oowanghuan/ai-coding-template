/* Prepared exact-data Node tests. Run only in the independently reviewed offline domain. */
'use strict';
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),assert=require('node:assert/strict'),crypto=require('node:crypto');
const root=path.resolve(__dirname,'../..');
const files=Object.fromEntries(['model','receipt','receipt-data','snapshot'].map(name=>[name,path.join(root,'apps/resource-console/management-'+name+'.js')]));
function read(file){const s=fs.lstatSync(file);assert(s.isFile()&&!s.isSymbolicLink()&&s.size<=2097152);return fs.readFileSync(file,'utf8');}
const source=Object.fromEntries(Object.entries(files).map(([name,file])=>[name,read(file)]));
const effects={fetch:0,storage:0,worker:0};
function environment(withCrypto=true){
  const box={TextEncoder,crypto:withCrypto?crypto.webcrypto:undefined,fetch(){effects.fetch++;throw Error('forbidden network');},Worker:function(){effects.worker++;throw Error('forbidden worker');}};
  for(const key of ['localStorage','sessionStorage'])Object.defineProperty(box,key,{get(){effects.storage++;throw Error('forbidden storage');}});
  const context=vm.createContext(box);
  for(const name of ['model','snapshot','receipt-data','receipt'])vm.runInContext(source[name],context,{timeout:1000,filename:files[name]});
  return context;
}
const context=environment(),api=context.V4ManagementReceipt;
const receipt=context.V4_MANAGEMENT_RECEIPT_RAW,snapshot=context.V4_MANAGEMENT_SNAPSHOT;
const bundle=JSON.parse(receipt),proposal=JSON.parse(bundle.proposalRaw),binding=JSON.parse(bundle.bindingRaw),observation=JSON.parse(bundle.observationRaw);
const followupParts=JSON.parse(bundle.followupRaw),followupRecord=JSON.parse(followupParts.recordRaw),followupObservation=JSON.parse(followupParts.observationRaw),followupReview=JSON.parse(followupParts.finalReviewRaw),deliveryCheck=JSON.parse(followupParts.deliveryRaw);
const clone=value=>JSON.parse(JSON.stringify(value));
const canonical=v=>Array.isArray(v)?'['+v.map(canonical).join(',')+']':v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}':JSON.stringify(v);
const hash=value=>crypto.createHash('sha256').update(value).digest('hex');
const taskId='wp303-console-attention';
function options(){return {snapshot:clone(snapshot),taskId,now:new Date(Date.parse(followupReview.reviewed_at)+60000).toISOString()};}
async function inspect(raw=receipt,opts=options()){return api.inspect(raw,opts);}
function flags(result){assert.equal(result.readOnly,true);for(const key of ['assigned','accepted','executionAuthorized','authorityWritten','live'])assert.equal(result[key],false,key+' must remain false');}
function refused(result){assert.notEqual(result.status,'recorded_advice');flags(result);assert.equal(result.followup,null);}
const cases=[];
async function test(name,fn){try{await fn();cases.push({name,passed:true});}catch(error){cases.push({name,passed:false,error:error.message,stack:String(error.stack).slice(0,4096)});}}
(async()=>{
await test('bundled_original_receipt_is_historical_recorded_advice_with_advanced_source',async()=>{
  assert.equal(typeof receipt,'string');assert.equal(snapshot.metadata.project,'oowanghuan/ai-coding-template');
  assert.equal(crypto.createHash('sha256').update(receipt).digest('hex'),'4f95c8da8a5a272838bdc8127c9b3c2aa70c081ac0bd2de3455932488a21be38');
  assert.equal(bundle.format,'v4-management-bundled-receipt/2');
  assert.equal(snapshot.metadata.revision,'d9671fa120d2f684cd6bff3a8d6d548f4dd58568');
  assert.equal(observation.observed_commit,'d6270063ac19725ee8f00061ca2eced94f817fed');
  const result=await inspect();assert.equal(result.status,'recorded_advice');assert.equal(result.sourceAdvanced,true);flags(result);
});
await test('recorded_advice_has_readonly_followup_without_assignment_or_acceptance',async()=>{
  const result=await inspect();assert.equal(result.status,'recorded_advice');flags(result);
  const d=result.details;assert.equal(d.taskId,taskId);assert.equal(d.proposalSource,binding.base_revision);assert.equal(d.registeredCommit,observation.observed_commit);assert.equal(d.currentSource,snapshot.metadata.revision);
  assert.equal(d.goalAdvice,proposal.proposed.goalContribution);assert.equal(d.responsibilityAdvice,proposal.proposed.responsibilitySuggestion);assert.equal(d.ownerRole,proposal.subject.originalTask.ownerRole);assert.deepEqual(clone(d.acceptance),proposal.subject.originalTask.acceptance);
  assert.equal(d.proposalSha256,binding.proposal_sha256);assert.equal(d.selectionSha256,binding.selection_sha256);assert.equal(d.reviewBodySha256,binding.review_body_sha256);assert.equal(d.commentBodySha256,observation.input_hashes.comment_body_raw);assert.equal(d.readbackSha256,observation.input_hashes.readback_pages_raw);
  const prefix='https://github.com/oowanghuan/ai-coding-template/';
  assert.deepEqual(Array.from(d.links,item=>item.href),[prefix+'blob/'+binding.base_revision+'/docs/v4/V4_WORK_PACKAGES.md',prefix+'commit/'+observation.observed_commit,binding.review_ref,observation.comment_url,snapshot.metadata.sourceUrl,prefix+'blob/'+snapshot.metadata.revision+'/docs/v4/evidence/management-actual-registration-20261208/FINAL-REVIEW.json']);
  for(const text of Object.values(result.handoffs)){assert.equal(typeof text,'string');assert(text.includes('未提交、未指派、未授权、未验收'));for(const value of [taskId,binding.base_revision,observation.observed_commit,snapshot.metadata.revision,binding.review_ref,observation.comment_url,binding.proposal_sha256,binding.selection_sha256])assert(text.includes(value));}
  assert(result.handoffs.responsibility.includes(proposal.proposed.responsibilitySuggestion));for(const criterion of proposal.subject.originalTask.acceptance)assert(result.handoffs.delivery.includes(criterion));for(const evidence of d.evidence)assert(result.handoffs.delivery.includes(evidence.href));
});
await test('any_raw_byte_change_is_not_blessed_by_caller_recomputed_hash',async()=>{
  const changedWhitespace=await inspect(receipt+'\n');assert.equal(changedWhitespace.status,'conflicting_receipt');flags(changedWhitespace);
  const changed=JSON.parse(receipt);changed.callerVerified=true;changed.trusted=true;changed.sha256=crypto.createHash('sha256').update(receipt).digest('hex');
  refused(await inspect(JSON.stringify(changed)));
});
await test('forged_authority_and_completion_claims_cannot_enter_recorded_advice',async()=>{
  const changed=JSON.parse(receipt),o=JSON.parse(changed.observationRaw);o.registered=true;o.assigned=true;o.accepted=true;o.execution_authorized=true;o.authority_written=true;o.live=true;changed.observationRaw=JSON.stringify(o);
  const result=await inspect(JSON.stringify(changed));assert.equal(result.status,'conflicting_receipt');flags(result);
});
await test('partial_or_malformed_receipt_has_no_success_state',async()=>{
  const malformed=await inspect('{');assert.equal(malformed.status,'unverifiable_receipt');flags(malformed);
  for(const value of ['null','[]',JSON.stringify({status:'published_verified',registered:true}),JSON.stringify({status:'partial'})]){const result=await inspect(value);assert.equal(result.status,'partial_receipt');flags(result);}
  const partial=JSON.parse(receipt);delete partial.captureReviewRaw;const result=await inspect(JSON.stringify(partial));assert.equal(result.status,'partial_receipt');flags(result);
});
await test('missing_receipt_and_wrong_original_task_are_explicit',async()=>{
  const missing=await inspect('');assert.equal(missing.status,'missing_receipt');flags(missing);
  const opts=options();opts.taskId='wp303-native-first-delivery';const wrong=await inspect(receipt,opts);assert.equal(wrong.status,'wrong_task');flags(wrong);
});
await test('oversized_or_nonstring_receipt_is_bounded_and_refused',async()=>{
  for(const value of ['x'.repeat(2097153),{},[receipt],true])refused(await inspect(value));
  const edge=receipt+' '.repeat(65536-Buffer.byteLength(receipt,'utf8'));
  assert.equal((await inspect(edge)).status,'conflicting_receipt');
  assert((await inspect(edge+' ')).reasonCodes.includes('receipt_size'));
  assert((await inspect(receipt+'界'.repeat(22000))).reasonCodes.includes('receipt_size'));
});
await test('same_revision_changed_fragment_or_ledger_hash_cannot_be_current_source',async()=>{
  let opts=options();opts.snapshot.ledgerText+='\n';refused(await inspect(receipt,opts));
  opts=options();opts.snapshot.metadata.ledgerSha256='a'.repeat(64);refused(await inspect(receipt,opts));
});
await test('different_project_revision_or_source_url_cannot_inherit_the_receipt',async()=>{
  for(const [key,value] of [['project','synthetic-store'],['revision','a'.repeat(40)],['sourceUrl','https://outside.invalid/ledger'],['ledgerSha256',['a'.repeat(64)]]]){
    const opts=options();opts.snapshot.metadata[key]=value;refused(await inspect(receipt,opts));
  }
  const missing=options();missing.snapshot=null;const result=await inspect(receipt,missing);assert.equal(result.status,'unverifiable_source');flags(result);
});
await test('stale_future_and_invalid_source_times_fail_without_refresh',async()=>{
  let opts=options();opts.now=new Date(Date.parse(opts.snapshot.metadata.observedAt)+86400001).toISOString();const stale=await inspect(receipt,opts);assert.equal(stale.status,'stale_source');flags(stale);
  opts=options();opts.now=new Date(Date.parse(opts.snapshot.metadata.observedAt)-1).toISOString();refused(await inspect(receipt,opts));
  opts=options();opts.now='not-a-time';refused(await inspect(receipt,opts));
});
await test('deterministic_readonly_result_never_mutates_inputs_or_uses_external_effects',async()=>{
  const opts=options(),before=JSON.stringify(opts),first=await inspect(receipt,opts),second=await inspect(receipt,opts);
  assert.deepEqual(clone(first),clone(second));assert.equal(JSON.stringify(opts),before);assert.equal(context.V4_MANAGEMENT_RECEIPT_RAW,receipt);
  assert.deepEqual(effects,{fetch:0,storage:0,worker:0});
});
await test('missing_crypto_does_not_downgrade_hash_verification_to_a_boolean',async()=>{
  const untrusted=environment(false);const result=await untrusted.V4ManagementReceipt.inspect(untrusted.V4_MANAGEMENT_RECEIPT_RAW,options());assert.equal(result.status,'unverifiable_receipt');assert(result.reasonCodes.includes('digest_unavailable'));flags(result);
  assert.deepEqual(effects,{fetch:0,storage:0,worker:0});
});
await test('actual_followup_preserves_original_bundle_and_binds_limited_five_criteria',async()=>{
  const original=clone(bundle);delete original.followupRaw;original.format='v4-management-bundled-receipt/1';
  assert.equal(hash(canonical(original)),'4f7f711f939aa5c33cafa41840d1f0d5ccc2528ec2ed66b637ad2e4b9aa0e0e9');
  assert.equal(followupParts.format,'v4-management-followup-bundle/1');
  const result=await inspect();assert.equal(result.status,'recorded_advice');const f=result.followup;flags(f);
  assert.equal(f.status,'recorded_historical_followup');assert.equal(f.sourceRevision,'63a54e8e86049194872e76e762186e07f6eef3bc');
  assert.equal(f.snapshotRevision,snapshot.metadata.revision);assert.equal(f.sourceNewerThanSnapshot,true);
  assert.equal(f.recordCommit,'ebbdc0ac0119a14241e1c6f0e68ddca262e84102');assert.equal(f.commentUrl,'https://github.com/oowanghuan/ai-coding-template/issues/3#issuecomment-7525468467');
  assert.equal(f.leadIdentity,'Current authorized Project Lead / root');assert.equal(f.leadConclusion,'CONFIRMED_EXISTING_LEAD_RESPONSIBILITY');assert.equal(f.deliveryConclusion,'GO_LIMITED_HISTORICAL_RECEIPT_PRESENTATION');
  assert.equal(f.recordIdentity,hash(f.sourceRevision+'\n'+hash(followupParts.leadRaw)+'\n'+hash(followupParts.deliveryRaw)));
  assert.equal(f.hashes.lead,hash(followupParts.leadRaw));assert.equal(f.hashes.delivery,hash(followupParts.deliveryRaw));assert.equal(f.hashes.record,hash(followupParts.recordRaw));assert.equal(f.hashes.comment,hash(followupParts.commentBodyRaw));assert.equal(f.hashes.readback,followupObservation.readback_pages_sha256);
  assert.equal(f.reviewedAt,followupReview.reviewed_at);assert(Date.parse(f.observedAt)>Date.parse(snapshot.metadata.observedAt));
  assert.equal(f.acceptanceCoverage.length,5);for(let i=0;i<5;i++){const row=f.acceptanceCoverage[i],old=deliveryCheck.acceptance_coverage[i];assert.equal(row.criterion,proposal.subject.originalTask.acceptance[i]);assert.equal(row.index,i+1);assert.equal(row.conclusion,old.conclusion);assert.deepEqual(clone(row.observed),old.observed);assert.deepEqual(clone(row.notEstablished),old.not_established);}
  assert.equal(f.acceptanceCoverage[1].conclusion,'NOT_ASSESSED_BY_THIS_SLICE');
  assert(f.links.some(row=>row.href===f.commentUrl));assert(f.links.some(row=>row.href.endsWith('/commit/'+f.recordCommit)));assert(f.links.every(row=>row.href.startsWith('https://github.com/oowanghuan/ai-coding-template/')));
  assert.equal(followupRecord.publication_observed,false);assert.equal(followupRecord.task_state,'in_progress');assert(f.nextAction.includes('in_progress'));
  assert(result.handoffs.responsibility.includes('待处理材料'));assert(result.handoffs.delivery.includes('未验收'));
});
await test('followup_missing_tampered_forged_or_future_never_leaks_a_success_card',async()=>{
  const missing=clone(bundle);delete missing.followupRaw;const absent=await inspect(JSON.stringify(missing));assert.equal(absent.status,'partial_receipt');refused(absent);
  for(const key of ['leadRaw','deliveryRaw','recordRaw','commentBodyRaw','publicationReviewRaw','observationRaw','finalReviewRaw']){
    const outer=clone(bundle),parts=JSON.parse(outer.followupRaw);delete parts[key];outer.followupRaw=canonical(parts);refused(await inspect(canonical(outer)));
  }
  const outer=clone(bundle),parts=JSON.parse(outer.followupRaw),record=JSON.parse(parts.recordRaw);record.whole_task_accepted=true;record.new_worker_assignment=true;record.publication_observed=true;parts.recordRaw=canonical(record);outer.followupRaw=canonical(parts);refused(await inspect(canonical(outer)));
  const opts=options();opts.now=new Date(Date.parse(followupReview.reviewed_at)-1).toISOString();refused(await inspect(receipt,opts));
  const claimed=options();claimed.trusted=true;claimed.pin=hash(receipt);refused(await inspect(receipt,claimed));
  assert.deepEqual(effects,{fetch:0,storage:0,worker:0});
});
const result={format:'v4-management-receipt-tests/1',count:cases.length,passed:cases.filter(row=>row.passed).length,failed:cases.filter(row=>!row.passed).length,cases,effects,
  sourceHashes:Object.fromEntries(Object.entries(files).map(([key,file])=>[key,crypto.createHash('sha256').update(fs.readFileSync(file)).digest('hex')]))};
console.log(JSON.stringify(result));process.exitCode=result.failed?1:0;
})().catch(error=>{console.log(JSON.stringify({format:'v4-management-receipt-tests/1',fatal:String(error),count:cases.length}));process.exitCode=1;});

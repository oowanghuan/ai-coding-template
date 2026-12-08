/* Fixed historical receipt projection. No publisher, assignment or authority API. */
(function (global) {
  'use strict';
  const PIN='4f7f711f939aa5c33cafa41840d1f0d5ccc2528ec2ed66b637ad2e4b9aa0e0e9';
  const TASK='wp303-console-attention', PROJECT='oowanghuan/ai-coding-template';
  const BASE='https://github.com/'+PROJECT+'/', LEDGER='docs/v4/V4_WORK_PACKAGES.md';
  const REQUIRED=['format','taskId','displaySource','proposalRaw','selectionRaw','bindingRaw','reviewBodyRaw','commentBodyRaw','observationRaw','independentReviewRaw','proposalReviewRaw','captureReviewRaw'];
  const FLAGS={readOnly:true,assigned:false,accepted:false,executionAuthorized:false,authorityWritten:false,live:false};
  const canonical=v=>Array.isArray(v)?'['+v.map(canonical).join(',')+']':v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}':JSON.stringify(v);
  const equal=(a,b)=>canonical(a)===canonical(b);
  const need=(v,reason)=>{if(!v)throw Error(reason);};
  async function digest(text) {
    need(global.crypto && global.crypto.subtle && typeof global.TextEncoder==='function','digest_unavailable');
    const bytes=new global.TextEncoder().encode(text);
    return Array.from(new Uint8Array(await global.crypto.subtle.digest('SHA-256',bytes)),x=>x.toString(16).padStart(2,'0')).join('');
  }
  function empty(status,reason) {
    return {status,...FLAGS,reasonCodes:reason?[reason]:[],sourceAdvanced:false,details:null,handoffs:null};
  }
  async function inspect(raw,options) {
    if(!options || options.taskId!==TASK)return empty('wrong_task','no_record_for_selected_task');
    if(raw===undefined || raw===null || raw==='')return empty('missing_receipt','receipt_not_bundled');
    let phase='receipt';
    try {
      need(Object.keys(options).sort().join(',')==='now,snapshot,taskId','invalid_context');
      need(typeof raw==='string' && raw.length<=65536,'receipt_size');
      need(typeof global.TextEncoder==='function','digest_unavailable');
      need(new global.TextEncoder().encode(raw).length<=65536,'receipt_size');
      const bundle=JSON.parse(raw);
      if(!bundle || typeof bundle!=='object' || REQUIRED.some(k=>!Object.hasOwn(bundle,k)))return empty('partial_receipt','original_evidence_missing');
      need(Object.keys(bundle).length===REQUIRED.length && bundle.format==='v4-management-bundled-receipt/1' && bundle.taskId===TASK,'receipt_shape');
      if(await digest(raw)!==PIN)return empty('conflicting_receipt','bundled_bytes_changed');
      // A fixed pin identifies independently reviewed package bytes, not remote authentication.
      const p=JSON.parse(bundle.proposalRaw),s=JSON.parse(bundle.selectionRaw),b=JSON.parse(bundle.bindingRaw);
      const o=JSON.parse(bundle.observationRaw),review=JSON.parse(bundle.independentReviewRaw);
      const proposalReview=JSON.parse(bundle.proposalReviewRaw),capture=JSON.parse(bundle.captureReviewRaw);
      need(p.subject.project===PROJECT && p.subject.taskId===TASK && s.task_id===TASK && b.task_id===TASK,'task_binding');
      need(p.subject.sourceRevision===b.base_revision && s.current_revision===b.base_revision && p.subject.ledgerSha256===b.before_ledger_sha256 && s.current_ledger_sha256===b.before_ledger_sha256,'original_source_binding');
      need(await digest(bundle.proposalRaw)===proposalReview.proposal_raw_sha256 && await digest(canonical(p))===b.proposal_sha256 && s.proposal_sha256===b.proposal_sha256,'proposal_binding');
      need(await digest(canonical(s))===b.selection_sha256 && s.review_ref===b.review_ref && s.goal_contribution===true && s.responsibility_advice===true && equal(s.acceptance_indices,[]) && equal(p.proposed.acceptanceAdditions,[]),'selection_binding');
      const subject=Object.fromEntries(Object.entries(s).filter(([k])=>k!=='review_ref'));
      need(await digest(canonical(subject))===b.selection_review_subject_sha256 && await digest(bundle.reviewBodyRaw)===b.review_body_sha256,'review_binding');
      need(bundle.reviewBodyRaw.split('\n').includes('<!-- v4-management-selection-subject:'+b.selection_review_subject_sha256+' -->'),'review_subject');
      need(o.status==='internally_consistent_observations' && o.publication_identity===b.publication_identity && o.source_revision===b.base_revision && o.input_hashes.base_ledger===b.before_ledger_sha256 && o.input_hashes.amended_ledger===b.after_ledger_sha256,'observation_binding');
      need(['registered','assigned','accepted','execution_authorized','authority_written','source_authenticity_verified','review_authenticity_verified','transport_authenticity_verified','complete_history_verified','current_branch_verified','retry_permitted'].every(k=>o[k]===false),'no_inferred_authority');
      need(await digest(bundle.commentBodyRaw)===o.input_hashes.comment_body_raw && o.input_hashes.review_body_raw===b.review_body_sha256,'original_body_binding');
      const body=bundle.commentBodyRaw,begin='<!-- v4-management-registration:v1 -->',end='<!-- /v4-management-registration -->';
      need(body.startsWith('[Project Lead · 意见处理]\n\n'+b.amendment_marker+'\n\n') && body.split(begin).length===2 && body.split(end).length===2,'original_comment_header');
      const match=/^\s*```json\s*([\s\S]*?)\s*```\s*$/.exec(body.split(begin)[1].split(end)[0]);
      need(match && equal(JSON.parse(match[1]),{...b,commit:o.observed_commit,registered:false,assigned:false,accepted:false}),'original_comment_fields');
      need(review.decision==='GO_EXACT_HISTORICAL_ADVICE_REGISTRATION_EVIDENCE' && review.source_revision===b.base_revision && review.registration_commit===o.observed_commit && review.registration_comment_url===o.comment_url,'independent_result_binding');
      need(await digest(bundle.captureReviewRaw)===review.actual_capture_review_sha256 && capture.registered_revision===o.observed_commit && capture.base_revision===b.base_revision && capture.readback_sha256===o.input_hashes.readback_pages_raw,'capture_binding');
      need(o.comment_url===BASE+'issues/3#issuecomment-'+capture.actual_registration_comment && b.review_ref===BASE+'issues/3#issuecomment-'+capture.actual_review_comment,'original_comment_ids');
      phase='source';
      const snapshot=options.snapshot;
      if(!snapshot || typeof snapshot.ledgerText!=='string' || !snapshot.metadata)return empty('unverifiable_source','snapshot_missing');
      need(snapshot.ledgerText.length<=1048576,'snapshot_size');
      if(await digest(canonical(snapshot))!==bundle.displaySource.snapshotSha256)return empty('conflicting_source','snapshot_changed_requires_lead_reconciliation');
      need(snapshot.metadata.revision===bundle.displaySource.revision && snapshot.metadata.ledgerSha256===bundle.displaySource.ledgerSha256 && snapshot.metadata.observedAt===bundle.displaySource.observedAt && bundle.displaySource.parent===o.observed_commit,'display_source_binding');
      need(global.V4Management && typeof global.V4Management.parseLedger==='function','source_component_missing');
      const view=global.V4Management.parseLedger(snapshot.ledgerText,{...snapshot.metadata,now:options.now});
      if(view.provenance.freshness==='stale')return empty('stale_source','current_snapshot_expired');
      need(view.ok && view.valid && view.provenance.freshness==='recent_snapshot','source_invalid_or_future');
      const task=view.tasks.find(t=>t.id===TASK),old=p.subject.originalTask;
      need(task && task.status!=='unknown' && task.owner===old.ownerRole && equal({reference:task.authorization.reference,expiresAt:task.authorization.expiresAt},old.authorization) && equal(task.acceptance,old.acceptance) && task.state===old.state && task.declaredStatus===old.status && equal(task.dependencies.map(d=>d.id),old.dependencies),'original_task_critical_conflict');
      const details={taskId:TASK,goalAdvice:p.proposed.goalContribution,responsibilityAdvice:p.proposed.responsibilitySuggestion,
        proposalSource:b.base_revision,registeredCommit:o.observed_commit,currentSource:snapshot.metadata.revision,
        observedAt:o.observation_time,currentObservedAt:snapshot.metadata.observedAt,
        proposalSha256:b.proposal_sha256,selectionSha256:b.selection_sha256,reviewBodySha256:b.review_body_sha256,
        commentBodySha256:o.input_hashes.comment_body_raw,readbackSha256:o.input_hashes.readback_pages_raw,
        ownerRole:task.owner,acceptance:task.acceptance,evidence:task.evidence,
        links:[{label:'原提案账本',href:BASE+'blob/'+b.base_revision+'/'+LEDGER},{label:'历史登记提交',href:BASE+'commit/'+o.observed_commit},
          {label:'原独立意见',href:b.review_ref},{label:'原登记评论',href:o.comment_url},
          {label:'当前冻结账本',href:snapshot.metadata.sourceUrl},{label:'原独立结果记录',href:BASE+'blob/'+snapshot.metadata.revision+'/docs/v4/evidence/management-actual-registration-20261208/FINAL-REVIEW.json'}]};
      const identity=['原任务：'+TASK,'提案来源：'+b.base_revision,'登记提交：'+o.observed_commit,'当前冻结来源：'+snapshot.metadata.revision,'原评审：'+b.review_ref,'原登记：'+o.comment_url,'提案/选择 SHA256：'+b.proposal_sha256+' / '+b.selection_sha256].join('\n');
      const warning='待处理材料；未提交、未指派、未授权、未验收。Lead 须沿原账本、Issue #3 与发布记录核对当前来源，不能将本材料当作审批或自动套用旧建议。';
      return {status:'recorded_advice',...FLAGS,reasonCodes:['historical_record_only','current_source_advanced'],sourceAdvanced:true,details,
        handoffs:{responsibility:warning+'\n\n'+identity+'\n\n由 Project Lead 核对原角色 '+task.owner+'，确认具体承担者及范围，保留其实际确认记录；本页没有认领或执行授权。\n职责建议：'+p.proposed.responsibilitySuggestion,
          delivery:warning+'\n\n'+identity+'\n\n由独立 Reviewer 按以下原标准核对准确交付及证据，逐项说明通过、退回或未验证。Lead 在原台账记录实际处理结果与下一动作。\n'+task.acceptance.map((x,i)=>(i+1)+'. '+x).join('\n')+'\n\n原证据引用（尚待逐件检查）：\n'+task.evidence.map(x=>x.href).join('\n')}};
    } catch(error) {
      const reason=error && error.message;
      const known=['digest_unavailable','receipt_size','receipt_shape','invalid_context','snapshot_size','source_component_missing','source_invalid_or_future','original_task_critical_conflict'];
      return empty(phase==='source'?'unverifiable_source':'unverifiable_receipt',known.includes(reason)?reason:'evidence_cannot_be_verified');
    }
  }
  global.V4ManagementReceipt=Object.freeze({inspect});
})(globalThis);

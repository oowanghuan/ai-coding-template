/* Fixed historical receipt projection. No publisher, assignment or authority API. */
(function (global) {
  'use strict';
  const PIN='4f95c8da8a5a272838bdc8127c9b3c2aa70c081ac0bd2de3455932488a21be38';
  const TASK='wp303-console-attention', PROJECT='oowanghuan/ai-coding-template';
  const BASE='https://github.com/'+PROJECT+'/', LEDGER='docs/v4/V4_WORK_PACKAGES.md';
  const REQUIRED=['format','taskId','displaySource','proposalRaw','selectionRaw','bindingRaw','reviewBodyRaw','commentBodyRaw','observationRaw','independentReviewRaw','proposalReviewRaw','captureReviewRaw','followupRaw'];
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
    return {status,...FLAGS,reasonCodes:reason?[reason]:[],sourceAdvanced:false,details:null,handoffs:null,followup:null};
  }
  async function inspectFollowup(raw,adviceObservation,originalTask,displaySource,now) {
    need(typeof raw==='string','followup_missing');
    const parts=JSON.parse(raw),keys=['leadRaw','deliveryRaw','recordRaw','commentBodyRaw','publicationReviewRaw','observationRaw','finalReviewRaw'];
    need(parts && typeof parts==='object' && !Array.isArray(parts) && equal(Object.keys(parts).sort(),['format',...keys].sort()) && parts.format==='v4-management-followup-bundle/1' && keys.every(k=>typeof parts[k]==='string'),'followup_shape');
    const lead=JSON.parse(parts.leadRaw),delivery=JSON.parse(parts.deliveryRaw),record=JSON.parse(parts.recordRaw);
    const publication=JSON.parse(parts.publicationReviewRaw),observation=JSON.parse(parts.observationRaw),finalReview=JSON.parse(parts.finalReviewRaw);
    const sourceRevision='63a54e8e86049194872e76e762186e07f6eef3bc',sourceLedger='a0b524c128a70195b94be5f86a72f95ff1bed0dda091dcbb44c1e8311254a230';
    const presentation='742fbfa6a060fb4fc335bd5e37bd94908ea8f33e',presentationReview='7fd6c2f436317d54d6b25eb5d3d77ffa016c96c7c4b4ac94c31efb103c7e67fd';
    need(lead.format==='v4-management-lead-responsibility/1' && delivery.format==='v4-independent-scoped-delivery-check/1' && record.format==='v4-management-followup-record/1' && observation.format==='v4-management-confirmation-observation/1','followup_formats');
    need([lead,record,observation].every(x=>x.task_id===TASK && x.source_revision===sourceRevision && x.source_ledger_sha256===sourceLedger) && delivery.task_id===TASK && delivery.wp_id==='WP-303' && delivery.current_ledger_revision===sourceRevision && delivery.current_ledger_sha256===sourceLedger,'followup_original_source');
    need(lead.actor_role==='Project Lead' && lead.actor_identity==='Current authorized Project Lead / root' && lead.decision==='CONFIRMED_EXISTING_LEAD_RESPONSIBILITY' && record.responsibility_conclusion===lead.decision,'followup_lead_confirmation');
    need(delivery.decision==='GO_LIMITED_HISTORICAL_RECEIPT_PRESENTATION' && delivery.reviewer==='guardian_independent_review' && delivery.reviewer_actual_acknowledgement===true && delivery.test_execution_this_check===false && record.delivery_conclusion===delivery.decision,'followup_limited_delivery');
    need([lead,record].every(x=>x.original_advice_commit===adviceObservation.observed_commit && x.original_advice_comment===adviceObservation.comment_url && x.presentation_source_commit===presentation && x.presentation_result_review_sha256===presentationReview) && delivery.subject_source_commit===presentation && delivery.original_final_review_sha256===presentationReview,'followup_prior_delivery');
    const noChanges=['new_worker_assignment','new_execution_authority','authorization_budget_expiry_changed','acceptance_criteria_changed','whole_task_accepted','store_accepted'];
    need([lead,record].every(x=>noChanges.every(k=>x[k]===false)) && record.publication_observed===false && record.task_state==='in_progress' && record.task_state===originalTask.state,'followup_no_new_authority');
    need(['new_worker_assignment','new_execution_authority','whole_task_accepted','store_accepted'].every(k=>observation[k]===false),'followup_observation_scope');
    need(delivery.overall.task_state==='in_progress' && ['task_accepted','wp303_accepted','alpha_accepted','issue15_accepted','owner_role_changed','authorization_changed','budget_changed','acceptance_criteria_changed','website_activated_or_restarted'].every(k=>delivery.overall[k]===false),'followup_whole_task_unaccepted');
    need(delivery.responsibility_boundary.actual_reviewer_for_this_check==='guardian_independent_review' && delivery.responsibility_boundary.product_author===false && ['worker_assigned','store_signed','new_execution_authorization'].every(k=>delivery.responsibility_boundary[k]===false),'followup_review_scope');
    const hashes={lead:await digest(parts.leadRaw),delivery:await digest(parts.deliveryRaw),record:await digest(parts.recordRaw),comment:await digest(parts.commentBodyRaw),publication:await digest(parts.publicationReviewRaw),observation:await digest(parts.observationRaw)};
    need(record.record_identity===await digest(sourceRevision+'\n'+hashes.lead+'\n'+hashes.delivery),'followup_record_identity');
    need(record.lead_ack_sha256===hashes.lead && record.delivery_check_sha256===hashes.delivery && observation.lead_ack_sha256===hashes.lead && observation.delivery_check_sha256===hashes.delivery && observation.record_sha256===hashes.record && observation.comment_body_sha256===hashes.comment && observation.publication_review_sha256===hashes.publication,'followup_original_hashes');
    need(publication.format==='v4-independent-management-confirmation-publication-review/1' && publication.decision==='GO_EXACT_ORIGINAL_CONFIRMATION_AND_SCOPED_CHECK_PUBLICATION' && publication.reviewer==='guardian_independent_review' && publication.base_revision===sourceRevision && publication.record_identity===record.record_identity && publication.original_publication_journal==='publication-management-confirmation-20261209.json','followup_publication_review');
    need(publication.inputs['before-ledger.md']===sourceLedger && publication.inputs['after-ledger.md']===observation.registered_ledger_sha256 && publication.inputs['ledger-append.md']===observation.append_sha256 && publication.inputs['LEAD-RESPONSIBILITY.json']===hashes.lead && publication.inputs['INDEPENDENT-DELIVERY-CHECK.json']===hashes.delivery && publication.inputs['FOLLOWUP-RECORD.json']===hashes.record,'followup_publication_inputs');
    need(observation.record_identity===record.record_identity && observation.registered_parent===sourceRevision && /^[a-f0-9]{40}$/.test(observation.registered_commit) && Number.isSafeInteger(observation.comment_id) && observation.comment_id>0 && observation.comment_url===BASE+'issues/3#issuecomment-'+observation.comment_id,'followup_actual_record');
    const marker='<!-- v4-management-confirmation:'+record.record_identity+' -->',body=parts.commentBodyRaw;
    need(/^[a-f0-9]{64}$/.test(record.record_identity) && body.startsWith('[Project Lead · 意见处理]\n'+marker+'\n') && body.split('\n').filter(line=>line===marker).length===1,'followup_comment_header');
    const begin='<!-- v4-management-followup-record:v1 -->',end='<!-- /v4-management-followup-record -->';
    need(body.split(begin).length===2 && body.split(end).length===2,'followup_comment_record');
    const match=/^\s*```json\s*([\s\S]*?)\s*```\s*$/.exec(body.split(begin)[1].split(end)[0]);
    need(match && equal(JSON.parse(match[1]),record) && body.split(observation.registered_commit).length===2,'followup_comment_record');
    need(await digest(body.replace(observation.registered_commit,'__REGISTERED_COMMIT__'))===publication.inputs['comment-prepared.md'],'followup_original_comment_template');
    // The final independent readback fields are checked only after the actual record exists.
    need(finalReview.format==='v4-independent-management-confirmation-readback-review/1' && finalReview.reviewer==='guardian_independent_review' && finalReview.decision==='GO_EXACT_HISTORICAL_CONFIRMATION_READBACK' && finalReview.base_revision===sourceRevision && finalReview.record_commit===observation.registered_commit && finalReview.comment_id===observation.comment_id && finalReview.comment_url===observation.comment_url && finalReview.record_identity===record.record_identity,'followup_final_review');
    need(finalReview.observation_sha256===hashes.observation && finalReview.publication_review_sha256===hashes.publication && finalReview.lead_ack_sha256===hashes.lead && finalReview.delivery_check_sha256===hashes.delivery && finalReview.record_sha256===hashes.record && finalReview.comment_body_sha256===hashes.comment && finalReview.readback_pages_sha256===observation.readback_pages_sha256,'followup_final_hashes');
    need(finalReview.registered_ledger_sha256===observation.registered_ledger_sha256 && ['new_worker_assignment','new_execution_authority','whole_task_accepted','store_accepted','candidate_executed_this_review'].every(k=>finalReview[k]===false),'followup_final_scope');
    const times=[displaySource.observedAt,lead.confirmed_at,delivery.checked_at,publication.reviewed_at,observation.observed_at,finalReview.reviewed_at,now].map(Date.parse);
    need(times.every(Number.isFinite) && times.every((value,index)=>index===0 || value>=times[index-1]) && sourceRevision!==displaySource.revision,'followup_chronology');
    const conclusions=['GO_WITHIN_FIXED_RECEIPT_SLICE','NOT_ASSESSED_BY_THIS_SLICE','GO_FOR_EXACT_SOURCE_AND_ENUMERATED_CASES_ONLY','GO_FOR_SELECTED_ORIGINAL_TASK_RECEIPT_VIEW','GO_FOR_FIXED_INPUT_FAILURE_AND_PENDING_HANDOFF_BEHAVIOR'];
    need(Array.isArray(delivery.acceptance_coverage) && delivery.acceptance_coverage.length===5 && originalTask.acceptance.length===5 && delivery.acceptance_coverage.every((row,i)=>row.index===i+1 && row.criterion===originalTask.acceptance[i] && row.conclusion===conclusions[i] && ['observed','not_established'].every(k=>Array.isArray(row[k]) && row[k].length>0 && row[k].every(x=>typeof x==='string' && x.length>0 && x.length<=8192))),'followup_criteria_scope');
    need(delivery.unique_case_count===21 && ['author','independent'].every(role=>delivery.original_runs[role].node_passed===12 && delivery.original_runs[role].browser_groups_passed===9 && delivery.original_runs[role].preflight_checks===39 && delivery.original_runs[role].input_hashes_unchanged===true && delivery.original_runs[role].cleanup_confirmed===true && delivery.original_runs[role].stopped_observed===true),'followup_original_checks');
    return {status:'recorded_historical_followup',...FLAGS,sourceRevision,sourceLedgerSha256:sourceLedger,
      recordIdentity:record.record_identity,recordCommit:observation.registered_commit,commentUrl:observation.comment_url,
      snapshotRevision:displaySource.revision,sourceNewerThanSnapshot:true,leadRole:lead.actor_role,leadIdentity:lead.actor_identity,
      leadConclusion:lead.decision,deliveryConclusion:delivery.decision,confirmedAt:lead.confirmed_at,checkedAt:delivery.checked_at,observedAt:observation.observed_at,reviewedAt:finalReview.reviewed_at,
      presentationSource:presentation,presentationReviewSha256:presentationReview,
      hashes:{lead:hashes.lead,delivery:hashes.delivery,record:hashes.record,comment:hashes.comment,readback:observation.readback_pages_sha256},
      acceptanceCoverage:delivery.acceptance_coverage.map(row=>({index:row.index,criterion:row.criterion,conclusion:row.conclusion,observed:row.observed.slice(),notEstablished:row.not_established.slice()})),
      nextAction:'Project Lead 继续沿原账本推进未覆盖的责任安排和完整交付；当前任务仍为 in_progress，不据有限 GO 分派 Worker 或宣告整体通过。',
      links:[{label:'处理依据（晚于冻结快照）',href:BASE+'blob/'+sourceRevision+'/'+LEDGER},{label:'历史确认记录提交',href:BASE+'commit/'+observation.registered_commit},{label:'原确认及有限检查评论',href:observation.comment_url},
        {label:'Lead 原确认',href:BASE+'blob/'+observation.registered_commit+'/docs/v4/evidence/management-confirmation-20261209/LEAD-RESPONSIBILITY.json'},
        {label:'独立逐项检查',href:BASE+'blob/'+observation.registered_commit+'/docs/v4/evidence/management-confirmation-20261209/INDEPENDENT-DELIVERY-CHECK.json'}]};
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
      need(Object.keys(bundle).length===REQUIRED.length && bundle.format==='v4-management-bundled-receipt/2' && bundle.taskId===TASK,'receipt_shape');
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
      const followup=await inspectFollowup(bundle.followupRaw,o,p.subject.originalTask,bundle.displaySource,options.now);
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
      return {status:'recorded_advice',...FLAGS,reasonCodes:['historical_record_only','current_source_advanced'],sourceAdvanced:true,details,followup,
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

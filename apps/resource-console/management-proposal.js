/* In-memory advice for an EXISTING public-ledger task; never authority or registration. */
(function (global) {
  'use strict';
  const PROJECT='oowanghuan/ai-coding-template';
  const LEDGER='docs/v4/V4_WORK_PACKAGES.md';
  const CHARTER='docs/v4/V4_CHARTER.md';
  const INPUT_KEYS=['taskId','goalContribution','responsibilitySuggestion','acceptanceAdditions'];
  function fail(code){const error=new Error(code);error.code=code;throw error;}
  function object(value){return value!==null&&typeof value==='object'&&!Array.isArray(value);}
  function text(value,maximum){
    if(typeof value!=='string'||value.length>maximum||!value.trim()||/[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f]/.test(value))fail('invalid_input');
    return value.trim();
  }
  function createDraft(snapshot,input){
    // Browser input cannot supply a source revision, actor, path, command,
    // decision, assignment, signature, receipt or lifecycle status.
    if(!object(input)||Object.keys(input).length!==INPUT_KEYS.length||Object.keys(input).some(key=>!INPUT_KEYS.includes(key)))fail('invalid_input');
    if(typeof input.taskId!=='string'||!/^[a-z0-9][a-z0-9-]{0,127}$/.test(input.taskId))fail('invalid_input');
    const goalContribution=text(input.goalContribution,2048);
    const responsibilitySuggestion=text(input.responsibilitySuggestion,512);
    if(!Array.isArray(input.acceptanceAdditions)||input.acceptanceAdditions.length>8)fail('invalid_input');
    for(let index=0;index<input.acceptanceAdditions.length;index++)if(!Object.hasOwn(input.acceptanceAdditions,index))fail('invalid_input');
    const acceptanceAdditions=input.acceptanceAdditions.map(value=>text(value,1024));
    if(new Set(acceptanceAdditions).size!==acceptanceAdditions.length)fail('invalid_input');
    if(!object(snapshot)||typeof snapshot.ledgerText!=='string'||!object(snapshot.metadata)||
       typeof snapshot.metadata.now!=='string'||typeof snapshot.metadata.ledgerSha256!=='string'||
       !/^[0-9a-f]{64}$/.test(snapshot.metadata.ledgerSha256)||snapshot.metadata.project!==PROJECT)fail('invalid_snapshot');
    if(!global.V4Management||typeof global.V4Management.parseLedger!=='function')fail('source_unavailable');
    const view=global.V4Management.parseLedger(snapshot.ledgerText,snapshot.metadata);
    if(!view||view.ok!==true||view.project!==PROJECT||view.readOnly!==true||view.executionAuthorized!==false||
       !object(view.provenance)||view.provenance.source!=='public_work_ledger'||view.provenance.live!==false||
       view.provenance.revision!==snapshot.metadata.revision||view.provenance.ledgerSha256!==snapshot.metadata.ledgerSha256||
       view.provenance.sourceUrl!==snapshot.metadata.sourceUrl)fail('invalid_snapshot');
    if(view.provenance.freshness!=='recent_snapshot')fail('stale_snapshot');
    // A malformed goal review cannot be treated as a usable basis for new goal advice.
    if(view.goal.assessment==='unknown'||view.issues.some(row=>row.severity==='error'&&!row.taskId))fail('invalid_snapshot');
    const task=view.tasks.find(row=>row.id===input.taskId);
    if(!task||task.status==='unknown'||task.issues.some(row=>row.severity==='error'))fail('unknown_task');
    const revision=view.provenance.revision;
    const prefix='https://github.com/'+PROJECT+'/blob/'+revision+'/';
    return {
      format:'v4-management-proposal/1',status:'draft',submissionStatus:'not_submitted',preparedAt:snapshot.metadata.now,
      registered:false,assigned:false,accepted:false,executionAuthorized:false,authorityWritten:false,providerLive:false,
      subject:{project:PROJECT,taskId:task.id,wpId:task.wpId,sourceRevision:revision,ledgerSha256:view.provenance.ledgerSha256,
        sourceUrl:view.provenance.sourceUrl,sourceObservedAt:view.provenance.observedAt,
        sourceBinding:'caller_supplied_frozen_snapshot_not_independently_verified',
        originalTask:{id:task.id,wpId:task.wpId,status:task.declaredStatus,state:task.state,ownerRole:task.owner,
          authorization:{reference:task.authorization.reference,expiresAt:task.authorization.expiresAt},
          dependencies:task.dependencies.map(row=>row.id),acceptance:task.acceptance.slice(),nextAction:task.nextAction,
          blockedReason:task.blockedReason,updatedAt:task.updatedAt,
          progress:{checkpoint:task.progress.checkpoint,milestone:task.progress.milestone,evidenceRefs:task.evidence.map(row=>row.path)}}},
      goalReference:{kind:'proposed_document_reference',path:CHARTER,revision,href:prefix+CHARTER,
        relationship:'proposed_not_registered',scope:'V4 engineering resource pool; no cross-project Runtime scope expansion'},
      proposed:{goalContribution,responsibilitySuggestion,acceptanceAdditions},
      registration:{status:'not_submitted',mode:'lead_review_existing_task',taskLedger:LEDGER,taskLedgerUrl:prefix+LEDGER,
        eventLedger:'https://github.com/'+PROJECT+'/issues/3',
        nextAction:'Project Lead reconciles this exact source revision, original task and existing decisions before an original-ledger amendment; export is not submission.'}
    };
  }
  global.V4ManagementProposal=Object.freeze({createDraft});
})(globalThis);

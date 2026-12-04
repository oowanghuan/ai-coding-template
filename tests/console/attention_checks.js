/* Additional path checks; the original 25 checks run unchanged first. */
globalThis.V4AttentionChecks=async function({nodes,nav,copy,assert}){
  let passed=0,failed=0;
  function test(name,action){try{action();passed++;print('ATTENTION PASS '+name);}catch(error){failed++;print('ATTENTION FAIL '+name+': '+error.message);}}
  const missing=copy(V4Demo);delete missing.consistency_errors;delete missing.state.snapshot.project.paused;
  delete missing.state.snapshot.project.budget;delete missing.state.snapshot.work_packages[0].blocking_conditions;
  delete missing.state.snapshot.checkpoints[0].unknown_operations;
  test('missing fields retain unknown instead of clear states',()=>{
    const v=V4View.project(missing);assert(v.paused===null&&v.budget==='unknown','project unknown');
    assert(v.consistencyErrors===null&&v.tasks[0].blockerCount===null&&v.checkpoints[0].unknown===null,'missing is not zero');
  });
  test('malformed source values remain unknown',()=>{
    for(const value of [{},true,'',1]){
      const d=copy(V4Demo);d.consistency_errors=value;d.state.snapshot.project.paused=value===true?'true':value;
      d.state.snapshot.checkpoints[0].unknown_operations=value;
      const v=V4View.project(d);assert(v.paused===null&&v.consistencyErrors===null&&v.checkpoints[0].unknown===null,'bad shape is not clear');
    }
  });
  test('object blockers keep explicit unknown without expanding private keys',()=>{
    const d=copy(V4Demo);d.state.snapshot.work_packages[0].blocking_conditions=[{reason:'PRIVATE_PAYLOAD',credential_ref:'SECRET_REF'}];
    d.consistency_errors=['PRIVATE_DIAGNOSTIC_PAYLOAD'];
    const v=V4View.project(d),w=v.tasks[0];assert(w.blockerCount===1&&!w.blockersKnown,'preserve object entry');
    assert(w.blockers.join('').includes('对象')&&!JSON.stringify(v).includes('PRIVATE_PAYLOAD')&&!JSON.stringify(v).includes('SECRET_REF')&&!JSON.stringify(v).includes('PRIVATE_DIAGNOSTIC_PAYLOAD'),'allowlist only');
  });
  test('available status does not suppress contradictory resource records',()=>{
    const d=copy(V4Demo),m=d.state.worker_runtime.workers['worker-review'];m.authenticated=false;m.authorized=false;
    d.state.worker_runtime.groups[m.quota_group].limited=true;
    const v=V4View.project(d),item=v.attention.items.find(x=>x.kind==='worker'&&x.id==='worker-review');
    assert(v.workers[1].status==='available'&&item&&item.records.join('').includes('认证'),'original status plus facts');
    assert(v.executionAuthorized===false&&!JSON.stringify(v).includes('canExecute'),'no invented execution result');
  });
  test('empty records are observations and nested lists are bounded',()=>{
    const d=copy(V4Demo);d.state.snapshot.work_packages[0].blocking_conditions=Array.from({length:80},(_,i)=>'block-'+i);
    for(let i=0;i<70;i++)d.state.snapshot.work_packages.push({...copy(d.state.snapshot.work_packages[0]),id:'WP-extra-'+i});
    d.consistency_errors=Array.from({length:80},(_,i)=>'error-'+i);
    const v=V4View.project(d);assert(v.tasks[0].blockerCount===80&&v.tasks[0].blockers.length<=20,'bounded blocker display');
    assert(v.consistencyCount===80&&v.consistencyErrors.length<=20,'bounded errors');
    assert(v.attention.total>50&&v.attention.items.length===50,'bounded attention sources');
  });
  test('checkpoint object payload stays hidden while count survives',()=>{
    const d=copy(V4Demo);d.state.snapshot.checkpoints[0].unknown_operations=[{id:'op',intent:'PRIVATE_INTENT',reconciliation:'PRIVATE_RECONCILIATION'}];
    const v=V4View.project(d);assert(v.checkpoints[0].unknown===1&&v.checkpoints[0].unknownKnown,'valid object observation');
    assert(!JSON.stringify(v).includes('PRIVATE_INTENT')&&!JSON.stringify(v).includes('PRIVATE_RECONCILIATION'),'no unknown payload expansion');
  });
  const file=nodes['snapshot-file'];
  async function importValue(value,name='attention.json'){
    file.files=[{name,size:1000,text:async()=>JSON.stringify(value)}];await file.fire('change');
  }
  const data=copy(V4Demo);data.state.snapshot.project.paused=true;data.state.snapshot.project.budget='exhausted';
  data.consistency_errors=['controller-reported-problem'];data.state.snapshot.work_packages[0].blocking_conditions=['Review the pending scope'];
  await importValue(data);
  test('direct project and task attention facts appear after import',()=>{
    assert(nodes['attention-project'].textContent.includes('已暂停')&&nodes['attention-project'].textContent.includes('耗尽'),'project facts');
    assert(nodes['attention-project'].textContent.includes('1 项')&&!nodes['attention-project'].textContent.includes('controller-reported-problem'),'controller count only');
    assert(nodes['attention-items'].textContent.includes('Review the pending scope'),'visible blockers');
    assert(nodes['attention-summary'].textContent.includes('不证明'),'no all-clear claim');
  });
  test('attention task and checkpoint entries open existing details',()=>{
    function button(kind,id){return nodes['attention-items'].children.find(c=>c.dataset.kind===kind&&c.dataset.id===id).children.find(c=>c.tagName==='button');}
    button('task','WP-DEMO-01').fire('click');assert(nodes.detail.open&&nodes['detail-title'].textContent==='WP-DEMO-01'&&!nodes['panel-tasks'].hidden,'task location');
    nodes['close-detail'].fire('click');button('checkpoint','checkpoint-demo').fire('click');
    assert(nodes.detail.open&&nodes['detail-title'].textContent==='checkpoint-demo'&&!nodes['panel-recovery'].hidden,'checkpoint location');
  });
  const previous=nodes['attention-items']&&nodes['attention-items'].textContent;
  file.files=[{name:'bad.json',size:1,text:async()=>'{'}];await file.fire('change');
  test('failed import retains attention alongside previous snapshot',()=>assert(nodes['attention-items'].textContent===previous&&!nodes.message.hidden,'retain source'));
  await importValue(missing);
  test('replacement closes stale detail and exposes unknowns',()=>{
    assert(!nodes.detail.open,'old detail closed');assert(nodes['attention-project'].textContent.includes('未知'),'unknown source');
    assert(nodes['task-cards'].textContent.includes('阻塞记录：未知'),'missing blockers directly visible');
    assert(nodes['checkpoint-cards'].textContent.includes('未决操作：未知'),'missing operations are not zero');
  });
  for(const [name,value,expected] of [
    ['missing',undefined,'阻塞记录：未知'],['wrong-type',{},'阻塞记录：未知'],
    ['empty',[],'阻塞记录：无记录（不证明无阻塞）'],['present',['first blocker'],'阻塞记录：1 项\nfirst blocker']
  ]){
    const source=copy(V4Demo);
    if(value===undefined)delete source.state.snapshot.work_packages[0].blocking_conditions;
    else source.state.snapshot.work_packages[0].blocking_conditions=value;
    await importValue(source);
    test('full blocker detail remains consistent for '+name,()=>{
      nav.find(n=>n.dataset.tab==='tasks').fire('click');
      nodes['task-cards'].children[0].children.find(n=>n.tagName==='button').fire('click');
      const fields=nodes['detail-body'].children[0].children;
      const index=fields.findIndex(n=>n.tagName==='dt'&&n.textContent==='阻塞');
      assert(index>=0&&fields[index+1].textContent===expected,'complete blocker field differs');
      assert(nodes.detail.open,'actual detail opened');
    });
  }
  nodes['clear-button'].fire('click');
  test('clear removes all attention facts and empty view does not grant',()=>{
    assert(nodes['attention-items'].children.length===0&&nodes['attention-project'].children.length===0,'attention erased');
    assert(nodes.loaded.hidden&&!nodes.empty.hidden,'empty mode');
  });
  nodes['demo-button'].fire('click');
  test('demo is explicitly synthetic and old worker counts are retained',()=>{
    assert(nodes['source-badge'].textContent.includes('演示'),'demo provenance');
    assert(nodes['count-attention'].textContent==='3'&&nodes['count-available'].textContent==='1','old worker counts');
    assert(nodes['attention-items'].textContent.includes('WP-DEMO-02'),'demo attention rebuilt');
  });
  print(JSON.stringify({attention_checks:passed+failed,passed,failed,browser_layout_verified:false}));
  if(failed)throw Error('attention checks failed');
};
load(CONSOLE_TEST_ROOT+'/console_checks.js');

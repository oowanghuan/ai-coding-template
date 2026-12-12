/* Prepared deterministic source checks; no browser, socket or runtime admission. */
globalThis.V4LiveResourceChecks=async function({nodes,copy,assert}){
  let passed=0,failed=0;
  async function test(name,fn){try{await fn();passed++;print('LIVE PASS '+name);}catch(error){failed++;print('LIVE FAIL '+name+': '+error.message);}}
  function rejects(fn){let rejected=false;try{fn();}catch(error){rejected=true;}assert(rejected,'expected refusal');}
  function data(revision=1){return {format:'lite-console-resources/1',source:'synthetic_fixture',project_id:'fixed-project',
    revision,observed_at:'2026-12-07T00:00:00Z',paused:false,budget:'available',consistency_error_count:0,
    workers:[{id:'worker',status:'unknown',tool:null,model:null,provider:null,host:'fixture-host',roles:['role'],capabilities:['spec'],
      authenticated:null,authorized:null,limited:null,tasks:[]}],
    tasks:[{id:'WP',title:'Actual document',state:'paused',worker:'worker',blocker_count:0,blockers_known:true,blockers:[]}],
    checkpoints:[{id:'checkpoint',task:'WP',unknown_count:null}],read_only:true,execution_authorized:false};}
  await test('live DTO is bound to project and cannot carry raw private fields',()=>{
    const value=data();rejects(()=>V4View.live(value,'another-project'));
    for(const [group,key,content] of [['top','operations',{}],['worker','credential_ref','secret'],['top','execution_authorized',true]]){
      const changed=copy(value);(group==='top'?changed:changed.workers[0])[key]=content;rejects(()=>V4View.live(changed,'fixed-project'));
    }
  });
  await test('missing runtime never becomes available and task remains paused',()=>{
    const v=V4View.live(data(),'fixed-project');assert(v.workers[0].status==='unknown'&&v.workers[0].authenticated===null,'unknown');
    assert(v.tasks[0].state==='paused'&&v.tasks[0].milestones.length===0&&!v.executionAuthorized,'no acceptance');
    assert(v.checkpoints[0].unknown===null,'missing not zero');
  });
  await test('malformed enums, counts, duplicate IDs and extra nested payload fail closed',()=>{
    const cases=[];let d=data();d.workers[0].status=['available'];cases.push(d);
    d=data();d.revision=true;cases.push(d);d=data();d.workers.push(copy(d.workers[0]));cases.push(d);
    d=data();d.tasks[0].blocker_count=null;cases.push(d);d=data();d.checkpoints[0].unknown_operations=[];cases.push(d);
    cases.forEach(v=>rejects(()=>V4View.live(v,'fixed-project')));
  });
  let next=async()=>data(),calls=0;
  const send=async(action,payload)=>{assert(action==='resource-status'&&Object.keys(payload).length===0,'readonly exact payload');calls++;return next();};
  await test('binding preserves explicit user view and exposes refresh',async()=>{
    nodes['demo-button'].fire('click');const before=nodes['project-name'].textContent;
    await V4Resources.bindTrustedAdapter(send,'fixed-project');
    assert(calls===0&&nodes['project-name'].textContent===before&&!nodes['live-refresh'].hidden,'manual choice retained');
  });
  await test('explicit live view renders same project real task and unknown worker',async()=>{
    await nodes['live-refresh'].fire('click');
    assert(nodes['project-name'].textContent==='fixed-project'&&nodes['source-badge'].textContent.includes('本机'),'bound source');
    assert(nodes['task-cards'].textContent.includes('Actual document')&&nodes['task-cards'].textContent.includes('已暂停'),'original task');
    assert(nodes['count-available'].textContent==='0'&&nodes['worker-rows'].textContent.includes('未知'),'no static online claim');
  });
  await test('task action refresh updates revision only for bound project',async()=>{
    next=async()=>data(2);const before=calls;await V4Resources.afterAction('another-project');assert(calls===before,'foreign action');
    await V4Resources.afterAction('fixed-project');assert(nodes['source-text'].textContent.includes('状态版本：2'),'fresh revision');
  });
  await test('delayed live success cannot replace user demo',async()=>{
    let release;next=()=>new Promise(resolve=>{release=resolve;});const pending=nodes['live-refresh'].fire('click');
    nodes['demo-button'].fire('click');release(data(3));await pending;
    assert(nodes['source-badge'].textContent.includes('演示'),'late live replaced demo');
    const before=calls;await V4Resources.afterAction('fixed-project');assert(calls===before,'background read replaced manual mode');
  });
  await test('delayed live failure cannot overwrite cleared page',async()=>{
    let reject;next=()=>new Promise((resolve,no)=>{reject=no;});const pending=nodes['live-refresh'].fire('click');
    nodes['clear-button'].fire('click');reject(Error('late'));await pending;
    assert(nodes['project-name'].textContent==='未连接项目'&&nodes.message.hidden,'late error changed empty mode');
  });
  await test('file selection invalidates in-flight resource response',async()=>{
    let release;next=()=>new Promise(resolve=>{release=resolve;});const pending=nodes['live-refresh'].fire('click');
    nodes['snapshot-file'].files=[{name:'manual.json',size:100,text:async()=>JSON.stringify(V4Demo)}];
    await nodes['snapshot-file'].fire('change');const project=nodes['project-name'].textContent;release(data(4));await pending;
    assert(nodes['source-badge'].textContent.includes('已导入')&&nodes['project-name'].textContent===project,'live overwrote import');
  });
  await test('explicit live refresh invalidates delayed imported file',async()=>{
    let release;nodes['snapshot-file'].files=[{name:'slow.json',size:100,text:()=>new Promise(resolve=>{release=resolve;})}];
    const pending=nodes['snapshot-file'].fire('change');next=async()=>data(5);await nodes['live-refresh'].fire('click');
    release(JSON.stringify(V4Demo));await pending;assert(nodes['project-name'].textContent==='fixed-project','late file overwrite');
  });
  await test('latest live request wins and wrong project is stale failure not replacement',async()=>{
    let release;next=()=>new Promise(resolve=>{release=resolve;});const pending=nodes['live-refresh'].fire('click');
    next=async()=>data(7);await nodes['live-refresh'].fire('click');release(data(6));await pending;
    assert(nodes['source-text'].textContent.includes('状态版本：7'),'old live overwritten');
    next=async()=>({...data(8),project_id:'foreign'});await nodes['live-refresh'].fire('click');
    assert(nodes['project-name'].textContent==='fixed-project'&&nodes['source-badge'].textContent.includes('失败'),'foreign response replaced view');
  });
  await test('bridge binds resources from validated task binding and display failure never retries mutation',async()=>{
    // Browser API fixtures only. No native timers/network/cancellation claim.
    if(typeof TextDecoder==='undefined')globalThis.TextDecoder=class{decode(bytes){
      assert(Array.from(bytes).every(b=>b<128),'fixture ASCII only');return Array.from(bytes,b=>String.fromCharCode(b)).join('');}};
    if(typeof AbortController==='undefined')globalThis.AbortController=class{constructor(){this.signal={};}abort(){}};
    if(typeof setTimeout==='undefined'){globalThis.setTimeout=()=>1;globalThis.clearTimeout=()=>{};}
    load(CONSOLE_ROOT+'/local-bridge.js');
    const original=globalThis.V4Resources,events=[];let taskSend,requests=0;
    globalThis.V4Resources={bindTrustedAdapter:async(send,project)=>{events.push('bind:'+project);},
      afterAction:project=>{events.push('refresh:'+project);throw Error('display-only failure');}};
    try{
      const browser={location:{origin:'http://127.0.0.1:18743',pathname:'/',search:'',hash:'#v4-cap='+'c'.repeat(64)},
        history:{replaceState:()=>events.push('strip')},fetch:async(url,options)=>{
          requests++;const request=JSON.parse(options.body);events.push(request.action);
          const encoded=JSON.stringify({ok:true,result:{project_id:'fixed-project'}}),bytes=new Uint8Array(Array.from(encoded,c=>c.charCodeAt(0)));let delivered=false;
          return {status:200,redirected:false,headers:{get:key=>key==='Content-Type'?'application/json':String(bytes.length)},
            body:{getReader:()=>({read:async()=>delivered?{done:true}:(delivered=true,{done:false,value:bytes}),cancel:async()=>{},releaseLock:()=>{}})}};
        }};
      await V4LocalBridge.attach(browser,{bindTrustedAdapter:async send=>{taskSend=send;await send('describe',{});return {binding:{project_id:'fixed-project'}};}});
      const result=await taskSend('register',{handle:'d'.repeat(32),confirm:true});
      assert(result.project_id==='fixed-project'&&requests===2,'display error affected original task');
      assert(events.join('|')==='strip|describe|bind:fixed-project|register|refresh:fixed-project','binding or ordering');
    }finally{globalThis.V4Resources=original;}
  });
  print(JSON.stringify({live_resource_checks:passed+failed,passed,failed,dom:'deterministic_fixture',browser_verified:false,network_calls:0}));
  if(failed)quit(1);
};
load(CONSOLE_TEST_ROOT+'/console_checks.js');

/* Prepared NOT_RUN. Uses existing console DOM fixture; no real browser/server.
 * The shared console_checks.js also exercises its original 25 baseline cases;
 * those repeated baseline methods are not counted as new native tests.
 */
globalThis.V4LiveResourceChecks=async function({nodes,copy,assert}){
 let passed=0,failed=0;
 async function test(name,fn){try{await fn();passed++;print('NATIVE RESOURCE PASS '+name);}catch(error){failed++;print('NATIVE RESOURCE FAIL '+name+': '+error.message);}}
 function rejects(fn){let caught=false;try{fn();}catch(error){caught=true;}assert(caught,'expected rejection');}
 function data(revision=1){return {format:'lite-console-resources/1',source:'native_task',project_id:'native-project',revision,observed_at:'2026-12-07T00:00:00Z',
  paused:false,budget:'available',consistency_error_count:0,workers:[{id:'ubuntu-worker',status:'unknown',tool:'codex',model:null,provider:null,host:'ubuntu',
   roles:['developer'],capabilities:['code'],authenticated:null,authorized:null,limited:null,tasks:['WP-native']}],
  tasks:[{id:'WP-native',title:'expense summary',state:'planned',worker:'ubuntu-worker',blocker_count:null,blockers_known:false,blockers:[]}],
  checkpoints:[{id:'checkpoint',task:'WP-native',unknown_count:null}],read_only:true,execution_authorized:false};}
 await test('native source is explicit without inferring runtime availability or acceptance',()=>{
  const v=V4View.live(data(),'native-project','native_task');
  assert(v.source==='native_task'&&v.workers[0].status==='unknown'&&v.workers[0].authorized===null,'source/runtime conflated');
  assert(v.tasks[0].blockerCount===null&&v.checkpoints[0].unknown===null&&!v.executionAuthorized,'unknown or authorization fabricated');
 });
 await test('source must match original trusted binding and cannot introduce private fields',()=>{
  rejects(()=>V4View.live(data(),'native-project'));rejects(()=>V4View.live({...data(),source:'synthetic_fixture'},'native-project','native_task'));
  rejects(()=>V4View.live(data(),'native-project','invented'));rejects(()=>V4View.live({...data(),operations:{}},'native-project','native_task'));
 });
 let next=async()=>data(),calls=0;
 const send=async(action,payload)=>{assert(action==='resource-status'&&Object.keys(payload).length===0,'resource action is not readonly');calls++;return next();};
 await test('same-project native resources render source and revision with unknown worker',async()=>{
  nodes['clear-button'].fire('click');await V4Resources.bindTrustedAdapter(send,'native-project','native_task');await nodes['live-refresh'].fire('click');
  assert(nodes['source-badge'].textContent.includes('原生任务')&&!nodes['source-badge'].textContent.includes('合成'),'wrong provenance label');
  assert(nodes['project-name'].textContent==='native-project'&&nodes['count-available'].textContent==='0','wrong project or online claim');
  next=async()=>data(2);await V4Resources.afterAction('native-project');assert(nodes['source-text'].textContent.includes('状态版本：2'),'revision stale');
 });
 await test('late native observation cannot replace manual demo',async()=>{
  let release;next=()=>new Promise(resolve=>{release=resolve;});const pending=nodes['live-refresh'].fire('click');
  nodes['demo-button'].fire('click');release(data(3));await pending;
  assert(nodes['source-badge'].textContent.includes('演示'),'late native replaced demo');const before=calls;
  await V4Resources.afterAction('native-project');assert(calls===before,'automatic refresh over manual choice');
 });
 await test('clear fences native failure and does not mutate the task',async()=>{
  let reject;next=()=>new Promise((resolve,no)=>{reject=no;});const pending=nodes['live-refresh'].fire('click');
  nodes['clear-button'].fire('click');reject(Error('late private path'));await pending;
  assert(nodes['project-name'].textContent==='未连接项目'&&nodes.message.hidden,'late failure changed cleared view');
 });
 await test('import and explicit native refresh fence each other by generation',async()=>{
  let release;next=()=>new Promise(resolve=>{release=resolve;});const pending=nodes['live-refresh'].fire('click');
  nodes['snapshot-file'].files=[{name:'manual.json',size:100,text:async()=>JSON.stringify(V4Demo)}];await nodes['snapshot-file'].fire('change');
  release(data(4));await pending;assert(nodes['source-badge'].textContent.includes('已导入'),'native replaced import');
  let fileDone;nodes['snapshot-file'].files=[{name:'slow.json',size:100,text:()=>new Promise(resolve=>{fileDone=resolve;})}];
  const filePending=nodes['snapshot-file'].fire('change');next=async()=>data(5);await nodes['live-refresh'].fire('click');
  fileDone(JSON.stringify(V4Demo));await filePending;
  assert(nodes['project-name'].textContent==='native-project'&&nodes['source-badge'].textContent.includes('原生任务'),'old import replaced native');
 });
 await test('same-project wrong source fails without replacing prior native data',async()=>{
  next=async()=>({...data(6),source:'synthetic_fixture'});await nodes['live-refresh'].fire('click');
  assert(nodes['source-badge'].textContent.includes('失败')&&nodes['source-text'].textContent.includes('状态版本：5'),'wrong source replaced view');
  assert(nodes['project-name'].textContent==='native-project','project lost on read error');
 });
 await test('bridge passes validated native source into resource binding exactly',async()=>{
  if(typeof TextDecoder==='undefined')globalThis.TextDecoder=class{decode(bytes){assert(Array.from(bytes).every(b=>b<128),'fixture ASCII only');return Array.from(bytes,b=>String.fromCharCode(b)).join('');}};
  if(typeof AbortController==='undefined')globalThis.AbortController=class{constructor(){this.signal={};}abort(){}};
  if(typeof setTimeout==='undefined'){globalThis.setTimeout=()=>1;globalThis.clearTimeout=()=>{};}
  load(CONSOLE_ROOT+'/local-bridge.js');const old=globalThis.V4Resources;let binding=null,requests=0;
  globalThis.V4Resources={bindTrustedAdapter:async(send,project,source)=>{binding={project,source};},afterAction:()=>{}};
  try{
   const browser={location:{origin:'http://127.0.0.1:18743',pathname:'/',search:'',hash:'#v4-cap='+'a'.repeat(64)},history:{replaceState:()=>{}},fetch:async()=>{
    requests++;const bytes=Uint8Array.from(Array.from('{"ok":true,"result":{}}',x=>x.charCodeAt(0)));let done=false;
    return {status:200,redirected:false,headers:{get:key=>key==='Content-Type'?'application/json':String(bytes.length)},
     body:{getReader:()=>({read:async()=>done?{done:true}:(done=true,{done:false,value:bytes}),cancel:async()=>{},releaseLock:()=>{}})}};
   }};
   await V4LocalBridge.attach(browser,{bindTrustedAdapter:async send=>{await send('describe',{});return {binding:{project_id:'native-project',source:'native_task'}};}});
   assert(requests===1&&binding.project==='native-project'&&binding.source==='native_task','source pin lost or extra action');
  }finally{globalThis.V4Resources=old;}
 });
 print(JSON.stringify({native_resource_checks:passed+failed,passed,failed,real_browser_execution:false,real_native_execution:false}));
 if(failed)quit(1);
};
load(CONSOLE_TEST_ROOT+'/console_checks.js');

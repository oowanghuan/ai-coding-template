/* Prepared client/DOM execution boundary cases. NOT RUN; no real runner/browser. */
'use strict';
load(CONSOLE_ROOT+'/task-flow.js');
const clone=x=>JSON.parse(JSON.stringify(x));
function check(v,m){if(!v)throw Error(m);}
function rejects(fn){let yes=false;try{fn();}catch(error){yes=true;}check(yes,'expected rejection');}
const handle='e'.repeat(32),digest='f'.repeat(64);
const original={format:'lite-console-flow/1',source:'synthetic_fixture',project_id:'fixed-fixture',handle,wp_id:'WP-DOC',
 goal:'Document fixture',allowed_paths:['docs/welcome.md'],acceptance:{positive:['Welcome'],negative:['No other edit']},
 registration:{operation_id:'register-original',status:'committed'},
 authorization:{input_available:true,operation_id:'authorize-original',receipt_status:'committed',current_state:'granted',expires_at:'2026-12-06T00:00:00Z'},
 task_state:'planned',revision:9,consistency_error_count:0,reconciliation_required:false,writable_phase:'none',
 execution_admission:'not_checked',worker_execution_supported:false};
function view(){return {format:'lite-console-execution/1',source:'synthetic_fixture',project_id:original.project_id,handle,wp_id:original.wp_id,
 configured:true,stage:'ready',reconciliation_required:false,invocation_available:true,can_execute:true,
 delivery:{submitted:false,exported:false,sha256:null},engineering_accepted:false,provider_live:false,execution_admission:'not_asserted'};}
function fixture(){let current=clone(original),result=view(),readFail=false,writeFail=false;const calls=[];
 async function send(action,payload){calls.push({action,payload:clone(payload)});
  if(action==='describe')return {format:'lite-console-flow/1',source:'synthetic_fixture',project_id:current.project_id,allowed_paths:current.allowed_paths,handle,flow:clone(current),worker_execution:false};
  if(action==='status')return clone(current);
  if(action==='execution-status'){if(readFail)throw Error('private read path');return clone(result);}
  if(action==='execute-fixture'){
   if(writeFail)throw Error('lost execution result');
   result={...result,stage:'exported',can_execute:false,delivery:{submitted:true,exported:true,sha256:digest}};
   current={...current,revision:15,task_state:'submitted'};return clone(result);
  }
  throw Error('unexpected request');
 }
 return {calls,send,set:x=>{result=x;},state:x=>{current=x;},failRead:()=>{readFail=true;},failWrite:()=>{writeFail=true;}};
}
async function main(){let passed=0,failed=0;
 async function test(name,fn){try{await fn();passed++;}catch(error){failed++;print(name+': '+String(error));}}
 await test('not configured and no invocation cannot enable execution',async()=>{
  const f=fixture(),c=V4TaskFlow.createClient(f.send);await c.connect();check(!c.snapshot().canExecute,'execution without read');
  f.set({...view(),configured:false,stage:'not_configured',invocation_available:false,can_execute:false});
  const s=await c.readExecution();check(!s.canExecute&&s.executionMessage.includes('未配置'),'missing gate');
 });
 await test('finite execution sends only original handle and confirmation',async()=>{
  const f=fixture(),c=V4TaskFlow.createClient(f.send);await c.connect();check((await c.readExecution()).canExecute,'ready missing');
  const s=await c.executeFixture();check(s.execution.delivery.exported&&!s.execution.engineering_accepted&&!s.canExecute,'wrong completion');
  check(JSON.stringify(f.calls[2])===JSON.stringify({action:'execute-fixture',payload:{handle,confirm:true}}),'extra execution inputs');
  check(!s.canQuality,'stale flow still usable');await c.refresh();check(c.snapshot().flow.task_state==='submitted','original state not refreshed');
  check(f.calls.filter(x=>x.action==='execute-fixture').length===1,'unexpected execution replay');
 });
 await test('lost response preserves handle and locks execution after read reconciliation',async()=>{
  const f=fixture(),c=V4TaskFlow.createClient(f.send);await c.connect();await c.readExecution();f.failWrite();
  await c.executeFixture();check(c.snapshot().uncertain&&c.snapshot().flow.handle===handle,'original lost');
  await c.refresh();const s=await c.readExecution();check(s.uncertain&&!s.canExecute,'read unlocked unknown write');
  check(f.calls.filter(x=>x.action==='execute-fixture').length===1,'unknown replay');
 });
 await test('execution read failure clears stale permission without marking unknown write',async()=>{
  const f=fixture(),c=V4TaskFlow.createClient(f.send);await c.connect();await c.readExecution();f.failRead();const s=await c.readExecution();
  check(s.execution===null&&!s.canExecute&&!s.uncertain,'unsafe stale state');check(!s.executionMessage.includes('private'),'private error leaked');
 });
 await test('wrong task project handle or unreviewed accepted claim rejected',async()=>{
  for(const [key,value] of [['project_id','other'],['handle','0'.repeat(32)],['wp_id','other'],['engineering_accepted',true],
    ['provider_live',true],['execution_admission','admitted']]){
   const f=fixture(),c=V4TaskFlow.createClient(f.send);await c.connect();f.set({...view(),[key]:value});
   const s=await c.readExecution();check(s.execution===null&&!s.canExecute,'wrong identity/claim accepted');
  }
  const f=fixture(),c=V4TaskFlow.createClient(f.send);await c.connect();
  f.set({...view(),stage:'exported',delivery:{submitted:true,exported:true,sha256:digest},can_execute:true});
  check((await c.readExecution()).execution===null,'terminal export reenabled execution');
 });
 await test('original authorization receipt remains required despite configured callback',async()=>{
  for(const grant of [{...original.authorization,receipt_status:'absent'},{...original.authorization,current_state:'revoked'}]){
   const f=fixture();f.state({...original,authorization:grant});const c=V4TaskFlow.createClient(f.send);await c.connect();
   check(!(await c.readExecution()).canExecute,'configuration became authorization');
  }
 });
 await test('in-flight execution cannot be submitted twice',async()=>{
  const f=fixture();let resolve;const send=(action,payload)=>action==='execute-fixture'?new Promise(r=>{resolve=r;}):f.send(action,payload);
  const c=V4TaskFlow.createClient(send);await c.connect();await c.readExecution();const pending=c.executeFixture();
  // Public method returns a rejected Promise for a second attempt; no extra send.
  let rejected=false;try{await c.executeFixture();}catch(error){rejected=true;}check(rejected,'duplicate allowed');
  resolve({...view(),stage:'blocked',can_execute:false,reconciliation_required:true});await pending;
  check(!c.snapshot().canExecute,'blocked write enabled');
 });
 await test('DOM renders submitted export as unaccepted and disables repeated run',async()=>{
  class Element{constructor(){this.children=[];this.listeners={};this.disabled=false;this.value='';this._text='';}
   set textContent(v){this._text=String(v);this.children=[];}get textContent(){return this._text+this.children.map(x=>x.textContent).join('');}
   set innerHTML(v){throw Error('unsafe HTML');}get options(){return this.children;}get selectedOptions(){return this.children.filter(x=>x.selected);}
   replaceChildren(...x){this.children=x;}append(...x){this.children.push(...x);}addEventListener(n,f){this.listeners[n]=f;}
   fire(n){return this.listeners[n]({preventDefault:()=>{}});}}
  const ids=['flow-connection','flow-paths','flow-goal','flow-positive','flow-negative','flow-inputs','flow-preview','flow-register',
   'flow-authorize','flow-refresh','flow-message','flow-result','flow-form','flow-quality-refresh','flow-quality-message','flow-quality-result',
   'flow-execution-refresh','flow-execute','flow-execution-message','flow-execution-result'];
  const nodes=Object.fromEntries(ids.map(id=>{check(CONSOLE_HTML.includes('id="'+id+'"'),'missing markup');return [id,new Element()];}));
  globalThis.document={getElementById:id=>nodes[id],createElement:()=>new Element()};const f=fixture();
  await V4TaskFlow.bindTrustedAdapter(f.send);check(nodes['flow-execute'].disabled,'default active');
  await nodes['flow-execution-refresh'].fire('click');await nodes['flow-execute'].fire('click');
  check(nodes['flow-execution-result'].textContent.includes('工程验收未验收')&&nodes['flow-execute'].disabled,'false acceptance/repeat');
  check(nodes['flow-result'].textContent.includes('登记和批准本身不启动 Worker'),'scope confusion');
 });
 print(JSON.stringify({execution_checks:passed+failed,passed,failed,browser_layout_verified:false,real_runner_executed:false}));
 if(failed)quit(1);
}
main().catch(error=>{print(String(error));quit(1);});

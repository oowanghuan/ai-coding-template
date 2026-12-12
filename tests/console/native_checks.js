/* Prepared NOT_RUN: native client/DOM protocol with synthetic transport only.
 * No SSH, native process, real browser, provider or external oracle executes.
 * Collection/submission DTOs below are future transport fixtures, not proof that
 * the current backend has a live receipt producer or has run its six checks.
 */
'use strict';
load(CONSOLE_ROOT+'/task-flow.js');
load(CONSOLE_ROOT+'/local-bridge.js');
const copy=x=>JSON.parse(JSON.stringify(x));
function check(ok,message){if(!ok)throw Error(message);}
async function rejects(fn){let rejected=false;try{await fn();}catch(error){rejected=true;}check(rejected,'expected rejection');}
const handle='c'.repeat(32),hash='d'.repeat(64),profile='ubuntu-expense-summary/1';
const fixed={goal:'实现固定 expense_summary.py CSV 金额汇总程序',allowed_paths:['README.md','expense_summary.py','tests/test_expense_summary.py'],
 acceptance:{positive:['使用Decimal按分类与总额准确汇总并输出两位小数','支持中文、CRLF和只有表头的空表'],negative:['拒绝错误表头、空分类、NaN/Infinity/指数或超过两位小数的金额','失败不创建或覆盖输出且不修改输入CSV']}};
function flow(){return {format:'lite-console-flow/1',source:'native_task',task_profile:profile,project_id:'native-project',handle,wp_id:'WP-native',...copy(fixed),
 registration:{operation_id:'original-register',status:'committed'},authorization:{input_available:true,operation_id:'original-authorize',receipt_status:'committed',current_state:'granted',expires_at:'2099-12-31T00:00:00Z'},
 task_state:'planned',revision:5,consistency_error_count:0,reconciliation_required:false,writable_phase:'none',execution_admission:'not_checked',worker_execution_supported:false};}
function ready(){return {format:'lite-console-native/1',source:'native_task',task_profile:profile,project_id:'native-project',handle,wp_id:'WP-native',configured:true,
 operation_id:'native-original-operation',stage:'ready',can_execute:true,can_collect:false,reconciliation_required:false,invocation_available:true,execution_admission:'not_asserted',
 process:{state:'not_started',exit_code:null},delivery:{artifact:'expense_summary.py',observed:false,submitted:false,sha256:null},checks:{status:'missing',passed:0,total:0},engineering_accepted:false};}
function available(){return {...ready(),stage:'result_available',can_execute:false,can_collect:true,process:{state:'exited',exit_code:0}};}
function submitted(){return {...ready(),stage:'submitted',can_execute:false,can_collect:false,process:{state:'exited',exit_code:0},
 delivery:{artifact:'expense_summary.py',observed:true,submitted:true,sha256:hash},checks:{status:'passed',passed:6,total:6}};}
function fixture(){let current=flow(),native=ready(),fail=null;const calls=[];
 function describe(){return {format:'lite-console-flow/1',source:'native_task',task_profile:profile,project_id:'native-project',allowed_paths:fixed.allowed_paths.slice(),fixed_request:copy(fixed),handle:current?handle:null,flow:copy(current),worker_execution:false};}
 async function send(action,payload){calls.push({action,payload:copy(payload)});if(fail===action)throw Error('/private/credential/path');
  if(action==='describe')return describe();if(action==='status')return copy(current);
  if(action==='draft'){current={...flow(),registration:{operation_id:'original-register',status:'absent'},authorization:{input_available:false,operation_id:null,receipt_status:'absent',current_state:null,expires_at:null},task_state:null,writable_phase:'register'};return copy(current);}
  if(action==='native-status')return copy(native);
  if(action==='execute-native'){native={...ready(),stage:'running',can_execute:false,can_collect:true,process:{state:'running',exit_code:null}};return copy(native);}
  if(action==='collect-native'){native=submitted();current={...current,revision:9,task_state:'submitted'};return copy(native);}
  throw Error('unexpected request '+action);
 }
 return {send,calls,describe,setFlow:x=>{current=x;},setNative:x=>{native=x;},fail:x=>{fail=x;}};
}
let passed=0,failed=0;
async function test(name,fn){try{await fn();passed++;print('NATIVE PASS '+name);}catch(error){failed++;print('NATIVE FAIL '+name+': '+String(error));}}
async function connected(f=fixture()){const c=V4TaskFlow.createClient(f.send);await c.connect();return {f,c};}
async function main(){
 await test('native fixed draft is readonly and cannot inject a path or command',async()=>{
  const f=fixture();f.setFlow(null);const {c}=await connected(f);check(!c.snapshot().editable&&c.snapshot().canPreview,'fixed draft editing enabled');
  await rejects(()=>c.edit());for(const input of [{...fixed,goal:'other'},{...fixed,allowed_paths:['other.py']},{...fixed,command:'ssh host'},
   {...fixed,acceptance:{positive:['invented'],negative:['invented']}}])await rejects(()=>c.preview(input));
  check(f.calls.length===1,'untrusted input sent');await c.preview(fixed);
  check(JSON.stringify(f.calls[1])===JSON.stringify({action:'draft',payload:fixed}),'fixed request changed');
 });
 await test('native identity and task profile cannot be replaced by another source',async()=>{
  for(const change of [{source:'synthetic_fixture'},{task_profile:'other-profile'},{allowed_paths:['docs/welcome.md']}]){
   const f=fixture(),send=(action,payload)=>action==='describe'?Promise.resolve({...f.describe(),...change}):f.send(action,payload);
   const c=V4TaskFlow.createClient(send);await c.connect();check(c.snapshot().binding===null&&!c.snapshot().canReadNative,'wrong native binding adopted');
  }
 });
 await test('synthetic flow cannot read or execute native task',async()=>{
  let calls=0;const f={...flow(),source:'synthetic_fixture',goal:'Demo',allowed_paths:['docs/welcome.md']};delete f.task_profile;
  const c=V4TaskFlow.createClient(async()=>{calls++;return {format:'lite-console-flow/1',source:'synthetic_fixture',project_id:f.project_id,allowed_paths:f.allowed_paths,handle,flow:f,worker_execution:false};});
  await c.connect();await rejects(()=>c.readNative());await rejects(()=>c.executeNative());check(calls===1,'native action on synthetic');
 });
 await test('native task cannot use synthetic execution or quality entry',async()=>{
  const {f,c}=await connected();await rejects(()=>c.readExecution());await rejects(()=>c.executeFixture());await rejects(()=>c.readQuality());check(f.calls.length===1,'synthetic route leaked');
 });
 await test('unconfigured native entry remains disabled',async()=>{
  const {f,c}=await connected();f.setNative({...ready(),configured:false,operation_id:null,stage:'not_configured',can_execute:false,invocation_available:false});
  const s=await c.readNative();check(!s.canExecuteNative&&!s.canCollectNative&&s.nativeMessage.includes('未配置'),'default enabled');
 });
 await test('execute preserves original handle with no automatic collection or replay',async()=>{
  const {f,c}=await connected();check(!c.snapshot().canExecuteNative,'no native read');await c.readNative();check(c.snapshot().canExecuteNative,'ready disabled');
  await c.executeNative();check(JSON.stringify(f.calls.at(-1))===JSON.stringify({action:'execute-native',payload:{handle,confirm:true}}),'extra execution input');
  await c.refresh();f.setNative(ready());await c.readNative();check(!c.snapshot().canExecuteNative,'original request allowed twice');
  check(f.calls.filter(x=>x.action==='execute-native').length===1&&!f.calls.some(x=>x.action==='collect-native'),'automatic replay/collection');
 });
 await test('collection is explicit and passed checks do not imply engineering acceptance',async()=>{
  const {f,c}=await connected();f.setNative(available());await c.readNative();check(c.snapshot().canCollectNative,'result not collectable');
  const s=await c.collectNative();check(s.native.delivery.submitted&&s.native.checks.status==='passed'&&s.native.engineering_accepted===false,'false engineering completion');
  check(JSON.stringify(f.calls.at(-1))===JSON.stringify({action:'collect-native',payload:{handle,confirm:true}}),'extra collection fields');
  check(!s.canCollectNative&&!s.canExecuteNative&&!s.uncertain,'stale permission or false unknown');
 });
 await test('lost execute response stays locked after reads',async()=>{
  const {f,c}=await connected();await c.readNative();f.fail('execute-native');await c.executeNative();f.fail(null);
  await c.refresh();await c.readNative();check(c.snapshot().uncertain&&!c.snapshot().canExecuteNative&&!c.snapshot().canCollectNative,'read unlocked unknown write');
  check(c.snapshot().flow.handle===handle&&f.calls.filter(x=>x.action==='execute-native').length===1,'original identity/replay');
 });
 await test('lost collection response never auto collects or resets unknown',async()=>{
  const {f,c}=await connected();f.setNative(available());await c.readNative();f.fail('collect-native');await c.collectNative();f.fail(null);
  await c.refresh();await c.readNative();check(c.snapshot().uncertain&&!c.snapshot().canCollectNative,'collection unknown cleared');
  check(f.calls.filter(x=>x.action==='collect-native').length===1,'collection replay');
 });
 await test('read failure removes stale permission without leaking private diagnostics',async()=>{
  const {f,c}=await connected();await c.readNative();f.fail('native-status');const s=await c.readNative();
  check(s.native===null&&!s.canExecuteNative&&!s.uncertain&&!s.nativeMessage.includes('/private/'),'read failure misclassified');
 });
 await test('expired revoked or absent finite authorization cannot enable native execution',async()=>{
  for(const change of [{expires_at:'2000-01-01T00:00:00Z'},{current_state:'revoked'},{receipt_status:'absent'},{expires_at:'invalid'}]){
   const f=fixture();f.setFlow({...flow(),authorization:{...flow().authorization,...change}});const {c}=await connected(f);await c.readNative();
   check(!c.snapshot().canExecuteNative,'invalid original approval accepted');
  }
 });
 await test('concurrent native execution cannot send twice',async()=>{
  const f=fixture();let resolve,sends=0;const c=V4TaskFlow.createClient((action,payload)=>action==='execute-native'?(sends++,new Promise(r=>{resolve=r;})):f.send(action,payload));
  await c.connect();await c.readNative();const pending=c.executeNative();await rejects(()=>c.executeNative());await rejects(()=>c.collectNative());
  resolve({...ready(),stage:'running',can_execute:false,can_collect:true,process:{state:'running',exit_code:null}});await pending;check(sends===1,'double native submit');
 });
 await test('restart observes original execution and never dispatches automatically',async()=>{
  const f=fixture();f.setNative(available());const {c}=await connected(f);await c.readNative();const s=c.snapshot();
  check(s.native.operation_id==='native-original-operation'&&!s.canExecuteNative&&s.canCollectNative,'restart state lost');
  check(f.calls.map(x=>x.action).join(',')==='describe,native-status','restart mutated');
 });
 await test('native DTO rejects identity substitution excess fields and fabricated acceptance',async()=>{
  for(const change of [{source:'synthetic_fixture'},{project_id:'another'},{handle:'0'.repeat(32)},{wp_id:'other'},{task_profile:'other'},
   {engineering_accepted:true},{execution_admission:'admitted'},{credential_ref:'private'},{checks:{status:'passed',passed:0,total:0}},{checks:{status:'passed',passed:12,total:12}},
   {delivery:{artifact:'other.py',observed:false,submitted:false,sha256:null}}]){
   const {f,c}=await connected();f.setNative({...ready(),...change});const s=await c.readNative();check(s.native===null&&!s.canExecuteNative,'malformed native view accepted');
  }
 });
 await test('unknown result cannot advertise run or collection permission',async()=>{
  const {f,c}=await connected();const blocked={...ready(),stage:'blocked',can_execute:false,can_collect:false,reconciliation_required:true,process:{state:'unknown',exit_code:null}};
  f.setNative(blocked);check((await c.readNative()).native!==null,'unknown record hidden');check(!c.snapshot().canExecuteNative&&!c.snapshot().canCollectNative,'unknown enabled');
  f.setNative({...blocked,can_collect:true});check((await c.readNative()).native===null,'unknown permission accepted');
 });
 await test('same handle cannot switch original native operation',async()=>{
  const {f,c}=await connected();await c.readNative();f.setNative({...ready(),operation_id:'replacement-operation'});
  check((await c.readNative()).native===null,'operation replaced');
 });
 await test('recovered running or exited operation cannot regress to ready and execute',async()=>{
  for(const observed of [{...ready(),stage:'running',can_execute:false,can_collect:true,process:{state:'running',exit_code:null}},available()]){
   const {f,c}=await connected();f.setNative(observed);await c.readNative();await c.refresh();f.setNative(ready());
   const s=await c.readNative();check(s.native===null&&!s.canExecuteNative,'recovered operation reenabled');
   await rejects(()=>c.executeNative());check(!f.calls.some(x=>x.action==='execute-native'),'recovery redispatched');
  }
 });
 await test('observed artifact and original process exit cannot be replaced or forgotten',async()=>{
  for(const changed of [{...submitted(),delivery:{...submitted().delivery,sha256:'e'.repeat(64)}},
   {...available()}, {...submitted(),delivery:{...submitted().delivery,submitted:false}},
   {...submitted(),process:{state:'exited',exit_code:1}}]){
   const {f,c}=await connected();f.setNative(submitted());await c.readNative();f.setNative(changed);
   const s=await c.readNative();check(s.native===null&&!s.canCollectNative&&!s.canExecuteNative,'original result changed');
  }
 });
 await test('bridge permits only explicit native actions without remote inputs or retries',async()=>{
  const saved={AbortController:globalThis.AbortController,setTimeout:globalThis.setTimeout,clearTimeout:globalThis.clearTimeout,TextDecoder:globalThis.TextDecoder};
  let next=0;const timers=new Set(),calls=[];
  globalThis.AbortController=class{constructor(){this.signal={};}abort(){}};
  globalThis.setTimeout=()=>{timers.add(++next);return next;};globalThis.clearTimeout=id=>timers.delete(id);
  globalThis.TextDecoder=class{decode(bytes){return Array.from(bytes,x=>String.fromCharCode(x)).join('');}};
  try{
   const bytes=Uint8Array.from(Array.from('{"ok":true,"result":{}}',x=>x.charCodeAt(0)));
   const sender=V4LocalBridge.createSender(async(url,options)=>{calls.push({url,body:JSON.parse(options.body)});let read=false;
    return {status:200,redirected:false,headers:{get:key=>key==='Content-Type'?'application/json':String(bytes.length)},
     body:{getReader:()=>({read:async()=>read?{done:true}:(read=true,{done:false,value:bytes}),cancel:async()=>{},releaseLock:()=>{}})}};
   },'http://127.0.0.1:18743','a'.repeat(64));
   for(const action of ['native-status','execute-native','collect-native']){
    const payload=action==='native-status'?{handle}:{handle,confirm:true};await sender(action,payload);
    check(JSON.stringify(calls.at(-1).body)===JSON.stringify({action,payload}),'native bridge request changed');
   }
   await rejects(()=>sender('ssh',{command:'anything'}));check(calls.length===3&&timers.size===0,'extra request or timer leak');
  }finally{for(const key of Object.keys(saved)){if(saved[key]===undefined)delete globalThis[key];else globalThis[key]=saved[key];}}
 });
 await test('native DOM keeps fixed form and source distinction with no HTML interpretation',async()=>{
  class Element{constructor(){this.children=[];this.listeners={};this.disabled=false;this.hidden=false;this.value='';this._text='';}
   set textContent(x){this._text=String(x);this.children=[];}get textContent(){return this._text+this.children.map(x=>x.textContent).join('');}
   set innerHTML(x){throw Error('HTML injection');}get options(){return this.children;}get selectedOptions(){return this.children.filter(x=>x.selected);}
   replaceChildren(...x){this.children=x;}append(...x){this.children.push(...x);}addEventListener(k,fn){this.listeners[k]=fn;}fire(k){return this.listeners[k]({preventDefault:()=>{}});}}
  const ids=['flow-connection','flow-paths','flow-goal','flow-positive','flow-negative','flow-inputs','flow-preview','flow-register','flow-authorize','flow-refresh','flow-message','flow-result','flow-form',
   'flow-quality-refresh','flow-quality-message','flow-quality-result','flow-execution-refresh','flow-execute','flow-execution-message','flow-execution-result',
   'flow-native-refresh','flow-native-execute','flow-native-collect','flow-native-message','flow-native-result','flow-fixture-section','flow-quality-section'];
  const nodes=Object.fromEntries(ids.map(id=>{check(CONSOLE_HTML.includes('id="'+id+'"'),'markup missing');return [id,new Element()];}));
  globalThis.document={getElementById:id=>nodes[id],createElement:()=>new Element()};const f=fixture();f.setNative(submitted());await V4TaskFlow.bindTrustedAdapter(f.send);
  check(nodes['flow-inputs'].disabled&&nodes['flow-fixture-section'].hidden&&nodes['flow-quality-section'].hidden&&nodes['flow-execute'].hidden&&nodes['flow-execution-refresh'].hidden,'wrong form/source');
  await nodes['flow-native-refresh'].fire('click');const text=nodes['flow-native-result'].textContent;
  check(text.includes('native-original-operation')&&text.includes('原生任务')&&text.includes('外部记录报告通过')&&text.includes('尚未独立验收'),'record/verification conflated');
  check(nodes['flow-native-execute'].disabled&&nodes['flow-native-collect'].disabled,'terminal task reenabled');
 });
 print(JSON.stringify({native_checks:passed+failed,passed,failed,real_native_execution:false,real_browser_execution:false,engineering_accepted:false}));
 if(failed)quit(1);
}
main().catch(error=>{print(String(error));quit(1);});

/* Prepared NOT_RUN: finite checker UI, synthetic transport only; no real checker/browser. */
'use strict';
load(CONSOLE_ROOT+'/task-flow.js');
const clone=x=>JSON.parse(JSON.stringify(x));
const handle='c'.repeat(32),profile='ubuntu-expense-summary/1';
const request={goal:'实现固定 expense_summary.py CSV 金额汇总程序',allowed_paths:['README.md','expense_summary.py','tests/test_expense_summary.py'],
 acceptance:{positive:['使用Decimal按分类与总额准确汇总并输出两位小数','支持中文、CRLF和只有表头的空表'],
 negative:['拒绝错误表头、空分类、NaN/Infinity/指数或超过两位小数的金额','失败不创建或覆盖输出且不修改输入CSV']}};
function flow(){return {format:'lite-console-flow/1',source:'native_task',task_profile:profile,project_id:'project',handle,wp_id:'WP-task',...clone(request),
 registration:{operation_id:'register',status:'committed'},authorization:{input_available:true,operation_id:'authorize',receipt_status:'committed',current_state:'granted',expires_at:'2099-01-01T00:00:00Z'},
 task_state:'paused',revision:8,consistency_error_count:0,reconciliation_required:false,writable_phase:'none',execution_admission:'not_checked',worker_execution_supported:false};}
function ready(){return {format:'lite-console-native/1',source:'native_task',task_profile:profile,project_id:'project',handle,wp_id:'WP-task',operation_id:'original-launch',
 configured:true,stage:'completion_ready',can_execute:false,can_collect:true,reconciliation_required:true,invocation_available:true,execution_admission:'not_asserted',
 process:{state:'exited',exit_code:0},delivery:{artifact:'expense_summary.py',observed:true,submitted:false,sha256:'d'.repeat(64)},
 checks:{status:'passed',passed:6,total:6},engineering_accepted:false};}
function fixture(){let current=flow(),native=checkingReady(),fail=false;const calls=[];
 async function send(action,payload){calls.push({action,payload:clone(payload)});
  if(action==='describe')return {format:'lite-console-flow/1',source:'native_task',task_profile:profile,project_id:'project',allowed_paths:request.allowed_paths,fixed_request:clone(request),handle,flow:clone(current),worker_execution:false};
  if(action==='status')return clone(current);
  if(action==='native-status')return clone(native);
  if(action==='collect-native'){if(fail)throw Error('lost original response');native=native.stage==='check_ready'?{...checkingReady(),stage:'checking',can_collect:false}:{...ready(),stage:'submitted',can_collect:false,reconciliation_required:false,delivery:{...ready().delivery,submitted:true}};return clone(native);}
  throw Error('unexpected '+action);
 }
 return {send,calls,setNative:x=>{native=x;},setFlow:x=>{current=x;},fail:()=>{fail=true;}};
}
function check(value,message){if(!value)throw Error(message);}
let passed=0,failed=0;
async function test(name,fn){try{await fn();passed++;print('CHECK DRIVER PASS '+name);}catch(e){failed++;print('CHECK DRIVER FAIL '+name+': '+String(e));}}
async function client(f){const c=V4TaskFlow.createClient(f.send);await c.connect();await c.readNative();return c;}
function checkingReady(){return {...ready(),stage:'check_ready',delivery:{...ready().delivery,observed:false,sha256:null},checks:{status:'missing',passed:0,total:0}};}
async function main(){
 await test('first confirmation starts checking and second confirmation submits original task',async()=>{
  const f=fixture(),c=await client(f);check(c.snapshot().canCollectNative,'check disabled');
  await c.collectNative();check(c.snapshot().native.stage==='checking'&&!c.snapshot().canCollectNative,'not checking');
  check(f.calls.filter(x=>x.action==='collect-native').length===1,'extra action');
  await c.refresh();await c.readNative();check(!c.snapshot().canCollectNative,'checking enabled');
  f.setNative(ready());await c.readNative();check(c.snapshot().canCollectNative,'completion unavailable');
  await c.collectNative();check(c.snapshot().native.delivery.submitted&&!c.snapshot().native.engineering_accepted,'false acceptance');
  const writes=f.calls.filter(x=>x.action==='collect-native');check(writes.length===2,'not two explicit actions');
  check(writes.every(x=>JSON.stringify(x.payload)===JSON.stringify({handle,confirm:true})),'browser supplied inputs');
 });
 await test('checking refresh never dispatches or duplicates a checker',async()=>{
  const f=fixture();f.setNative({...checkingReady(),stage:'checking',can_collect:false});const c=await client(f);
  for(let i=0;i<3;i++){await c.refresh();await c.readNative();}
  check(!c.snapshot().canCollectNative&&!c.snapshot().canExecuteNative,'write allowed while checking');
  check(!f.calls.some(x=>x.action==='collect-native'||x.action==='execute-native'),'read made effects');
 });
 await test('unresolved read does not clear original lost confirmation',async()=>{
  const f=fixture(),c=await client(f);f.fail();await c.collectNative();f.setNative(ready());await c.refresh();await c.readNative();
  check(c.snapshot().uncertain&&!c.snapshot().canCollectNative,'response loss unlocked');
  check(f.calls.filter(x=>x.action==='collect-native').length===1,'retried');
 });
 await test('checking cannot claim completion or grant actions',async()=>{
  for(const change of [{can_collect:true},{can_execute:true},{reconciliation_required:false},
   {process:{state:'running',exit_code:null}},{checks:{status:'passed',passed:6,total:6}},
   {delivery:{...ready().delivery,submitted:true}}]){
   const f=fixture();f.setNative({...checkingReady(),stage:'checking',can_collect:false,...change});const c=await client(f);
   check(c.snapshot().native===null&&!c.snapshot().canCollectNative,'invalid checking accepted');
  }
 });
 await test('expired or revoked original grant does not allow new check confirmation',async()=>{
  for(const change of [{expires_at:'2000-01-01T00:00:00Z'},{current_state:'revoked'}]){
   const f=fixture();f.setFlow({...flow(),authorization:{...flow().authorization,...change}});const c=await client(f);
   check(!c.snapshot().canCollectNative,'grant bypassed');
   let refused=false;try{await c.collectNative();}catch(e){refused=true;}check(refused,'effect sent');
   check(!f.calls.some(x=>x.action==='collect-native'),'unexpected write');
  }
 });
 await test('flow uncertainty remains independent of checker status',async()=>{
  const f=fixture();f.setFlow({...flow(),reconciliation_required:true});const c=await client(f);
  check(!c.snapshot().canCollectNative,'flow lock bypassed');
 });
 await test('restart checking keeps original operation and cannot become new launch',async()=>{
  const f=fixture();f.setNative({...checkingReady(),stage:'checking',can_collect:false});const c=await client(f);
  f.setNative({...checkingReady(),operation_id:'replacement'});await c.readNative();
  check(c.snapshot().native===null&&!c.snapshot().canExecuteNative&&!c.snapshot().canCollectNative,'operation replaced');
 });
 await test('missing transport never configures checker capability',async()=>{
  const c=V4TaskFlow.createClient(async()=>{throw Error('offline');});await c.connect();
  check(!c.snapshot().canCollectNative&&!c.snapshot().canExecuteNative,'offline executable');
 });
 print(JSON.stringify({native_check_driver_checks:passed+failed,passed,failed,real_native_execution:false,real_browser_execution:false,engineering_accepted:false}));
 if(failed)quit(1);
}
main().catch(e=>{print(String(e));quit(1);});

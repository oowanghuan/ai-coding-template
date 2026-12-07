/* Prepared NOT_RUN; isolated JS context, synthetic transport only. */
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
function fixture(){let current=flow(),native=ready(),fail=false;const calls=[];
 async function send(action,payload){calls.push({action,payload:clone(payload)});
  if(action==='describe')return {format:'lite-console-flow/1',source:'native_task',task_profile:profile,project_id:'project',allowed_paths:request.allowed_paths,fixed_request:clone(request),handle,flow:clone(current),worker_execution:false};
  if(action==='status')return clone(current);
  if(action==='native-status')return clone(native);
  if(action==='collect-native'){if(fail)throw Error('lost original response');native={...ready(),stage:'submitted',can_collect:false,reconciliation_required:false,delivery:{...ready().delivery,submitted:true}};return clone(native);}
  throw Error('unexpected '+action);
 }
 return {send,calls,setNative:x=>{native=x;},setFlow:x=>{current=x;},fail:()=>{fail=true;}};
}
function check(value,message){if(!value)throw Error(message);}
let passed=0,failed=0;
async function test(name,fn){try{await fn();passed++;print('COMPLETION PASS '+name);}catch(e){failed++;print('COMPLETION FAIL '+name+': '+String(e));}}
async function client(f){const c=V4TaskFlow.createClient(f.send);await c.connect();await c.readNative();return c;}
async function main(){
 await test('exact completion request preserves unresolved source and original handle',async()=>{
  const f=fixture(),c=await client(f);check(c.snapshot().canCollectNative&&!c.snapshot().canExecuteNative,'wrong actions');
  check(c.snapshot().native.reconciliation_required&&c.snapshot().nativeMessage.includes('尚未证明停止'),'false source resolution');
  await c.collectNative();check(JSON.stringify(f.calls.at(-1))===JSON.stringify({action:'collect-native',payload:{handle,confirm:true}}),'new inputs');
  check(c.snapshot().native.delivery.submitted&&!c.snapshot().native.engineering_accepted,'false acceptance');
 });
 await test('other unknown stages remain disabled',async()=>{
  for(const stage of ['blocked','result_available','running','observed']){
   const f=fixture();f.setNative({...ready(),stage});const c=await client(f);
   check(!c.snapshot().canCollectNative&&c.snapshot().native===null,'unknown widened '+stage);
  }
 });
 await test('each completion prerequisite must be exact',async()=>{
  for(const change of [{process:{state:'exited',exit_code:1}},{process:{state:'unknown',exit_code:null}},
   {checks:{status:'failed',passed:5,total:6}},{checks:{status:'passed',passed:0,total:0}},
   {reconciliation_required:false},{can_execute:true},{invocation_available:false},
   {delivery:{...ready().delivery,observed:false,sha256:null}}]){
   const f=fixture();f.setNative({...ready(),...change});const c=await client(f);
   check(!c.snapshot().canCollectNative&&c.snapshot().native===null,'invalid completion admitted');
  }
 });
 await test('original flow reconciliation and consistency locks remain',async()=>{
  for(const change of [{reconciliation_required:true},{consistency_error_count:1}]){
   const f=fixture();f.setFlow({...flow(),...change});const c=await client(f);
   check(!c.snapshot().canCollectNative,'flow lock bypassed');
   let denied=false;try{await c.collectNative();}catch(e){denied=true;}check(denied,'mutation sent');
   check(!f.calls.some(x=>x.action==='collect-native'),'write under flow lock');
  }
 });
 await test('lost collection remains sticky despite completion ready reads',async()=>{
  const f=fixture(),c=await client(f);f.fail();await c.collectNative();await c.refresh();await c.readNative();
  check(c.snapshot().uncertain&&!c.snapshot().canCollectNative,'lost response unlocked');
  check(f.calls.filter(x=>x.action==='collect-native').length===1,'duplicate collect');
 });
 await test('completion cannot replace original operation or observed artifact',async()=>{
  for(const change of [{operation_id:'other-launch'},{delivery:{...ready().delivery,sha256:'e'.repeat(64)}}]){
   const f=fixture(),c=await client(f);f.setNative({...ready(),...change});await c.readNative();
   check(c.snapshot().native===null&&!c.snapshot().canCollectNative,'identity swapped');
  }
 });
 print(JSON.stringify({native_completion_checks:passed+failed,passed,failed,real_native_execution:false,real_browser_execution:false,engineering_accepted:false}));
 if(failed)quit(1);
}
main().catch(e=>{print(String(e));quit(1);});

/* Prepared only: original client quality reads and DOM labels. NOT RUN. */
'use strict';
load(CONSOLE_ROOT+'/task-flow.js');
const clone=x=>JSON.parse(JSON.stringify(x));
function check(ok,message){if(!ok)throw Error(message);}
const handle='a'.repeat(32);
const task={format:'lite-console-flow/1',source:'synthetic_fixture',project_id:'synthetic-project',handle,wp_id:'WP-Q',
  goal:'Document the feature',allowed_paths:['docs/welcome.md'],acceptance:{positive:['Example'],negative:['No unrelated edits']},
  registration:{operation_id:'console:register',status:'committed'},
  authorization:{input_available:true,operation_id:'console:grant',receipt_status:'absent',current_state:null,expires_at:null},
  task_state:'planned',revision:7,consistency_error_count:0,reconciliation_required:false,writable_phase:'authorize',
  execution_admission:'not_checked',worker_execution_supported:false};
const description={format:'lite-console-flow/1',source:'synthetic_fixture',project_id:task.project_id,allowed_paths:task.allowed_paths,
  handle,flow:task,worker_execution:false};
function quality(){return {format:'lite-console-quality/1',source:'synthetic_fixture',project_id:task.project_id,wp_id:task.wp_id,
  registration_operation_id:task.registration.operation_id,submit_operation_id:null,task_revision:0,store_task_state:'planned',
  stages:Object.fromEntries(['export','capsule','plan','collector','gate'].map(x=>[x,{state:'missing',reported_status:null,verified:false,reasons:['artifact_not_provided']}])),
  counts:null,engineering_acceptance:'not_verified',authority_written:false,provider_live:false};}
function fixture(){let view=quality(),failure=false,mutationFailure=false;const calls=[];
  async function send(action,payload){calls.push({action,payload:clone(payload)});
    if(action==='describe')return clone(description);
    if(action==='status')return clone(task);
    if(action==='authorize'&&mutationFailure)throw Error('lost response');
    if(action==='quality-status'){if(failure)throw Error('private path must not leak');return clone(view);}
    throw Error('unexpected request');
  }
  return {send,calls,set:x=>{view=x;},fail:()=>{failure=true;},failMutation:()=>{mutationFailure=true;}};
}
async function main(){let passed=0,failed=0;
  async function test(name,fn){try{await fn();passed++;}catch(error){failed++;print(name+': '+String(error));}}
  await test('missing is not zero or accepted and reads original handle',async()=>{
    const f=fixture(),c=V4TaskFlow.createClient(f.send);await c.connect();const before=c.snapshot().flow;
    const s=await c.readQuality();check(s.quality.counts===null&&s.quality.engineering_acceptance==='not_verified','invented result');
    check(JSON.stringify(before)===JSON.stringify(s.flow),'quality changed task');
    check(JSON.stringify(f.calls[1])===JSON.stringify({action:'quality-status',payload:{handle}}),'privileged request');
    check(s.quality.task_revision!==s.flow.revision,'fixture must distinguish WP and Store revision');
  });
  await test('wrong task original operation or promoted acceptance rejected',async()=>{
    for(const [key,value] of [['project_id','other'],['wp_id','other'],['registration_operation_id','other'],
      ['engineering_acceptance','accepted'],['authority_written',true],['provider_live',true]]){
      const f=fixture(),c=V4TaskFlow.createClient(f.send);await c.connect();f.set({...quality(),[key]:value});
      check((await c.readQuality()).quality===null,'wrong identity/acceptance accepted: '+key);
    }
  });
  await test('unknown collector and passed gate both remain unverified',async()=>{
    const f=fixture(),c=V4TaskFlow.createClient(f.send);await c.connect();const q=quality();
    q.stages.collector={state:'unknown',reported_status:'unknown',verified:false,reasons:['collector_outcome_unknown']};
    q.stages.gate={state:'recorded',reported_status:'passed',verified:false,reasons:['gate_not_rerun']};f.set(q);
    const s=await c.readQuality();check(s.quality.stages.collector.state==='unknown'&&s.quality.stages.gate.verified===false,'overstated result');
  });
  await test('quality failure clears stale quality without changing write outcome',async()=>{
    const f=fixture(),c=V4TaskFlow.createClient(f.send);await c.connect();await c.readQuality();f.fail();const s=await c.readQuality();
    check(s.quality===null&&!s.uncertain&&s.canAuthorize,'read poisoned mutation state');
    check(!s.qualityMessage.includes('private path'),'private error leaked');
    check(f.calls.length===3,'unexpected retry');
  });
  await test('quality read cannot clear earlier mutation uncertainty',async()=>{
    const f=fixture(),c=V4TaskFlow.createClient(f.send);await c.connect();f.failMutation();await c.authorize();await c.refresh();
    const s=await c.readQuality();check(s.uncertain&&!s.canAuthorize,'quality unlocked unknown mutation');
    check(f.calls.filter(x=>x.action==='authorize').length===1,'mutation replayed');
  });
  await test('task refresh clears previous quality observation',async()=>{
    const f=fixture(),c=V4TaskFlow.createClient(f.send);await c.connect();await c.readQuality();
    check((await c.refresh()).quality===null,'stale quality persisted through refresh');
  });
  await test('raw diagnostics verified flags and malformed counts rejected',async()=>{
    const variants=[];let q=quality();q.stages.gate.verified=true;variants.push(q);
    q=quality();q.stages.gate.reasons=['/private/path'];variants.push(q);
    q=quality();q.counts={passed:1,failed:0,skipped:0,not_run:-1};variants.push(q);
    q=quality();q.path='/private/path';variants.push(q);
    for(const value of variants){const f=fixture(),c=V4TaskFlow.createClient(f.send);await c.connect();f.set(value);
      check((await c.readQuality()).quality===null,'untrusted output displayed');}
  });
  await test('DOM passed report explicitly remains unverified with unknown collector',async()=>{
    class Element{constructor(){this.children=[];this.listeners={};this.disabled=false;this.value='';this._text='';}
      set textContent(v){this._text=String(v);this.children=[];}get textContent(){return this._text+this.children.map(x=>x.textContent).join('');}
      set innerHTML(v){throw Error('unsafe HTML');}get options(){return this.children;}get selectedOptions(){return this.children.filter(x=>x.selected);}
      replaceChildren(...x){this.children=x;}append(...x){this.children.push(...x);}addEventListener(n,f){this.listeners[n]=f;}
      fire(n){return this.listeners[n]({preventDefault:()=>{}});}}
    const ids=['flow-connection','flow-paths','flow-goal','flow-positive','flow-negative','flow-inputs','flow-preview','flow-register',
      'flow-authorize','flow-refresh','flow-message','flow-result','flow-form','flow-quality-refresh','flow-quality-message','flow-quality-result','flow-execution-refresh','flow-execute','flow-execution-message','flow-execution-result'];
    const nodes=Object.fromEntries(ids.map(id=>{check(CONSOLE_HTML.includes('id="'+id+'"'),'missing element');return [id,new Element()];}));
    globalThis.document={getElementById:id=>nodes[id],createElement:()=>new Element()};
    const f=fixture(),q=quality();q.stages.gate={state:'recorded',reported_status:'passed',verified:false,reasons:['gate_not_rerun']};
    q.stages.collector={state:'unknown',reported_status:'unknown',verified:false,reasons:['collector_outcome_unknown']};f.set(q);
    await V4TaskFlow.bindTrustedAdapter(f.send);await nodes['flow-quality-refresh'].fire('click');
    const displayed=nodes['flow-quality-result'].textContent;
    check(displayed.includes('报告记载：通过（未独立核验）')&&displayed.includes('检查结果未知')&&displayed.includes('工程验收未独立核验'),'misleading acceptance');
    check(!displayed.includes('验收完成')&&f.calls.length===2,'unexpected execution');
  });
  print(JSON.stringify({quality_checks:passed+failed,passed,failed,browser_layout_verified:false,real_store_transport:false}));
  if(failed)quit(1);
}
main().catch(error=>{print(String(error));quit(1);});

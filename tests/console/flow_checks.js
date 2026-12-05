/* Prepared behavioral cases, NOT executed on the unadmitted M5 boundary.
 * Callback fixtures test the client contract, not browser/HTTP/real Store wiring.
 */
'use strict';
load(CONSOLE_ROOT+'/task-flow.js');
const duplicate=value=>JSON.parse(JSON.stringify(value));
function check(ok,message){if(!ok)throw Error(message);}
function rejects(fn){let caught=false;try{fn();}catch(error){caught=true;}check(caught,'expected rejection');}
const h='a'.repeat(32),project='fixed-synthetic-project';
const input={goal:'Describe feature',allowed_paths:['docs/welcome.md'],acceptance:{positive:['Includes example'],negative:['Rejects unrelated edit']}};
function state(overrides={}){
  return Object.assign({format:'lite-console-flow/1',source:'synthetic_fixture',project_id:project,handle:h,wp_id:'WP-DOC-test',
    ...duplicate(input),registration:{operation_id:'console:fixed:register',status:'absent'},
    authorization:{input_available:false,operation_id:null,receipt_status:'absent',current_state:null,expires_at:null},
    task_state:null,revision:1,consistency_error_count:0,reconciliation_required:false,writable_phase:'register',
    execution_admission:'not_checked',worker_execution_supported:false},overrides);
}
function description(flow=null){return {format:'lite-console-flow/1',source:'synthetic_fixture',project_id:project,allowed_paths:input.allowed_paths.slice(),handle:flow?flow.handle:null,flow,worker_execution:false};}
function fake(){
  const calls=[];let current=null,override=null;
  const send=async(action,payload)=>{
    calls.push({action,payload:duplicate(payload)});
    if(override)return override(action,payload);
    if(action==='describe')return description(current);
    if(action==='draft'){current=state({...duplicate(payload),handle:current?'b'.repeat(32):h});}
    if(action==='register'){current=state({...current,registration:{operation_id:'console:fixed:register',status:'committed'},task_state:'planned',revision:2,writable_phase:'none'});}
    if(action==='authorize'){current=state({...current,registration:{operation_id:'console:fixed:register',status:'committed'},authorization:{input_available:true,operation_id:'original-approved-op',receipt_status:'committed',current_state:'granted',expires_at:'2026-12-05T00:00:00Z'},task_state:'planned',revision:3,writable_phase:'none'});}
    return duplicate(current);
  };
  return {calls,send,set:value=>{current=value;},intercept:fn=>{override=fn;}};
}
let passed=0,failed=0;
async function test(name,fn){try{await fn();passed++;print('FLOW PASS '+name);}catch(error){failed++;print('FLOW FAIL '+name+': '+error.message);}}
async function ready(){const f=fake(),c=V4TaskFlow.createClient(f.send);await c.connect();await c.preview(input);return {f,c};}
async function main(){
  await test('disconnected client rejects writes and sends nothing',async()=>{
    const f=fake(),c=V4TaskFlow.createClient(f.send);rejects(()=>c.preview(input));rejects(()=>c.register());rejects(()=>c.authorize());
    check(f.calls.length===0&&!c.snapshot().canRefresh,'default detached');
  });
  await test('browser request cannot add actor path command or authorization fields',async()=>{
    const {f,c}=await ready();const before=f.calls.length;
    for(const key of ['actor','root','command','decision_ref','signature'])rejects(()=>c.preview({...input,[key]:'injected'}));
    rejects(()=>c.preview({...input,allowed_paths:['/Users/host/secret']}));
    check(f.calls.length===before,'untrusted field reached adapter');
  });
  await test('edit invalidates registration until a replacement preview',async()=>{
    const {f,c}=await ready();c.edit();rejects(()=>c.register());
    await c.preview({...input,goal:'Revised goal'});await c.register();
    check(f.calls.at(-1).payload.handle==='b'.repeat(32)&&f.calls.at(-1).payload.confirm===true,'old handle used');
    check(!c.snapshot().editable&&!c.snapshot().canAuthorize,'registration neither editable nor approval');
  });
  await test('normalization matches intake and rejects duplicate criteria before send',async()=>{
    const {f,c}=await ready();await c.preview({...input,goal:'  Describe feature  '});
    check(f.calls.at(-1).payload.goal===input.goal,'normalization');const count=f.calls.length;
    rejects(()=>c.preview({...input,acceptance:{positive:['x',' x '],negative:['n']}}));check(f.calls.length===count,'duplicate criteria sent');
  });
  await test('preview accepts reordered acceptance object keys without an unknown outcome',async()=>{
    const f=fake(),c=V4TaskFlow.createClient(f.send);await c.connect();
    f.intercept((action,payload)=>{
      check(action==='draft','unexpected request');
      return state({...payload,acceptance:{negative:payload.acceptance.negative.slice(),positive:payload.acceptance.positive.slice()}});
    });
    await c.preview(input);const observed=c.snapshot();
    check(observed.flow&&observed.flow.handle===h&&observed.canRegister&&!observed.uncertain,'equivalent preview locked');
    check(f.calls.length===2&&f.calls[1].action==='draft','unexpected replay');
  });
  await test('status accepts reordered acceptance object keys while preserving the original task',async()=>{
    const {f,c}=await ready();
    f.intercept((action,payload)=>{
      check(action==='status'&&payload.handle===h,'not original status');
      return state({acceptance:{negative:input.acceptance.negative.slice(),positive:input.acceptance.positive.slice()}});
    });
    await c.refresh();const observed=c.snapshot();
    check(observed.canRegister&&!observed.uncertain&&observed.flow.handle===h,'equivalent read locked');
    check(f.calls.filter(x=>x.action==='draft').length===1,'read produced another draft');
  });
  for(const action of ['draft','status'])await test(action+' still rejects changed criterion content length order and polarity',async()=>{
    const request={...duplicate(input),acceptance:{positive:['positive one','positive two'],negative:['negative one','negative two']}};
    const altered=[];
    for(const key of ['positive','negative']){
      for(const values of [['changed',...request.acceptance[key].slice(1)],request.acceptance[key].slice(0,1),[...request.acceptance[key],'extra'],request.acceptance[key].slice().reverse()])
        altered.push({...duplicate(request.acceptance),[key]:values});
    }
    altered.push({positive:request.acceptance.negative.slice(),negative:request.acceptance.positive.slice()});
    for(const acceptance of altered){
      const f=fake(),c=V4TaskFlow.createClient(f.send);await c.connect();
      if(action==='status')await c.preview(request);
      f.intercept((received)=>{check(received===action,'unexpected operation');return state({...duplicate(request),acceptance});});
      if(action==='draft')await c.preview(request);else await c.refresh();
      const observed=c.snapshot();check(!observed.canRegister&&!observed.canAuthorize&&!observed.canPreview,'changed criterion accepted');
      check(observed.uncertain===(action==='draft'),'unknown mutation versus failed read distinction');
      if(action==='draft')check(observed.flow===null,'rejected preview adopted');
      else check(JSON.stringify(observed.flow.acceptance)===JSON.stringify(request.acceptance),'original criteria overwritten');
      check(f.calls.filter(x=>x.action==='draft').length===1,'automatic re-preview');
    }
  });
  await test('double click and edit while a mutation is pending cannot send again',async()=>{
    const {f,c}=await ready();let release;f.intercept(()=>new Promise(resolve=>{release=resolve;}));
    const pending=c.register();rejects(()=>c.register());rejects(()=>c.edit());rejects(()=>c.preview(input));
    check(f.calls.filter(x=>x.action==='register').length===1,'duplicate sent');
    release(state({registration:{operation_id:'console:fixed:register',status:'committed'},writable_phase:'none',task_state:'planned',revision:2}));await pending;
  });
  await test('unknown registration remains read-only even after receipt observation',async()=>{
    const {f,c}=await ready();f.intercept(()=>{throw Error('PRIVATE_HOST_PATH');});await c.register();
    check(c.snapshot().uncertain&&!c.snapshot().message.includes('PRIVATE_HOST_PATH'),'unknown/error leak');
    f.intercept(null);f.set(state({registration:{operation_id:'console:fixed:register',status:'committed'},writable_phase:'none',task_state:'planned',revision:2}));
    await c.refresh();rejects(()=>c.preview(input));rejects(()=>c.register());rejects(()=>c.authorize());
    check(f.calls.at(-1).action==='status'&&f.calls.at(-1).payload.handle===h,'original reconciliation');
  });
  await test('lost initial preview response recovers original handle using describe',async()=>{
    const f=fake(),c=V4TaskFlow.createClient(f.send);await c.connect();f.intercept(()=>{throw Error('lost');});await c.preview(input);
    f.intercept(null);f.set(state());await c.refresh();check(f.calls.at(-1).action==='describe'&&c.snapshot().flow.handle===h,'lost draft recovery');
    check(!c.snapshot().canRegister,'unknown save not silently writable');
  });
  await test('lost replacement preview response recovers new handle without another draft',async()=>{
    const {f,c}=await ready();c.edit();f.intercept(()=>{throw Error('lost');});await c.preview({...input,goal:'Updated'});
    f.intercept(null);f.set(state({handle:'b'.repeat(32),goal:'Updated'}));await c.refresh();
    check(c.snapshot().flow.handle==='b'.repeat(32)&&f.calls.at(-1).action==='describe'&&!c.snapshot().canPreview,'replacement recovery');
  });
  await test('existing independently provided grant is confirmed without transporting its payload',async()=>{
    const {f,c}=await ready();await c.register();f.set(state({registration:{operation_id:'console:fixed:register',status:'committed'},authorization:{input_available:true,operation_id:'original-approved-op',receipt_status:'absent',current_state:null,expires_at:null},task_state:'planned',revision:2,writable_phase:'authorize'}));
    await c.refresh();check(c.snapshot().canAuthorize,'existing grant unavailable');await c.authorize();
    check(JSON.stringify(f.calls.at(-1))===JSON.stringify({action:'authorize',payload:{handle:h,confirm:true}}),'browser sent grant fields');
    check(c.snapshot().flow.authorization.receipt_status==='committed'&&!c.snapshot().canAuthorize,'original receipt');
  });
  await test('restored attempted-without-receipt and consistency errors block writes',async()=>{
    for(const changed of [{reconciliation_required:true},{consistency_error_count:1}]){
      const f=fake();f.set(state({...changed,writable_phase:'none'}));const c=V4TaskFlow.createClient(f.send);await c.connect();
      check(!c.snapshot().canPreview&&!c.snapshot().canRegister&&!c.snapshot().canAuthorize,'restore unlocked');
    }
  });
  await test('malformed capability response and changed project do not create usable binding',async()=>{
    const f=fake();f.intercept(()=>({...description(),worker_execution:true}));const c=V4TaskFlow.createClient(f.send);await c.connect();
    check(c.snapshot().binding===null&&!c.snapshot().canPreview,'unsupported capability admitted');
    const pair=await ready();pair.f.intercept(()=>state({project_id:'different-project'}));await pair.c.register();
    check(pair.c.snapshot().uncertain&&pair.c.snapshot().flow.project_id===project,'binding switched');
  });
  await test('failed status disables stale write controls until a valid read',async()=>{
    const {f,c}=await ready();f.intercept(()=>state({project_id:'wrong-project'}));await c.refresh();
    check(!c.snapshot().canRegister&&!c.snapshot().canPreview,'stale write remained enabled');
    f.intercept(null);await c.refresh();check(c.snapshot().canRegister,'valid read did not restore pre-write state');
  });
  await test('render callback failure prevents further writes and never escapes as no-send proof',async()=>{
    const f=fake();let throwNow=false;
    const c=V4TaskFlow.createClient(f.send,()=>{if(throwNow)throw Error('render failed');});
    await c.connect();await c.preview(input);throwNow=true;const before=f.calls.length;await c.register();
    check(c.snapshot().uncertain&&!c.snapshot().canRegister&&f.calls.length===before,'initial notification failure dispatched write');
  });
  await test('same handle cannot silently change task definition or original grant',async()=>{
    for(const patch of [{goal:'Different'}, {wp_id:'WP-DOC-other'}, {acceptance:{positive:['Changed'],negative:['n']}}]){
      const {f,c}=await ready();f.intercept(()=>state(patch));await c.refresh();
      check(!c.snapshot().canRegister&&c.snapshot().flow.goal===input.goal,'immutable definition changed');
    }
  });
  await test('display projection does not retain unlisted private response data',async()=>{
    const f=fake();f.set(state({private_diagnostic:'SECRET',authorization_payload:{secret:'SECRET'}}));
    const c=V4TaskFlow.createClient(f.send);await c.connect();check(!JSON.stringify(c.snapshot()).includes('SECRET'),'private data retained');
  });
  await test('actual form handlers use text sinks and one fixed binding',async()=>{
    class Element{
      constructor(){this.children=[];this.listeners={};this.value='';this.disabled=true;this.selected=false;this._text='';}
      set textContent(value){this._text=String(value);this.children=[];}get textContent(){return this._text+this.children.map(x=>x.textContent).join('');}
      set innerHTML(value){throw Error('unsafe HTML');}get options(){return this.children;}get selectedOptions(){return this.children.filter(x=>x.selected);}
      replaceChildren(...nodes){this.children=nodes;}append(...nodes){this.children.push(...nodes);}addEventListener(name,fn){this.listeners[name]=fn;}
      fire(name){return this.listeners[name]({preventDefault:()=>{}});}
    }
    const ids=['flow-connection','flow-paths','flow-goal','flow-positive','flow-negative','flow-inputs','flow-preview','flow-register','flow-authorize','flow-refresh','flow-message','flow-result','flow-form','flow-quality-refresh','flow-quality-message','flow-quality-result','flow-execution-refresh','flow-execute','flow-execution-message','flow-execution-result'];
    const nodes=Object.fromEntries(ids.map(id=>{check(CONSOLE_HTML.includes('id="'+id+'"'),'missing markup');return [id,new Element()];}));
    globalThis.document={getElementById:id=>nodes[id],createElement:()=>new Element()};
    const f=fake();await V4TaskFlow.bindTrustedAdapter(f.send);rejects(()=>V4TaskFlow.bindTrustedAdapter(f.send));
    nodes['flow-goal'].value='<img src=x onerror=attack()>';nodes['flow-positive'].value='Includes example';nodes['flow-negative'].value='Rejects unrelated edit';nodes['flow-paths'].options[0].selected=true;
    await nodes['flow-form'].fire('submit');check(!nodes['flow-register'].disabled&&nodes['flow-authorize'].disabled,'form state');
    nodes['flow-goal'].value='Edited';await nodes['flow-goal'].fire('input');check(nodes['flow-register'].disabled,'edit did not invalidate');
    await nodes['flow-form'].fire('submit');await nodes['flow-register'].fire('click');
    check(nodes['flow-connection'].textContent.includes(project)&&nodes['flow-result'].textContent.includes('console:fixed:register'),'original result rendered');
    check(nodes['flow-inputs'].disabled&&nodes['flow-result'].textContent.includes('不启动 Worker'),'no implied execution');
  });
  print(JSON.stringify({flow_checks:passed+failed,passed,failed,real_store_transport:false,browser_layout_verified:false}));
  if(failed)quit(1);
}
main().catch(error=>{print(String(error));quit(1);});

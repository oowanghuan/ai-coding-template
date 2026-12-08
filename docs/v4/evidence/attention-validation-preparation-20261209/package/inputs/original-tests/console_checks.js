'use strict';
let passed=0,failed=0;
function assert(condition,message){if(!condition)throw Error(message);}
function test(name,action){try{action();passed++;print('PASS '+name);}catch(error){failed++;print('FAIL '+name+': '+error.message);}}
function copy(value){return JSON.parse(JSON.stringify(value));}
function rejects(action){let failed=false;try{action();}catch(e){failed=true;}assert(failed,'expected rejection');}
load(CONSOLE_ROOT+'/model.js');load(CONSOLE_ROOT+'/demo.js');
test('N providers and shared quota remain distinct',()=>{const v=V4View.project(V4Demo);assert(v.workers.length===5&&v.groups.length===4,'counts');assert(new Set(v.workers.map(w=>w.provider)).size===4,'N providers');assert(v.groups.find(g=>g.id==='shared-compute').members.length===2,'shared group');});
test('unknown runtime never becomes available',()=>{const d=copy(V4Demo);delete d.state.worker_runtime;const v=V4View.project(d);assert(v.workers.every(w=>w.status==='unknown'),'unknown statuses');assert(!v.executionAuthorized,'no grant');});
test('unknown reset time is preserved',()=>{assert(V4View.project(V4Demo).groups.every(g=>g.retryAt===null),'no fabricated reset');});
test('raw Store does not invent observation time',()=>{assert(V4View.project(V4Demo.state).observedAt===null,'unknown observation');});
test('invalid format missing lists and duplicate identity rejected',()=>{rejects(()=>V4View.project({}));const d=copy(V4Demo);d.state.snapshot.workers.push(d.state.snapshot.workers[0]);rejects(()=>V4View.project(d));const e=copy(V4Demo);delete e.state.snapshot.assignments;rejects(()=>V4View.project(e));});
test('display does not mutate authoritative input',()=>{const before=JSON.stringify(V4Demo);V4View.project(V4Demo);assert(JSON.stringify(V4Demo)===before,'input mutation');});
test('unfamiliar adapter selected by capabilities',()=>{const d=copy(V4Demo);d.state.worker_runtime.workers['worker-review'].resource.agent_tool='future-tool';const v=V4View.project(d);assert(V4View.select(v,'future-tool','available').length===1,'generic selection');assert(V4View.select(v,'architecture','all').length===1,'capability search');});
test('credential identities never enter display projection',()=>{const d=copy(V4Demo);d.state.worker_runtime.workers['worker-review'].resource.credential_ref='SECRETREF';d.state.worker_runtime.workers['worker-review'].auth_identity='SECRETIDENTITY';const out=JSON.stringify(V4View.project(d));assert(!out.includes('SECRETREF')&&!out.includes('SECRETIDENTITY'),'credential metadata leaked');});
test('milestones remain separate from submission',()=>{const v=V4View.project(V4Demo),t=v.tasks.find(t=>t.state==='submitted');assert(t.milestones.every(m=>m.status==='pending'),'submission is not acceptance');});
test('unknown worker state and prototype-like keys fail closed',()=>{const d=copy(V4Demo);d.state.worker_runtime.workers['worker-review'].status='__proto__';assert(V4View.project(d).workers[1].status==='unknown','prototype property accepted');});
test('non-string lifecycle statuses consistently become unknown',()=>{
  for(const value of [['available'],['running'],[],{},true,1,null]){
    const d=copy(V4Demo);d.state.worker_runtime.workers['worker-review'].status=value;
    const v=V4View.project(d),w=v.workers[1];assert(w.status==='unknown'&&w.label==='未知','malformed status accepted: '+JSON.stringify(value));
    assert(V4View.select(v,'worker-review','available').length===0&&V4View.select(v,'worker-review','unknown').length===1,'filter inconsistent');
  }
});

// A deterministic DOM fixture verifies handlers and text sinks, not browser layout.
class Element {
  constructor(tag){this.tagName=tag;this.children=[];this.listeners={};this.dataset={};this.attributes={};this.value='';this.hidden=false;this.open=false;this._text='';this.className='';this.classList={toggle:()=>{}};}
  set textContent(value){this._text=String(value);this.children=[];}
  get textContent(){return this._text+this.children.map(x=>x.textContent).join('');}
  set innerHTML(value){throw Error('unsafe HTML sink');}
  append(...children){this.children.push(...children);}
  replaceChildren(...children){this._text='';this.children=[...children];}
  setAttribute(k,v){this.attributes[k]=v;}
  removeAttribute(k){delete this.attributes[k];}
  addEventListener(k,fn){this.listeners[k]=fn;}
  fire(k,event){return this.listeners[k](event||{target:this});}
  showModal(){this.open=true;}
  close(){this.open=false;}
}
const ids=['detail-title','detail-body','detail','project-name','clear-button','source-badge','source-text','count-total','count-providers','count-available','count-running','count-attention','search','status-filter','worker-rows','no-workers','worker-count','quota-groups','task-cards','checkpoint-cards','message','loaded','empty','page-title','snapshot-file','demo-button','empty-demo','close-detail','panel-workers','panel-tasks','panel-recovery','panel-about','panel-task-flow'];
['attention-project','attention-items','attention-summary','live-refresh'].forEach(id=>{if(CONSOLE_HTML.includes('id="'+id+'"'))ids.push(id);});
const nodes=Object.fromEntries(ids.map(id=>[id,new Element('div')]));nodes['status-filter'].value='all';
// Seed visibility from the shipped HTML, not from Element's default false.
ids.forEach(id=>{const tag=CONSOLE_HTML.match(new RegExp('<[^>]+\\bid="'+id+'"[^>]*>'));assert(tag,'missing HTML id '+id);nodes[id].hidden=/\bhidden(?:\s|>|=)/.test(tag[0]);});
function visibleClick(node){assert(!node.hidden&&!node.disabled,'cannot activate hidden/disabled button');node.fire('click');}
const nav=['workers','tasks','task-flow','recovery','about'].map(id=>{const n=new Element('button');n.dataset.tab=id;return n;});
globalThis.document={getElementById:id=>{assert(nodes[id],'missing element '+id);return nodes[id];},createElement:tag=>new Element(tag),querySelectorAll:()=>nav};
load(CONSOLE_ROOT+'/app.js');
test('initial page is empty rather than fabricated live data',()=>{assert(nodes.loaded.hidden&&!nodes.empty.hidden,'initial mode');});
test('demo renders resource and quota cards with explicit synthetic label',()=>{nodes['demo-button'].fire('click');assert(nodes['worker-rows'].children.length===5,'resource rows');assert(nodes['quota-groups'].children.length===4,'quota cards');assert(nodes['source-badge'].textContent.includes('演示'),'demo label');});
test('search and status filters change visible resources',()=>{nodes.search.value='code';nodes.search.fire('input');assert(nodes['worker-rows'].children.length===3,'query');nodes['status-filter'].value='available';nodes['status-filter'].fire('change');assert(nodes['worker-rows'].children.length===1,'status');});
test('details open and close through actual handlers',()=>{const row=nodes['worker-rows'].children[0];row.children[5].children[0].fire('click');assert(nodes.detail.open&&nodes['detail-title'].textContent==='worker-review','open');nodes['close-detail'].fire('click');assert(!nodes.detail.open,'closed');});
test('task and recovery navigation shows separate sections',()=>{nav[1].fire('click');assert(!nodes['panel-tasks'].hidden&&nodes['panel-workers'].hidden,'task panel');assert(nodes['task-cards'].children.length===4,'tasks');nav.find(n=>n.dataset.tab==='recovery').fire('click');assert(!nodes['panel-recovery'].hidden,'recovery');assert(nodes['checkpoint-cards'].textContent.includes('不证明可接管'),'not auto recovery');});
async function imports(){
  const file=nodes['snapshot-file'];
  // First import from an empty page: cancellation must be visible/reachable.
  visibleClick(nodes['clear-button']);
  for(const outcome of ['success','error']){
    let resolve,reject;
    file.files=[{name:'first-slow.json',size:100,text:()=>new Promise((yes,no)=>{resolve=yes;reject=no;})}];
    const first=file.fire('change');
    test('first '+outcome+' read exposes visible cancel action',()=>{assert(!nodes['clear-button'].hidden,'cancel hidden during first read');assert(nodes['clear-button'].textContent.includes('取消'),'cancel label absent');});
    if(!nodes['clear-button'].hidden)visibleClick(nodes['clear-button']);
    if(outcome==='success')resolve(JSON.stringify(V4Demo));else reject(Error('late first read error'));
    await first;
    test('cancelled first '+outcome+' result cannot alter empty page',()=>{assert(nodes.loaded.hidden&&!nodes.empty.hidden,'late result replaced empty page');assert(nodes['project-name'].textContent==='未连接项目','late project retained');assert(nodes.message.hidden,'late error displayed');assert(nodes['clear-button'].hidden,'cancel reset incomplete');});
    // Recover fixture after a pre-fix failure without using a hidden control.
    if(!nodes['clear-button'].hidden)visibleClick(nodes['clear-button']);
    nodes.message.hidden=true;
  }
  const malformed=copy(V4Demo);malformed.state.worker_runtime.workers['worker-review'].status=['available'];
  file.files=[{name:'malformed-state.json',size:100,text:async()=>JSON.stringify(malformed)}];await file.fire('change');
  test('malformed status agrees across row detail totals and filters',()=>{
    assert(nodes['worker-rows'].children[1].children[2].textContent==='未知','row claims available');
    nodes['worker-rows'].children[1].children[5].children[0].fire('click');assert(nodes['detail-body'].textContent.includes('未知'),'detail inconsistent');nodes['close-detail'].fire('click');
    assert(nodes['count-available'].textContent==='0'&&nodes['count-attention'].textContent==='4','totals inconsistent');
    nodes['status-filter'].value='unknown';nodes['status-filter'].fire('change');assert(nodes['worker-rows'].children.length===1,'unknown filter mismatch');
    nodes['status-filter'].value='available';nodes['status-filter'].fire('change');assert(nodes['worker-rows'].children.length===0,'available filter mismatch');
  });
  const imported=copy(V4Demo);imported.state.snapshot.project.id='<img src=x onerror=attack()>';delete imported.observed_at;
  file.files=[{name:'state.json',size:1200,text:async()=>JSON.stringify(imported)}];await file.fire('change');
  test('file import uses text sinks and unknown timestamp',()=>{assert(nodes['project-name'].textContent==='<img src=x onerror=attack()>','literal data');assert(nodes['source-badge'].textContent.includes('已导入'),'import label');assert(nodes['source-text'].textContent.includes('观测时间：未知'),'time unknown');});
  file.files=[{name:'bad.json',size:2,text:async()=>'{'}];await file.fire('change');
  test('bad JSON reports failure without replacing previous snapshot',()=>{assert(!nodes.message.hidden&&nodes.message.textContent.includes('上一份快照'),'error');assert(nodes['project-name'].textContent.includes('<img'),'previous retained');});
  file.files=[{name:'huge.json',size:3*1024*1024,text:()=>{throw Error('must not read huge file');}}];await file.fire('change');
  test('oversized files rejected before reading',()=>assert(nodes.message.textContent.includes('2 MiB'),'bounded import'));
  let release;file.files=[{name:'late.json',size:100,text:()=>new Promise(resolve=>{release=resolve;})}];const pending=file.fire('change');nodes['clear-button'].fire('click');release(JSON.stringify(imported));await pending;
  test('clear cancels in-flight file result and removes displayed data',()=>{assert(nodes.loaded.hidden&&nodes['worker-rows'].children.length===0,'cleared');assert(nodes['project-name'].textContent==='未连接项目','late import ignored');assert(nodes['detail-body'].children.length===0,'details cleared');});
  if(globalThis.V4AttentionChecks)await globalThis.V4AttentionChecks({nodes,nav,copy,assert});
  if(globalThis.V4LiveResourceChecks)await globalThis.V4LiveResourceChecks({nodes,nav,copy,assert});
  print(JSON.stringify({console_checks:passed+failed,passed,failed,engine:'QuickJS',dom:'deterministic_fixture',browser_layout_verified:false,network_calls:0}));
  if(failed)quit(1);
}
imports().catch(error=>{print('FAIL '+error.stack);quit(1);});

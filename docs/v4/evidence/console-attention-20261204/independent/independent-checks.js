/* Independent black-box probes. No author test helpers or assertions imported. */
load(CONSOLE_ROOT+'/model.js');load(CONSOLE_ROOT+'/demo.js');
const clone=x=>JSON.parse(JSON.stringify(x));
let count=0,failures=0,network=0,storage=0;
function ok(v,msg){if(!v)throw Error(msg);}
async function check(name,fn){count++;try{await fn();print('INDEPENDENT PASS '+name);}catch(e){failures++;print('INDEPENDENT FAIL '+name+': '+e.message);}}
class Node{
 constructor(tag='div'){this.tagName=tag;this.children=[];this.listeners={};this.dataset={};this.attributes={};this._text='';this.hidden=false;this.open=false;this.value='';this.classList={toggle:()=>{}};}
 set textContent(x){this._text=String(x);this.children=[];}get textContent(){return this._text+this.children.map(x=>x.textContent).join('');}
 set innerHTML(x){throw Error('HTML injection sink');}append(...xs){this.children.push(...xs);}replaceChildren(...xs){this._text='';this.children=xs;}
 setAttribute(k,v){this.attributes[k]=v;}removeAttribute(k){delete this.attributes[k];}addEventListener(k,fn){(this.listeners[k]||(this.listeners[k]=[])).push(fn);}
 async fire(k){for(const fn of this.listeners[k]||[])await fn({target:this});}showModal(){this.open=true;}close(){this.open=false;}
}
const nodes={};for(const m of CONSOLE_HTML.matchAll(/<[^>]+\bid="([^"]+)"[^>]*>/g)){nodes[m[1]]=new Node();nodes[m[1]].hidden=/\bhidden\b/.test(m[0]);}
const nav=['workers','tasks','recovery','about'].map(x=>{let n=new Node('button');n.dataset.tab=x;return n;});
globalThis.document={getElementById:id=>{if(!nodes[id])throw Error('missing id '+id);return nodes[id];},createElement:t=>new Node(t),querySelectorAll:()=>nav};
globalThis.fetch=()=>{network++;throw Error('network forbidden');};globalThis.localStorage={setItem:()=>{storage++;throw Error('storage forbidden');},getItem:()=>{storage++;throw Error('storage forbidden');}};
load(CONSOLE_ROOT+'/app.js');
async function ingest(data,name='independent.json'){nodes['snapshot-file'].files=[{name,size:JSON.stringify(data).length,text:async()=>JSON.stringify(data)}];await nodes['snapshot-file'].fire('change');}
function snapshotDOM(){return ['attention-project','attention-items','attention-summary','source-badge','source-text'].map(k=>nodes[k].textContent).join('\n');}
(async()=>{
 await check('frozen input unchanged and clear observations do not confer authority',async()=>{
  let d=clone(V4Demo);d.state.snapshot.project.paused=false;d.state.snapshot.project.budget='available';d.consistency_errors=[];
  for(let w of Object.values(d.state.worker_runtime.workers)){w.status='available';w.authenticated=true;w.authorized=true;}for(let g of Object.values(d.state.worker_runtime.groups))g.limited=false;
  for(let w of d.state.snapshot.work_packages)w.blocking_conditions=[];for(let c of d.state.snapshot.checkpoints)c.unknown_operations=[];
  const prior=JSON.stringify(d);let v=V4View.project(d);ok(JSON.stringify(d)===prior,'projection mutated input');ok(v.attention.total===0&&v.executionAuthorized===false&&v.authority==='snapshot_only','zero means admission');
  await ingest(d);ok(nodes['attention-summary'].textContent.includes('不证明'),'no caveat');ok(nodes['task-cards'].textContent.includes('不证明无阻塞'),'task empty overclaims');
 });
 await check('all malformed boolean/budget values remain unknown',()=>{
  for(const x of [null,0,1,'false','true',[],{},'constructor','__proto__']){let d=clone(V4Demo);d.state.snapshot.project.paused=x;d.state.snapshot.project.budget=x;let v=V4View.project(d);ok(v.paused===null&&v.budget==='unknown','coercion '+JSON.stringify(x));}
 });
 await check('50-source truncation keeps exact source count with bounded child records',async()=>{
  let d=clone(V4Demo);d.state.snapshot.workers=[];d.state.snapshot.assignments=[];d.state.snapshot.checkpoints=[];
  d.state.snapshot.work_packages=Array.from({length:5000},(_,i)=>({id:'T'+i,blocking_conditions:Array.from({length:21},(_,n)=>'why'+n)}));
  let v=V4View.project(d);ok(v.attention.total===5000&&v.attention.items.length===50,'source cap/count');ok(v.attention.items.every(x=>x.records.length===21),'record cap');
  d.state.snapshot.work_packages.push({id:'T5000',blocking_conditions:[]});let rejected=false;try{V4View.project(d);}catch(e){rejected=true;}ok(rejected,'5001 accepted');
 });
 await check('missing checkpoint fields and malformed nested records preserve actual count',()=>{
  for(const ops of [undefined,null,{},'none',false,[null],['x'],[{}],[{id:'x',intent:'a',reconciliation:''}]]){let d=clone(V4Demo);if(ops===undefined)delete d.state.snapshot.checkpoints[0].unknown_operations;else d.state.snapshot.checkpoints[0].unknown_operations=ops;let c=V4View.project(d).checkpoints[0];ok(c.unknown===(Array.isArray(ops)?ops.length:null)&&c.unknownKnown===false,'lost unknown/count');}
 });
 await check('sensitive unexpected nested fields never enter projection or attention DOM',async()=>{
  let d=clone(V4Demo);d.consistency_errors=['SECRET_DIAGNOSTIC',{token:'SECRET_ERROR'}];d.state.snapshot.work_packages[0].blocking_conditions=[{credential_ref:'SECRET_BLOCKER'}];d.state.snapshot.checkpoints[0].unknown_operations=[{id:'op',intent:'SECRET_INTENT',reconciliation:'SECRET_RECONCILE',token:'SECRET_TOKEN'}];
  d.state.worker_runtime.workers['worker-review'].credential_ref='SECRET_CREDENTIAL';d.state.worker_runtime.workers['worker-review'].auth_identity='SECRET_IDENTITY';
  ok(!JSON.stringify(V4View.project(d)).includes('SECRET_'),'private projection');await ingest(d);ok(!snapshotDOM().includes('SECRET_'),'private DOM');
 });
 await check('literal markup remains inert and each attention link selects current identity',async()=>{
  let d=clone(V4Demo);d.state.snapshot.work_packages[0].blocking_conditions=['<img src=x onerror=fetch(1)>'];await ingest(d);
  ok(nodes['attention-items'].textContent.includes('<img src=x onerror=fetch(1)>'),'literal not shown');
  for(const card of nodes['attention-items'].children){let b=card.children.find(x=>x.tagName==='button');await b.fire('click');ok(nodes.detail.open&&nodes['detail-title'].textContent===card.dataset.id,'wrong identity');await nodes['close-detail'].fire('click');}
 });
 await check('invalid replacement retains prior coherent attention and source',async()=>{
  const prior=snapshotDOM();let d=clone(V4Demo);d.state.snapshot.work_packages.push(d.state.snapshot.work_packages[0]);await ingest(d,'duplicate.json');ok(snapshotDOM()===prior&&!nodes.message.hidden,'invalid mixed/new snapshot');
 });
 await check('clear fences late import and replacement resets stale open detail',async()=>{
  await nodes['demo-button'].fire('click');let first=nodes['attention-items'].children[0];await first.children.find(x=>x.tagName==='button').fire('click');ok(nodes.detail.open,'setup detail');
  let d=clone(V4Demo);d.state.snapshot.project.id='replacement';await ingest(d);ok(!nodes.detail.open&&nodes['project-name'].textContent==='replacement','stale detail');
  let resolve;const promise=new Promise(r=>resolve=r);nodes['snapshot-file'].files=[{name:'late.json',size:1,text:()=>promise}];const pending=nodes['snapshot-file'].fire('change');await nodes['clear-button'].fire('click');resolve(JSON.stringify(d));await pending;
  ok(nodes['attention-items'].children.length===0&&nodes['attention-project'].children.length===0&&nodes['attention-summary'].textContent===''&&nodes.loaded.hidden&&!nodes.detail.open,'late response resurrected facts');
 });
 await check('oversize rejected before file read and no execution side effects',async()=>{
  let reads=0;nodes['snapshot-file'].files=[{name:'oversized',size:2*1024*1024+1,text:()=>{reads++;return '{}';}}];await nodes['snapshot-file'].fire('change');ok(reads===0&&!nodes.message.hidden,'size boundary');ok(network===0&&storage===0,'side effects');
 });
 print(JSON.stringify({independent_checks:count,passed:count-failures,failed:failures,network_calls:network,storage_calls:storage,real_browser:false,human_expert:false}));quit(failures?1:0);
})().catch(e=>{print('INDEPENDENT HARNESS ERROR '+e.stack);quit(2);});

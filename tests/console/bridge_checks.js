/* Prepared only. Deterministic fetch/history fixtures, NOT a browser or socket run. */
'use strict';
load(CONSOLE_ROOT+'/task-flow.js');load(CONSOLE_ROOT+'/local-bridge.js');
// QuickJS lacks browser TextDecoder; these fixtures contain ASCII JSON only.
// This shim does not claim browser Unicode decoding has been verified.
if(typeof TextDecoder==='undefined')globalThis.TextDecoder=class{
  decode(bytes){if(Array.from(bytes).some(b=>b>127))throw Error('fixture non-ASCII');return Array.from(bytes,b=>String.fromCharCode(b)).join('');}
};
// Test-only deterministic browser API shims. No real timer wait, abort, request,
// browser cancellation or wall-clock bound is exercised by these cases.
const timers={next:0,pending:new Map(),started:[],cleared:[],
  fire(){check(this.pending.size===1,'expected one total deadline');const [id,item]=this.pending.entries().next().value;
    check(item.delay===120000,'deadline differs from fixed 120 seconds');this.pending.delete(id);item.fn();},
  reset(){this.pending.clear();}};
globalThis.setTimeout=(fn,delay)=>{const id=++timers.next;timers.pending.set(id,{fn,delay});timers.started.push({id,delay});return id;};
globalThis.clearTimeout=id=>{timers.cleared.push(id);timers.pending.delete(id);};
globalThis.AbortController=class{constructor(){this.signal={aborted:false};}abort(){this.signal.aborted=true;}};
const token='a'.repeat(64),origin='http://127.0.0.1:18743',handle='b'.repeat(32);
function check(ok,message){if(!ok)throw Error(message);}
async function rejects(fn){let caught=false;try{await fn();}catch(error){caught=true;}check(caught,'expected rejection');}
function bytes(text){return new Uint8Array(Array.from(text,c=>c.charCodeAt(0)));}
function deferred(){let resolve,reject;const promise=new Promise((yes,no)=>{resolve=yes;reject=no;});return {promise,resolve,reject};}
function watch(promise){const state={done:false,rejected:false};Promise.resolve(promise).then(value=>{state.done=true;state.value=value;},()=>{state.done=true;state.rejected=true;});return state;}
async function flush(){for(let i=0;i<32;i++)await Promise.resolve();}
function response(result,options={}){
  const text=JSON.stringify({ok:true,result}),chunks=options.chunks||[bytes(text)];let index=0;
  const observed={cancelled:0,released:0,read:0,acquired:0};
  return {observed,status:options.status||200,redirected:!!options.redirected,
    headers:{get:name=>name==='Content-Type'?(options.type||'application/json; charset=utf-8'):name==='Content-Length'?(options.length===undefined?String(text.length):options.length):null},
    body:{getReader:()=>{observed.acquired++;return {read:async()=>{observed.read++;if(options.read)return options.read();if(options.failRead)throw Error('lost response');return index<chunks.length?{done:false,value:chunks[index++]}:{done:true};},
      cancel:()=>{observed.cancelled++;return options.cancel?options.cancel():Promise.resolve();},releaseLock:()=>{observed.released++;}};}}};
}
const input={goal:'Document feature',allowed_paths:['docs/welcome.md'],acceptance:{positive:['Includes example'],negative:['Rejects unrelated changes']}};
function flow(committed=false){return {format:'lite-console-flow/1',source:'synthetic_fixture',project_id:'fixed-project',handle,wp_id:'WP-DOC-fixture',...input,
  registration:{operation_id:'console:fixed:register',status:committed?'committed':'absent'},authorization:{input_available:false,operation_id:null,receipt_status:'absent',current_state:null,expires_at:null},
  task_state:committed?'planned':null,revision:committed?2:1,consistency_error_count:0,reconciliation_required:false,writable_phase:committed?'none':'register',execution_admission:'not_checked',worker_execution_supported:false};}
function describe(){return {format:'lite-console-flow/1',source:'synthetic_fixture',project_id:'fixed-project',allowed_paths:input.allowed_paths,handle:null,flow:null,worker_execution:false};}
function authorized(){return {...flow(true),authorization:{input_available:true,operation_id:'console:fixed:authorize',receipt_status:'committed',current_state:'granted',expires_at:'2099-01-01T00:00:00Z'}};}
function execution(exported=false){return {format:'lite-console-execution/1',source:'synthetic_fixture',project_id:'fixed-project',handle,wp_id:'WP-DOC-fixture',
  configured:true,stage:exported?'exported':'ready',reconciliation_required:false,invocation_available:true,can_execute:!exported,
  delivery:{submitted:exported,exported,sha256:exported?'c'.repeat(64):null},engineering_accepted:false,provider_live:false,execution_admission:'not_asserted'};}
let passed=0,failed=0;
async function test(name,fn){try{await fn();check(timers.pending.size===0,'deadline timer leaked');passed++;print('BRIDGE PASS '+name);}catch(error){failed++;print('BRIDGE FAIL '+name+': '+error.message);}finally{timers.reset();}}
async function main(){
  await test('fragment removed synchronously before binding and sending any request',async()=>{
    const events=[];let calls=0;
    const browser={location:{origin,pathname:'/',search:'',hash:'#v4-cap='+token},history:{replaceState:(_,title,path)=>{events.push('strip');check(path==='/','clean path');}},
      fetch:async(url,options)=>{calls++;events.push('fetch');check(!url.includes(token)&&url===origin+'/api/flow','token in URL');check(options.headers.Authorization==='Bearer '+token,'missing capability');return response(describe());}};
    await V4LocalBridge.attach(browser,{bindTrustedAdapter:async send=>{events.push('bind');await send('describe',{});}});
    check(events.join(',')==='strip,bind,fetch'&&calls===1,'ordering or automatic replay');
  });
  await test('missing malformed or untrusted location cannot bind a controller',async()=>{
    for(const changed of [{hash:''},{hash:'#v4-cap=short'},{origin:'https://example.test'},{origin:'http://localhost:18743'},{pathname:'/other'},{search:'?actor=owner'}]){
      let calls=0;const browser={location:{origin,pathname:'/',search:'',hash:'#v4-cap='+token,...changed},history:{replaceState:()=>{}},fetch:async()=>{calls++;}};
      await rejects(()=>V4LocalBridge.attach(browser,{bindTrustedAdapter:()=>{calls++;}}));check(calls===0,'untrusted bind');
    }
  });
  await test('history failure leaves all requests disabled',async()=>{
    let calls=0;const browser={location:{origin,pathname:'/',search:'',hash:'#v4-cap='+token},history:{replaceState:()=>{throw Error('denied');}},fetch:async()=>{calls++;}};
    await rejects(()=>V4LocalBridge.attach(browser,{bindTrustedAdapter:()=>{calls++;}}));check(calls===0,'sent with visible capability');
  });
  await test('sender uses only fixed same-origin POST with no credentials redirects or retry',async()=>{
    const calls=[];const send=V4LocalBridge.createSender(async(url,options)=>{calls.push({url,options});return response(describe());},origin,token);
    await send('describe',{});await rejects(()=>send('provide_authorization',{}));
    check(calls.length===1,'unexpected action sent');const options=calls[0].options;
    check(options.method==='POST'&&options.credentials==='omit'&&options.redirect==='error'&&options.mode==='same-origin'&&options.cache==='no-store'&&options.referrerPolicy==='same-origin','unsafe fetch policy');
    check(options.body===JSON.stringify({action:'describe',payload:{}}),'unexpected payload');
  });
  await test('HTTP failure redirect and incorrect content type are rejected without replay',async()=>{
    for(const options of [{status:403},{redirected:true},{type:'text/html'}]){
      let calls=0;const send=V4LocalBridge.createSender(async()=>{calls++;return response(describe(),options);},origin,token);
      await rejects(()=>send('describe',{}));check(calls===1,'automatic retry');
    }
  });
  await test('declared oversized response is rejected before reading',async()=>{
    const received=response(describe(),{length:'524289'});const send=V4LocalBridge.createSender(async()=>received,origin,token);
    await rejects(()=>send('describe',{}));check(received.observed.read===0,'oversized response consumed');
  });
  await test('stream size is bounded even when declared size is absent or dishonest',async()=>{
    for(const length of [null,'1']){
      const received=response(describe(),{length,chunks:[new Uint8Array(524288),new Uint8Array(1)]});
      const send=V4LocalBridge.createSender(async()=>received,origin,token);await rejects(()=>send('describe',{}));
      check(received.observed.cancelled===1&&received.observed.released===1,'unbounded response stream');
    }
  });
  await test('malformed envelope JSON and decoding errors never become controller results',async()=>{
    for(const value of [bytes('{'),bytes('{"ok":true,"result":{},"private":"x"}'),bytes('{"ok":false,"error":"private"}'),new Uint8Array([255])]){
      const send=V4LocalBridge.createSender(async()=>response(null,{chunks:[value],length:null}),origin,token);
      await rejects(()=>send('describe',{}));
    }
  });
  await test('lost mutation response leaves original client readonly after status reconciliation',async()=>{
    const calls=[];let originalCommitted=false;
    const send=V4LocalBridge.createSender(async(url,options)=>{
      const request=JSON.parse(options.body);calls.push(request);
      if(request.action==='describe')return response(describe());
      if(request.action==='draft')return response(flow());
      if(request.action==='register'){originalCommitted=true;return response(flow(true),{failRead:true});}
      check(request.action==='status'&&request.payload.handle===handle,'replaced original operation');return response(flow(originalCommitted));
    },origin,token);
    const client=V4TaskFlow.createClient(send);await client.connect();await client.preview(input);await client.register();
    check(client.snapshot().uncertain&&!client.snapshot().canRegister,'unknown write unlocked');await client.refresh();
    check(client.snapshot().flow.registration.status==='committed'&&!client.snapshot().canPreview&&!client.snapshot().canRegister,'receipt falsely cleared uncertainty');
    check(calls.filter(x=>x.action==='register').length===1&&calls.filter(x=>x.action==='draft').length===1,'write replayed');
  });
  await test('permanently pending fetch times out and late success never opens a body',async()=>{
    const pending=deferred();let calls=0,signal;
    const send=V4LocalBridge.createSender((url,options)=>{calls++;signal=options.signal;return pending.promise;},origin,token);
    const state=watch(send('describe',{}));await flush();check(!state.done,'fetch did not remain pending');
    timers.fire();await flush();check(state.done&&state.rejected&&signal.aborted,'fetch deadline did not reject and abort');
    const late=response(describe());pending.resolve(late);await flush();
    check(late.observed.acquired===0&&late.observed.read===0&&calls===1,'late fetch read body or retried');
  });
  await test('late fetch rejection remains observed after deadline without retry',async()=>{
    const pending=deferred();let calls=0;
    const send=V4LocalBridge.createSender(()=>{calls++;return pending.promise;},origin,token);
    const state=watch(send('describe',{}));await flush();timers.fire();await flush();
    check(state.done&&state.rejected,'deadline unresolved');pending.reject(Error('late private failure'));await flush();
    check(state.done&&state.rejected&&calls===1,'late failure changed settled result');
  });
  await test('pending stream and pending cancel cannot keep sender waiting or renew deadline',async()=>{
    const read=deferred(),cancel=deferred();let signal;
    const received=response(describe(),{read:()=>read.promise,cancel:()=>cancel.promise});
    const start=timers.started.length;
    const send=V4LocalBridge.createSender(async(url,options)=>{signal=options.signal;return received;},origin,token);
    const state=watch(send('describe',{}));await flush();check(received.observed.read===1&&!state.done,'body was not pending');
    timers.fire();await flush();
    check(state.done&&state.rejected&&signal.aborted&&received.observed.cancelled===1,'pending cancellation blocked timeout');
    read.resolve({done:false,value:bytes('late bytes')});cancel.reject(Error('late cancel failure'));await flush();
    check(received.observed.read===1&&timers.started.length===start+1,'late body read or deadline renewal');
  });
  await test('body failure does not await cancellation that never settles',async()=>{
    const cancel=deferred();const received=response(describe(),{failRead:true,cancel:()=>cancel.promise});
    const send=V4LocalBridge.createSender(async()=>received,origin,token);
    const state=watch(send('describe',{}));await flush();
    check(state.done&&state.rejected&&received.observed.cancelled===1,'read failure waited for cancel');
    check(timers.pending.size===0,'failed response kept deadline running');
  });
  await test('one total deadline spans fetch and every body chunk and clears on success',async()=>{
    const fetch=deferred(),first=deferred(),second=deferred(),third=deferred();let reads=0;
    const received=response(describe(),{read:()=>[first,second,third][reads++].promise});
    const start=timers.started.length;const send=V4LocalBridge.createSender(()=>fetch.promise,origin,token);
    const state=watch(send('describe',{}));const id=timers.pending.keys().next().value;
    fetch.resolve(received);await flush();first.resolve({done:false,value:bytes('{"ok":true,')});await flush();
    check(timers.pending.has(id)&&timers.started.length===start+1,'first chunk renewed deadline');
    second.resolve({done:false,value:bytes('"result":'+JSON.stringify(describe())+'}')});await flush();
    check(timers.pending.has(id)&&timers.started.length===start+1,'second chunk renewed deadline');
    third.resolve({done:true});await flush();
    check(state.done&&!state.rejected&&state.value.project_id==='fixed-project','successful parse failed');
    check(timers.pending.size===0&&timers.cleared.includes(id)&&received.observed.cancelled===0,'success timer/stream cleanup failed');
  });
  await test('register fetch timeout releases busy but preserves original handle and unknown after refresh',async()=>{
    const pending=deferred(),calls=[];
    const send=V4LocalBridge.createSender(async(url,options)=>{
      const request=JSON.parse(options.body);calls.push(request);
      if(request.action==='describe')return response(describe());
      if(request.action==='draft')return response(flow());
      if(request.action==='register')return pending.promise;
      check(request.action==='status'&&request.payload.handle===handle,'original status handle lost');return response(flow(true));
    },origin,token);
    const client=V4TaskFlow.createClient(send);await client.connect();await client.preview(input);
    const state=watch(client.register());await flush();check(client.snapshot().busy,'write not in flight');
    timers.fire();await flush();
    check(state.done&&!client.snapshot().busy&&client.snapshot().uncertain&&client.snapshot().flow.handle===handle,'unknown/busy handling failed');
    const late=response(flow(true));pending.resolve(late);await flush();check(late.observed.read===0,'late mutation body read');
    check(client.snapshot().flow.registration.status==='absent','late response updated flow');
    await client.refresh();const current=client.snapshot();
    check(current.flow.registration.status==='committed'&&current.uncertain&&!current.canRegister&&!current.canPreview,'status cleared unknown');
    check(calls.filter(row=>row.action==='register').length===1,'register replayed');
  });
  await test('execute stream timeout preserves unknown after late body and readonly status reads',async()=>{
    const read=deferred(),cancel=deferred(),calls=[];let completed=false;
    const received=response(execution(true),{read:()=>read.promise,cancel:()=>cancel.promise});
    const send=V4LocalBridge.createSender(async(url,options)=>{
      const request=JSON.parse(options.body);calls.push(request);
      if(request.action==='describe')return response({...describe(),handle,flow:authorized()});
      check(request.payload.handle===handle,'execution original handle replaced');
      if(request.action==='status')return response(authorized());
      if(request.action==='execution-status')return response(execution(completed));
      check(request.action==='execute-fixture'&&request.payload.confirm===true,'unexpected action');return received;
    },origin,token);
    const client=V4TaskFlow.createClient(send);await client.connect();await client.readExecution();
    check(client.snapshot().canExecute,'original fixed fixture not ready');
    const state=watch(client.executeFixture());await flush();timers.fire();await flush();
    check(state.done&&!client.snapshot().busy&&client.snapshot().uncertain&&!client.snapshot().canExecute,'execution deadline did not lock');
    completed=true;read.resolve({done:false,value:bytes(JSON.stringify({ok:true,result:execution(true)}))});
    cancel.reject(Error('late cancel rejection'));await flush();
    check(received.observed.read===1&&client.snapshot().execution===null,'late body updated execution');
    await client.refresh();await client.readExecution();const current=client.snapshot();
    check(current.flow.handle===handle&&current.execution.delivery.exported&&current.uncertain&&!current.canExecute,'readonly reads unlocked unknown');
    check(calls.filter(row=>row.action==='execute-fixture').length===1,'execution automatically retried');
  });
  print(JSON.stringify({bridge_checks:passed+failed,passed,failed,browser_execution:false,http_execution:false,native_unicode_decoder_verified:false}));
  if(failed)quit(1);
}
main().catch(error=>{print(String(error));quit(1);});

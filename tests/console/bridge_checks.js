/* Prepared only. Deterministic fetch/history fixtures, NOT a browser or socket run. */
'use strict';
load(CONSOLE_ROOT+'/task-flow.js');load(CONSOLE_ROOT+'/local-bridge.js');
// QuickJS lacks browser TextDecoder; these fixtures contain ASCII JSON only.
// This shim does not claim browser Unicode decoding has been verified.
if(typeof TextDecoder==='undefined')globalThis.TextDecoder=class{
  decode(bytes){if(Array.from(bytes).some(b=>b>127))throw Error('fixture non-ASCII');return Array.from(bytes,b=>String.fromCharCode(b)).join('');}
};
const token='a'.repeat(64),origin='http://127.0.0.1:18743',handle='b'.repeat(32);
function check(ok,message){if(!ok)throw Error(message);}
async function rejects(fn){let caught=false;try{await fn();}catch(error){caught=true;}check(caught,'expected rejection');}
function bytes(text){return new Uint8Array(Array.from(text,c=>c.charCodeAt(0)));}
function response(result,options={}){
  const text=JSON.stringify({ok:true,result}),chunks=options.chunks||[bytes(text)];let index=0;
  const observed={cancelled:0,released:0,read:0};
  return {observed,status:options.status||200,redirected:!!options.redirected,
    headers:{get:name=>name==='Content-Type'?(options.type||'application/json; charset=utf-8'):name==='Content-Length'?(options.length===undefined?String(text.length):options.length):null},
    body:{getReader:()=>({read:async()=>{observed.read++;if(options.failRead)throw Error('lost response');return index<chunks.length?{done:false,value:chunks[index++]}:{done:true};},
      cancel:async()=>{observed.cancelled++;},releaseLock:()=>{observed.released++;}})}};
}
const input={goal:'Document feature',allowed_paths:['docs/welcome.md'],acceptance:{positive:['Includes example'],negative:['Rejects unrelated changes']}};
function flow(committed=false){return {format:'lite-console-flow/1',source:'synthetic_fixture',project_id:'fixed-project',handle,wp_id:'WP-DOC-fixture',...input,
  registration:{operation_id:'console:fixed:register',status:committed?'committed':'absent'},authorization:{input_available:false,operation_id:null,receipt_status:'absent',current_state:null,expires_at:null},
  task_state:committed?'planned':null,revision:committed?2:1,consistency_error_count:0,reconciliation_required:false,writable_phase:committed?'none':'register',execution_admission:'not_checked',worker_execution_supported:false};}
function describe(){return {format:'lite-console-flow/1',source:'synthetic_fixture',project_id:'fixed-project',allowed_paths:input.allowed_paths,handle:null,flow:null,worker_execution:false};}
let passed=0,failed=0;
async function test(name,fn){try{await fn();passed++;print('BRIDGE PASS '+name);}catch(error){failed++;print('BRIDGE FAIL '+name+': '+error.message);}}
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
  print(JSON.stringify({bridge_checks:passed+failed,passed,failed,browser_execution:false,http_execution:false,native_unicode_decoder_verified:false}));
  if(failed)quit(1);
}
main().catch(error=>{print(String(error));quit(1);});

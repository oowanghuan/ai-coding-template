/* Loaded only by the fixed loopback serving path, never by the static preview. */
(function () {
  'use strict';
  const LIMIT=512*1024,WAIT_MS=120000;
  function requireValue(ok){if(!ok)throw Error('local bridge unavailable');}
  async function readJSON(response,lifetime){
    lifetime.active();
    requireValue(response&&response.status===200&&!response.redirected);
    requireValue(/^application\/json(?:\s*;\s*charset=utf-8)?$/i.test(response.headers.get('Content-Type')||''));
    const declared=response.headers.get('Content-Length');
    if(declared!==null)requireValue(/^[0-9]+$/.test(declared)&&Number(declared)<=LIMIT);
    requireValue(response.body&&typeof response.body.getReader==='function');
    lifetime.active();
    const reader=response.body.getReader(),chunks=[];let total=0;
    lifetime.reader(reader);
    try{
      for(;;){
        lifetime.active();
        const part=await reader.read();lifetime.active();if(part.done)break;
        requireValue(part.value instanceof Uint8Array);total+=part.value.byteLength;
        requireValue(total<=LIMIT);chunks.push(part.value);
      }
    }catch(error){lifetime.cancel();throw Error('local bridge response unavailable');}
    finally{lifetime.release();}
    lifetime.active();
    const bytes=new Uint8Array(total);let offset=0;
    chunks.forEach(chunk=>{bytes.set(chunk,offset);offset+=chunk.byteLength;});
    const value=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(bytes));
    lifetime.active();
    requireValue(value&&typeof value==='object'&&!Array.isArray(value)&&
      Object.keys(value).sort().join('|')==='ok|result'&&value.ok===true);
    return value.result;
  }
  function createSender(fetchFunction,origin,capability){
    requireValue(typeof fetchFunction==='function'&&typeof origin==='string'&&/^http:\/\/127\.0\.0\.1:[1-9][0-9]{0,4}$/.test(origin));
    requireValue(Number(origin.split(':').pop())>=1024&&Number(origin.split(':').pop())<=65535);
    requireValue(typeof capability==='string'&&/^[0-9a-f]{64}$/.test(capability));
    return async function send(action,payload){
      requireValue(['describe','draft','register','authorize','status','quality-status','execution-status','execute-fixture','resource-status','native-status','execute-native','collect-native'].includes(action));
      requireValue(typeof AbortController==='function'&&typeof setTimeout==='function'&&typeof clearTimeout==='function');
      const controller=new AbortController();let expired=false,reader=null,cancelled=false,released=false,timer;
      const lifetime={
        active:()=>requireValue(!expired),
        reader:value=>{reader=value;},
        cancel:()=>{
          if(!reader||cancelled)return;cancelled=true;
          // Cancellation may never settle or may reject later. Neither outcome
          // can hold the caller pending, and rejection must remain observed.
          try{Promise.resolve(reader.cancel()).catch(()=>{});}catch(ignored){}
        },
        release:()=>{if(reader&&!released){try{reader.releaseLock();released=true;}catch(ignored){}}}
      };
      function abort(){try{controller.abort();}catch(ignored){}lifetime.cancel();lifetime.release();}
      // One total client-wait deadline, never renewed per chunk. Browser timer
      // scheduling is not a wall-clock guarantee and cannot interrupt synchronous
      // JS or prove that any backend invocation/worker has stopped.
      const deadline=new Promise((resolve,reject)=>{
        timer=setTimeout(()=>{expired=true;reject(Error('local bridge wait expired'));abort();},WAIT_MS);
      });
      // No retries, credential cookies, redirects, URL capabilities or storage.
      // A failed request propagates to V4TaskFlow's original-handle/unknown logic.
      const operation=(async()=>{
        lifetime.active();
        const response=await fetchFunction(origin+'/api/flow',{
        // Fetch may serialize Origin as null for same-origin POST under
        // no-referrer. Keep the precise-origin contract without sending any
        // cross-origin referrer; the capability fragment was already removed.
        method:'POST',mode:'same-origin',credentials:'omit',cache:'no-store',redirect:'error',referrerPolicy:'same-origin',signal:controller.signal,
        headers:{'Content-Type':'application/json','Authorization':'Bearer '+capability},
        body:JSON.stringify({action,payload})
        });
        lifetime.active(); // A late fetch must not acquire or start a body reader.
        return readJSON(response,lifetime);
      })();
      // Promise.race observes late operation success/rejection; only its winner
      // reaches the caller. A late body result never updates the client flow.
      try{return await Promise.race([operation,deadline]);}
      catch(error){abort();throw Error('local bridge response unavailable');}
      finally{clearTimeout(timer);}
    };
  }
  async function attach(browser,flow){
    // Capture once, then remove the fragment BEFORE any asynchronous call.
    // history failure is fatal: never keep a capability in the visible URL.
    const location=browser.location,fragment=location.hash;
    const origin=location.origin,path=location.pathname,query=location.search;
    requireValue(/^http:\/\/127\.0\.0\.1:[1-9][0-9]{0,4}$/.test(origin)&&['/','/index.html'].includes(path));
    if(fragment)browser.history.replaceState(null,'',path);
    requireValue(query===''&&/^#v4-cap=[0-9a-f]{64}$/.test(fragment));
    const sender=createSender(browser.fetch.bind(browser),origin,fragment.slice('#v4-cap='.length));
    requireValue(flow&&typeof flow.bindTrustedAdapter==='function');
    const resources=globalThis.V4Resources;
    const connected=await flow.bindTrustedAdapter(async(action,payload)=>{
      const result=await sender(action,payload);
      // A display read never changes the original task request's outcome or
      // retries it. Resource failures have their own stale-observation notice.
      if(resources&&action!=='describe'&&action!=='resource-status'){
        try{Promise.resolve(resources.afterAction(result.project_id)).catch(()=>{});}catch(ignored){}
      }
      return result;
    });
    if(resources&&connected&&connected.binding){
      try{await resources.bindTrustedAdapter(sender,connected.binding.project_id,connected.binding.source);}catch(ignored){}
    }
    return connected;
  }
  globalThis.V4LocalBridge=Object.freeze({createSender,attach});
  if(typeof window!=='undefined'&&typeof document!=='undefined'){
    attach(window,globalThis.V4TaskFlow).catch(()=>{
      const notice=document.getElementById('flow-connection');
      if(notice)notice.textContent='本机连接未建立。请使用可信启动器提供的入口；不要重复提交未知操作。';
    });
  }
})();

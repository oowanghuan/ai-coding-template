/* Loaded only by the fixed loopback serving path, never by the static preview. */
(function () {
  'use strict';
  const LIMIT=512*1024;
  function requireValue(ok){if(!ok)throw Error('local bridge unavailable');}
  async function readJSON(response){
    requireValue(response&&response.status===200&&!response.redirected);
    requireValue(/^application\/json(?:\s*;\s*charset=utf-8)?$/i.test(response.headers.get('Content-Type')||''));
    const declared=response.headers.get('Content-Length');
    if(declared!==null)requireValue(/^[0-9]+$/.test(declared)&&Number(declared)<=LIMIT);
    requireValue(response.body&&typeof response.body.getReader==='function');
    const reader=response.body.getReader(),chunks=[];let total=0;
    try{
      for(;;){
        const part=await reader.read();if(part.done)break;
        requireValue(part.value instanceof Uint8Array);total+=part.value.byteLength;
        requireValue(total<=LIMIT);chunks.push(part.value);
      }
    }catch(error){try{await reader.cancel();}catch(ignored){}throw Error('local bridge response unavailable');}
    finally{reader.releaseLock();}
    const bytes=new Uint8Array(total);let offset=0;
    chunks.forEach(chunk=>{bytes.set(chunk,offset);offset+=chunk.byteLength;});
    const value=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(bytes));
    requireValue(value&&typeof value==='object'&&!Array.isArray(value)&&
      Object.keys(value).sort().join('|')==='ok|result'&&value.ok===true);
    return value.result;
  }
  function createSender(fetchFunction,origin,capability){
    requireValue(typeof fetchFunction==='function'&&typeof origin==='string'&&/^http:\/\/127\.0\.0\.1:[1-9][0-9]{0,4}$/.test(origin));
    requireValue(Number(origin.split(':').pop())>=1024&&Number(origin.split(':').pop())<=65535);
    requireValue(typeof capability==='string'&&/^[0-9a-f]{64}$/.test(capability));
    return async function send(action,payload){
      requireValue(['describe','draft','register','authorize','status','quality-status','execution-status','execute-fixture'].includes(action));
      // No retries, credential cookies, redirects, URL capabilities or storage.
      // A failed request propagates to V4TaskFlow's original-handle/unknown logic.
      const response=await fetchFunction(origin+'/api/flow',{
        // Fetch may serialize Origin as null for same-origin POST under
        // no-referrer. Keep the precise-origin contract without sending any
        // cross-origin referrer; the capability fragment was already removed.
        method:'POST',mode:'same-origin',credentials:'omit',cache:'no-store',redirect:'error',referrerPolicy:'same-origin',
        headers:{'Content-Type':'application/json','Authorization':'Bearer '+capability},
        body:JSON.stringify({action,payload})
      });
      return readJSON(response);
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
    return flow.bindTrustedAdapter(sender);
  }
  globalThis.V4LocalBridge=Object.freeze({createSender,attach});
  if(typeof window!=='undefined'&&typeof document!=='undefined'){
    attach(window,globalThis.V4TaskFlow).catch(()=>{
      const notice=document.getElementById('flow-connection');
      if(notice)notice.textContent='本机连接未建立。请使用可信启动器提供的入口；不要重复提交未知操作。';
    });
  }
})();

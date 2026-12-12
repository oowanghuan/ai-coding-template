'use strict';
/* Fixed 16-case compatibility adapter, not an isolation boundary.
 * Only the separately reviewed container supplies isolation. This file neither
 * creates that container nor authorizes execution. The outer controller owns
 * the 45-second total timeout including preflight. No product/test bytes are rewritten or instrumented.
 */
const fs=require('node:fs');
const crypto=require('node:crypto');
const vm=require('node:vm');

process.exitCode=1; // Pending Promises without a completed summary cannot pass.
const INPUTS=Object.freeze({
  '/console/task-flow.js':Object.freeze({path:'/input/task-flow.js',sha256:'2b0614320e9e6785e0b9b503b87afa0f5e54add645ee9775c3e1363ab5aa6001'}),
  '/console/local-bridge.js':Object.freeze({path:'/input/local-bridge.js',sha256:'f6941fc41d5f37308b1075e5ee827699f29b360d130ded18a2b7940de55e96b2'}),
  '/console/bridge_checks.js':Object.freeze({path:'/input/bridge_checks.js',sha256:'e741cf06851d7816285b5ee7eb73f8a317a52d3e5d69227b4ab64d72b43acf5e'})
});
const sources=new Map(),loaded=new Set();
let context,failed=false,summary=null,summaryCount=0,passLines=0,outputBytes=0;

function fail(reason){
  failed=true;process.exitCode=1;
  process.stderr.write('ADAPTER FAILURE: '+String(reason).slice(0,1000)+'\n');
}
function print(...values){
  const line=values.map(value=>String(value)).join(' ');
  outputBytes+=Buffer.byteLength(line,'utf8')+1;
  if(outputBytes>131072){fail('fixed output limit exceeded');throw Error('adapter output limit');}
  process.stdout.write(line+'\n');
  if(line.startsWith('BRIDGE PASS '))passLines++;
  if(line.startsWith('BRIDGE FAIL '))failed=true;
  let value;
  try{value=JSON.parse(line);}catch(ignored){return;}
  if(!value||typeof value!=='object'||Array.isArray(value)||!Object.hasOwn(value,'bridge_checks'))return;
  summaryCount++;
  const fields=['bridge_checks','passed','failed','browser_execution','http_execution','native_unicode_decoder_verified'].sort();
  if(summaryCount!==1||Object.keys(value).sort().join('|')!==fields.join('|')||
      value.bridge_checks!==16||value.passed!==16||value.failed!==0||
      value.browser_execution!==false||value.http_execution!==false||value.native_unicode_decoder_verified!==false){
    fail('missing, duplicate or invalid exact 16-case summary');return;
  }
  summary=value;
}
function load(name){
  if(typeof name!=='string'||!sources.has(name)||loaded.has(name)){
    fail('unexpected or repeated fixed load');throw Error('fixed load refused');
  }
  loaded.add(name);
  return new vm.Script(sources.get(name),{filename:name}).runInContext(context);
}
function quit(code){
  // The fixed checks never quit on success. Treat every explicit quit as failure,
  // so a premature quit(0) cannot mask pending cases or bypass the final summary.
  fail('fixed checks requested quit '+String(code));
  throw Error('fixed checks quit');
}

process.on('unhandledRejection',()=>fail('unhandled asynchronous rejection'));
process.on('uncaughtException',()=>fail('uncaught asynchronous exception'));
process.once('beforeExit',()=>{
  const complete=!failed&&summaryCount===1&&summary!==null&&passLines===16&&
    loaded.size===3&&Object.keys(INPUTS).every(name=>loaded.has(name));
  process.exitCode=complete?0:1;
  if(!complete)process.stderr.write('ADAPTER FAILURE: fixed run did not complete successfully\n');
});

try{
  if(process.argv.length!==3||process.argv[1]!=='/input/container-preflight.cjs'||
      !/^[0-9a-f]{64}$/.test(process.argv[2]))throw Error('exact preflight entry and manifest pin required');
  if(process.platform!=='linux'||process.arch!=='arm64'||!process.versions.node.startsWith('22.')){
    throw Error('reviewed Node 22 Linux ARM64 runtime required');
  }
  for(const [name,input] of Object.entries(INPUTS)){
    const fd=fs.openSync(input.path,fs.constants.O_RDONLY|fs.constants.O_NOFOLLOW);
    try{
      const before=fs.fstatSync(fd);
      if(!before.isFile()||before.nlink!==1||before.size>1048576)throw Error('fixed regular bounded input required');
      const bytes=fs.readFileSync(fd),after=fs.fstatSync(fd);
      if(bytes.length!==before.size||before.ino!==after.ino||before.dev!==after.dev||before.size!==after.size||
          before.mtimeMs!==after.mtimeMs||before.ctimeMs!==after.ctimeMs||
          crypto.createHash('sha256').update(bytes).digest('hex')!==input.sha256){
        throw Error('fixed input bytes changed or hash mismatch');
      }
      sources.set(name,bytes.toString('utf8'));
    }finally{fs.closeSync(fd);}
  }
  const globals=Object.create(null);
  Object.defineProperties(globals,{
    CONSOLE_ROOT:{value:'/console',enumerable:true},
    load:{value:load,enumerable:true},print:{value:print,enumerable:true},quit:{value:quit,enumerable:true}
  });
  // No process, require, Buffer, native fetch, native timer, DOM or AbortController
  // is injected. Original tests install their own deterministic API shims.
  context=vm.createContext(globals,{name:'fixed-bridge-sixteen'});
  load('/console/bridge_checks.js');
}catch(error){fail(error&&error.message?error.message:'fixed adapter failure');}

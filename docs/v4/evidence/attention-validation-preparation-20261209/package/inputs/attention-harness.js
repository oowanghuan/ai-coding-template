/* Exact original attention16 extraction; not a browser or an independent VM security boundary.
 * Only the separately reviewed outer offline container isolates this fixture. */
'use strict';
const fs=require('node:fs'),crypto=require('node:crypto'),vm=require('node:vm');
const ROOT='/input',hash=value=>crypto.createHash('sha256').update(value).digest('hex');
const need=(value,reason)=>{if(!value)throw Error(reason);};
function read(name){const path=ROOT+'/'+name,st=fs.lstatSync(path);need(st.isFile()&&!st.isSymbolicLink()&&st.nlink===1&&st.size<=262144,'fixed input shape');return fs.readFileSync(path,'utf8');}
const contract=JSON.parse(read('suite-contract.json'));
need(contract.format==='v4-exact-attention-contract/1'&&contract.cases.length===16&&new Set(contract.cases).size===16,'fixed attention cases');
const originals=Object.fromEntries(Object.entries(contract.source_sha256).map(([name,pin])=>{const value=read(name);need(hash(value)===pin,'original source drift');return [name,value];}));
const consoleSource=originals['original-tests/console_checks.js'],attentionSource=originals['original-tests/attention_checks.js'];
const assertText='function assert(condition,message){if(!condition)throw Error(message);}\n';
const copyText='function copy(value){return JSON.parse(JSON.stringify(value));}\n';
const begin='class Element {',end="load(CONSOLE_ROOT+'/app.js');\n",tail="load(CONSOLE_TEST_ROOT+'/console_checks.js');\n";
function unique(source,part){need(source.split(part).length===2,'nonunique extraction boundary');return source.indexOf(part);}
unique(consoleSource,assertText);unique(consoleSource,copyText);const start=unique(consoleSource,begin),stop=unique(consoleSource,end)+end.length;
unique(attentionSource,tail);need(attentionSource.endsWith(tail),'unexpected attention entry suffix');
const spans={helpers:assertText+copyText,dom_setup:consoleSource.slice(start,stop),attention_definition:attentionSource.slice(0,-tail.length)};
for(const [key,value] of Object.entries(spans)){need(hash(value)===contract.extraction[key].sha256&&Buffer.byteLength(value)===contract.extraction[key].bytes,'original extraction bytes changed');}
const effects={fetch:0,storage:0,worker:0,xhr:0,console_old_tests:0};
const lines=[],loads=[],outcomes=[],summaries=[];
function forbidden(key){return function(){effects[key]++;throw Error('unexpected '+key);};}
const box={CONSOLE_ROOT:'/assets',CONSOLE_HTML:originals['assets/index.html'],fetch:forbidden('fetch'),Worker:forbidden('worker'),XMLHttpRequest:forbidden('xhr'),print(value){
  need(typeof value==='string'&&lines.length<40&&value.length<=8192,'bounded original output');lines.push(value);
  if(value.startsWith('ATTENTION PASS '))outcomes.push({name:value.slice(15),passed:true});
  else if(value.startsWith('ATTENTION FAIL ')){const name=contract.cases.find(name=>value.startsWith('ATTENTION FAIL '+name+': '));need(name,'unrecognized original failure');outcomes.push({name,passed:false});}
  else if(value.startsWith('{'))summaries.push(JSON.parse(value));
  else {effects.console_old_tests++;throw Error('unexpected old-suite output');}
}};
for(const key of ['localStorage','sessionStorage'])Object.defineProperty(box,key,{get:forbidden('storage')});
const context=vm.createContext(box,{codeGeneration:{strings:false,wasm:false}});
box.load=function(path){need(['/assets/model.js','/assets/demo.js','/assets/app.js'].includes(path),'unselected load refused');const name='assets/'+path.slice('/assets/'.length);need(!loads.includes(name),'duplicate candidate load');loads.push(name);vm.runInContext(originals[name],context,{timeout:2000,filename:name});};
const result={format:'v4-attention-exact-result/1',expected:contract.cases,cases:outcomes,lines,effects,success:false,old_console_cases_executed:0,browser_layout_verified:false,node_version:process.version,source_sha256:contract.source_sha256,extraction:contract.extraction};
(async()=>{
 try{
  vm.runInContext(spans.helpers,context,{timeout:1000,filename:'original-console-helpers'});
  box.load('/assets/model.js');box.load('/assets/demo.js');
  vm.runInContext(spans.dom_setup,context,{timeout:2000,filename:'original-console-dom-setup'});
  vm.runInContext(spans.attention_definition,context,{timeout:1000,filename:'original-attention-definition'});
  await vm.runInContext('V4AttentionChecks({nodes,nav,copy,assert})',context,{timeout:2000,filename:'selected-attention-entry'});
  need(outcomes.length===16&&outcomes.every((row,i)=>row.name===contract.cases[i]&&row.passed===true),'exact original sixteen results');
  need(summaries.length===1&&summaries[0].attention_checks===16&&summaries[0].passed===16&&summaries[0].failed===0&&summaries[0].browser_layout_verified===false,'original completion summary');
  need(loads.join(',')==='assets/model.js,assets/demo.js,assets/app.js','fixed load sequence');
  need(Object.values(effects).every(n=>n===0),'unexpected effects');
  for(const [name,pin] of Object.entries(contract.source_sha256))need(hash(read(name))===pin,'original input mutation');
  result.original_summary=summaries[0];result.success=true;
 }catch(error){result.error_type=error.name;result.error_message=String(error.message).slice(0,2048);result.trace=String(error.stack).slice(0,8192);}
 result.count=outcomes.length;result.passed=outcomes.filter(x=>x.passed).length;result.failed=outcomes.filter(x=>!x.passed).length;result.loads=loads;
 process.stdout.write(JSON.stringify(result)+'\n');process.exitCode=result.success?0:2;
})().catch(error=>{process.stdout.write(JSON.stringify({format:'v4-attention-exact-fatal/1',error:String(error).slice(0,2048)})+'\n');process.exitCode=2;});

// Real Store.inspect output from an isolated synthetic project, not UI demo data.
const root=scriptArgs[1],source=scriptArgs[2];
std.loadScript(root+'/model.js');
const states=JSON.parse(std.loadFile(source));
const before=V4View.project(states.before),after=V4View.project(states.after);
if(before.workers.length!==3||before.groups.length!==2||!before.workers.every(w=>w.status==='available'))throw Error('real Store projection mismatch');
if(after.workers.filter(w=>w.status==='quota_limited').length!==2||after.workers.find(w=>w.id==='worker-c').status!=='available')throw Error('shared group isolation mismatch');
if(after.groups.find(g=>g.id==='Q1').retryAt!==null||after.executionAuthorized)throw Error('fabricated recovery or authority');
print(JSON.stringify({actual_store_projection:true,workers:3,groups:2,limited_workers:2,independent_worker:'available',model_calls:0}));

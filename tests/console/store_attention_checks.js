// Actual Store.inspect observations from a trusted synthetic fixture under A01.
const root=scriptArgs[1],source=scriptArgs[2];
std.loadScript(root+'/model.js');
const inputs=JSON.parse(std.loadFile(source)),view=V4View.project(inputs.observed),bad=V4View.project(inputs.inconsistent);
if(view.paused!==true||view.budget!=='unknown'||view.consistencyCount!==0)throw Error('project observations lost');
if(view.tasks[0].blockerCount!==1||!view.tasks[0].blockers[0].includes('original scope'))throw Error('actual string blocker lost');
if(view.checkpoints[0].unknown!==1||!view.checkpoints[0].unknownKnown)throw Error('actual object operation shape lost');
if(!view.attention.items.some(x=>x.kind==='task'&&x.id==='WP-A')||!view.attention.items.some(x=>x.kind==='checkpoint'))throw Error('actual record not locatable');
if(bad.consistencyCount!==inputs.inconsistent.consistency_errors.length||!bad.consistencyCount)throw Error('controller count lost');
const output=JSON.stringify([view,bad]);
if(output.includes('PRIVATE_UNKNOWN_PAYLOAD')||output.includes('PRIVATE_RECONCILIATION')||output.includes('unknown-principal:'))throw Error('private diagnostics expanded');
if(view.executionAuthorized||bad.executionAuthorized)throw Error('projection granted execution');
print(JSON.stringify({actual_store_attention:true,blocking_conditions_shape:'string_array',unknown_operations_shape:'object_array',
  project_paused:view.paused,budget:view.budget,blockers:view.tasks[0].blockerCount,unknown_operations:view.checkpoints[0].unknown,
  consistency_count:bad.consistencyCount,authority_written:false,engineering_accepted:false}));

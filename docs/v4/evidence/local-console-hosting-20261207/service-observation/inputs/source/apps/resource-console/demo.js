/* Synthetic UI fixture. No real project, provider availability or evidence claim. */
globalThis.V4Demo = (function () {
  const workers=[
    ['worker-design','claude-code','anthropic','local-mac','running','team-subscription',['code','architecture']],
    ['worker-review','codex','openai','local-mac','available','review-subscription',['review','test']],
    ['worker-build','fixture-executor','synthetic','build-host','quota_limited','shared-compute',['test','build']],
    ['worker-docs','fixture-executor','synthetic','build-host','recovering','shared-compute',['docs']],
    ['worker-elastic','custom-agent','enterprise-model','remote-host','offline','elastic-budget',['code']]
  ];
  const tasks=[['WP-DEMO-01','统一工作区检查','in_progress','worker-design'],['WP-DEMO-02','检查点恢复验证','paused','worker-build'],['WP-DEMO-03','独立交付评审','ready',null],['WP-DEMO-04','接入说明更新','submitted','worker-docs']];
  const runtime={format:'worker-runtime/1',workers:{},groups:{},policy:{}};
  workers.forEach(([id,tool,provider,host,status,group,capabilities])=>{
    runtime.workers[id]={status,quota_group:group,resource:{agent_tool:tool,model_provider:provider,model:null},mode:id==='worker-elastic'?'elastic':'dedicated',authenticated:true,authorized:true,stop_confirmed:status==='available',heartbeat_at:'2026-11-29T00:00:00Z'};
    runtime.groups[group]={limited:group==='shared-compute',retry_at:null,reason:group==='shared-compute'?'synthetic quota event':null};
  });
  const milestones={review_passed:{status:'pending',subject_sha:null},merged:{status:'pending',subject_sha:null},engineering_accepted:{status:'pending',subject_sha:null}};
  const snapshot={schema_version:'0.2',project:{id:'资源池演示',profile:'lite',state_backend:'local_git',paused:false,budget:'available'},
    providers:workers.map(([id,adapter,provider])=>({id:'provider-'+id,adapter})),
    workers:workers.map(([id,tool,provider,host,status,group,capabilities])=>({id,host_ref:host,provider_ref:'provider-'+id,capabilities,role_refs:['role-engineer']})),
    assignments:tasks.filter(t=>t[3]).map(([id,title,status,worker])=>({id:'assignment-'+id,wp_ref:id,worker_ref:worker,state:status==='in_progress'?'active':'revoked'})),
    work_packages:tasks.map(([id,title,state,worker])=>({id,title,state,risk:'medium',accountable_role:'role-engineer',assignment_ref:worker?'assignment-'+id:null,
      dependencies:id==='WP-DEMO-03'?[{wp_ref:'WP-DEMO-01'}]:[],baseline_sha:'a'.repeat(40),evidence_refs:[],milestones,checkpoint_ref:id==='WP-DEMO-02'?'checkpoint-demo':null,blocking_conditions:state==='paused'?['核对原写者与未决操作']:[]})),
    checkpoints:[{id:'checkpoint-demo',wp_ref:'WP-DEMO-02',created_at:'2026-11-29T00:00:00Z',baseline_sha:'a'.repeat(40),remaining:['确认全部写者停止','核对未知操作'],unknown_operations:[{id:'synthetic-unknown'}],next_actions:['保全成果后核对原执行权'],uncommitted:[{location:'.ai-org/checkpoints/checkpoint-demo'}],evidence_refs:[]}]
  };
  return {state:{format:'local-state/1',revision:12,snapshot,worker_runtime:runtime},observed_at:'2026-11-29T00:00:00Z',consistency_errors:[]};
})();

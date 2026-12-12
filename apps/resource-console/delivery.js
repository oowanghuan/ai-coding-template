/* Only the bundled, revision-pinned public excerpt is supported here. */
(async () => {
  'use strict';
  const byId = id => document.getElementById(id);
  const snapshot = globalThis.V4_DELIVERY_SNAPSHOT;
  if (!snapshot || !globalThis.V4Management || !globalThis.crypto?.subtle) return;
  // Capture immutable JSON bytes before the asynchronous check.
  const encoded = JSON.stringify(snapshot);
  const digest = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(encoded));
  const actual = Array.from(new Uint8Array(digest), n => n.toString(16).padStart(2, '0')).join('');
  if (actual !== 'f63070f1ae705e6385953a78e709ae7e6d706694eb630f1cab09eb2e6eca9079') return;
  const {ledgerText, metadata} = JSON.parse(encoded);
  const model = V4Management.parseLedger(ledgerText, {...metadata, now:new Date().toISOString()});
  if (!model.valid || !model.readOnly || model.executionAuthorized || model.goal.assessment !== 'incomplete') return;

  const summaries = {
    'wp303-console-attention':['前端交付与验收','核对本版原型，分开真实项目与模拟操作。'],
    'issue15-natural-delivery':['无人干预的连续交付','原 31 项已离线通过。仍需自然空闲唤醒、连续交付和实际额度恢复证据。'],
    'wp302-stopped-observer':['停止旧写者','需验证所有写者已停止，才可进行真实接管。'],
    'wp303-native-first-delivery':['真实 Worker 首单','旧站已退出 255，窗口已过。先查原节点与未决操作。'],
    'wp303-linux-quality-prepare-case-runtime':['Linux 质量检查','核对原失败和纳秒时间戳，不能重试旧操作。']
  };
  const labels = {ready:'当时可推进',blocked:'受阻',done:'局部完成',unknown:'当前状态待核'};
  const add = (parent,tag,text) => {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    parent.append(node);
    return node;
  };
  function row(parent,task,compact) {
    const [title,description] = summaries[task.id] || [task.id,task.progress.milestone];
    const details = add(parent,'details');
    const summary = add(details,'summary',title);
    add(summary,'small',[task.wpId, task.owner, labels[task.status]].join(' · '));
    add(details,'p',description);
    if (task.blockedReason) {
      add(details,'b','阻塞记录');
      add(details,'p',task.blockedReason);
    }
    add(details,'b','原账本中的下一步');
    add(details,'p',task.nextAction);
    if (compact) return;
    add(details,'b','验收标准');
    const criteria = add(details,'ul');
    task.acceptance.forEach(line => add(criteria,'li',line));
    add(details,'b','该版本的进展记录');
    add(details,'p',task.progress.milestone);
    add(details,'code',task.progress.checkpoint);
    if (task.dependencies.length) add(details,'p','依赖　'+task.dependencies.map(d => d.id).join('、'));
    const refs = add(details,'ul');
    for (const ref of task.evidence) {
      const link = add(add(refs,'li'),'a',ref.label);
      link.href = ref.href;
      link.rel = 'noreferrer';
    }
  }
  // This ordered mapping only applies to the exact ledger bytes checked above.
  // Keep the reviewed subject distinct from the commit containing its report.
  const original = model.tasks.find(t => t.id === 'wp303-console-attention');
  const history = '6aa1242390647e38234489030a286eac87f91c53';
  const demo = '60da56b649c42d81d098e3c821ffb9ffc491a8b5';
  const submission = '083f091be5d593c8fe3f6e0261b949bcae8d0fa7';
  const evidence = '../../docs/v4/evidence/';
  const historicalReview = evidence+'console-acceptance-reconciliation-20261209/INDEPENDENT-REVIEW.json';
  const demoReview = evidence+'od14-resume-20261212/ui-review.json';
  const criteria = [
    {
      title:'缺失信息与隐私保护', status:'缺少实测', subject:history,
      artifact:evidence+'console-attention-20261204/README.md', label:'原关注事项设计与源码记录',
      verdict:'历史独立复核仅确认资源接口的未知值处理与字段限制。原关注事项未验收。',
      gap:'仍需核对缺失、矛盾的资源信息，以及对象内容隐藏和列表上限。'
    },
    {
      title:'导入、更换与清空工作区', status:'缺少实测', subject:history,
      artifact:evidence+'live-resource-projection-20261207/runtime/reviews/final/REPORT.md', label:'临时 Store 与导入检查报告',
      verdict:'历史独立复核确认临时 Store 投影和部分导入测试通过，未覆盖关注事项的完整路径。',
      gap:'缺少任务和检查点直达、失败导入保留原值、更换后关闭旧详情、清空与四种阻塞详情的验证。'
    },
    {
      title:'独立复核与边界场景', status:'缺少独立实测', subject:history,
      artifact:evidence+'live-resource-projection-20261207/runtime/input-revisions/r1/node-resource-adapter.cjs.txt', label:'原测试选择器',
      verdict:'历史独立复核发现后续运行没有选中原关注事项的 16 项检查。只有相关组件的局部结论。',
      gap:'缺少原场景执行回执与布局验证。新页面的浏览器结果不能填补这项空白。'
    },
    {
      title:'从项目目标追溯到责任与成果', status:'限只读视图', subject:history,
      artifact:evidence+'management-console-20261208/RESULT.json', label:'原管理视图交付记录',
      verdict:'历史独立复核确认管理视图能展示来源、责任、标准、证据和后续动作，未把任务数量当作项目完成率。',
      gap:'目标拆解的完整性、真实分派和管理写回仍未证明。'
    },
    {
      title:'过期、冲突与操作权限', status:'限管理视图', subject:history,
      artifact:evidence+'management-console-20261208/independent-result-review.json', label:'管理视图边界测试',
      verdict:'历史独立复核覆盖管理视图的缺失、过期、冲突与权限保留。只读展示不产生执行授权。',
      gap:'原关注事项的缺失字段仍待核实。不能据此验收完整工作包或 Lite Alpha。'
    },
    {
      title:'找到本轮成果并复现', status:'限离线说明', subject:submission,
      artifact:'../../docs/v4/prototype/README.md', label:'原型与复现步骤', review:demoReview,
      verdict:'Advisor 在 #3 评论 7649316516 确认原总览入口与可观察标准。非作者浏览器报告只检查该提交引用的模拟原型。',
      gap:'单项费用和用量未知。未获 Owner 设计签认，也没有可据此放行的真实执行。'
    },
    {
      title:'退回 A 后检查 B 是否继续等待', status:'限模拟走查', subject:demo,
      artifact:'../../docs/v4/prototype/index.html', label:'送审的离线原型', review:demoReview,
      verdict:'非作者在 Chromium 完成六组检查。退回时 B 等待，核对修订版并模拟回写后 B 可安排，未自动分派。',
      gap:'固定情景无法判定任意自定义标准。真实资源、交付检查和回写仍待验证。'
    }
  ];
  if (original?.acceptance.length !== criteria.length) return;
  function link(parent,kind,label,href) {
    const a = add(parent,'a',label);
    a.className = kind;
    a.href = href;
  }
  const entries = criteria.map((item,index) => {
    const details = add(byId('criteria'),'details');
    details.dataset.criterion = String(index+1);
    const summary = add(details,'summary');
    add(summary,'span',(index+1)+'　'+item.title);
    add(summary,'small',item.status);
    const body = add(details,'div');
    add(body,'b','标准原文');
    add(body,'p',original.acceptance[index]).lang = 'en';
    add(body,'b','独立结论');
    add(body,'p',item.verdict);
    add(body,'b','尚待验证');
    add(body,'p',item.gap);
    add(body,'code','送审版本 '+item.subject);
    if (item.subject === submission) add(body,'code','原型版本 '+demo);
    link(body,'artifact',item.label,item.artifact);
    link(body,'verdict',item.review ? '原型独立报告' : '原五项独立报告',item.review || historicalReview);
    return details;
  });
  function filterInspection() {
    const gaps = byId('gaps-only').checked;
    entries.forEach((entry,index) => { entry.hidden = gaps && index >= 3; });
    byId('inspection-count').textContent = gaps ? '显示原验收缺证的 3 项。其他项目仍有范围限制。' : '显示原验收 5 项与 OD-14 新增 2 项。';
  }
  byId('gaps-only').addEventListener('change',filterInspection);
  filterInspection();
  const source = byId('source');
  add(source,'b',model.provenance.freshness === 'stale' ? '快照已过期 · 仅可查历史' : '固定快照 · 无实时连接');
  add(source,'time','观察于 '+metadata.observedAt.slice(0,16).replace('T',' ')+' UTC').dateTime = metadata.observedAt;
  add(source,'code',metadata.revision);
  const filter = byId('filter');
  const rows = model.tasks.slice().sort((a,b) => Number(b.declaredStatus==='ready')-Number(a.declaredStatus==='ready'));
  function render() {
    const visible = rows.filter(t => filter.value === 'all' ||
      (filter.value === 'open' ? t.status !== 'done' : t.status === filter.value));
    const list = byId('list');
    list.replaceChildren();
    byId('count').textContent = '显示 '+visible.length+' 条，原任务片段共 '+rows.length+' 条。';
    visible.forEach(t => row(list,t,false));
  }
  filter.addEventListener('change',render);
  render();
  rows.filter(t => t.status === 'blocked').forEach(t => row(byId('blocked'),t,true));
  byId('error').hidden = true;
  byId('content').hidden = false;
})().catch(() => {
  document.getElementById('content').hidden = true;
  document.getElementById('error').hidden = false;
});

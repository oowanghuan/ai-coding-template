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
  const source = byId('source');
  add(source,'b',model.provenance.freshness === 'stale' ? '快照已过期 · 仅可查历史' : '固定快照 · 无实时连接');
  add(source,'code',metadata.revision+' · '+metadata.observedAt);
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

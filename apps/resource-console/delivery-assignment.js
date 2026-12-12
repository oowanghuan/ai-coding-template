/* Read-only questions about one proposed output. No assignment or matching API. */
(function (global) {
  'use strict';
  function show({area,task,title,namedGap,taskTitle,tasks,plan,index,kind,add,button,fact,
                 sources,current,revise,back}) {
    const [output,role,criterion,proof] = plan.values[index];
    const letter = index===0 ? 'A' : 'B';
    const blocked = task.status==='blocked' || Boolean(task.blockedReason);
    const native = task.id==='wp303-native-first-delivery';
    const completed = task.declaredStatus==='done';
    const panel = add(area,'div');
    panel.id = 'assign-panel';
    panel.dataset.item = letter.toLowerCase();
    panel.dataset.task = task.id;
    panel.dataset.state = blocked ? 'blocked' : 'unconfirmed';
    panel.tabIndex = -1;
    panel.setAttribute('role','region');
    panel.setAttribute('aria-label','拟议交付 '+letter+' 的分派前核对');
    const valid = () => panel.isConnected && current();
    const actions = add(panel,'div');
    actions.className = 'revision-bar';
    button(actions,'← 返回交付 '+letter,() => {
      if (valid()) back();
    }).id = 'assign-back';
    button(actions,'修改拆解',() => {
      if (valid()) revise();
    }).id = 'assign-edit';
    const summary = add(panel,'div');
    summary.id = 'assign-summary';
    add(summary,'b',title+' · '+task.wpId+' / 拟议交付 '+letter);
    add(summary,'h3',output);
    add(summary,'strong',blocked ? '原任务仍受阻 · 暂不能分派' : '分派条件需核实');
    const impact = native ? '原 Ubuntu 节点状态与旧操作结果未知。即使没有登记前置，首单仍须等待对账。'
      : blocked ? '先核实原阻塞的解除记录。新建议不解除阻塞。'
      : completed ? '原任务已完成。需单独确认新工作的范围，原任务未重开。'
      : '原任务的就绪记录只适用于原工作。请先核实认领人、独立检查人和资源。';
    add(summary,'div',impact);

    const roles = add(panel,'div');
    roles.id = 'assign-roles';
    roles.className = 'assign-grid';
    const who = add(roles,'div');
    add(who,'b','谁负责交付？');
    const owners = add(who,'dl');
    fact(owners,'账本责任角色',task.owner || '未知');
    fact(owners,'本项建议角色',role);
    fact(owners,'实际认领人','未知');
    add(who,'p','Project Lead 请原责任方确认分工，索取绑定任务、版本和交付物的认领记录。角色相同也须核实。');
    const check = add(roles,'div');
    add(check,'b','谁能独立验收？');
    const review = add(check,'dl');
    fact(review,'独立检查人','未知');
    fact(review,'建议通过条件',criterion);
    fact(review,'拟索取证据',proof);
    add(check,'p','由非作者核定检查步骤和可观察结果，交验时对照准确版本、原件和独立结论。');

    const order = add(panel,'div');
    order.id = 'assign-order';
    if (plan.relation==='parallel') {
      add(order,'b','建议并行');
      add(order,'span','先由 Project Lead 确认输入互不依赖，核对两项是否争用同一设备或额度组。');
    } else if (index===0) {
      add(order,'b','建议 A 先交验');
      add(order,'span','请独立检查人保留 A 的版本与结论。B 等待 A 检查通过后再核实自身条件。');
    } else {
      add(order,'b','建议 B 等待 A');
      add(order,'span','需取得 A 的独立通过记录和对应版本，确认 B 可使用这份产出。当前结果未知。');
      add(order,'div','等待的产出 · '+plan.values[0][0]);
    }
    const links = add(panel,'div');
    links.className = 'assign-grid';
    const deps = add(links,'div');
    deps.id = 'assign-deps';
    add(deps,'b','账本直接前置');
    if (!task.dependencies.length) add(deps,'p','无登记。仍须核实环境和授权。');
    for (const dep of task.dependencies) {
      const before = tasks.find(t => t.id===dep.id);
      const state = {done:'局部完成',ready:'原任务就绪',blocked:'受阻'}[dep.status] || '未知';
      add(deps,'p',(before ? taskTitle(before) : dep.id)+' · '+state);
      add(deps,'code',dep.id);
    }
    if (task.dependencies.length) add(deps,'p','请逐项核对前置成果的版本和验收记录。');
    const gaps = add(links,'div');
    gaps.id = 'assign-gaps';
    add(gaps,'b','共用验收缺口');
    for (const id of task.gapIds) {
      const pair = add(gaps,'div');
      add(pair,'span',namedGap.get(id) || id);
      add(pair,'code',id);
    }
    add(gaps,'p',task.gapIds.length ? '核对影响范围，缺口本身不增加前置。' : '未列关联缺口，仍保留原验收标准。');

    const needs = add(panel,'div');
    needs.id = 'assign-needs';
    add(needs,'b','分派前，请谁补什么证据？');
    const requests = add(needs,'ul');
    if (native) {
      add(requests,'li','Project Lead 先取得原 Ubuntu 身份与可达性的当前只读记录，再核实旧写者隔离、安装和 Store 状态，以及过期 8d9e 的原操作回执与影响。结果未知，不得重放。');
    } else if (blocked) {
      add(requests,'li','Project Lead 先按原阻塞记录核对解除条件，请独立检查人确认解除证据。');
    }
    add(requests,'li','资源负责人提供最近核验时间、设备容量、Worker 能力、工具与模型供应商、共享额度组余量。实际可用性、费用和交期未知。');
    const auth = task.authorization;
    const expiry = auth.expiresAt ? '原到期时间 '+auth.expiresAt : '未登记期限';
    add(requests,'li','Project Lead 核对原授权 '+(auth.reference || '未知')+'（'+expiry+'）的范围和有效期，索取与本项及执行环境匹配的授权依据。本项执行权限未知。');
    const scope = kind==='scope' ? '范围变更须由 Owner 裁定。' :
      kind==='defect' ? '请对照未达标条款和复现证据，扩大范围或权限须由 Owner 裁定。' :
      '请确认新增标准能单独验收，扩大范围或权限须由 Owner 裁定。';
    add(needs,'p',scope+'Advisor 评审与独立检查分别记录。本页未登记、未分派。');

    const records = add(panel,'details');
    records.id = 'assign-records';
    add(records,'summary','核对任务、两版检查点与原始证据');
    add(records,'code',task.wpId+' / '+task.id);
    if (task.blockedReason) add(records,'p',task.blockedReason).lang = 'en';
    sources(records,valid);
    records.addEventListener('toggle',() => {
      if (records.open) valid();
    });
    return panel;
  }
  global.V4DeliveryAssignment = Object.freeze({show});
})(globalThis);

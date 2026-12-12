/* Read-only facts for the delivery view. No import, persistence or dispatch path. */
(function (global) {
  'use strict';
  const known = new Map([
    ['issue15-natural-delivery', '无人干预的连续交付'],
    ['wp302-stopped-observer', '停止旧写者'],
    ['wp303-native-first-delivery', '真实 Worker 首单'],
    ['wp303-linux-quality-prepare-case-runtime', 'Linux 质量检查']
  ]);
  const resource = new Map([
    ['available','记录为可用'], ['running','记录为运行中'],
    ['disabled','记录为停用'], ['quota_limited','记录为额度受限']
  ]);
  const own = (object,key) => object && typeof object === 'object' && !Array.isArray(object)
    ? Object.getOwnPropertyDescriptor(object,key)?.value : undefined;
  const flag = value => typeof value === 'boolean' ? value : null;
  const count = value => Array.isArray(value) ? value.length : null;
  const projections = new WeakSet();

  function project(input) {
    const worker = own(input,'worker');
    const status = own(worker,'status');
    const authenticated = flag(own(worker,'authenticated'));
    const authorized = flag(own(worker,'authorized'));
    const limited = flag(own(worker,'limited'));
    const budget = own(input,'budget');
    const paused = flag(own(input,'paused'));
    // A missing check cannot clear a contradiction or establish eligibility.
    let conflict = null;
    if (status === 'available') {
      if (authenticated === false || authorized === false || limited === true) conflict = true;
      else if (authenticated === true && authorized === true && limited === false) conflict = false;
    }
    const source = own(input,'blocking_conditions');
    const blockerCount = count(source);
    const blockers = [];
    // Resolve public task ids only. Never read arbitrary nested record fields.
    for (let i=0; i<Math.min(4,blockerCount ?? 0); i++) {
      const value = Object.getOwnPropertyDescriptor(source,String(i))?.value;
      blockers.push(known.get(value) || '未识别记录 · 内容隐藏');
    }
    const result = Object.freeze({
      paused, budget:budget === 'available' || budget === 'exhausted' ? budget : 'unknown',
      consistencyCount:count(own(input,'consistency_errors')),
      blockerCount, shown:blockers.length, blockers:Object.freeze(blockers),
      workerStatus:resource.has(status) ? status : 'unknown', authenticated, authorized, limited, conflict,
      unknownCount:count(own(input,'unknown_operations')), executionAuthorized:false
    });
    projections.add(result);
    return result;
  }

  function fromLedger(model) {
    // The work ledger has declared task states, but no runtime observation.
    // Its batch control, continuation budget and checkpoint hashes are not runtime fields.
    if (!model?.valid || !model.readOnly || model.executionAuthorized !== false ||
        !Array.isArray(model.tasks) || !model.tasks.length ||
        !model.tasks.every(t=>['ready','done','blocked'].includes(t?.declaredStatus))) return project({});
    return project({blocking_conditions:model.tasks.filter(t=>t.declaredStatus==='blocked').map(t=>t.id)});
  }

  function render(container,facts) {
    container.replaceChildren();
    if (!projections.has(facts)) throw new TypeError('Expected delivery facts');
    const add = (parent,tag,text) => {
      const node = document.createElement(tag);
      if (text !== undefined) node.textContent = text;
      parent.append(node);
      return node;
    };
    const tri = (value,yes,no) => value === null ? '未知' : value ? yes : no;
    const number = value => value === null ? '未知' : value+' 项';
    const stats = add(container,'dl');
    stats.className = 'facts-grid';
    const stat = (name,value,detail) => {
      const cell = add(stats,'div');
      add(cell,'dt',name);
      const dd = add(cell,'dd',value);
      add(dd,'small',detail);
    };
    stat('账本受阻记录',number(facts.blockerCount),'仅限该版已登记的工作包');
    stat('项目运行暂停',tri(facts.paused,'已暂停','记录为未暂停'),'与本批次调度开关分开核对');
    stat('项目预算',facts.budget==='exhausted'?'已耗尽':facts.budget==='available'?'记录为可用':'未知','不从续做次数推算费用');
    stat('检查点未决操作记录',number(facts.unknownCount),'提交版本无法证明操作结果');
    const panel = add(container,'details');
    add(panel,'summary','查看资源冲突、记录范围和复查办法');
    const counts = facts.blockerCount===null ? '阻塞数量未知' :
      '显示 '+facts.shown+' / '+facts.blockerCount+(facts.shown < facts.blockerCount ? ' · 列表已截断' : '');
    add(panel,'b',counts);
    if (facts.blockerCount===0) add(panel,'p','当前无记录，不证明无阻塞。');
    if (facts.shown) {
      const list = add(panel,'ul');
      for (const text of facts.blockers) add(list,'li',text);
    }
    add(panel,'p','一致性问题记录 · '+number(facts.consistencyCount)+'。诊断内容隐藏。');
    add(panel,'b','Worker · '+(resource.get(facts.workerStatus)||'状态未知'));
    const checks = [
      tri(facts.authenticated,'认证通过','认证未通过'),
      tri(facts.authorized,'已授权','未授权'),
      tri(facts.limited,'额度受限','未记录额度限制')
    ];
    add(panel,'p',checks.map((v,i)=>v==='未知'?['认证','授权','额度'][i]+'未知':v).join(' · '));
    const message = facts.conflict===true ? '可用标记与准入记录冲突，先核对原始状态。' :
      facts.conflict===false ? '所列三项未发现矛盾，不能据此执行。' : '可用性冲突尚无法判定。';
    add(panel,'p',message+' 此页不派单。');
    add(panel,'b','未决操作记录 · '+number(facts.unknownCount));
    add(panel,'p','仅统计记录条数，内容和结果未核实。空列表不能证明所有操作均已结束。');
    add(panel,'p','Project Lead 先只读核对原检查点、操作日志和回执。未核清前不重试，不展示操作内容。');
  }

  global.V4DeliveryFacts = Object.freeze({project,fromLedger,render});
})(globalThis);

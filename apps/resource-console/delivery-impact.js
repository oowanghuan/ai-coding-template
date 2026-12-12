/* Compare a proposal against a later frozen revision. The original remains authoritative
   for the draft; no reconciliation payload is submitted, persisted or applied here. */
(function (global) {
  'use strict';
  const pin = 'd61aea914cdcaba842e80876895c54dcfa25eab6550fb4a5e66d6515e3ecfb92';
  async function capture(base) {
    try {
      const current = global.V4_DELIVERY_CURRENT;
      if (!current) return null;
      const raw = JSON.stringify(current);
      const hash = await crypto.subtle.digest('SHA-256',new TextEncoder().encode(raw));
      const hex = Array.from(new Uint8Array(hash),n => n.toString(16).padStart(2,'0')).join('');
      if (hex!==pin || current.metadata.revision===base.revision ||
          !(Date.parse(current.metadata.observedAt)>Date.parse(base.observedAt))) return null;
      return () => {
        try {
          return global.V4_DELIVERY_CURRENT===current && JSON.stringify(current)===raw ? JSON.parse(raw) : null;
        } catch { return null; }
      };
    } catch { return null; }
  }

  // Only the original proposal and two validated public snapshots enter the existing model.
  function assess(original,draft,later) {
    const current = later?.();
    if (!current || !global.V4ManagementReconcile) return null;
    const now = new Date().toISOString();
    const view = V4Management.parseLedger(current.ledgerText,{...current.metadata,now});
    if (!view.valid || !view.readOnly || view.executionAuthorized ||
        view.provenance.freshness!=='recent_snapshot') return null;
    const report = V4ManagementReconcile.preview(draft,{originalSnapshot:original,currentSnapshot:current,now});
    if (!report.readOnly || report.registered || report.assigned || report.accepted ||
        report.executionAuthorized || report.authorityWritten || report.providerLive ||
        !['source_advanced','conflict'].includes(report.outcome) ||
        report.taskId!==draft.subject.taskId ||
        report.source.original?.revision!==original.metadata.revision ||
        report.source.current?.revision!==current.metadata.revision ||
        report.reasonCodes.includes('source_identity_inconsistent')) return null;
    const task = view.tasks.find(t => t.id===report.taskId);
    if (!task || task.status==='unknown' || task.wpId!==draft.subject.wpId) return null;
    const changed = report.differences.filter(d => d.field.startsWith('task.'));
    const critical = report.differences.filter(d => d.critical);
    const change = critical.length || report.outcome==='conflict' ? 'critical' : changed.length ? 'task' : 'ledger';
    // Compare original ledger rows, never projected evidence URLs. Every blob
    // link gets a new revision even when its gap and evidence paths are unchanged.
    const goals = report.differences.find(d => d.field==='plan.goal_review');
    const changedGaps = new Set();
    if (goals) {
      const before = new Map(goals.before.gaps.map(g => [g.id,JSON.stringify(g)]));
      for (const row of goals.current.gaps) {
        if (before.get(row.id)!==JSON.stringify(row)) changedGaps.add(row.id);
      }
    }
    return {change,view,task,changed,critical,changedGaps,outcome:report.outcome};
  }

  function attach({result,draft,kind,original,model,taskTitle,namedGap,later,active,add,button}) {
    const id = draft.subject.taskId;
    const base = model.tasks.find(t => t.id===id);
    const open = button(result,'核对新版影响',compare);
    open.id = 'impact-open';
    open.setAttribute('aria-controls','revision-impact');
    open.setAttribute('aria-expanded','false');
    const panel = add(result,'div');
    panel.id = 'revision-impact';
    panel.hidden = true;
    panel.tabIndex = -1;
    panel.setAttribute('role','region');
    panel.setAttribute('aria-label','新版影响与复核安排');
    let discardPlan;
    function clearPanel() {
      discardPlan?.();
      discardPlan = undefined;
      panel.replaceChildren();
    }

    function latest() {
      try { return assess(original,draft,later); } catch { return null; }
    }

    function compare() {
      if (!open.isConnected || !active()) return;
      clearPanel();
      const changeSet = latest();
      panel.dataset.outcome = changeSet?.outcome || 'unverifiable';
      panel.dataset.change = changeSet?.change || 'unknown';
      const back = button(panel,'← 返回原建议',() => {
        if (!back.isConnected || !active()) return;
        panel.hidden = true;
        clearPanel();
        delete panel.dataset.outcome;
        delete panel.dataset.change;
        open.setAttribute('aria-expanded','false');
        open.focus();
      });
      back.id = 'impact-back';
      if (!changeSet) {
        add(panel,'h3','无法核对新版影响');
        add(panel,'p','新版缺失、已过期或来源无法验证。原建议保留在原版本，请由 Project Lead 核对账本后再判断。');
      } else {
        const {view,task,change,changed,critical} = changeSet;
        const summary = add(panel,'div');
        summary.id = 'impact-summary';
        const heading = {
          task:'任务记录已更新',ledger:'账本已推进，任务记录未变',critical:'关键条件变化，暂停沿用原建议'
        };
        add(summary,'h3',heading[change]+' · '+taskTitle(task));
        if (change==='critical') {
          const authority = critical.some(row => row.field.startsWith('plan.') || row.field.startsWith('task.authorization'));
          add(summary,'p',authority ? '批次控制或授权条件变化。请先核实授权范围与期限。'
            : '责任、状态、依赖或标准等任务条件变化。请先核实原任务。');
          add(summary,'b','不得据此规划执行。');
        } else {
          const fields = {nextAction:'下一步',updatedAt:'记录时间',progress:'成果与证据'};
          const what = changed.map(row => fields[row.field.slice(5)] || row.field);
          const note = what.length ? '变化项为'+what.join('、')+'。' : '新版没有改变这项工作的记录。';
          // Editorial context for the two pinned revisions only.
          if (task.id==='wp303-console-attention') {
            add(summary,'b','计划预览已有独立走查。先核对建议是否仍补足缺口，避免重复安排。');
          } else if (task.gapIds.includes('console-behavior')) {
            add(summary,'b','前端新增了预览证据。它不能代替本项的独立验收。');
          }
          add(summary,'p',note+'责任、原标准、依赖和授权条件保持原样。');
        }
        if (task.blockedReason) add(summary,'b','受阻状态保留，先核对解除条件。');
        add(summary,'div','建议未迁移，执行人、投入、成本和交期未知。两版均为历史快照。');
        renderValues(task);
        renderRelations(task,view,changeSet.changedGaps);
        const gate = add(panel,'div');
        gate.id = 'impact-gate';
        add(gate,'b','进入计划前，谁来核对？');
        const guidance = {
          new:'确认能否单独验收，保留原标准。',
          defect:'对应未达标的原条款，列出复现步骤和修订证据。',
          scope:'列明范围与原约定的差异，等 Owner 裁定后再调整计划。'
        };
        add(gate,'p','Project Lead 对照新版和现有阻塞，'+guidance[kind]);
        add(gate,'p','独立检查人按准确版本核对成果和补充标准。改变范围或授权需另由 Owner 决定。本页不派单。');
        if (change!=='critical' && global.V4DeliveryBreakdown) {
          // Re-check the draft, both original authorities and the frozen pair on each transition.
          function valid() {
            if (!active()) return false;
            const fresh = latest();
            if (fresh && fresh.change===change && fresh.task.id===id &&
                fresh.view.provenance.revision===view.provenance.revision) return true;
            compare();
            return false;
          }
          discardPlan = V4DeliveryBreakdown.mount({panel,base,task,title:taskTitle(task),draft,kind,
            namedGap,taskTitle,tasks:view.tasks,valid,add,button,
            sources:(parent,guard) => versionColumns(parent,view,task,guard)});
        }
        records(view,task,critical);
      }
      panel.hidden = false;
      open.setAttribute('aria-expanded','true');
      panel.focus({preventScroll:true});
      panel.scrollIntoView({block:'start'});
    }

    function renderValues(task) {
      const area = add(panel,'div');
      area.id = 'impact-values';
      area.className = 'preview-grid';
      for (const [label,t] of [['原计划',base],['新版计划',task]]) {
        const cell = add(area,'div');
        add(cell,'b',label);
        add(cell,'p','目标贡献未单列');
        add(cell,'p','责任 · '+(t.owner || '未知'));
        add(cell,'p','验收标准 · '+t.acceptance.length+' 项');
        add(cell,'p','证据引用 · '+t.evidence.length+' 条');
      }
      const proposed = add(area,'div');
      add(proposed,'b','原建议 · 未登记');
      add(proposed,'p','贡献 · '+draft.proposed.goalContribution);
      add(proposed,'p','分工 · '+draft.proposed.responsibilitySuggestion);
      add(proposed,'p','补充标准 · '+draft.proposed.acceptanceAdditions[0]);
    }

    function renderRelations(task,view,changedGaps) {
      const area = add(panel,'div');
      area.id = 'impact-relations';
      add(area,'b','新版中，哪些工作可能受影响？');
      const list = add(area,'div');
      list.className = 'preview-grid';
      function group(key,label) {
        const cell = add(list,'div');
        cell.id = 'impact-'+key;
        add(cell,'strong',label);
        return cell;
      }
      function show(cell,other) {
        add(cell,'p',taskTitle(other));
        add(cell,'code',other.id);
      }
      const before = group('before','直接前置');
      const after = group('after','直接下游');
      const shared = group('shared','共用验收缺口');
      const inputs = view.tasks.filter(t => task.dependencies.some(d => d.id===t.id));
      const outputs = view.tasks.filter(t => t.dependencies.some(d => d.id===task.id));
      if (!inputs.length && !outputs.length) list.classList.add('no-edges');
      for (const [cell,items] of [[before,inputs],[after,outputs]]) {
        if (!items.length) add(cell,'p','无登记');
        items.forEach(t => show(cell,t));
      }
      const gaps = view.gaps.filter(g => g.taskIds.includes(task.id));
      if (!gaps.length) add(shared,'p','无登记');
      for (const gap of gaps) {
        const group = add(shared,'div');
        group.dataset.gap = gap.id;
        add(group,'p',namedGap.get(gap.id) || gap.id);
        add(group,'code',gap.id);
        if (changedGaps.has(gap.id)) add(group,'span','缺口记录有更新');
        const peers = view.tasks.filter(t => t.id!==id && t.declaredStatus!=='done' && gap.taskIds.includes(t.id));
        if (!peers.length) add(group,'p','无其他未完成项');
        peers.forEach(t => show(group,t));
      }
      add(area,'p',(outputs.length ? '逐项检查下游交付是否需要重新验收。' : '未登记直接下游，仍须核对验收影响。')+
        '共用缺口只列其他未完成项，不增加依赖或改变排期。');
    }

    function records(view,task,critical) {
      const details = add(panel,'details');
      details.id = 'impact-records';
      add(details,'summary','查看两版原件、检查点与验收标准');
      details.addEventListener('toggle',() => {
        if (details.open && details.isConnected && active() && !later?.()) compare();
      });
      add(details,'code',task.wpId+' / '+id);
      for (const row of critical) add(details,'code','冲突字段 · '+row.field);
      versionColumns(details,view,task,() => {
        if (!active()) return false;
        if (later?.()) return true;
        compare();
        return false;
      },true);
    }

    function versionColumns(details,view,task,guard,expanded=false) {
      const box = add(details,'div');
      box.className = 'work-columns';
      for (const [label,source,t] of [['原计划',model,base],['新版计划',view,task]]) {
        const cell = add(box,'div');
        const ref = source.provenance;
        function link(text,url) {
          // Keep the file extension (or the end of a short label) with the arrow.
          const tail = text.match(/\.[a-z0-9]{1,5}$/i)?.[0] || text.slice(-2);
          const anchor = add(cell,'a',text.slice(0,-tail.length));
          add(anchor,'span',tail+' ↗').className = 'link-tail';
          anchor.href = url;
          anchor.rel = 'noreferrer';
          anchor.addEventListener('click',event => {
            if (!anchor.isConnected || !guard()) event.preventDefault();
          });
        }
        link(label+'账本',ref.sourceUrl);
        add(cell,'code',ref.revision);
        add(cell,'code','观察时间 · '+ref.observedAt);
        if (expanded) add(cell,'code','更新记录 · '+t.updatedAt);
        add(cell,'code','检查点 · '+(t.progress.checkpoint || '未知'));
        const evidence = t.evidence[t.evidence.length-1];
        if (evidence) link('末条证据 · '+evidence.label,evidence.href);
        else add(cell,'p','原任务证据未知');
        if (!expanded) continue;
        const text = add(cell,'details');
        text.className = 'record-text';
        add(text,'summary',label+' · 进度、下一步及 '+t.acceptance.length+' 项标准');
        add(text,'p',t.progress.milestone).lang = 'en';
        if (t.blockedReason) add(text,'p',t.blockedReason).lang = 'en';
        add(text,'b','原定下一步').className = 'next-heading';
        add(text,'p',t.nextAction || '未知').lang = 'en';
        add(text,'b','验收标准');
        const criteria = add(text,'ol');
        criteria.lang = 'en';
        t.acceptance.forEach(line => add(criteria,'li',line));
      }
    }
    return clearPanel;
  }

  global.V4DeliveryImpact = Object.freeze({capture,attach});
})(globalThis);

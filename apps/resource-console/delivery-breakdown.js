/* Temporary planning for an existing suggestion. No task creation or execution API. */
(function (global) {
  'use strict';
  function mount({panel,base,task,title,draft,kind,namedGap,taskTitle,tasks,sources,valid,add,button}) {
    const proposal = draft.proposed;
    const host = add(panel,'div');
    host.className = 'breakdown';
    const open = button(host,'试排两项交付 →',begin);
    open.id = 'split-open';
    open.setAttribute('aria-controls','split-panel');
    open.setAttribute('aria-expanded','false');
    const area = add(host,'div');
    area.id = 'split-panel';
    area.hidden = true;
    const bar = add(area,'div');
    bar.className = 'line';
    add(bar,'h3','工作拆解建议');
    button(bar,'取消拆解',cancel).id = 'split-cancel';
    const context = add(area,'div');
    context.id = 'split-context';
    add(context,'b',title+' · '+base.wpId);
    const overview = add(context,'dl');
    function fact(parent,label,value) {
      add(parent,'dt',label);
      add(parent,'dd',value);
    }
    fact(overview,'业务目标',proposal.goalContribution);
    fact(overview,'预期结果',proposal.acceptanceAdditions[0]);
    fact(overview,'分工建议',proposal.responsibilitySuggestion);
    const user = input(context,'user','谁会用到这项改动？','填写受影响的用户或岗位',120);
    const next = button(context,'继续拆解',startEditing);
    next.id = 'split-next';
    const editor = add(area,'div');
    editor.id = 'split-editor';
    editor.hidden = true;
    add(editor,'p','按可独立检查的成果拆分。只填写角色，不填写账号或敏感信息。');
    const columns = add(editor,'div');
    columns.className = 'split-columns';
    const fields = [
      ['output','交付物','交付什么可查看的成果？'],
      ['role','建议角色','哪类角色负责产出？'],
      ['check','通过条件','给定条件、检查动作和应看到的结果'],
      ['proof','独立复核所需证据','需要保留哪些原件、版本和观察记录？']
    ];
    const groups = ['a','b'].map(key => {
      const box = add(columns,'fieldset');
      add(box,'legend','拟议交付 '+key.toUpperCase());
      return fields.map(([name,label,hint]) =>
        input(box,key+'-'+name,label,hint,name==='role'?120:480));
    });
    const dependencies = add(editor,'label','两项交付的关系');
    const relation = add(dependencies,'select');
    relation.id = 'split-relation';
    for (const [value,label] of [['','选择建议关系'],['parallel','A 和 B 并行'],['after','B 等待 A 独立检查通过']]) {
      add(relation,'option',label).value = value;
    }
    add(editor,'p','这里只提出先后顺序。共用缺口不增加前置条件，也不能证明资源独立。');
    const controls = add(editor,'div');
    controls.className = 'revision-bar';
    button(controls,'预览工作拆解',preview).id = 'split-preview';
    const undo = button(controls,'撤销编辑',restore);
    undo.id = 'split-undo';
    undo.hidden = true;
    const error = add(area,'p');
    error.id = 'split-error';
    error.setAttribute('role','alert');
    const result = add(area,'div');
    result.id = 'split-result';
    result.hidden = true;
    result.tabIndex = -1;
    result.setAttribute('role','region');
    result.setAttribute('aria-label','拟议工作安排');
    let previous;
    let inspection;

    function input(parent,key,label,hint,max) {
      const wrapper = add(parent,'label',label);
      const node = add(wrapper,'textarea');
      node.id = 'split-'+key;
      node.placeholder = hint;
      node.required = true;
      node.rows = max===120 ? 1 : 2;
      node.maxLength = max;
      node.spellcheck = false;
      node.autocomplete = 'off';
      return node;
    }
    function ready() {
      return host.isConnected && valid();
    }
    function emptyResult() {
      inspection?.remove();
      inspection = undefined;
      result.hidden = true;
      result.replaceChildren();
      error.textContent = '';
    }
    function reset() {
      previous = undefined;
      emptyResult();
      for (const field of [user,...groups.flat()]) field.value = '';
      relation.selectedIndex = 0;
      area.hidden = editor.hidden = undo.hidden = true;
      open.hidden = context.hidden = next.hidden = false;
      open.setAttribute('aria-expanded','false');
    }
    function begin() {
      if (!area.hidden || !ready()) return;
      reset();
      area.hidden = false;
      open.hidden = true;
      open.setAttribute('aria-expanded','true');
      user.focus();
      area.scrollIntoView({block:'start'});
    }
    function cancel() {
      if (area.hidden || !ready()) return;
      reset();
      open.focus();
    }
    function usable(field) {
      return field.value.trim() && field.value.length<=field.maxLength &&
        !/[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f]/.test(field.value);
    }
    function fail(message,node) {
      error.textContent = message;
      node.focus();
    }
    function startEditing() {
      if (area.hidden || !ready()) return;
      emptyResult();
      if (!usable(user)) return fail('请先说明受影响的用户。',user);
      next.hidden = true;
      editor.hidden = false;
      undo.hidden = !previous;
      groups[0][0].focus();
    }
    function preview() {
      if (editor.hidden || !ready()) return;
      emptyResult();
      const missing = [user,...groups.flat()].find(field => !usable(field));
      if (missing) return fail('请填写受影响用户和两项交付的全部内容。',missing);
      const values = groups.map(group => group.map(field => field.value.trim()));
      const compact = value => value.replace(/\s+/g,' ').toLowerCase();
      if (compact(values[0][0])===compact(values[1][0])) {
        return fail('交付物重复，请分清两项产出。',groups[1][0]);
      }
      if (!['parallel','after'].includes(relation.value)) return fail('请选择两项交付的关系。',relation);
      previous = {user:user.value.trim(),values,relation:relation.value};
      display(previous);
    }
    function restore() {
      if (!previous || editor.hidden || !ready()) return;
      user.value = previous.user;
      relation.value = previous.relation;
      groups.forEach((group,i) => group.forEach((field,j) => { field.value = previous.values[i][j]; }));
      display(previous);
    }

    function display(plan) {
      emptyResult();
      context.hidden = editor.hidden = true;
      function current() {
        if (previous!==plan || !ready()) return false;
        if (usable(user) && user.value.trim()===plan.user && relation.value===plan.relation &&
            groups.every((group,i) => group.every((field,j) =>
              usable(field) && field.value.trim()===plan.values[i][j]))) return true;
        edited();
        error.textContent = '拆解输入已变化，请重新预览。';
        error.tabIndex = -1;
        error.focus();
        return false;
      }
      function revise() {
        context.hidden = false;
        startEditing();
      }
      add(result,'b',title+' · 拟议拆解，未登记');
      const intent = add(result,'dl');
      fact(intent,'业务目标',proposal.goalContribution);
      fact(intent,'受影响用户',plan.user);
      fact(intent,'预期结果',proposal.acceptanceAdditions[0]);
      fact(intent,'原分工建议',proposal.responsibilitySuggestion);
      const flow = add(result,'div');
      flow.id = 'split-flow';
      flow.dataset.relation = plan.relation;
      const parallel = plan.relation==='parallel';
      add(flow,'b',parallel ? '建议 A 与 B 并行' : '建议 B 等待 A 独立检查通过');
      add(flow,'div',parallel ? '两项分别交验。须先确认没有输入依赖或资源冲突。' :
        '先交验 A。由独立检查人核实 A 的产出和证据，再判断 B 的前置条件是否满足。');
      const cards = add(result,'div');
      cards.className = 'split-columns';
      plan.values.forEach((values,index) => {
        const key = index===0 ? 'a' : 'b';
        const card = add(cards,'div');
        card.className = 'split-item';
        card.dataset.item = key;
        add(card,'strong','拟议交付 '+key.toUpperCase());
        const list = add(card,'dl');
        fields.forEach(([,label],i) => fact(list,label,values[i]));
        if (!global.V4DeliveryAssignment) return;
        const openCheck = button(card,'核对 '+key.toUpperCase()+' 分派条件 →',() => {
          if (!openCheck.isConnected || result.hidden || !current()) return;
          result.hidden = true;
          inspection = V4DeliveryAssignment.show({area,task,title,namedGap,taskTitle,tasks,
            plan,index,kind,add,button,fact,sources,current,revise,
            back() {
              inspection.remove();
              inspection = undefined;
              result.hidden = false;
              openCheck.focus();
            }});
          inspection.focus({preventScroll:true});
          inspection.scrollIntoView({block:'start'});
        });
        openCheck.id = 'assign-'+key;
      });
      add(result,'b','两项均基于 '+task.wpId+' / '+task.id);
      add(result,'p','未改变原有依赖和验收标准。共用缺口仍须逐项核对，不构成先后关系。');
      const basis = add(result,'details');
      basis.id = 'split-basis';
      add(basis,'summary','核对两项交付的共同依据和原件');
      add(basis,'code',task.wpId+' / '+task.id);
      sources(basis,current);
      basis.addEventListener('toggle',() => {
        if (basis.open && basis.isConnected) current();
      });
      const gate = add(result,'div');
      gate.className = 'split-gate';
      add(gate,'b','进入计划前的决定');
      const check = {new:'确认新增结果可以独立验收',defect:'对照未达标条款与复现证据',
        scope:'列清范围差异并请 Owner 裁定'};
      add(gate,'p','Project Lead 先'+check[kind]+'，再核实两项交付的顺序和资源。实际执行人、投入、成本与交期未知。');
      add(gate,'p','独立检查人核实通过条件能否实测。Advisor 评审与 Owner 裁定分别保留，涉及范围或授权须由 Owner 决定。未分派，也未开始执行。');
      if (task.blockedReason) add(gate,'b','原任务仍受阻，先核实解除条件。');
      if (task.declaredStatus==='done') add(gate,'b','原任务已完成，未重新开启。');
      button(result,'修改拆解',() => {
        if (!result.hidden && current()) revise();
      }).id = 'split-edit';
      result.hidden = false;
      result.focus({preventScroll:true});
      result.scrollIntoView({block:'start'});
    }
    function edited() {
      if (area.hidden || !ready()) return;
      if (!result.hidden || inspection) {
        emptyResult();
        context.hidden = editor.hidden = undo.hidden = false;
      }
      error.textContent = '';
    }
    area.addEventListener('input',edited);
    area.addEventListener('change',edited);
    return reset;
  }
  global.V4DeliveryBreakdown = Object.freeze({mount});
})(globalThis);

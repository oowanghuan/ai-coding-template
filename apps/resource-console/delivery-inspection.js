/* Read a criterion in context. No disposition, assignment or decision is submitted. */
(function (global) {
  'use strict';

  // These checks describe exactly the native clauses in the verified original ledger.
  const nativeChecks = [
    {
      title:'真实任务与独立 Gate',
      limit:'原生首单仍受阻。没有真实执行并通过独立 Gate 的交付证明。',
      later:'24 项本地规则检查没有启动原 Ubuntu 上的任务。原 500ms 停止要求仍未通过。',
      next:'先只读核对原 Ubuntu 身份、安装、旧写者隔离、Store 与过期 8d9e 的效果。取得准确授权、实际任务、产出版本和独立 Gate 回执后再审。未知操作不得重放。'
    },
    {
      title:'S12 轻量用户路径',
      limit:'尚缺低风险文案任务从输入到结果确认的完整记录，以及高风险反例。',
      later:'本地方法验证没有走完用户路径，无法证明 Lite 的确认次数和风险控制。',
      next:'索取原始输入、工具生成字段、命令和产物清单。检查风险不变时最多两次确认，另查低风险是否被强制走完整组织流程、高风险是否被错误放行。'
    },
    {
      title:'分清本地与真实证据',
      limit:'模拟结果不得转作原生验收。证据分开列示也不能代替实际交付。',
      later:'本地检查使用模拟进程和文件记录。未执行真实守护进程或 SSH，无法判断原节点当前状态。',
      next:'按来源区分模拟记录与原始现场回执。请非作者复核实际执行身份、版本、日志和结果的对应关系，缺件保留未知。'
    },
    {
      title:'真实依赖、回写与恢复',
      limit:'没有真实 A 的验收回执，不能据此启动 B。双供应商 CLI、安装回退、Lite 和 S15 分开验收。',
      later:'前端可以建议并行或 B 等待 A，未登记依赖。24 项本地检查没有验证真实依赖任务的连续交付。',
      next:'索取真实授权、A 的产出版本和独立结论、B 的准入与实际执行记录、结果回写和中断恢复证据。先核清旧操作，不得重放。'
    }
  ];
  const frontLimits = [
    '影响修订消除了缺口误报。拆解和分派前核对能区分建议与未知认领，未验证原数据的缺失值、冲突、私有内容和显示上限。',
    '修订按缺口 ID 对照原记录。固定快照返回、换任务与失效清除已走查，仍缺真实 Store 的导入、更换和清空证据。',
    '修订版独立走查覆盖两版影响与返回。拆解和分派前核对各有独立报告，旧 16 项仍为 NOT_RUN。'
  ];

  function mount({panel,task,criteria,handoffs,history,add,button,file,link,active}) {
    const front = task.id==='wp303-console-attention';
    const evidence = history.inspection;
    const output = history.tasks['wp303-console-attention'].steps;
    const native = history.tasks['wp303-native-first-delivery'].steps;
    const options = front ? criteria.slice(0,handoffs.length) : nativeChecks;
    const open = button(panel,front ? '核对原验收缺证的 3 项 →' : '核对首单的 4 项原条件 →',inspect);
    open.id = 'inspect-open';
    open.setAttribute('aria-expanded','false');
    function inspect() {
      if (!open.isConnected || open.hidden || !active()) return;
      // Keep the existing work-package selection, disclosure state and return path.
      const siblings = Array.from(panel.children).filter(node => !node.hidden);
      siblings.forEach(node => { node.hidden = true; });
      open.setAttribute('aria-expanded','true');
      const view = add(panel,'div');
      view.id = 'inspect-panel';
      view.dataset.task = task.id;
      view.tabIndex = -1;
      view.setAttribute('role','region');
      view.setAttribute('aria-label','核对原验收条款');
      const valid = () => view.isConnected && active();
      const bar = add(view,'div');
      bar.className = 'line';
      add(bar,'b',front ? '前端交付 · 原五项整体未通过' : '真实 Worker 首单 · 仍受阻');
      button(bar,'← 返回进展',() => {
        if (!valid()) return;
        view.remove();
        siblings.forEach(node => { node.hidden = false; });
        open.setAttribute('aria-expanded','false');
        open.focus();
      }).id = 'inspect-back';
      const choices = add(view,'div');
      choices.id = 'inspect-choices';
      choices.setAttribute('role','group');
      choices.setAttribute('aria-label','选择原验收条款');
      options.forEach((item,i) => {
        const choice = button(choices,(i+1)+' · '+item.title,() => {
          if (valid()) select(i);
        });
        choice.dataset.index = String(i+1);
        choice.setAttribute('aria-controls','inspect-detail');
      });
      const detail = add(view,'div');
      detail.id = 'inspect-detail';
      detail.setAttribute('aria-live','polite');
      function select(i) {
        detail.replaceChildren();
        detail.dataset.index = String(i+1);
        for (const choice of choices.children) {
          choice.setAttribute('aria-pressed',String(choice.dataset.index===detail.dataset.index));
        }
        const item = options[i];
        const old = add(detail,'div');
        old.id = 'inspect-original';
        add(old,'b','原条款 '+(i+1)+' · '+(front ? item.status : '仍待核实'));
        add(old,'p',task.acceptance[i]).lang = 'en';
        add(old,'div',front ? item.verdict : item.limit);
        const later = add(detail,'div');
        later.id = 'inspect-later';
        add(later,'b','后续证据能说明什么？');
        add(later,'p',front ? frontLimits[i] : item.later);
        if (front) add(later,'div',item.gap);
        const next = add(detail,'div');
        next.id = 'inspect-next';
        add(next,'b',(task.owner || '未知')+' · 建议下一步');
        add(next,'div',front ? handoffs[i].required : item.next);
        if (front) add(next,'div','请非作者对应原条款复核，缺证保持未通过。');
        const refs = add(detail,'details');
        refs.id = 'inspect-evidence';
        add(refs,'summary','核对第 '+(i+1)+' 项原件与后续记录');
        refs.addEventListener('toggle',() => {
          if (refs.open && refs.isConnected) valid();
        });
        add(refs,'code',task.id);
        link(refs,'原计划条款',history.observations[0].sourceUrl);
        if (front) {
          add(refs,'code',evidence.overall+' · '+evidence.verdicts[i]);
          add(refs,'code','原受审版本 '+evidence.originalSubject);
          file(refs,item.label,{revision:evidence.originalSubject,path:item.artifact.replace(/^\.\.\/\.\.\//,'')});
          file(refs,'原五项独立报告',evidence.originalReport);
          file(refs,'影响修订独立结论',output.verification.report);
          file(refs,'A/B 拆解独立结论',output.breakdown.report);
          file(refs,'分派前核对独立结论',output.latest.report);
        } else {
          file(refs,'原验收计划',evidence.acceptancePlan);
          file(refs,'24 项本地验证',native.local.result);
          file(refs,'非作者本地结果',native.local.independent);
          file(refs,'阻塞记录',native.unresolved.summary);
        }
      }
      select(0);
      const scope = add(view,'div');
      scope.id = 'inspect-scope';
      add(scope,'b','独立检查 · A/B 拆解');
      add(scope,'div','走查样例 · A 版本差异清单，B 复核意见摘要。');
      add(scope,'div','建议顺序已走查。无真实 A 验收证明，B 不可据此启动。');
      file(scope,'原走查样例',{revision:output.breakdown.report.revision,
        path:'docs/v4/evidence/od14-resume-20261212/breakdown-contract.json'});
      file(scope,'两项产出与顺序的独立报告',output.breakdown.report);
      add(scope,'b','Advisor · 三项前端静态复核，均为限定 GO');
      const labels = ['试排两项与返回','分派前核对与修改','两项历史进展与返回'];
      evidence.advisor.forEach((op,i) => link(scope,labels[i]+' · '+op.review.comment,op.review.url));
      add(scope,'div',front ? '上述结论不覆盖本次条款对照，也不解除原整体阻塞。' : '前端评审未给真实首单放行。');
      add(scope,'b','Owner · 设计签认未知');
      add(scope,'div','只读核对，未发起退回、验收、分派或回写。');
      view.focus({preventScroll:true});
      view.scrollIntoView({block:'start'});
    }
  }
  global.V4DeliveryInspection = Object.freeze({mount});
})(globalThis);

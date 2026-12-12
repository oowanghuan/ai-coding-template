/* Display two evidence histories without changing the original task projection. */
(function (global) {
  'use strict';
  const repo = 'https://github.com/oowanghuan/ai-coding-template';
  const digest = '088b88915ceb97db964004c83fbcaca2a66b9faaebee697d7352905524efaf70';
  const front = 'wp303-console-attention';
  const native = 'wp303-native-first-delivery';
  const supported = id => id===front || id===native;
  const missing = '进展原件无法核实，请重新核对同版文件。原计划仍可查看。';

  async function capture(metadata) {
    let source, encoded, history;
    try {
      source = global.V4_DELIVERY_PROGRESS;
      encoded = JSON.stringify(source);
      const hash = await crypto.subtle.digest('SHA-256',new TextEncoder().encode(encoded));
      const hex = Array.from(new Uint8Array(hash),n => n.toString(16).padStart(2,'0')).join('');
      if (hex===digest) {
        const copy = JSON.parse(encoded);
        const first = copy.observations[0];
        if (first.revision===metadata.revision && first.ledgerSha256===metadata.ledgerSha256 &&
            first.observedAt===metadata.observedAt) history = copy;
      }
    } catch { /* The plan can still be read without its later evidence. */ }

    function unavailable(panel) {
      panel.dataset.state = 'unavailable';
      panel.textContent = missing;
    }
    function check() {
      if (!history) return false;
      try {
        if (global.V4_DELIVERY_PROGRESS===source && JSON.stringify(source)===encoded) return true;
      } catch { /* A replaced object must not keep its predecessor's findings. */ }
      history = undefined;
      document.querySelectorAll('.progress-cue').forEach(cue => { cue.textContent = missing; });
      const panel = document.getElementById('progress');
      if (panel) unavailable(panel);
      return false;
    }
    function cue(parent,task,add) {
      if (!supported(task.id)) return false;
      const label = task.id===front ? '查看源码退回、修订与独立核对 →' : '查看 24 项本地检查与首单阻塞 →';
      add(parent,'span',check() ? label : missing).className = 'progress-cue';
      return true;
    }

    function show({work,task,add,button,currentSource,criteria,handoffs}) {
      if (!supported(task.id)) return;
      const panel = add(work,'div');
      panel.id = 'progress';
      panel.dataset.task = task.id;
      panel.setAttribute('role','region');
      panel.setAttribute('aria-label','实际进展与验收缺口');
      if (!check()) return unavailable(panel);
      const row = history.tasks[task.id];
      const isFront = row.task===front;
      const steps = row.steps;
      panel.dataset.state = isFront ? 'verified' : 'blocked';
      function active() {
        return panel.isConnected && work.dataset.task===row.task && currentSource() && check();
      }
      function link(parent,label,href) {
        const a = add(parent,'a',label+' ↗');
        a.href = href;
        a.rel = 'noreferrer';
        a.addEventListener('click',event => { if (!active()) event.preventDefault(); });
      }
      function file(parent,label,ref) {
        link(parent,label,repo+'/blob/'+ref.revision+'/'+ref.path);
      }
      function disclosure(id,text) {
        const box = add(panel,'details');
        box.id = id;
        add(box,'summary',text);
        box.addEventListener('toggle',() => {
          if (box.open && box.isConnected) active();
        });
        return box;
      }
      const outcome = add(panel,'div');
      outcome.id = 'progress-outcome';
      const result = add(outcome,'div');
      add(result,'b','进展选摘 · 截至 '+history.subject.revision.slice(0,7));
      if (isFront) {
        add(result,'h3','分派前核对已通过只读走查');
        add(result,'div','已走查 A/B 拆解与建议顺序。分派前核对的两轮各检查 7 组交互、32 处布局。真实 A 验收与 B 启动均无证据。');
        file(outcome,'非作者结论',steps.latest.report);
      } else {
        add(result,'h3','24 项本地检查通过，首单仍受阻');
        add(result,'div','14 项管理检查与 10 项发送检查各经两轮隔离验证。未连接 Ubuntu，无法确认真实执行。');
        file(outcome,'本地独立结果',steps.local.independent);
      }
      const columns = add(panel,'div');
      columns.className = 'progress-columns';
      const gap = add(columns,'div');
      gap.id = 'progress-gap';
      add(gap,'b','尚缺的验收证据');
      add(gap,'div',isFront ?
        '原验收前 3 项仍缺实际 Store 投影、导入与清空及独立边界验证。旧 16 项未运行。' :
        '500ms 停止要求仍未通过。原节点可达性与过期 8d9e 操作结果未知，双供应商交付待验。');
      const next = add(columns,'div');
      next.id = 'progress-next';
      add(next,'b',row.owner+' · 下一步');
      add(next,'div',isFront ?
        '对照原标准核实真实工作区还缺哪些操作证据，交由非作者按准确版本复核。' :
        '先只读核对原 Ubuntu 身份、旧写者、安装、Store 和回执。结果未明不得重放。');
      add(panel,'p','实际执行人、资源绑定、成本、交期及 Owner 签认未知。临时建议与团队模拟不计入进展。').id = 'progress-limits';

      if (global.V4DeliveryInspection) {
        V4DeliveryInspection.mount({panel,task,criteria,handoffs,history,add,button,file,link,active});
      }
      const log = disclosure('progress-log',isFront ? '追溯源码退回、修订、A/B 拆解与独立验证' : '核对本地验证范围与未解除的阻塞');
      function step(key,title,description) {
        const entry = steps[key];
        const block = add(log,'div');
        block.className = 'progress-step';
        block.dataset.step = key;
        add(block,'b',title);
        add(block,'div',description);
        if (entry.reviewedAt) {
          const time = add(block,'time',entry.reviewedAt);
          time.dateTime = entry.reviewedAt;
          add(block,'code',entry.decision);
          link(block,'实现 '+entry.implementation,repo+'/commit/'+entry.implementation);
        }
        return block;
      }
      if (isFront) {
        const returned = step('return','源码退回 · NOT_RUN',
          '初稿把证据链接中的版本变化误计为缺口更新，错误标记了双供应商缺口。未进入浏览器执行。');
        file(returned,'退回原件',steps.return.report);
        const fix = step('correction','修订通过源码检查',
          '改为按缺口 ID 比较原始记录。仅交付工作台缺口有变化，双供应商缺口未变。');
        file(fix,'源码复核',steps.correction.report);
        file(fix,'修订文件',steps.correction.file);
        const verified = step('verification','修订版完成独立验证',
          '作者与非作者各通过 7 组、14 处布局。限原建议、两版影响核对和返回。');
        file(verified,'独立结论',steps.verification.report);
        file(verified,'双轮记录',steps.verification.checks);
        const breakdown = step('breakdown','A/B 拆解 · 建议顺序已走查',
          '两项产出可建议并行或 B 等待 A。未登记依赖，未证明真实 A 已验收，不能据此启动 B。');
        file(breakdown,'拆解独立结论',steps.breakdown.report);
        file(breakdown,'拆解双轮记录',steps.breakdown.checks);
        const latest = step('latest','后续交付 · 分派前核对',
          '两项真实任务上的示例均保留未知认领与资源。独立结论只覆盖只读交互，未发生派工。');
        file(latest,'独立结论',steps.latest.report);
        file(latest,'双轮记录',steps.latest.checks);
      } else {
        const local = step('local','本地验证 · 每轮 24 / 24',
          '核验管理与发送规则，进程和文件记录采用模拟输入。未运行真实守护进程或 SSH。');
        add(local,'code','验证记录版本 '+steps.local.result.revision);
        file(local,'两轮结果',steps.local.result);
        file(local,'非作者原件',steps.local.independent);
        const blocked = step('unresolved','仍须核对原节点',
          '既往 SSH 失败不能确定当前是否在线。账本中的旧检查点不能证明远端停止、安装或首单交付。');
        file(blocked,'原阻塞说明',steps.unresolved.summary);
        file(blocked,'任务账本',steps.unresolved.ledger);
      }
      const sources = disclosure('progress-sources','查看计划观察时间和进展来源');
      add(sources,'code',row.task);
      add(sources,'div','两次观察均早于后续前端评审。历史任务与进展记录分别保留，未刷新快照时效。');
      history.observations.forEach((meta,i) => {
        link(sources,i===0 ? '原计划' : '对照计划',meta.sourceUrl);
        add(sources,'code',meta.revision);
        add(sources,'time',meta.observedAt).dateTime = meta.observedAt;
      });
      file(sources,'进展依据 · 工作包 §16.145',history.subject);
      add(sources,'code',history.subject.revision);
      add(sources,'code','该版任务检查点 · '+row.checkpoint);
      add(sources,'div','三版证据引用数依次为 '+row.referenceCounts.join('、')+'。保留原 '+row.criteria+' 项验收标准。');
    }
    return Object.freeze({show,cue,check});
  }
  global.V4DeliveryProgress = Object.freeze({capture});
})(globalThis);

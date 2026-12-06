#!/usr/bin/env python3
"""Inspect a node or review a pinned installation proposal; never install."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from framework.local.node_setup import collect, plan, readiness


def human(value):
    observation = value if value['format'] == 'worker-node-observation/1' else value['observation']
    facts = observation['facts']
    lines = ['Worker 接入检查（只读；不会安装、登录或启动任务）']
    for key, label in [('system', '系统'), ('distribution', '发行版'), ('release', '系统版本'),
                       ('architecture', '架构'), ('logical_cpus', '逻辑 CPU'), ('memory_bytes', '内存字节')]:
        row = facts[key]
        lines.append('%s：%s' % (label, row['value'] if row['state'] == 'present' else row['state'] + ' / ' + row['reason']))
    state = readiness(observation) if value['format'] == 'worker-node-observation/1' else value['readiness']
    installed = {'present_unverified': '发现入口，版本和安装归属未核验',
                 'missing_in_checked_locations': '在固定检查范围内未发现', 'unknown': '未知'}
    lines += ['CLI 安装观察：' + installed[state['installed']], '有效登录：unknown（未读取凭据）',
              '项目登记：unknown（未连接权威项目）', '执行准入：not_checked；当前 Linux Worker runner 未受本工具准入。']
    if value['format'] == 'worker-setup-plan/1':
        lines += ['计划状态：' + value['status'], '原操作：' + value['operation_id'],
                  '计划指纹：' + value['plan_sha256']]
        if value['artifact']:
            lines.append('固定候选版本：%s %s；仅历史观察的官方构件，尚未安装。' %
                         (value['artifact']['cli'], value['artifact']['version']))
        if value['blockers']:
            messages = {'exact_cli_version_required': '指定准确版本，例如 --cli codex --version 0.174.0。',
                'exact_release_not_in_observed_catalog': '所选版本尚无已固定的构件记录；等待工具发布对应目录，不能使用 latest。',
                'existing_cli_requires_version_and_ownership_reconciliation': '保留已有 CLI；先核对版本、来源及安装归属，禁止覆盖。',
                'cli_observation_incomplete': '检查固定 CLI 位置的观察失败；先排查未知项，不能当作未安装。'}
            lines.append('下一步：')
            for reason in value['blockers']:
                if reason.endswith('_tool_metadata_requires_reconciliation'):
                    detail = '已有包版本记录，但固定工具入口尚未核验（可能是符号链接或不可执行文件）；保留原安装，核对入口与包的关联：' + reason.split('_')[0]
                elif reason.endswith('_exact_dependency_source_required'):
                    detail = '缺少可核对的依赖版本记录；工具还没有该依赖的准确安装来源，不会自动安装最新版本：' + reason.split('_')[0]
                else:
                    detail = messages.get(reason, '核对不支持或未取得的系统观察：' + reason)
                lines.append('- ' + detail)
        else:
            lines.append('下一步：核对这个原计划；安装/恢复功能尚未实现，后续仍须精确边界验证。')
    else:
        lines.append('下一步：运行 plan --cli codex --version 0.174.0 查看固定版本提案；无需手改 JSON。')
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('collect', 'plan'))
    parser.add_argument('--cli', choices=('codex', 'claude'), default='codex')
    parser.add_argument('--version', help='准确发行版本；省略时计划明确阻塞，不选择 latest')
    parser.add_argument('--json', action='store_true', dest='as_json')
    args = parser.parse_args(argv)
    if args.action == 'collect' and (args.version is not None or args.cli != 'codex'):
        parser.error('collect 只读固定事实；CLI/版本选择用于 plan')
    try:
        observation = collect()
        result = observation if args.action == 'collect' else plan(observation, cli=args.cli, version=args.version)
        print(json.dumps(result, ensure_ascii=False, indent=2) if args.as_json else human(result))
        return 0 if args.action == 'collect' or result['status'] == 'reviewable_proposal' else 2
    except (ValueError, OSError, TypeError, KeyError):
        # Raw system errors can expose account paths; keep output fixed.
        print(json.dumps(dict(error='setup_observation_or_plan_unavailable')) if args.as_json else
              '未取得可核对的接入检查。未执行安装；请保留现有成果并核对观察条件。', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())

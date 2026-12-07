"""One fixed coding task; provenance/criteria, never execution permission."""
import copy

PROFILE = 'ubuntu-expense-summary/1'
ARTIFACT = 'expense_summary.py'
PATHS = ['README.md', ARTIFACT, 'tests/test_expense_summary.py']
REQUEST = dict(goal='实现固定 expense_summary.py CSV 金额汇总程序', allowed_paths=PATHS,
    acceptance=dict(positive=['使用Decimal按分类与总额准确汇总并输出两位小数',
                             '支持中文、CRLF和只有表头的空表'],
                    negative=['拒绝错误表头、空分类、NaN/Infinity/指数或超过两位小数的金额',
                              '失败不创建或覆盖输出且不修改输入CSV']))
ORACLE_SHA256 = 'ff1a764b547f1a0c80fe5b318d5156b2675446298cc104a8a0166da099a909ff'
# This replaces the ambiguous historical "new sample directory" instruction.
# The exact new prompt must be included in the future launcher boundary review.
PROMPT = '''Implement the fixed Python standard-library CLI expense_summary.py in the current registered workspace ROOT, never in a nested sample directory.
Only modify expense_summary.py, README.md and tests/test_expense_summary.py. No other paths, dependencies, network, permission changes, delegation or background processes.
Usage: python3 expense_summary.py INPUT.csv --output OUTPUT.json.
UTF-8 CSV header must be exactly category,amount. Category must be nonempty. Amount is decimal money, may be negative, at most two fractional digits; reject NaN, Infinity and exponent notation.
Use exact Decimal arithmetic. Output JSON {"totals":{"category":"two-decimal string"},"grand_total":"two-decimal string"}. Support Chinese categories, CRLF and header-only input.
Success exits 0. Invalid header/category/amount exits nonzero with stderr and must not create or overwrite output or alter input. Implement and self-test inside the fixed scope. External acceptance is separate.
'''

def checked(request):
    if type(request) is not dict or request != REQUEST:
        raise ValueError('exact trusted native task required')
    return copy.deepcopy(REQUEST)

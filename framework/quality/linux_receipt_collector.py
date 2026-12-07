"""Aggregate fixed, externally recorded Linux document receipts; no task execution.

An independently pinned, candidate-inaccessible T/records is required. This
module neither launches a recorder nor authenticates it from its JSON. Mock
records can test this contract but cannot establish production admission.
"""
from pathlib import Path

from framework.quality import collector as base
from framework.quality import linux_contract as contract


def collect(plan_path, expected_plan_sha):
    """Write one exclusive aggregation intent and deterministic complete evidence.

    Missing, unknown, conflicting or malformed raw observations raise and retain
    the original intent. No retry, replacement ID, cleanup assertion or repaired
    receipt is created. A fully observed failed check remains a failed check.
    """
    raw, _ = base.regular(plan_path)
    contract.require(base.digest(raw) == contract.hash_value(expected_plan_sha))
    plan = base.strict_json(raw)
    contract.validate_plan(plan)
    trusted = Path(plan['trusted_root'])
    contract.require(Path(plan_path) == trusted / 'plan.json')
    program, _ = base.regular(Path(__file__).resolve(), 1024 * 1024)
    contract.require(base.digest(program) == plan['collector_sha256'])
    contract.require(not (trusted / 'evidence.json').exists() and not (trusted / 'evidence.json').is_symlink())
    suffix = '/2' if plan['format'] == contract.PLAN_V2 else '/1'
    base.save_new(trusted / 'aggregation-intent.json', dict(format='linux-quality-aggregation-intent' + suffix,
        run_id=plan['run_id'], plan_sha256=expected_plan_sha, collector_sha256=plan['collector_sha256'],
        domain_sha256=plan['linux_document']['domain_sha256'], record_root=str(trusted / 'records')))
    try:
        evidence = contract.read_records(plan, expected_plan_sha)
    except (OSError, ValueError, KeyError, TypeError, UnicodeError, OverflowError, RecursionError) as error:
        raise ValueError('original Linux receipt bundle is incomplete or unverifiable; aggregation intent retained') from error
    base.save_new(trusted / 'evidence.json', evidence)
    return evidence

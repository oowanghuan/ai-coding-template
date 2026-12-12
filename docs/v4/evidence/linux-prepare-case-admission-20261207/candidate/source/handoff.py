"""Prepare a fixed Linux document plan; never execute, sign or admit a domain.

Review pins originate outside the candidate. The controller preserves the raw
review, controller/recorder/helper sources and canonical capsule/oracle/domain at
fixed T paths BEFORE calling this function. Nothing is written or authorized.
"""
from pathlib import Path

from framework.quality import collector as base
from framework.quality import linux_contract as contract


def prepare_linux_quality_plan(*, trusted_root, scratch_root, run_id, capsule, oracle,
                               reviewed, python_version, domain):
    """Return a distinct Linux plan; all required expectations stay independent.

    This is not Darwin quality-plan/1. T/records is a fixed future recorder root;
    it need not exist at preparation. Hash bindings are not OS protection proofs.
    """
    return _prepare(trusted_root=trusted_root, scratch_root=scratch_root, run_id=run_id,
        capsule=capsule, oracle=oracle, reviewed=reviewed, python_version=python_version,
        domain=domain, version=1)


def prepare_linux_recorder_plan(*, trusted_root, scratch_root, run_id, capsule, oracle,
                                reviewed, python_version, domain):
    """Explicit v2: one fixed case, prepared payload image, external plan/records.

    The caller supplies final externally reviewed pins after image preparation.
    Neither this function nor the prepare operation produces those approvals.
    """
    return _prepare(trusted_root=trusted_root, scratch_root=scratch_root, run_id=run_id,
        capsule=capsule, oracle=oracle, reviewed=reviewed, python_version=python_version,
        domain=domain, version=2)


def _prepare(*, trusted_root, scratch_root, run_id, capsule, oracle, reviewed,
             python_version, domain, version):
    capsule, oracle, reviewed, domain = base.strict_json(base.canonical([capsule, oracle, reviewed, domain]))
    base.fields(reviewed, contract.PIN_KEYS)
    for pin in reviewed.values(): contract.hash_value(pin)
    base.fields(capsule, 'format profile capsule')
    contract.require(capsule['format'] == 'linux-document-capsule/1' and capsule['profile'] == contract.PROFILE)
    base.fields(capsule['capsule'], 'subject manifest commit_object entrypoint')
    base.fields(oracle, 'format wp_id wp_revision criteria_ref tests')
    for value, key in [(capsule, 'capsule_sha256'), (oracle, 'oracle_sha256'), (domain, 'domain_sha256')]:
        contract.require(base.digest(base.canonical(value)) == reviewed[key])
    trusted = base.directory(trusted_root)
    record_binding = {k: v for k, v in reviewed.items() if k != 'collector_sha256'}
    record_binding.update(profile=contract.PROFILE, record_root=str(trusted / 'records'))
    plan = dict(format=contract.PLAN_V2 if version == 2 else contract.PLAN, run_id=run_id, wp_id=oracle['wp_id'], wp_revision=oracle['wp_revision'],
        kind='document', trusted_root=str(trusted), scratch_root=str(Path(scratch_root)),
        subject_root=str(trusted / 'subject'), **capsule['capsule'], collector_sha256=reviewed['collector_sha256'],
        environment=dict(platform='linux', python='/usr/bin/python3', python_version=python_version,
                         sandbox=contract.SANDBOX_V2 if version == 2 else contract.SANDBOX), tests=oracle['tests'], linux_document=record_binding)
    contract.validate_plan(plan)
    return plan

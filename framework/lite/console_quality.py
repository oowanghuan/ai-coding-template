"""Read-only projection of trusted-supplied bytes, NOT a quality verifier.

The bootstrap binds its fixed project/root, registered flow task, original
requests and protected artifact bytes before calling this function. NONE of
these inputs are browser configuration. No paths are opened here, no Store
instance/lock is created, and no collector, Gate or signature is executed.
Existing schema checks may read installed schema bytes, never artifact paths.

Expected hashes bind the caller's chosen bytes; they do not authenticate review,
freshness, OS protection or independent acceptance. Even a fully linked recorded
Gate pass remains verified=False. Historical task state is a recorded fact, not
an acceptance conclusion. Missing dependencies do not become successful stages.
"""
import base64
import json
import re

from framework.lite.delivery import receipt, strict_json
from framework.local.storage import fingerprint
from framework.local.store import shape
from framework.quality.gate import canonical, digest, git_object, schema_errors

ARTIFACTS = frozenset(('export', 'capsule', 'plan', 'collector', 'gate', 'artifact', 'binding', 'checker', 'trust'))
STAGES = ('export', 'capsule', 'plan', 'collector', 'gate')
HASH = re.compile('[0-9a-f]{64}')
ID = re.compile('[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}')


def fields(value, names):
    if type(value) is not dict or set(value) != set(names.split()):
        raise ValueError('shape')


def parse(raw, limit=4 * 1024 * 1024):
    if type(raw) is not bytes or len(raw) > limit:
        raise ValueError('bounded bytes')
    value = strict_json(raw.decode('utf-8'))
    canonical(value)  # Also rejects overflow-to-infinity and lone surrogates.
    return value


def unique(rows, identity):
    found = [row for row in rows if row['id'] == identity]
    if len(found) != 1:
        raise ValueError('identity')
    return found[0]


def stage(state='missing', reported=None, *reasons):
    return dict(state=state, reported_status=reported, verified=False,
                reasons=list(reasons) or ['artifact_not_provided'])


def _project(*, project_id, wp_id, registration_request, authority_bytes,
             original_delivery_requests, artifacts, expected_hashes):
    if any(type(value) is not str or ID.fullmatch(value) is None for value in (project_id, wp_id)):
        raise ValueError('fixed identity')
    state = parse(authority_bytes)
    shape(state)  # Existing local-state/schema checks; no Store constructor or writes.
    project = state['snapshot']['project']
    if project['id'] != project_id or project['profile'] != 'lite':
        raise ValueError('project')
    wp = unique(state['snapshot']['work_packages'], wp_id)
    registration_request = parse(canonical(registration_request))
    registered = receipt(state, registration_request, 'register-document-task')
    draft = registration_request['payload']; context = draft['context']
    if (draft['format'] != 'lite-task-draft/1' or draft['work_package']['id'] != wp_id
            or draft['work_package']['project_id'] != project_id or context['project_id'] != project_id
            or registered['actor'] not in project['owner_principals']
            or registered['revision'] > state['revision']
            or registered['result'] != dict(wp_id=wp_id, state='planned', draft_sha256=fingerprint(draft),
                baseline_sha=context['baseline_sha'], source_context_sha256=fingerprint(context),
                execution_authorized=False, worker_started=False)):
        raise ValueError('registration binding')
    original_id = registration_request['operation_id']
    if type(original_id) is not str or ID.fullmatch(original_id) is None:
        raise ValueError('operation')
    if type(artifacts) is not dict or set(artifacts) - ARTIFACTS:
        raise ValueError('artifact names')
    if type(expected_hashes) is not dict or set(expected_hashes) - set(artifacts):
        raise ValueError('pin names')
    artifacts = dict(artifacts)
    expected_hashes = dict(expected_hashes)
    if sum(len(raw) for raw in artifacts.values() if type(raw) is bytes) > 16 * 1024 * 1024:
        raise ValueError('aggregate bytes')
    for name, raw in artifacts.items():
        if type(raw) is not bytes or len(raw) > (65536 if name in ('artifact', 'binding', 'checker') else 4 * 1024 * 1024):
            raise ValueError('artifact bytes')
        if name in expected_hashes:
            pin = expected_hashes[name]
            if type(pin) is not str or HASH.fullmatch(pin) is None or digest(raw) != pin:
                raise ValueError('artifact pin')
    values = {name: parse(raw) for name, raw in artifacts.items() if name not in ('artifact', 'checker')}
    if any(type(value) is not dict for value in values.values()):
        raise ValueError('structured artifact object required')
    for name in ('plan', 'collector', 'gate', 'binding'):
        if name in values:
            value = values[name]
            if type(value) is not dict:
                raise ValueError('artifact shape')
            for key, wanted in (('wp_id', wp_id), ('wp_revision', wp['revision'])):
                if value.get(key) is not None and (type(value[key]) is not type(wanted) or value[key] != wanted):
                    raise ValueError('task binding')
    output = dict(format='lite-console-quality/1', source='synthetic_fixture', project_id=project_id,
        wp_id=wp_id, registration_operation_id=original_id, submit_operation_id=None,
        task_revision=wp['revision'], store_task_state=wp['state'],
        stages={name: stage() for name in STAGES}, counts=None,
        engineering_acceptance='not_verified', authority_written=False, provider_live=False)

    def observed(name, reported, complete, dependencies):
        reasons = ['binding_checks_only', 'independent_acceptance_not_verified']
        if any(key not in expected_hashes for key in dependencies):
            reasons.append('caller_pin_missing')
        if not complete:
            reasons.append('binding_dependency_missing')
        output['stages'][name] = stage('recorded' if complete else 'unverified', reported, *reasons)

    exported = values.get('export'); export_bound = False
    if exported is not None:
        fields(exported, 'format binding authority_sha256 content_base64 evidence_level provider_live '
                         'engineering_accepted acceptance_status authority_written')
        if (exported['format'] != 'lite-delivery-export/1' or exported['evidence_level'] != 'synthetic_fixture'
                or exported['provider_live'] is not False or exported['engineering_accepted'] is not False
                or exported['authority_written'] is not False
                or exported['acceptance_status'] != 'awaiting_independent_collector_and_gate'):
            raise ValueError('export source')
        binding = exported['binding']
        fields(binding, 'format wp_id wp_revision assignment_id worker_id workspace_id epoch token path '
            'artifact_sha256 baseline_sha authority_sha256 submit_operation_id submit_revision provenance scope')
        data = base64.b64decode(exported['content_base64'], validate=True)
        if (len(data) > 65536 or binding['format'] != 'worker-delivery-binding/1'
                or binding['provenance'] != 'synthetic_fixture' or binding['scope'] != 'document-artifact'
                or binding['wp_id'] != wp_id or type(binding['wp_revision']) is not int
                or binding['wp_revision'] != wp['revision'] or binding['artifact_sha256'] != digest(data)
                or binding['baseline_sha'] != wp['baseline_sha']
                or binding['authority_sha256'] != digest(authority_bytes)
                or exported['authority_sha256'] != binding['authority_sha256']):
            raise ValueError('export binding')
        if original_delivery_requests is not None:
            requests = parse(canonical(original_delivery_requests))
            fields(requests, 'registration authorization submission')
            if requests['registration'] != registration_request:
                raise ValueError('original registration')
            authorized = receipt(state, requests['authorization'], 'authorize-document-task')
            submitted = receipt(state, requests['submission'], 'submit')
            delivery = state['deliveries'][wp_id]
            assignment = unique(state['snapshot']['assignments'], delivery['assignment_id'])
            if (not registered['revision'] < authorized['revision'] < submitted['revision'] <= state['revision']
                    or requests['authorization']['payload']['draft'] != draft
                    or requests['authorization']['payload']['registration_operation_id'] != original_id
                    or authorized['result']['wp_id'] != wp_id or authorized['actor'] not in project['owner_principals']
                    or submitted['result'] != dict(delivery_id=wp_id, sha256=digest(data), accepted=False)
                    or binding['submit_operation_id'] != requests['submission']['operation_id']
                    or binding['submit_revision'] != submitted['revision']
                    or assignment['wp_ref'] != wp_id or binding['assignment_id'] != assignment['id']
                    or binding['worker_id'] != assignment['worker_ref'] or binding['workspace_id'] != assignment['workspace_id']
                    or any(binding[key] != delivery[source] for key, source in (
                        ('epoch', 'epoch'), ('token', 'token'), ('path', 'path'), ('baseline_sha', 'baseline_sha')))
                    or delivery['content_base64'] != exported['content_base64'] or delivery['sha256'] != digest(data)
                    or any(requests['submission']['payload'][key] != delivery[key]
                           for key in ('assignment_id', 'epoch', 'token', 'path', 'sha256'))):
                raise ValueError('original delivery')
            output['submit_operation_id'] = binding['submit_operation_id']
            if type(output['submit_operation_id']) is not str or ID.fullmatch(output['submit_operation_id']) is None:
                raise ValueError('submit operation')
            export_bound = True
        observed('export', 'exported', export_bound, ('export',))

    capsule = values.get('capsule'); capsule_bound = False
    if capsule is not None:
        fields(capsule, 'subject manifest commit_object entrypoint')
        if capsule['entrypoint'] != 'check.py' or set(capsule['manifest']) != {'artifact.txt', 'delivery-binding.json', 'check.py'}:
            raise ValueError('capsule source set')
        names = {'artifact.txt': 'artifact', 'delivery-binding.json': 'binding', 'check.py': 'checker'}
        for filename, name in names.items():
            record = capsule['manifest'][filename]; fields(record, 'sha256 mode')
            if record['mode'] != '100644' or type(record['sha256']) is not str or HASH.fullmatch(record['sha256']) is None:
                raise ValueError('capsule manifest')
            if name in artifacts and digest(artifacts[name]) != record['sha256']:
                raise ValueError('capsule bytes')
        subject = capsule['subject']; fields(subject, 'commit tree manifest_sha256')
        if (subject['manifest_sha256'] != digest(canonical(capsule['manifest']))
                or git_object('commit', capsule['commit_object'].encode()).hex() != subject['commit']
                or [line for line in capsule['commit_object'].split('\n\n', 1)[0].splitlines() if line.startswith('tree ')] != ['tree ' + subject['tree']]):
            raise ValueError('capsule subject')
        if exported is not None and (('binding' in values and values['binding'] != exported['binding'])
                or ('artifact' in artifacts and artifacts['artifact'] != data)):
            raise ValueError('capsule export')
        if all(name in artifacts for name in names.values()):
            tree = b''.join(b'100644 ' + filename.encode() + b'\0' + git_object('blob', artifacts[names[filename]]) for filename in sorted(names))
            if git_object('tree', tree).hex() != subject['tree']:
                raise ValueError('capsule tree')
            capsule_bound = export_bound
        observed('capsule', 'captured', capsule_bound, ('capsule', 'artifact', 'binding', 'checker'))

    plan = values.get('plan'); plan_bound = False
    if plan is not None:
        if schema_errors(plan, 'plan') or plan['kind'] != 'document':
            raise ValueError('plan schema')
        if capsule is not None and any(plan[key] != capsule[key] for key in ('subject', 'manifest', 'commit_object', 'entrypoint')):
            raise ValueError('plan capsule')
        plan_bound = capsule_bound
        observed('plan', 'prepared', plan_bound, ('plan',))

    evidence = values.get('collector'); evidence_bound = False
    if evidence is not None:
        if schema_errors(evidence, 'evidence') or evidence['kind'] != 'document':
            raise ValueError('collector schema')
        counts = {key: sum(case['status'] == key for case in evidence['cases']) for key in ('passed', 'failed', 'skipped', 'not_run')}
        if counts != evidence['counts'] or len({case['id'] for case in evidence['cases']}) != len(evidence['cases']):
            raise ValueError('collector counts')
        if plan is not None and (evidence['plan_sha256'] != digest(artifacts['plan'])
                or evidence['evidence_id'] != plan['run_id']
                or any(evidence[key] != plan[key] for key in ('wp_id', 'wp_revision', 'subject', 'collector_sha256', 'environment'))):
            raise ValueError('collector plan')
        evidence_bound = plan_bound
        observed('collector', evidence['state'], evidence_bound, ('collector',))
        if evidence['state'] == 'unknown':
            output['stages']['collector']['state'] = 'unknown'
            output['stages']['collector']['reasons'].append('collector_outcome_unknown')
        if evidence['source_unchanged'] is not True:
            if evidence['state'] != 'unknown':
                output['stages']['collector']['state'] = 'unverified'
            output['stages']['collector']['reasons'].append('collector_source_not_unchanged')
        if evidence_bound:
            output['counts'] = counts

    report = values.get('gate')
    if report is not None:
        fields(report, 'format status reasons gate_id evidence_id evidence_sha256 plan_sha256 trust_sha256 wp_id wp_revision subject')
        if report['format'] != 'quality-gate/1' or report['status'] not in ('passed', 'failed', 'unverifiable'):
            raise ValueError('gate format')
        if type(report['reasons']) is not list or any(type(reason) is not str for reason in report['reasons']):
            raise ValueError('gate reasons')
        for key in ('gate_id', 'evidence_sha256', 'plan_sha256', 'trust_sha256'):
            if report[key] is not None and (type(report[key]) is not str or HASH.fullmatch(report[key]) is None):
                raise ValueError('gate hash')
        if plan is not None and any(report[key] is not None and report[key] != wanted for key, wanted in (
                ('evidence_id', plan['run_id']), ('subject', plan['subject']), ('plan_sha256', digest(artifacts['plan'])))):
            raise ValueError('gate plan')
        if evidence is not None and report['evidence_sha256'] is not None and report['evidence_sha256'] != digest(artifacts['collector']):
            raise ValueError('gate collector')
        trust = values.get('trust')
        if trust is not None:
            if schema_errors(trust, 'trust') or report['trust_sha256'] != digest(artifacts['trust']):
                raise ValueError('gate trust')
            if plan is not None:
                registered_run = trust['runs'].get(plan['run_id'])
                if registered_run is None or (registered_run['plan_sha256'] != digest(artifacts['plan'])
                        or any(registered_run[key] != plan[key] for key in ('wp_id', 'wp_revision', 'subject', 'collector_sha256'))):
                    raise ValueError('trust run')
        complete = evidence_bound and trust is not None and all(report[key] is not None for key in (
            'gate_id', 'evidence_id', 'evidence_sha256', 'plan_sha256', 'trust_sha256', 'wp_id', 'wp_revision', 'subject'))
        if complete and 'trust' in expected_hashes:
            decision = dict(report); decision.pop('gate_id')
            if report['gate_id'] != digest(canonical(dict(expected_trust_sha256=expected_hashes['trust'],
                    requested_run_id=plan['run_id'], decision=decision))):
                raise ValueError('gate decision binding')
        observed('gate', report['status'], complete, ('gate', 'trust'))
        output['stages']['gate']['reasons'].append('gate_not_rerun')
    return output


def project_quality_view(*, project_id, wp_id, registration_request, authority_bytes,
                         original_delivery_requests=None, artifacts=None, expected_hashes=None):
    """Trusted-only fixed-byte API. Never expose its arguments as browser RPC.

    Raises one public category for malformed/conflicting input. Missing artifacts
    remain missing/unverified, not rejected solely because quality has not run.
    This reports the supplied observation, not its freshness against a live root.
    """
    try:
        return _project(project_id=project_id, wp_id=wp_id, registration_request=registration_request,
            authority_bytes=authority_bytes, original_delivery_requests=original_delivery_requests,
            artifacts={} if artifacts is None else artifacts, expected_hashes={} if expected_hashes is None else expected_hashes)
    except (ValueError, KeyError, TypeError, AttributeError, OSError, OverflowError, RecursionError):
        raise ValueError('quality_observation_invalid') from None

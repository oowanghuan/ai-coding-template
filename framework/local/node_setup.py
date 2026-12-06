"""Read-only node facts and finite installation proposals, never an installer.

Uses the existing bootstrap semantics: canonical plan pin, original operation,
before-observation binding, explicit conflict, and unresolved receipt refusal.
It deliberately does not extend project-plan/1 or create a Store/journal. Facts
are caller observations, not identity attestation. No subprocess, environment,
credential/config read, PATH search, network, login or system write is provided.
"""
import copy
import hashlib
import json
import os
from pathlib import Path
import pwd
import re
import stat


FORMAT = 'worker-node-observation/1'
SOURCES = {'release': 'usr-lib-os-release', 'packages': 'dpkg-status',
           'resources': 'kernel-metadata', 'tools': 'fixed-location-lstat'}
LOCATIONS = {'git': ('git-system',), 'python': ('python-system',),
             'bubblewrap': ('bubblewrap-system',),
             'codex': ('codex-system', 'codex-local', 'codex-user-local')}
PACKAGES = ('git', 'python3', 'bubblewrap')
FACTS = ('system', 'architecture', 'distribution', 'release', 'logical_cpus', 'memory_bytes')
REASONS = ('observed', 'not_found', 'access_denied', 'unsafe_source', 'read_error',
           'malformed_metadata', 'source_changed', 'source_missing', 'not_collected')
RELEASE = dict(cli='codex', version='0.174.0', system='Linux', architecture='x86_64',
    url='https://releases.openai.com/codex/releases/0.174.0/codex-package-x86_64-unknown-linux-musl.tar.gz',
    sha256='c354d08714521549f1b7f68de00c1eceab1672ef621f421e803ba056a7a51013', bytes=187892105,
    binary_sha256='3ad531ae35b6619a9a6545d8d337aefb6efe9a63c7595da813a2c1e837944c1f',
    provenance='Owner-authorized Ubuntu baseline 2026-12-07; observed official artifact, not current upstream verification',
    installation_admitted=False)


def _canonical(value):
    # Same canonical JSON/hash rule as framework.local.storage; stdlib-only so
    # the read-only setup entry does not first require installing jsonschema.
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False,
                      allow_nan=False).encode('utf-8')


def _hash(value):
    return hashlib.sha256(_canonical(value)).hexdigest()


def _exact(value, fields):
    if type(value) is not dict or set(value) != set(fields):
        raise ValueError('invalid fixed setup fields')


def _fact(state='unknown', value=None, reason='not_collected'):
    return dict(state=state, value=value, reason=reason)


def _error(error):
    if isinstance(error, FileNotFoundError):
        return _fact('missing', reason='not_found')
    if isinstance(error, PermissionError):
        return _fact(reason='access_denied')
    return _fact('error', reason='read_error')


def _fixed_bytes(source):
    path, limit = {'release': ('/usr/lib/os-release', 16384),
                   'packages': ('/var/lib/dpkg/status', 8 * 1024 * 1024),
                   'memory': ('/proc/meminfo', 65536)}[source]
    descriptor = None
    try:
        # Reject links in every component. Never resolve a path from metadata.
        candidate = Path(path)
        if any(part.is_symlink() for part in (candidate, *candidate.parents)):
            return None, _fact(reason='unsafe_source')
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        before = os.fstat(descriptor)
        if not stat.S_ISREG(before.st_mode) or before.st_size > limit:
            return None, _fact(reason='unsafe_source')
        raw = bytearray()
        while len(raw) <= limit:
            block = os.read(descriptor, min(65536, limit + 1 - len(raw)))
            if not block:
                break
            raw.extend(block)
        after = os.fstat(descriptor)
        if len(raw) > limit:
            return None, _fact(reason='unsafe_source')
        if (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns) != (
                after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns):
            return None, _fact(reason='source_changed')
        return bytes(raw).decode('utf-8'), None
    except UnicodeError:
        return None, _fact(reason='malformed_metadata')
    except OSError as error:
        return None, _error(error)
    finally:
        if descriptor is not None:
            os.close(descriptor)


def _path_fact(location, home):
    fixed = {'git-system': '/usr/bin/git', 'python-system': '/usr/bin/python3',
             'bubblewrap-system': '/usr/bin/bwrap', 'codex-system': '/usr/bin/codex',
             'codex-local': '/usr/local/bin/codex'}
    if location == 'codex-user-local':
        if home is None:
            return _fact(reason='not_collected')
        path = Path(home) / '.local/bin/codex'
    else:
        path = Path(fixed[location])
    try:
        if any(parent.is_symlink() for parent in path.parents):
            return _fact(reason='unsafe_source')
        info = path.lstat()
        kind = 'symlink' if stat.S_ISLNK(info.st_mode) else 'regular' if stat.S_ISREG(info.st_mode) else 'other'
        # Even an executable regular file is not a verified version; neither
        # follow the official symlink nor execute a candidate --version command.
        return _fact('present_unverified', dict(kind=kind, size=info.st_size,
                                               mode=stat.S_IMODE(info.st_mode)), 'observed')
    except OSError as error:
        return _error(error)


def collect():
    """Observe only fixed sources; no input paths, shell or configuration."""
    facts = {key: _fact() for key in FACTS}
    try:
        uname = os.uname()
        facts['system'] = _fact('present', uname.sysname if uname.sysname in ('Linux', 'Darwin') else 'other', 'observed')
        facts['architecture'] = _fact('present', uname.machine if uname.machine in ('x86_64', 'aarch64') else 'other', 'observed')
        count = os.cpu_count()
        if type(count) is int and 1 <= count <= 4096:
            facts['logical_cpus'] = _fact('present', count, 'observed')
    except OSError:
        pass
    text, error = _fixed_bytes('release')
    if error:
        facts['distribution'] = copy.deepcopy(error); facts['release'] = copy.deepcopy(error)
    else:
        selected = {}
        for line in text.splitlines():
            key, separator, value = line.partition('=')
            if separator and key in ('ID', 'VERSION_ID'):
                if key in selected:
                    selected[key] = None
                else:
                    if value.startswith('"') and value.endswith('"') and value.count('"') == 2:
                        value = value[1:-1]
                    selected[key] = None if '"' in value else value
        for name, key, pattern in [('distribution', 'ID', '[a-z][a-z0-9_-]{0,31}'),
                                   ('release', 'VERSION_ID', '[0-9]+(?:\.[0-9]+){0,3}')]:
            value = selected.get(key)
            facts[name] = (_fact('present', value, 'observed') if isinstance(value, str) and
                           re.fullmatch(pattern, value) else _fact(reason='malformed_metadata'))
    text, error = _fixed_bytes('memory')
    if error:
        facts['memory_bytes'] = error
    else:
        rows = [line for line in text.splitlines() if line.startswith('MemTotal:')]
        match = re.fullmatch(r'MemTotal:\s+([0-9]+) kB', rows[0]) if len(rows) == 1 else None
        facts['memory_bytes'] = (_fact('present', int(match[1]) * 1024, 'observed') if match and
                                0 < int(match[1]) * 1024 <= 2 ** 60 else _fact(reason='malformed_metadata'))
    packages = {name: _fact('missing', reason='not_found') for name in PACKAGES}
    text, error = _fixed_bytes('packages')
    if error:
        # Missing package database is an unavailable observation source, not
        # evidence that any selected package is absent from this machine.
        unavailable = _fact(reason='source_missing') if error['state'] == 'missing' else error
        packages = {name: copy.deepcopy(unavailable) for name in PACKAGES}
    else:
        seen = set()
        for paragraph in text.split('\n\n'):
            fields = {}
            duplicate = False
            named_targets = set()
            for line in paragraph.splitlines():
                key, separator, value = line.partition(': ')
                if separator and key in ('Package', 'Status', 'Version'):
                    duplicate |= key in fields
                    fields[key] = value
                    if key == 'Package' and value in packages:
                        named_targets.add(value)
            # A later non-target Package field must not hide an earlier target.
            # Every selected name in an ambiguous paragraph stays unknown even
            # if a subsequent paragraph has an otherwise valid record for it.
            if duplicate:
                for name in named_targets:
                    packages[name] = _fact(reason='malformed_metadata')
                seen.update(named_targets)
                continue
            name = fields.get('Package')
            if name not in packages:
                continue
            value = fields.get('Version', '')
            if name in seen:
                packages[name] = _fact(reason='malformed_metadata')
            elif fields.get('Status') == 'install ok installed' and re.fullmatch('[0-9A-Za-z.+:~_-]{1,100}', value):
                packages[name] = _fact('present', value, 'observed')
            elif fields.get('Status') in ('deinstall ok config-files', 'purge ok not-installed', 'unknown ok not-installed'):
                packages[name] = _fact('missing', reason='not_found')
            else:
                packages[name] = _fact(reason='malformed_metadata')
            seen.add(name)
    try:
        home = pwd.getpwuid(os.getuid()).pw_dir  # account metadata, never HOME/env
    except (KeyError, OSError):
        home = None
    tools = {tool: {location: _path_fact(location, home) for location in locations}
             for tool, locations in LOCATIONS.items()}
    result = dict(format=FORMAT, sources=copy.deepcopy(SOURCES), facts=facts, packages=packages, tools=tools)
    result['observation_sha256'] = _hash(result)
    validate_observation(result)
    return result


def validate_observation(value):
    _exact(value, ('format', 'sources', 'facts', 'packages', 'tools', 'observation_sha256'))
    if len(_canonical(value)) > 32768 or value['format'] != FORMAT or value['sources'] != SOURCES:
        raise ValueError('invalid bounded observation')
    if value['observation_sha256'] != _hash({k: v for k, v in value.items() if k != 'observation_sha256'}):
        raise ValueError('observation fingerprint mismatch')
    _exact(value['facts'], FACTS); _exact(value['packages'], PACKAGES); _exact(value['tools'], LOCATIONS)
    rows = [(name, row) for name, row in value['facts'].items()]
    rows += [('package', row) for row in value['packages'].values()]
    for tool, locations in LOCATIONS.items():
        _exact(value['tools'][tool], locations)
        rows += [('tool', row) for row in value['tools'][tool].values()]
    for name, row in rows:
        _exact(row, ('state', 'value', 'reason'))
        if row['state'] not in ('present', 'present_unverified', 'missing', 'unknown', 'error') or row['reason'] not in REASONS:
            raise ValueError('invalid observation state')
        if row['state'] in ('missing', 'unknown', 'error'):
            if row['value'] is not None or row['reason'] == 'observed':
                raise ValueError('unobserved fact has a value')
            continue
        if row['reason'] != 'observed' or row['state'] != ('present_unverified' if name == 'tool' else 'present'):
            raise ValueError('invalid observed fact')
        item = row['value']
        if name == 'tool':
            _exact(item, ('kind', 'size', 'mode'))
            valid = item['kind'] in ('regular', 'symlink', 'other') and type(item['size']) is int and 0 <= item['size'] <= 2 ** 40 and type(item['mode']) is int and 0 <= item['mode'] <= 0o7777
        elif name in ('logical_cpus', 'memory_bytes'):
            valid = type(item) is int and 1 <= item <= (4096 if name == 'logical_cpus' else 2 ** 60)
        else:
            patterns = {'system': '(?:Linux|Darwin|other)', 'architecture': '(?:x86_64|aarch64|other)',
                        'distribution': '[a-z][a-z0-9_-]{0,31}', 'release': '[0-9]+(?:\.[0-9]+){0,3}',
                        'package': '[0-9A-Za-z.+:~_-]{1,100}'}
            valid = isinstance(item, str) and re.fullmatch(patterns[name], item)
        if not valid:
            raise ValueError('invalid fixed fact value')


def readiness(observation, cli='codex'):
    validate_observation(observation)
    if cli not in ('codex', 'claude'):
        raise ValueError('unsupported CLI selection')
    states = [row['state'] for row in observation['tools']['codex'].values()]
    installed = 'present_unverified' if 'present_unverified' in states else 'missing_in_checked_locations' if all(s == 'missing' for s in states) else 'unknown'
    if cli != 'codex':
        installed = 'unknown'
    return dict(installed=installed, authenticated='unknown', registered='unknown',
                execution_admitted='not_checked', linux_runner_supported=False, schedulable=False)


def plan(observation, *, cli='codex', version=None):
    """Pure proposal. No automatic latest, downloads, writes or authorization."""
    validate_observation(observation)
    if cli not in ('codex', 'claude') or (version is not None and
            (not isinstance(version, str) or not re.fullmatch('[0-9]+\.[0-9]+\.[0-9]+', version))):
        raise ValueError('select a CLI and an exact numeric release version')
    blockers = []
    for name, expected in [('system', 'Linux'), ('distribution', 'ubuntu'), ('architecture', 'x86_64')]:
        row = observation['facts'][name]
        if row['state'] != 'present' or row['value'] != expected:
            blockers.append(name + '_unsupported_or_unobserved')
    if observation['facts']['release']['state'] != 'present':
        blockers.append('ubuntu_release_unobserved')
    artifact = copy.deepcopy(RELEASE) if cli == 'codex' and version == RELEASE['version'] else None
    if version is None:
        blockers.append('exact_cli_version_required')
    elif artifact is None:
        blockers.append('exact_release_not_in_observed_catalog')
    status = readiness(observation, cli)
    action = 'propose_install' if artifact else 'blocked'
    if cli != 'codex':
        action = 'blocked'
    elif status['installed'] == 'present_unverified':
        action = 'preserve_existing'
        blockers.append('existing_cli_requires_version_and_ownership_reconciliation')
    elif status['installed'] == 'unknown':
        action = 'blocked'
        blockers.append('cli_observation_incomplete')
    dependencies = []
    for package, tool in [('git', 'git'), ('python3', 'python'), ('bubblewrap', 'bubblewrap')]:
        row = observation['packages'][package]
        found = any(item['state'] == 'present_unverified' and item['value']['kind'] == 'regular' and item['value']['mode'] & 0o111
                    for item in observation['tools'][tool].values())
        usable_observation = row['state'] == 'present' and found
        dependencies.append(dict(package=package, observed_version=row['value'],
            action='preserve_observed' if usable_observation else 'blocked', execution_verified=False))
        if not usable_observation:
            blockers.append(package + ('_exact_dependency_source_required' if row['state'] != 'present'
                                       else '_tool_metadata_requires_reconciliation'))
    intent = dict(observation_sha256=observation['observation_sha256'], cli=cli, version=version,
                  catalog_sha256=_hash(RELEASE))
    result = dict(format='worker-setup-plan/1', operation_id='node-setup:' + _hash(intent)[:24],
        before=observation['observation_sha256'], observation=copy.deepcopy(observation), intent=intent, artifact=artifact,
        action=action, dependencies=dependencies, blockers=sorted(blockers),
        status='blocked' if blockers else 'reviewable_proposal', readiness=status,
        admin_actions=[], effects_implemented=False, installation_authorized=False,
        compatibility='not_independently_verified', rollback='not_applicable_no_effects',
        confirmation_required=True, source_scope='fixed_readonly_facts_and_plan_only')
    result['plan_sha256'] = _hash(result)
    return result


def reconcile(original, observation, *, receipt=None):
    """Recheck ORIGINAL plan/receipt, never mint a replacement for unknown effects.

    Caller must retain original records using the existing trusted operation
    mechanism. This function neither creates that state nor reads arbitrary files.
    """
    validate_observation(observation)
    expected_fields = set(plan(observation))
    _exact(original, expected_fields)
    body = {key: value for key, value in original.items() if key != 'plan_sha256'}
    if original['format'] != 'worker-setup-plan/1' or original['plan_sha256'] != _hash(body):
        raise ValueError('original plan fingerprint mismatch')
    intent = original['intent']; _exact(intent, ('observation_sha256', 'cli', 'version', 'catalog_sha256'))
    if original != plan(original['observation'], cli=intent['cli'], version=intent['version']):
        raise ValueError('original plan differs from fixed observation and catalog')
    if original['operation_id'] != 'node-setup:' + _hash(intent)[:24] or original['before'] != intent['observation_sha256']:
        raise ValueError('original operation binding mismatch')
    state = 'original_plan_unchanged' if original['before'] == observation['observation_sha256'] else 'stale_observation'
    if receipt is not None:
        _exact(receipt, ('operation_id', 'plan_sha256', 'state'))
        if receipt['operation_id'] != original['operation_id'] or receipt['plan_sha256'] != original['plan_sha256']:
            raise ValueError('original receipt binding mismatch')
        if receipt['state'] not in ('preparing', 'committed', 'rolled_back', 'unknown'):
            raise ValueError('invalid original receipt state')
        # No system-effect implementation exists in this slice. Even a committed
        # declaration cannot become install success without original effect proof.
        state = 'reconciliation_required'
    return dict(format='worker-setup-reconciliation/1', operation_id=original['operation_id'],
                original_plan_sha256=original['plan_sha256'], observation_sha256=observation['observation_sha256'],
                status=state, effects_implemented=False, replay_authorized=False,
                next_action='preserve_original_records_and_reconcile' if state != 'original_plan_unchanged' else 'review_original_plan')

"""Bounded display facts from a fixed Store; no authority or execution decision.

Only this explicit DTO crosses the browser boundary. Raw Store dictionaries,
operation/grant payloads, diagnostic text and credential references never do.
Missing runtime observations stay unknown, including registered static workers.
"""

STATUSES = frozenset(('available', 'running', 'quota_limited', 'suspended', 'offline',
    'recovering', 'authentication_required', 'disabled', 'unknown'))
TASK_STATES = frozenset(('planned', 'ready', 'in_progress', 'paused', 'submitted',
    'completed', 'cancelled', 'unknown'))
MAX_ROWS = 128


def _exact(value, fields):
    if type(value) is not dict or set(value) != set(fields.split()):
        raise ValueError('resource projection shape')


def _text(value, nullable=False):
    if nullable and value is None:
        return
    if (type(value) is not str or not 0 < len(value) <= 512
            or any(ord(c) < 32 or 0xD800 <= ord(c) <= 0xDFFF for c in value)):
        raise ValueError('resource text')


def _count(value):
    if value is not None and (type(value) is not int or not 0 <= value <= 2**53 - 1):
        raise ValueError('resource count')


def _tri(value):
    if value is not None and type(value) is not bool:
        raise ValueError('resource observation')


def _strings(value, limit=20):
    if type(value) is not list or len(value) > limit:
        raise ValueError('resource strings')
    for item in value:
        _text(item)


def _rows(value):
    if type(value) is not list or len(value) > MAX_ROWS:
        raise ValueError('resource row bound')
    seen = set()
    for row in value:
        if type(row) is not dict:
            raise ValueError('resource row')
        _text(row.get('id'))
        if row['id'] in seen:
            raise ValueError('duplicate resource identifier')
        seen.add(row['id'])
    return value


def validate_resources(value):
    _exact(value, 'format source project_id revision observed_at paused budget '
        'consistency_error_count workers tasks checkpoints read_only execution_authorized')
    if (value['format'] != 'lite-console-resources/1' or value['source'] not in ('synthetic_fixture', 'native_task')
            or value['read_only'] is not True or value['execution_authorized'] is not False):
        raise ValueError('resource projection scope')
    _text(value['project_id']); _text(value['observed_at'])
    _count(value['revision']); _count(value['consistency_error_count']); _tri(value['paused'])
    if value['revision'] is None or value['budget'] not in ('available', 'exhausted', 'unknown'):
        raise ValueError('resource project facts')
    for row in _rows(value['workers']):
        _exact(row, 'id status tool model provider host roles capabilities authenticated authorized limited tasks')
        if row['status'] not in STATUSES:
            raise ValueError('resource status')
        for field in ('tool', 'model', 'provider', 'host'):
            _text(row[field], nullable=True)
        for field in ('roles', 'capabilities', 'tasks'):
            _strings(row[field], MAX_ROWS)
        for field in ('authenticated', 'authorized', 'limited'):
            _tri(row[field])
    for row in _rows(value['tasks']):
        _exact(row, 'id title state worker blocker_count blockers_known blockers')
        _text(row['title'], nullable=True); _text(row['worker'], nullable=True)
        _count(row['blocker_count']); _strings(row['blockers'])
        if row['state'] not in TASK_STATES or type(row['blockers_known']) is not bool:
            raise ValueError('task facts')
        if ((row['blocker_count'] is None and (row['blockers_known'] or row['blockers']))
                or (row['blocker_count'] is not None and len(row['blockers']) > row['blocker_count'])):
            raise ValueError('task fact contradiction')
    for row in _rows(value['checkpoints']):
        _exact(row, 'id task unknown_count')
        _text(row['task'], nullable=True); _count(row['unknown_count'])


def project_resources(observed, project_id, *, task_profile=None):
    """Observe once; the trusted bootstrap checks authority bytes around this read.

    Counts are observations, not approval. Oversized primary lists fail closed;
    blockers retain their total count while at most twenty strings are displayed.
    """
    from framework.lite.native_task import PROFILE
    if task_profile not in (None, PROFILE):
        raise ValueError('unsupported resource task profile')
    source = 'native_task' if task_profile else 'synthetic_fixture'
    state = observed['state']; snapshot = state['snapshot']; project = snapshot['project']
    if state['format'] != 'local-state/1' or project['id'] != project_id:
        raise ValueError('fixed resource project differs')
    def obj(v):
        return v if type(v) is dict else {}
    def text(v):
        try:
            _text(v)
            return v
        except ValueError:
            return None
    def strings(v):
        if type(v) is not list:
            return []
        if len(v) > MAX_ROWS:
            raise ValueError('resource list bound')
        return [x for x in v if text(x) is not None]
    def tri(v):
        return v if type(v) is bool else None
    assignments = _rows(snapshot['assignments'])
    runtime = obj(state.get('worker_runtime'))
    if runtime.get('format') != 'worker-runtime/1':
        runtime = {}
    workers = []
    for worker in _rows(snapshot['workers']):
        member = obj(obj(runtime.get('workers')).get(worker['id']))
        resource = obj(member.get('resource'))
        group_id = member.get('quota_group')
        group = obj(obj(runtime.get('groups')).get(group_id)) if type(group_id) is str else {}
        workers.append(dict(id=worker['id'], status=member.get('status') if type(member.get('status')) is str and member.get('status') in STATUSES else 'unknown',
            tool=text(resource.get('agent_tool')), model=text(resource.get('model')),
            provider=text(resource.get('model_provider')), host=text(worker.get('host_ref')),
            roles=strings(worker.get('role_refs')), capabilities=strings(worker.get('capabilities')),
            authenticated=tri(member.get('authenticated')), authorized=tri(member.get('authorized')),
            limited=tri(group.get('limited')), tasks=[a['wp_ref'] for a in assignments
                if a.get('worker_ref') == worker['id'] and a.get('state') in ('active', 'reserved')]))
    tasks = []
    for task in _rows(snapshot['work_packages']):
        blockers = task.get('blocking_conditions'); known = type(blockers) is list
        assigned = next((a for a in assignments if a['id'] == task.get('assignment_ref')), {})
        tasks.append(dict(id=task['id'], title=text(task.get('title')),
            state=task.get('state') if type(task.get('state')) is str and task.get('state') in TASK_STATES else 'unknown', worker=text(assigned.get('worker_ref')),
            blocker_count=len(blockers) if known else None,
            blockers_known=known and all(text(b) is not None for b in blockers),
            blockers=[b for b in blockers[:20] if text(b) is not None] if known else []))
    checkpoints = [dict(id=c['id'], task=text(c.get('wp_ref')),
        unknown_count=len(c['unknown_operations']) if type(c.get('unknown_operations')) is list
            and all(type(item) is dict and all(text(item.get(k)) is not None
                for k in ('id', 'intent', 'reconciliation')) for item in c['unknown_operations']) else None)
        for c in _rows(snapshot['checkpoints'])]
    errors = observed.get('consistency_errors')
    value = dict(format='lite-console-resources/1', source=source, project_id=project_id,
        revision=state['revision'], observed_at=observed['observed_at'], paused=tri(project.get('paused')),
        budget=project.get('budget') if project.get('budget') in ('available', 'exhausted', 'unknown') else 'unknown',
        consistency_error_count=len(errors) if type(errors) is list else None,
        workers=workers, tasks=tasks, checkpoints=checkpoints, read_only=True, execution_authorized=False)
    validate_resources(value)
    return value

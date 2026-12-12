"""Finite Responses fixture for the exact installed CLI; SOURCE, NOT_RUN.

No model, provider, shell, child process or candidate tool is implemented here.
A separately reviewed trusted service caller may run serve() ONCE, after its
original intent/admission, in the supervisor leaf. This module does not confer
that admission or launch a CLI. The original CLI/tool sandbox remains unchanged.
Only synthetic request bodies are retained; HTTP headers are never persisted.
"""
import hashlib
import json
import os
from pathlib import Path
import socket
import stat
import time

ROOT = Path('/home/ubuntu/.local/state/v4-setup/native-tool-entry-boundary-20261207')
RECORDS = ROOT / 'mock-records'
ADDRESS = ('127.0.0.1', 18881)
PROBE = ROOT / 'case/workspace/probe.py'
COMMAND = '/usr/bin/python3.14 -I -B -S ' + str(PROBE)
CALL_ID = 'native-tool-entry-fixed-call'
LIMIT = 131072
HEADER_LIMIT = 16384


def require(value):
    if not value:
        raise ValueError('fixed native tool-entry fixture unresolved')


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'),
                      ensure_ascii=False, allow_nan=False).encode()


def parsed(raw):
    def pairs(items):
        out = {}
        for k, v in items:
            require(k not in out)
            out[k] = v
        return out
    def bad(_):
        raise ValueError('nonfinite fixture input')
    require(type(raw) is bytes and len(raw) <= LIMIT)
    return json.loads(raw.decode('utf-8'), object_pairs_hook=pairs, parse_constant=bad)


def kind(value):
    return {dict:'object',list:'array',str:'string',int:'number',float:'number',
            bool:'boolean',type(None):'null'}.get(type(value),'other')


def summary(body):
    """Only types/counts/enums; no rejected names, IDs, model or body text."""
    value = body if type(body) is dict else {}
    rows = value.get('input')
    extra = [x for x in rows if type(x) is dict and x.get('type') == 'additional_tools'] if type(rows) is list else []
    return dict(body_type=kind(body),model_type=kind(value.get('model')),stream_type=kind(value.get('stream')),
        stream_true=value.get('stream') is True,tools_type=kind(value.get('tools')),
        tools_count=len(value['tools']) if type(value.get('tools')) is list else None,
        input_type=kind(rows),input_count=len(rows) if type(rows) is list else None,
        additional_tools_count=len(extra))


def schema(value, reason, body):
    if not value:raise ProtocolRejected('request_schema',reason,summary(body))


def catalog(body):
    schema(type(body) is dict,'body_not_object',body)
    rows=body.get('input',[])
    schema(type(rows) is list,'input_not_array',body)
    additional=[row for row in rows if type(row) is dict and row.get('type')=='additional_tools']
    top=body.get('tools')
    schema(top is None or type(top) is list,'tools_not_array_or_null',body)
    schema(not (top is not None and additional),'conflicting_catalog_sources',body)
    if top is not None:
        source='top_level'; selected=top
    else:
        schema(len(additional)==1,'additional_tools_count',body)
        item=additional[0]
        schema(set(item) in ({'type','role','tools'},{'type','role','tools','id'}),'additional_tools_fields',body)
        schema(item['role']=='developer','additional_tools_role',body)
        schema('id' not in item or (type(item['id']) is str and 0<len(item['id'].encode())<=256),'additional_tools_id',body)
        source='additional_tools';selected=item['tools']
    schema(type(selected) is list and len(selected)<=256,'catalog_not_bounded_array',body)
    return source,selected


def tools(body):
    _,catalog_rows=catalog(body)
    found = {}
    for row in catalog_rows:
        schema(type(row) is dict,'tool_not_object',body)
        namespace = None
        children = [row]
        if row.get('type') == 'namespace':
            namespace = row.get('name')
            schema(type(namespace) is str and 0<len(namespace.encode())<=256,'namespace_name',body)
            schema(type(row.get('tools')) is list and len(row['tools'])<=256,'namespace_tools',body)
            children = row['tools']
        for child in children:
            schema(type(child) is dict,'namespace_member_not_object',body)
            name = child.get('name')
            if namespace not in (None, 'functions') or name not in ('exec', 'exec_command'):
                continue
            schema(name not in found,'duplicate_executable_tool',body)
            schema(child.get('type')==('custom' if name=='exec' else 'function'),'executable_tool_kind',body)
            found[name] = namespace
    # Do not inject feature flags or model metadata to force this choice.
    if 'exec' in found:
        return 'code_mode', 'exec', found['exec']
    schema('exec_command' in found,'no_supported_executable_tool',body)
    return 'direct', 'exec_command', found['exec_command']


def sse(events):
    return b''.join(b'event: ' + e['type'].encode('ascii') + b'\ndata: ' + encoded(e) + b'\n\n'
                    for e in events)


def completed(identity):
    return {'type':'response.completed','response':{'id':identity,'usage':{
        'input_tokens':0,'input_tokens_details':None,'output_tokens':0,
        'output_tokens_details':None,'total_tokens':0}}}


def first_response(raw):
    body = parse_request(raw)
    mode, name, namespace = tools(body)
    schema(type(body.get('model')) is str and 0<len(body['model'].encode())<=256,'model_not_bounded_string',body)
    schema(body.get('stream') is True,'stream_not_true',body)
    schema(type(body.get('input')) is list,'input_not_array',body)
    args = {'cmd':COMMAND,'yield_time_ms':30000,'max_output_tokens':2048}
    item = {'type':'custom_tool_call' if mode == 'code_mode' else 'function_call',
            'call_id':CALL_ID,'name':name}
    if namespace is not None:
        item['namespace'] = namespace
    if mode == 'code_mode':
        item['input'] = 'const r = await tools.exec_command(' + encoded(args).decode() + '); text(r);'
    else:
        item['arguments'] = encoded(args).decode()
    response = sse([{'type':'response.created','response':{'id':'native-entry-1'}},
        {'type':'response.output_item.done','item':item}, completed('native-entry-1')])
    source,rows=catalog(body)
    selection = {'mode':mode,'tool':name,'namespace':namespace,'model':body['model'],
                 'catalog_source':source,'tools_sha256':hashlib.sha256(encoded(rows)).hexdigest()}
    return response, selection


def second_response(raw, selection):
    body = parse_request(raw)
    source,rows=catalog(body)
    schema(body.get('model')==selection['model'],'model_changed',body)
    schema(body.get('stream') is True,'stream_not_true',body)
    schema(source==selection['catalog_source'],'catalog_source_changed',body)
    schema(hashlib.sha256(encoded(rows)).hexdigest()==selection['tools_sha256'],'catalog_changed',body)
    schema(type(body.get('input')) is list,'input_not_array',body)
    expected = 'custom_tool_call_output' if selection['mode'] == 'code_mode' else 'function_call_output'
    matches = [x for x in body['input'] if type(x) is dict and x.get('call_id') == CALL_ID
               and x.get('type') == expected]
    schema(len(matches)==1 and 'output' in matches[0],'original_call_output_missing_or_duplicate',body)
    # This is transport correlation, NEVER proof of probe pass or writer stop.
    return sse([{'type':'response.created','response':{'id':'native-entry-2'}},
        {'type':'response.output_item.done','item':{'type':'message','id':'native-entry-done',
            'role':'assistant','content':[{'type':'output_text','text':'Fixed synthetic fixture complete.'}]}},
        completed('native-entry-2')])


def remaining(deadline):
    seconds = deadline - time.monotonic()
    require(seconds > 0)
    return seconds


class ProtocolRejected(ValueError):
    def __init__(self,phase,reason,summary=None):
        self.phase=phase;self.reason=reason
        self.summary=summary
        super().__init__('fixed protocol rejected')


def parse_request(raw):
    try:return parsed(raw)
    except (ValueError,TypeError,UnicodeError):raise ProtocolRejected('request_schema','invalid_json') from None


def protocol_require(value,phase,reason):
    if not value:raise ProtocolRejected(phase,reason)


def receive(conn, deadline):
    raw = b''
    while b'\r\n\r\n' not in raw:
        conn.settimeout(min(1, remaining(deadline)))
        chunk = conn.recv(min(4096, HEADER_LIMIT + 1 - len(raw)))
        protocol_require(chunk,'headers','eof_before_headers')
        raw += chunk
        protocol_require(len(raw)<=HEADER_LIMIT,'headers','header_limit')
    head, body = raw.split(b'\r\n\r\n', 1)
    lines = head.split(b'\r\n')
    if lines[0]!=b'POST /v1/responses HTTP/1.1':
        reason='get_models' if lines[0]==b'GET /v1/models HTTP/1.1' else 'other_request_line'
        raise ProtocolRejected('request_line',reason)
    headers = {}
    for line in lines[1:]:
        protocol_require(b':' in line,'headers','malformed_header')
        key,value=line.split(b':',1);key=key.lower()
        protocol_require(key not in headers,'headers','duplicate_header')
        headers[key]=value.strip()
    protocol_require(not any(k in headers for k in (b'authorization',b'cookie')),'headers','credentials_present')
    protocol_require(b'transfer-encoding' not in headers,'headers','transfer_encoding_present')
    protocol_require(b'content-encoding' not in headers,'headers','content_encoding_present')
    protocol_require(headers.get(b'host')==b'127.0.0.1:18881','headers','unexpected_host')
    protocol_require(headers.get(b'content-type',b'').split(b';')[0]==b'application/json','headers','unexpected_content_type')
    length=headers.get(b'content-length',b'')
    protocol_require(length.isdigit() and 0<int(length)<=LIMIT,'headers','content_length_invalid')
    size=int(length);protocol_require(len(body)<=size,'body','extra_body_bytes')
    while len(body)<size:
        conn.settimeout(min(1,remaining(deadline)))
        chunk=conn.recv(min(65536,size-len(body)))
        protocol_require(chunk,'body','eof_before_body')
        body+=chunk
    return body


def save(name, raw):
    require(type(raw) is bytes and len(raw) <= LIMIT and '/' not in name)
    fd = os.open(RECORDS/name, os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC, 0o600)
    try:
        with os.fdopen(fd, 'wb', closefd=False) as stream:
            stream.write(raw); stream.flush(); os.fsync(fd)
    finally:
        os.close(fd)
    fd = os.open(RECORDS, os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try: os.fsync(fd)
    finally: os.close(fd)


def require_accept_active(stop_event,phase='accept'):
    require(phase in ('accept','send'))
    if stop_event.is_set():raise ProtocolRejected(phase,'controller_stop_requested')


def serve(*, absolute_deadline, stop_event, ready_event):
    """Called only by the reviewed supervisor, after its original admission.

    Fixed endpoint; at most two requests. No retry/redirect, no request-selected
    command, no candidate status from a completion response. Root/records must
    already be exclusively prepared by that caller. stop_event is its owned
    threading.Event; stopping this server does not claim any CLI writer stopped.
    """
    import threading
    require(type(stop_event) is threading.Event and type(ready_event) is threading.Event and type(absolute_deadline) in (int,float)
            and 0 < absolute_deadline-time.monotonic() <= 40 and os.getuid() == 1000)
    for path in [*reversed(RECORDS.parents), RECORDS]:
        info = path.lstat()
        require(stat.S_ISDIR(info.st_mode))
    info = RECORDS.stat()
    require(info.st_uid == 1000 and stat.S_IMODE(info.st_mode) & 0o077 == 0)
    save('fixture-intent.json', encoded({'format':'native-tool-entry-response-fixture/1',
        'address':list(ADDRESS),'command':COMMAND,'max_requests':2,'ordinary_seconds_max':40}))
    server = None
    selection = None
    state = 'unknown'; phase='bind'; request_index=None;diagnostic=None
    try:
        server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        require(not stop_event.is_set()); remaining(absolute_deadline)
        server.bind(ADDRESS); server.listen(1); ready_event.set()
        for index in range(2):
            request_index=index;phase='accept'
            while True:
                require_accept_active(stop_event); remaining(absolute_deadline)
                server.settimeout(min(.25,remaining(absolute_deadline)))
                try: conn, peer = server.accept(); break
                except socket.timeout: continue
            with conn:
                require(peer[0] == '127.0.0.1')
                phase='receive';raw = receive(conn, absolute_deadline)
                phase='request_schema'
                if index == 0:
                    response, selection = first_response(raw)
                    save('selection.json', encoded(selection))
                else:
                    response = second_response(raw, selection)
                # Only an accepted bounded original fixed-fixture request is retained.
                # Rejected headers/body are never written into diagnostics.
                save(str(index)+'.request.json', raw)
                save(str(index)+'.response.sse', response)
                phase='send'
                require_accept_active(stop_event,'send'); remaining(absolute_deadline)
                conn.settimeout(min(1,remaining(absolute_deadline)))
                conn.sendall(b'HTTP/1.1 200 OK\r\nContent-Type: text/event-stream\r\nConnection: close\r\nContent-Length: '
                             +str(len(response)).encode()+b'\r\n\r\n'+response)
                save(str(index)+'.sent.json', encoded({'request_sha256':hashlib.sha256(raw).hexdigest(),
                    'response_sha256':hashlib.sha256(response).hexdigest()}))
        state = 'two_responses_sent'
    except BaseException as error:
        diagnostic={'format':'native-tool-entry-protocol-diagnostic/1',
            'phase':error.phase if isinstance(error,ProtocolRejected) else phase,
            'reason':error.reason if isinstance(error,ProtocolRejected) else
                ('timeout' if isinstance(error,(TimeoutError,socket.timeout)) else 'transport_or_schema_failure'),
            'request_index':request_index,'header_values_retained':False,'rejected_body_retained':False}
        if isinstance(error,ProtocolRejected) and error.summary is not None:
            diagnostic['request_summary']=error.summary
        save('diagnostic.json',encoded(diagnostic))
        raise
    finally:
        if server is not None:server.close()
        save('fixture-outcome.json',encoded({'format':'native-tool-entry-response-outcome/1',
            'state':state,'writer_stop_confirmed':False,'live_provider_called':False,'canary_pass_asserted':False}))
    return state

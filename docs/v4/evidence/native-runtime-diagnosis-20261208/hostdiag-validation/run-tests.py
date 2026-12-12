"""Trusted finite controller: reviewed diagnostic tool-entry pure mock helpers and owned temporary files, no host candidate import.

Only author / independent, each once; original operation identities are retained. Package data in a never-started container;
no host bind/volume, network, credentials, image pull, app service or model. All
effect intents and unknown outcomes retain their original container identity.
"""
from pathlib import Path
import hashlib
import io
import json
import os
import pwd
import re
import selectors
import signal
import stat
import subprocess
import sys
import tarfile
import time
import uuid
from datetime import datetime, timezone

ACCOUNT_HOME = Path(pwd.getpwuid(os.getuid()).pw_dir)
BASE = ACCOUNT_HOME / '.codex/v4-project-lead/wp303-evidence/native-console-bridge-20261207/native-tool-entry-host-diagnostic-validation'
INPUT = BASE / 'inputs'
IMAGE = 'sha256:c5815b1f22591a1e3919f8a2b5373e6b6e5f1b0c53f4050c7970e626e823ace4'
BASE_LAYERS = ['sha256:9a354992483c962fa69075527e7a2690fd9103f53d2c10af083fb31f24335256', 'sha256:4aff305cca15d79431846eb83b1b8b9a5b33f4e84bd0be540fd5354d984562cd', 'sha256:b1a98b49c3c5e9cb6691107911ae403a9474ac804572abc91d3d20e5b6e961a9', 'sha256:faf6422597f2274f88b687bd7f735de7361d44be3f1b55e3151826f7ef4ca105', 'sha256:76fd4ec9d33d54dda2a1e0b76a7b01ea75c15344e734b17825e17bbbd27f43a7', 'sha256:86fd9cfb17fac5cc8f535b4559491e54cf5cc973894357164fb9155f58f9c41f', 'sha256:de78c07a7b96c4981a5bbc6034c012964bf0bfa6ce1ea45ec8dc53c1907c9f65']
BASE_CONFIG = {'Cmd': ['/bin/bash'], 'Env': ['PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin', 'LANG=C.UTF-8', 'LC_ALL=C.UTF-8', 'PLAYWRIGHT_BROWSERS_PATH=/ms-playwright'], 'Labels': {'org.opencontainers.image.version': '24.04'}}
DOCKER = '/usr/local/bin/docker'
DOCKER_SHA = 'd47e67dc2187c8e9ea2bf9cb83f1fd4b7cfce95a34acaf9c31b6c38328b1efc9'
SOCKET = ACCOUNT_HOME / '.docker/run/docker.sock'
PIN = 'bb89a503fa8095298958fc3bb9889dfe4bceddcda9fabc40254d461c586dc2c6'
EXPECTED_TESTS = ['test_canary.NoModelCanaryTests.test_barrier_timeout_never_reads', 'test_canary.NoModelCanaryTests.test_child_regular_output_hard_limit_and_signal_are_fixed', 'test_canary.NoModelCanaryTests.test_cli_rejects_missing_or_arbitrary_parameters_before_effects', 'test_canary.NoModelCanaryTests.test_dbus_requires_actual_connect_denial_not_success_or_timeout', 'test_canary.NoModelCanaryTests.test_denied_open_never_writes_parent_or_peer', 'test_canary.NoModelCanaryTests.test_embedded_probe_is_exact_separate_original_bytes', 'test_canary.NoModelCanaryTests.test_exact_release_requires_full_frame_and_eof', 'test_canary.NoModelCanaryTests.test_export_preserves_exact_fixed_raw_bytes_and_missing_records', 'test_canary.NoModelCanaryTests.test_original_policy_features_and_exec_entry_preserved_with_explicit_local_provider_delta', 'test_canary.NoModelCanaryTests.test_parent_eof_and_extra_release_bytes_never_execute', 'test_canary.NoModelCanaryTests.test_release_refuses_expiry_or_stop_after_intent', 'test_canary.NoModelCanaryTests.test_slow_release_intent_never_releases_after_ordinary_deadline', 'test_canary.NoModelCanaryTests.test_socket_creation_failure_is_not_connect_denial', 'test_canary.NoModelCanaryTests.test_source_reader_rejects_links_and_exclusive_write_retains_original', 'test_canary.NoModelCanaryTests.test_unrelated_open_error_is_not_isolation_success', 'test_canary.UserServiceCanaryTests.test_embedded_controller_exact_source_and_original_failure_pins', 'test_canary.UserServiceCanaryTests.test_expired_or_stopped_manager_never_starts_ordinary_effect', 'test_canary.UserServiceCanaryTests.test_fixed_service_has_all_descendants_below_unit_and_no_scope_migration', 'test_canary.UserServiceCanaryTests.test_main_exit_is_not_unit_absence_or_terminal_proof', 'test_canary.UserServiceCanaryTests.test_requested_properties_are_not_substitute_for_actual_show', 'test_canary.UserServiceCanaryTests.test_service_trampoline_replaces_environment_and_does_not_receive_manager_bus', 'test_canary.UserServiceCanaryTests.test_unit_layout_rejects_other_internal_process_before_any_write', 'test_canary.UserServiceCanaryTests.test_unit_properties_reject_duplicate_and_unselected_fields', 'test_canary.ClientOutputBoundsTests.test_actual_preexec_hooks_set_distinct_hard_limits_and_default_signal', 'test_canary.ClientOutputBoundsTests.test_at_hard_limit_retains_all_bounded_bytes_but_never_complete', 'test_canary.ClientOutputBoundsTests.test_fixed_command_captures_both_original_streams_and_completed_hashes', 'test_canary.ClientOutputBoundsTests.test_one_stream_read_failure_does_not_discard_other_original_bytes', 'test_canary.ClientOutputBoundsTests.test_spawn_failure_retains_original_empty_files_and_unknown', 'test_canary.ClientOutputBoundsTests.test_timeout_retains_partial_bytes_and_only_kills_original_client', 'test_canary.ClientOutputBoundsTests.test_unlisted_client_command_is_rejected_before_any_file_or_process', 'test_canary.ToolEntryDeltaTests.test_embedded_mock_is_exact_and_no_arbitrary_tool_command', 'test_canary.ToolEntryDeltaTests.test_invalid_admission_template_has_no_runtime_window', 'test_canary.ToolEntryDeltaTests.test_missing_and_partial_probe_is_preserved_as_missing_not_success', 'test_canary.ToolEntryDeltaTests.test_network_creation_failure_never_counts_as_connect', 'test_canary.ToolEntryDeltaTests.test_network_requires_actual_unreachable_not_timeout_or_eperm', 'test_canary.ToolEntryDeltaTests.test_new_root_unit_and_local_home_do_not_reuse_prior_slots', 'test_canary.ToolEntryReviewR2Tests.test_code_mode_host_pin_is_exact_and_drift_refused_before_config_checks', 'test_canary.ToolEntryReviewR2Tests.test_ordinary_deadline_clips_original_expiry_without_extending_cleanup', 'test_canary.ToolEntryEnvironmentR2Tests.test_exact_official_runtime_injections_and_bounded_shell_entries', 'test_canary.ToolEntryEnvironmentR2Tests.test_missing_changed_unknown_environment_never_exports_arbitrary_values', 'test_canary.ToolEntryEnvironmentR2Tests.test_old_sandbox_six_variable_shape_is_not_exec_runtime_contract', 'test_canary.CorrectedOutputAndTerminalTests.test_different_generation_or_existing_group_cannot_be_adopted_as_terminal', 'test_canary.CorrectedOutputAndTerminalTests.test_exact_64k_prefix_with_eof_is_complete_without_global_fsize_change', 'test_canary.CorrectedOutputAndTerminalTests.test_inherited_service_limit_must_match_without_raising_or_lowering_it', 'test_canary.CorrectedOutputAndTerminalTests.test_pipe_eagain_is_not_eof_or_complete', 'test_canary.CorrectedOutputAndTerminalTests.test_pipe_prefix_is_bounded_and_overflow_never_claims_complete', 'test_canary.CorrectedOutputAndTerminalTests.test_same_generation_failed_and_absent_group_is_terminal_not_unit_absence', 'test_mock_responses.FixedResponseTests.test_code_mode_uses_advertised_namespace_and_callback', 'test_mock_responses.FixedResponseTests.test_credentials_chunked_duplicate_header_and_other_route_refused', 'test_mock_responses.FixedResponseTests.test_direct_uses_only_original_advertised_function_and_fixed_command', 'test_mock_responses.FixedResponseTests.test_duplicate_json_and_nonfinite_input_refused', 'test_mock_responses.FixedResponseTests.test_missing_duplicate_wrong_namespace_and_wrong_kind_refused', 'test_mock_responses.FixedResponseTests.test_mixed_advertisement_selects_existing_exec_without_changing_tools', 'test_mock_responses.FixedResponseTests.test_original_absolute_deadline_cannot_be_renewed_by_chunks', 'test_mock_responses.FixedResponseTests.test_partial_body_eof_and_oversize_header_refused', 'test_mock_responses.FixedResponseTests.test_receive_preserves_original_body_split_across_chunks', 'test_mock_responses.FixedResponseTests.test_second_response_requires_original_call_output_and_same_model_tools', 'test_mock_responses.ProtocolDiagnosticTests.test_compression_and_credentials_remain_refused_with_fixed_codes', 'test_mock_responses.ProtocolDiagnosticTests.test_get_catalog_is_classified_without_header_or_body_export', 'test_mock_responses.ProtocolDiagnosticTests.test_partial_header_and_body_are_distinct_without_retaining_raw', 'test_mock_responses.LiteWireTests.test_additional_role_fields_id_and_catalog_shape_are_strict', 'test_mock_responses.LiteWireTests.test_catalog_sources_mutually_exclusive_even_when_top_empty', 'test_mock_responses.LiteWireTests.test_diagnostic_contains_only_type_count_and_fixed_enums', 'test_mock_responses.LiteWireTests.test_duplicate_or_wrong_type_exec_in_lite_still_refused', 'test_mock_responses.LiteWireTests.test_invalid_json_and_nonobject_body_have_fixed_reason_without_raw', 'test_mock_responses.LiteWireTests.test_lite_optional_id_and_null_or_missing_top_tools', 'test_mock_responses.LiteWireTests.test_lite_second_catalog_nonselected_members_and_model_cannot_drift', 'test_mock_responses.LiteWireTests.test_lite_second_response_original_output_and_source_are_required', 'test_mock_responses.LiteWireTests.test_original_lite_custom_exec_uses_code_mode_and_complete_catalog_pin', 'test_mock_responses.LiteWireTests.test_original_lite_direct_namespace_without_forcing_model_or_feature', 'test_mock_responses.LiteWireTests.test_zero_or_multiple_additional_items_cannot_select_arbitrary_catalog', 'test_host_diagnostic.HostDiagnosticTests.test_diagnostic_preserves_output_resource_limits_and_exact_embeddings', 'test_host_diagnostic.HostDiagnosticTests.test_fixed_logging_is_cli_only_with_no_candidate_environment_expansion', 'test_host_diagnostic.HostDiagnosticTests.test_original_wire_closure_is_bound_and_changed_or_partial_records_refuse']
ENV = dict(PATH='/usr/bin:/bin', HOME='/tmp/home', TMPDIR='/tmp', LANG='C.UTF-8',
           LC_ALL='C.UTF-8', HOSTNAME='v4-native-tool-entry-host-diagnostic-validation', PLAYWRIGHT_BROWSERS_PATH='/ms-playwright',
           PYTHONUNBUFFERED='1', PYTHONDONTWRITEBYTECODE='1', PYTHONNOUSERSITE='1')
REQUIRED = {'source/canary/remote-manager.py', 'source/canary/ADMISSION-TEMPLATE.json', 'source/canary/canary-probe.py', 'source/framework/adapters/entries.py', 'suite-contract.json', 'source/framework/adapters/native_cgroup.py', 'source/canary/canary.py', 'container-preflight.py', 'source/canary/ORIGINAL-FAILED-CLOSURE.json', 'readonly-sentinel.txt', 'tool-entry-validation-harness.py', 'dependency-contract.json', 'source/framework/adapters/runspec.py', 'source/canary/mock_responses.py', 'source/canary/test_mock_responses.py', 'source/framework/adapters/__init__.py', 'source/framework/adapters/registry.py', 'source/canary/test_canary.py', 'source/canary/WIRE-FAILED-CLOSURE.json', 'source/framework/adapters/results.py', 'source/canary/test_host_diagnostic.py'}


def sha(data): return hashlib.sha256(data).hexdigest()
def now(): return datetime.now(timezone.utc).isoformat()


def frozen():
    if INPUT.is_symlink(): raise ValueError('linked input directory')
    paths = list(INPUT.rglob('*'))
    if any(p.is_symlink() or not (p.is_file() or p.is_dir()) for p in paths):
        raise ValueError('unsafe staged input')
    files = {p.relative_to(INPUT).as_posix(): p for p in paths if p.is_file()}
    if set(files) != REQUIRED | {'input-manifest.json'}: raise ValueError('unexpected input set')
    for p in files.values():
        st = p.stat()
        if st.st_nlink != 1 or st.st_size > 262144: raise ValueError('input shape/size')
    raw = files['input-manifest.json'].read_bytes()
    if sha(raw) != PIN: raise ValueError('reviewed manifest pin differs')
    manifest = json.loads(raw)
    if set(manifest) != {'format', 'sha256'} or manifest['format'] != 'v4-native-tool-entry-host-diagnostic-validation-inputs/1' or set(manifest['sha256']) != REQUIRED:
        raise ValueError('manifest scope')
    for key in REQUIRED:
        if sha(files[key].read_bytes()) != manifest['sha256'][key]: raise ValueError('frozen input drift')
    return manifest


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in ('author', 'independent'):
        raise ValueError('fixed once-only role')
    if Path(__file__).resolve() != BASE / 'run-tests.py': raise ValueError('outside controller path')
    role = sys.argv[1]; manifest = frozen()
    config = BASE / 'docker-config'; home = BASE / 'cli-home'
    si = SOCKET.stat()
    if (not stat.S_ISSOCK(si.st_mode) or si.st_uid != os.geteuid()
            or sha(Path(DOCKER).read_bytes()) != DOCKER_SHA
            or config.is_symlink() or home.is_symlink()
            or set(p.name for p in config.iterdir()) != {'config.json'}
            or (config/'config.json').is_symlink() or (config/'config.json').read_bytes() != b'{}\n'
            or list(home.iterdir())): raise ValueError('controller dependency/config drift')
    run = BASE / (role + '-run'); run.mkdir(mode=0o700, exist_ok=False)
    name = 'v4-native-tool-entry-host-diagnostic-validation-20261207-' + role
    seed_name = name + '-input'
    nonce = uuid.uuid4().hex
    env = dict(HOME=str(home), PATH='/usr/bin:/bin:/usr/sbin:/sbin', LANG='C')
    journal = dict(format='v4-native-tool-entry-host-diagnostic-validation-runtime/1', role=role, started_at=now(),
        controller_sha256=sha(Path(__file__).read_bytes()), image=IMAGE, manifest_sha256=PIN,
        inputs=manifest, state='intent', steps=[], cid=None, seed_cid=None, derived_image=None,
        ownership_nonce=nonce, tests_passed=False,
        cleanup_confirmed=False, stopped_observed=False, candidate_host_imported=False)
    cid = seed = derived = base_image = None
    interrupted = False
    cleaning = False

    def stop_requested(signum, frame):
        nonlocal interrupted
        interrupted = True

    signal.signal(signal.SIGTERM, stop_requested)
    signal.signal(signal.SIGINT, stop_requested)

    def save():
        t = run/'journal.tmp'
        with t.open('w') as f:
            json.dump(journal,f,ensure_ascii=False,indent=2); f.write('\n'); f.flush(); os.fsync(f.fileno())
        os.replace(t,run/'journal.json')

    def call(args, timeout=15, input_path=None):
        if interrupted and not cleaning: raise InterruptedError('stop requested before next effect')
        if input_path is not None and input_path != run/'inputs.tar': raise ValueError('fixed archive stdin only')
        step = dict(index=len(journal['steps']), argv=[DOCKER,'--host','unix://'+str(SOCKET),
            '--config',str(config)]+args, state='intent',at=now())
        journal['steps'].append(step); save()
        out,err=bytearray(),bytearray(); proc=None; code=None; source=None
        try:
            source=input_path.open('rb') if input_path else None
            proc=subprocess.Popen(step['argv'],stdin=source if source else subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env)
            deadline=time.monotonic()+timeout
            with selectors.DefaultSelector() as sel:
                sel.register(proc.stdout,selectors.EVENT_READ,out);sel.register(proc.stderr,selectors.EVENT_READ,err)
                while sel.get_map():
                    if interrupted and not cleaning: raise InterruptedError('stop requested; retain original operation')
                    if time.monotonic()>deadline: raise TimeoutError('original Docker operation outcome requires reconciliation')
                    for key,_ in sel.select(min(.2,max(0,deadline-time.monotonic()))):
                        chunk=os.read(key.fileobj.fileno(),16384)
                        if not chunk: sel.unregister(key.fileobj)
                        else:
                            key.data.extend(chunk)
                            if len(out)+len(err)>2*1024*1024: raise ValueError('bounded Docker output exceeded')
                code=proc.wait(timeout=max(.01,deadline-time.monotonic()))
            step.update(state='returned',exit_code=code)
        except BaseException as exc:
            code=None
            step.update(state='unknown_or_failed',exit_code=None,error_type=type(exc).__name__)
        finally:
            if source is not None: source.close()
            if proc is not None:
                step['client_cleanup_errors']=[]
                try:
                    if proc.poll() is None: proc.kill()
                except BaseException as exc: step['client_cleanup_errors'].append(type(exc).__name__)
                try: proc.wait(timeout=5)
                except BaseException as exc: step['client_cleanup_errors'].append(type(exc).__name__)
                for f in (proc.stdout,proc.stderr):
                    try: f.close()
                    except BaseException as exc: step['client_cleanup_errors'].append(type(exc).__name__)
                if step['client_cleanup_errors']: code=None
            for suffix,data in [('stdout',out),('stderr',err)]:
                with (run/('%02d.%s.log'%(step['index'],suffix))).open('xb') as f:
                    f.write(data);f.flush();os.fsync(f.fileno())
                step[suffix+'_sha256']=sha(data)
            save()
        return code,bytes(out)

    def inspect(identifier, image=False):
        code,raw=call((['image','inspect'] if image else ['inspect'])+[identifier])
        if code!=0: raise ValueError('original container observation unavailable')
        values=json.loads(raw)
        if len(values)!=1: raise ValueError('ambiguous original container')
        return values[0]

    def owned(v, seed_object=False):
        n=seed_name if seed_object else name
        return (v['Name']=='/'+n and v['Image']==(IMAGE if seed_object else derived) and
                v['Config']['Labels'].get('v4.operation')==n and
                v['Config']['Labels'].get('v4.setup.nonce')==nonce and
                re.fullmatch('[0-9a-f]{64}',v['Id']) is not None)

    def normalized_config(config):
        return {k:v for k,v in config.items() if v not in (None,'',[],{})}

    def derived_ok(v):
        config=dict(base_image['Config']);config['Labels']=dict(config.get('Labels') or {},**{'v4.operation':seed_name,'v4.setup.nonce':nonce,'desktop.docker.io/ports.scheme':'v2'})
        return (v['Id']!=IMAGE and v['Os']==base_image['Os'] and v['Architecture']==base_image['Architecture']
            and v['RootFS']['Type']=='layers' and len(v['RootFS']['Layers'])==len(base_image['RootFS']['Layers'])+1
            and v['RootFS']['Layers'][:-1]==base_image['RootFS']['Layers']
            and normalized_config(v['Config'])==normalized_config(config))

    def seed_boundary(v):
        h=v['HostConfig']
        if (not owned(v,True) or v['State']['Running'] or v['State']['Restarting'] or v['State']['Status']!='created'
            or v['State']['Pid']!=0 or v['State']['StartedAt']!='0001-01-01T00:00:00Z'
            or h['Privileged'] or h['NetworkMode']!='none' or v['Mounts'] or h.get('Binds')
            or h.get('VolumesFrom') or v['Config'].get('Volumes') or h.get('PortBindings')
            or h.get('Devices') or h.get('DeviceRequests') or h['PidMode'] not in ('','private')
            or h['IpcMode'] not in ('','private') or h.get('CapAdd') or set(h['CapDrop'])!={'ALL'}):
            raise ValueError('seed must be original never-started object with no host access')

    def boundary(v):
        h=v['HostConfig'];c=v['Config']; expected=['-I','-B','/input/container-preflight.py',PIN]
        if (not owned(v) or v['State']['Running'] or c['User']!='65534:65534'
            or c['Hostname']!='v4-native-tool-entry-host-diagnostic-validation' or c['Entrypoint']!=['/usr/bin/python3'] or c['Cmd']!=expected
            or sorted(c['Env'])!=sorted(k+'='+val for k,val in ENV.items())
            or h['NetworkMode']!='none' or not h['ReadonlyRootfs'] or h['Privileged']
            or h['PidMode'] not in ('','private') or h['IpcMode'] not in ('','private')
            or h.get('CapAdd') or set(h['CapDrop'])!={'ALL'}
            or set(h['SecurityOpt']) not in ({'no-new-privileges:true'},{'no-new-privileges'})
            or h['PidsLimit']!=64 or h['Memory']!=536870912 or h['MemorySwap']!=536870912
            or h['NanoCpus']!=1000000000 or h['ShmSize']!=67108864
            or h.get('PortBindings') or h.get('Devices') or h.get('DeviceRequests')
            or h.get('Binds') or h.get('VolumesFrom') or c.get('Volumes') or v['Mounts']
            or h.get('Tmpfs')!={'/tmp':'rw,noexec,nosuid,nodev,size=128m,mode=1777'}
            or h['RestartPolicy']['Name']!='no'): raise ValueError('exact no-host-mount boundary differs; never start')

    save()
    try:
        # Deterministic regular-file archive; no host chmod or bind mount.
        # UID0 / modes are data packaging inside the new image, not host policy.
        dirs={'input'}
        for key in REQUIRED|{'input-manifest.json'}:
            dirs.update(str(p) for p in (Path('input')/key).parents if str(p)!='.')
        with (run/'inputs.tar').open('xb') as stream:
            with tarfile.open(fileobj=stream,mode='w',format=tarfile.USTAR_FORMAT) as archive:
                for directory in sorted(dirs):
                    info=tarfile.TarInfo(directory);info.type=tarfile.DIRTYPE;info.mode=0o755;archive.addfile(info)
                for key in sorted(REQUIRED|{'input-manifest.json'}):
                    data=(INPUT/key).read_bytes();expected=PIN if key=='input-manifest.json' else manifest['sha256'][key]
                    if sha(data)!=expected: raise ValueError('input bytes changed before archive')
                    info=tarfile.TarInfo('input/'+key);info.mode=0o444;info.size=len(data);archive.addfile(info,io.BytesIO(data))
            stream.flush();os.fsync(stream.fileno())
        journal['archive_sha256']=sha((run/'inputs.tar').read_bytes());save();frozen()
        base_image=inspect(IMAGE,True)
        if (base_image['Id']!=IMAGE or base_image['Os']!='linux' or base_image['Architecture']!='arm64'
            or base_image['RootFS']!={'Type':'layers','Layers':BASE_LAYERS}
            or normalized_config(base_image['Config'])!=BASE_CONFIG):
            raise ValueError('exact cached base missing')
        journal['seed_create_intent']=True;save()
        code,raw=call(['create','--name',seed_name,'--label','v4.operation='+seed_name,
            '--label','v4.setup.nonce='+nonce,'--pull=never','--network=none',
            '--cap-drop=ALL','--security-opt=no-new-privileges:true',IMAGE])
        if code!=0 or not re.fullmatch(b'[0-9a-f]{64}\n?',raw):
            journal['state']='seed_create_unknown_or_failed';raise ValueError('seed create not confirmed; never retry')
        seed=raw.decode().strip();journal['seed_cid']=seed;save();seed_boundary(inspect(seed))
        frozen();code,_=call(['cp','-',seed+':/'],input_path=run/'inputs.tar')
        if code!=0: raise ValueError('input copy unknown or failed; seed never starts')
        frozen();seed_boundary(inspect(seed));code,raw=call(['diff',seed])
        if code!=0: raise ValueError('seed diff unavailable')
        permitted={'/input'}
        for f in REQUIRED|{'input-manifest.json'}:
            path=Path('/input')/f;permitted.add(str(path));permitted.update(str(p) for p in path.parents if str(p)!='/')
        lines=raw.decode().splitlines()
        if not lines or any(not line.startswith('A ') or line[2:] not in permitted for line in lines):
            raise ValueError('seed changed outside fixed added input paths')
        journal['seed_diff']=lines;save()
        code,raw=call(['commit',seed],timeout=30)
        if code!=0 or not re.fullmatch(b'sha256:[0-9a-f]{64}\n?',raw):
            journal['state']='commit_unknown_or_failed';raise ValueError('derived image unknown; never retry')
        derived=raw.decode().strip();journal['derived_image']=derived;save()
        if not derived_ok(inspect(derived,True)): raise ValueError('derived exact base/config/layers differ')
        seed_boundary(inspect(seed));journal['seed_never_started_observed']=True;save()
        command=['create','--name',name,'--label','v4.operation='+name,'--pull=never',
            '--label','v4.setup.nonce='+nonce,
            '--network=none','--read-only','--user','65534:65534','--cap-drop=ALL',
            '--security-opt=no-new-privileges:true','--pids-limit=64','--memory=512m',
            '--memory-swap=512m','--cpus=1','--shm-size=64m',
            '--tmpfs','/tmp:rw,noexec,nosuid,nodev,size=128m,mode=1777',
            '--hostname','v4-native-tool-entry-host-diagnostic-validation','--workdir','/tmp','--entrypoint','/usr/bin/python3']
        for key,val in ENV.items(): command+=['--env',key+'='+val]
        command += [derived,'-I','-B','/input/container-preflight.py',PIN]
        journal['test_create_intent']=True;save();code,raw=call(command)
        if code!=0 or not re.fullmatch(b'[0-9a-f]{64}\n?',raw):
            journal['state']='create_unknown_or_failed';raise ValueError('create not confirmed; never retry')
        cid=raw.decode().strip();journal['cid']=cid;save();boundary(inspect(cid))
        frozen();boundary(inspect(cid));journal['boundary_inspect_passed']=True;save()
        code,raw=call(['start','--attach',cid],timeout=180);journal['container_attach_exit_code']=code
        observed=inspect(cid);journal['exit_observation']=observed['State']
        if code!=0 or observed['State']['Running'] or observed['State']['ExitCode']!=0:
            raise ValueError('preflight/tests failed or incomplete')
        rows=[json.loads(line) for line in raw.decode().splitlines() if line.startswith('{')]
        pre=[x for x in rows if x.get('format')=='v4-native-tool-entry-host-diagnostic-validation-container-preflight/1']
        results=[x for x in rows if x.get('format')=='v4-native-tool-entry-host-diagnostic-validation/1']
        if len(pre)!=1 or pre[0].get('passed') is not True or len(results)!=1:
            raise ValueError('missing bounded result')
        result=results[0]
        if (result.get('test_count')!=74 or result.get('passed')!=74 or result.get('failed')!=0 or result.get('errors')!=0
            or result.get('skipped')!=0
            or result.get('expected_failures')!=0 or result.get('unexpected_successes')!=0
            or result.get('linux_fixture_runner_execution') is not False or result.get('input_hashes_unchanged') is not True
            or result.get('service_execution') is not False or result.get('dbus_execution') is not False
            or result.get('cleanup_confirmed') is not True): raise ValueError('incomplete fixed cases')
        if (len(result.get('unit_cases',[]))!=74 or {r.get('name') for r in result['unit_cases']}!=set(EXPECTED_TESTS)
            or not all(r.get('passed') is True for r in result['unit_cases'])
            or any(result.get(k) is not False for k in ('browser_execution','http_execution','provider_live','engineering_accepted','generic_worker_admitted','installation_performed','execution_admitted','real_checker_execution','collector_execution','gate_execution','native_process_execution','proxy_socket_execution','cgroup_effects','bwrap_execution'))):
            raise ValueError('fixed individual outcomes required')
        if (result.get('owned_process_regression_enabled') is not False or result.get('worker_execution_scope')!='none' or result.get('checker_transport')!='not_executed'): raise ValueError('exact mock-only tool-entry helper scope required')
        if (set(result.get('effect_backstop_calls', {})) != {'process','socket','fork','execve','execv','system','kill','killpg','setrlimit','signal','thread'} or any(type(v) is not int or v != 0 for v in result['effect_backstop_calls'].values())): raise ValueError('unmocked effect backstop changed')
        frozen();journal.update(state='tests_observed',tests_passed=True,receipt=result,preflight=pre[0],inputs_unchanged=True)
    except BaseException as exc:
        journal.update(error_type=type(exc).__name__,error=str(exc))
        if journal['state']=='intent': journal['state']='failed'
    finally:
        cleaning=True;journal['cleanup']={}
        for identity,fallback,is_seed in [(cid,name,False),(seed,seed_name,True)]:
            try:
                if not journal.get('seed_create_intent' if is_seed else 'test_create_intent'):
                    journal['cleanup'][fallback]=dict(not_created=True,removed=True,stopped=True);continue
                value=inspect(identity if identity is not None else fallback)
                if not owned(value,is_seed): raise ValueError('cleanup original nonce ownership mismatch')
                original=value['Id']
                if value['State']['Running']:
                    call(['stop','--time=2',original],timeout=10);value=inspect(original)
                stopped=not value['State']['Running'] and not value['State']['Restarting']
                if not stopped: raise ValueError('original container still running')
                code,_=call(['rm',original]);journal['cleanup'][fallback]=dict(cid=original,stopped=stopped,removed=code==0)
            except BaseException as exc:
                journal['cleanup'][fallback]=dict(removed=False,error_type=type(exc).__name__)
        try:
            if not all(journal['cleanup'][n].get('removed') is True for n in (name,seed_name)):
                raise ValueError('retain derived image while any original container cleanup unresolved')
            if derived is None:
                code,raw=call(['image','ls','--no-trunc','--quiet','--filter','label=v4.setup.nonce='+nonce])
                ids=raw.decode().splitlines()
                if code!=0 or len(ids)!=1: raise ValueError('unknown derived image requires original reconciliation')
                derived=ids[0]
            if not derived_ok(inspect(derived,True)): raise ValueError('refuse removing unowned derived image')
            code,_=call(['image','rm',derived]);journal['cleanup']['derived_image']=dict(image=derived,removed=code==0)
        except BaseException as exc:
            journal['cleanup']['derived_image']=dict(removed=False,error_type=type(exc).__name__)
        journal['cleanup_confirmed']=len(journal['cleanup'])==3 and all(r.get('removed') is True for r in journal['cleanup'].values())
        journal['stopped_observed']=all(journal['cleanup'][n].get('stopped') is True for n in (name,seed_name))
        journal['finished_at']=now();save()
    return 0 if journal['tests_passed'] and journal['cleanup_confirmed'] else 2


if __name__=='__main__': raise SystemExit(main())

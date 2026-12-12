"""Trusted finite controller: reviewed raw-result/capture tests and owned Python/Git fixtures, no host candidate import.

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
BASE = ACCOUNT_HOME / '.codex/v4-project-lead/wp303-evidence/native-console-bridge-20261207/native-user-service-validation-r2'
INPUT = BASE / 'inputs'
IMAGE = 'sha256:c5815b1f22591a1e3919f8a2b5373e6b6e5f1b0c53f4050c7970e626e823ace4'
BASE_LAYERS = ['sha256:9a354992483c962fa69075527e7a2690fd9103f53d2c10af083fb31f24335256', 'sha256:4aff305cca15d79431846eb83b1b8b9a5b33f4e84bd0be540fd5354d984562cd', 'sha256:b1a98b49c3c5e9cb6691107911ae403a9474ac804572abc91d3d20e5b6e961a9', 'sha256:faf6422597f2274f88b687bd7f735de7361d44be3f1b55e3151826f7ef4ca105', 'sha256:76fd4ec9d33d54dda2a1e0b76a7b01ea75c15344e734b17825e17bbbd27f43a7', 'sha256:86fd9cfb17fac5cc8f535b4559491e54cf5cc973894357164fb9155f58f9c41f', 'sha256:de78c07a7b96c4981a5bbc6034c012964bf0bfa6ce1ea45ec8dc53c1907c9f65']
BASE_CONFIG = {'Cmd': ['/bin/bash'], 'Env': ['PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin', 'LANG=C.UTF-8', 'LC_ALL=C.UTF-8', 'PLAYWRIGHT_BROWSERS_PATH=/ms-playwright'], 'Labels': {'org.opencontainers.image.version': '24.04'}}
DOCKER = '/usr/local/bin/docker'
DOCKER_SHA = 'd47e67dc2187c8e9ea2bf9cb83f1fd4b7cfce95a34acaf9c31b6c38328b1efc9'
SOCKET = ACCOUNT_HOME / '.docker/run/docker.sock'
PIN = 'a98e47aaedc4a7df7c9ad302b15b359357ac9c8599cd1d467698a2f41198c522'
EXPECTED_TESTS = ['test_native_user_service.NativeUserServiceDomainTests.test_changed_properties_or_generation_not_accepted_as_current', 'test_native_user_service.NativeUserServiceDomainTests.test_child_deadline_is_minimum_of_original_grant_and_service', 'test_native_user_service.NativeUserServiceDomainTests.test_layout_mainpid_membership_or_creator_drift_even_with_new_raw_pin_refused', 'test_native_user_service.NativeUserServiceDomainTests.test_old_v1_parent_and_receipt_remain_explicit', 'test_native_user_service.NativeUserServiceDomainTests.test_registration_v2_pins_original_service_files_without_changing_fixed_command', 'test_native_user_service.NativeUserServiceDomainTests.test_v1_cannot_carry_service_and_v2_cannot_omit_it', 'test_native_user_service.NativeUserServiceDomainTests.test_v2_complete_original_records_still_not_strong_recovery', 'test_native_user_service.NativeUserServiceDomainTests.test_v2_missing_layout_or_changed_original_raw_rejected', 'test_native_user_service.NativeUserServiceCompositionTests.test_fixed_layout_journal_before_effect_and_four_records_retained', 'test_native_user_service.NativeUserServiceCompositionTests.test_layout_response_loss_retains_intent_inode_and_never_adopts', 'test_native_user_service.NativeUserServiceCompositionTests.test_no_serving_boundary_no_layout_or_listener', 'test_native_user_service.NativeUserServiceCompositionTests.test_old_cross_delegation_membership_refused_before_intent', 'test_native_user_service.NativeUserServiceCompositionTests.test_previous_layout_intent_blocks_before_move_and_no_new_id', 'test_native_user_service.NativeUserServiceCompositionTests.test_product_entry_composes_original_native_console_without_automatic_operations', 'test_native_user_service.NativeUserServiceCompositionTests.test_session_deadline_fork_generation_drift_refuse_new_actions', 'test_native_user_service.NativeUserServiceCompositionTests.test_wrong_pin_or_expired_original_observation_has_no_layout_effect', 'test_native_user_service.NativeUserServiceCheckerInputsTests.test_explicit_service_inputs_parse_without_starting_checker', 'test_native_user_service.NativeUserServiceCheckerInputsTests.test_missing_service_layout_pin_or_self_stop_assertion_refused', 'test_native_user_service.NativeUserServiceCheckerInputsTests.test_service_input_cannot_downgrade_manifest_or_observation', 'test_native_user_service.NativeUserServiceCaptureTests.test_v2_capture_to_checker_producer_and_reader_keeps_source_unknown', 'test_native_user_service.NativeUserServiceCaptureTests.test_v2_changed_original_layout_prevents_result_read_no_recovery_or_submit', 'test_native_cgroup.NativeCgroupTests.test_arbitrary_pid_cannot_join', 'test_native_cgroup.NativeCgroupTests.test_barrier_exact_release_and_eof', 'test_native_cgroup.NativeCgroupTests.test_barrier_extra_bytes_and_partial_eof_refused', 'test_native_cgroup.NativeCgroupTests.test_barrier_parent_eof_without_release', 'test_native_cgroup.NativeCgroupTests.test_barrier_timeout_does_not_read', 'test_native_cgroup.NativeCgroupTests.test_boolean_alias_cannot_mint_stopped_or_admitted', 'test_native_cgroup.NativeCgroupTests.test_changed_original_domain_identity_refused', 'test_native_cgroup.NativeCgroupTests.test_duplicate_json_field_refused', 'test_native_cgroup.NativeCgroupTests.test_events_rejects_duplicate_and_unknown_keys', 'test_native_cgroup.NativeCgroupTests.test_executor_configuration_has_no_invocation_hash_cycle', 'test_native_cgroup.NativeCgroupTests.test_expired_spawn_never_forks', 'test_native_cgroup.NativeCgroupTests.test_fixed_argv_no_shell_systemd_or_arbitrary_command', 'test_native_cgroup.NativeCgroupTests.test_fixed_prompt_pin_cannot_be_replaced', 'test_native_cgroup.NativeCgroupTests.test_fsync_failure_prevents_cgroup_creation', 'test_native_cgroup.NativeCgroupTests.test_missing_stop_or_removal_receipt_refused', 'test_native_cgroup.NativeCgroupTests.test_monitor_always_stops_original_domain_even_on_wait_error', 'test_native_cgroup.NativeCgroupTests.test_original_intent_cannot_be_replaced', 'test_native_cgroup.NativeCgroupTests.test_populated_or_nonterminal_wait_status_refused', 'test_native_cgroup.NativeCgroupTests.test_registration_exact_original_identity', 'test_native_cgroup.NativeCgroupTests.test_registration_pin_mismatch_before_effect', 'test_native_cgroup.NativeCgroupTests.test_registration_rejects_extra_boolean_epoch_and_wrong_workspace', 'test_native_cgroup.NativeCgroupTests.test_regular_reader_rejects_symlink', 'test_native_cgroup.NativeCgroupTests.test_release_failure_always_closes_without_sending', 'test_native_cgroup.NativeCgroupTests.test_standalone_entry_is_disabled_without_exact_fixed_argv', 'test_native_cgroup.NativeCgroupTests.test_synthetic_receipt_never_becomes_recovery_admission', 'test_native_cgroup_stop.NativeStopIntegrationTests.test_authority_revocation_routes_same_scope', 'test_native_cgroup_stop.NativeStopIntegrationTests.test_captured_both_streams_survive_native_stop_failure', 'test_native_cgroup_stop.NativeStopIntegrationTests.test_default_none_retains_existing_owned_process_stop', 'test_native_cgroup_stop.NativeStopIntegrationTests.test_eof_wait_timeout_routes_same_scope_without_extra_wait_budget', 'test_native_cgroup_stop.NativeStopIntegrationTests.test_explicit_stop_uses_original_scope_before_owned_wrapper_exit', 'test_native_cgroup_stop.NativeStopIntegrationTests.test_external_stop_without_child_wait_keeps_invocation_unknown', 'test_native_cgroup_stop.NativeStopIntegrationTests.test_natural_exit_still_requires_original_domain_receipt', 'test_native_cgroup_stop.NativeStopIntegrationTests.test_output_limit_routes_same_scope', 'test_native_cgroup_stop.NativeStopIntegrationTests.test_partial_capture_collision_preserves_old_bytes_and_other_stream', 'test_native_cgroup_stop.NativeStopIntegrationTests.test_popen_error_without_owned_handle_does_not_guess_domain', 'test_native_cgroup_stop.NativeStopIntegrationTests.test_scope_failure_does_not_add_another_wait_budget', 'test_native_cgroup_stop.NativeStopIntegrationTests.test_supervision_error_preserves_unknown_and_uses_scope_once', 'test_native_cgroup_stop.NativeStopIntegrationTests.test_supervisor_failure_does_not_repeat_scope_cleanup_budget', 'test_native_cgroup_stop.NativeStopIntegrationTests.test_thread_initialization_error_calls_scope_for_actual_owned_handle', 'test_native_cgroup_stop.NativeStopIntegrationTests.test_wall_timeout_routes_same_scope', 'test_native_cgroup_stop.NativeExternalStopTests.test_domain_close_error_does_not_skip_owned_wrapper_or_result', 'test_native_cgroup_stop.NativeExternalStopTests.test_existing_unknown_stop_intent_does_not_send_again', 'test_native_cgroup_stop.NativeExternalStopTests.test_lost_wrapper_external_empty_is_never_child_wait', 'test_native_cgroup_stop.NativeExternalStopTests.test_missing_original_creation_cannot_kill_or_adopt_a_group', 'test_native_cgroup_stop.NativeExternalStopTests.test_original_complete_receipt_does_not_signal', 'test_native_cgroup_composition.NativeCgroupCompositionTests.test_changed_expiry_does_not_replace_original_registration', 'test_native_cgroup_composition.NativeCgroupCompositionTests.test_document_scope_cannot_register_coding_boundary', 'test_native_cgroup_composition.NativeCgroupCompositionTests.test_expired_original_request_cannot_create_registration', 'test_native_cgroup_composition.NativeCgroupCompositionTests.test_original_assignment_binds_existing_executor_and_finite_expiry', 'test_native_cgroup_composition.NativeCgroupCompositionTests.test_restore_identical_bytes_does_not_renew_or_rewrite', 'test_native_cgroup_composition.NativeCgroupCompositionTests.test_trusted_composition_does_not_create_launch_registration', 'test_native_cgroup_composition.NativeCgroupCompositionTests.test_untrusted_extra_deployment_fields_rejected', 'test_native_cgroup_composition.NativeCgroupCompositionTests.test_wrong_external_review_does_not_create_registration', 'test_native_capture.NativeCaptureTests.test_actual_preservation_and_exact_eight_parser_inputs', 'test_native_capture.NativeCaptureTests.test_actual_shape_restores_capture_and_rejects_changed_original_operations', 'test_native_capture.NativeCaptureTests.test_artifact_symlink_is_not_followed', 'test_native_capture.NativeCaptureTests.test_capture_itself_is_preservation_not_new_execution_after_expiry', 'test_native_capture.NativeCaptureTests.test_changed_export_refuses_replay_without_store_write', 'test_native_capture.NativeCaptureTests.test_complete_replay_after_expiry_has_no_store_or_preserve_effect', 'test_native_capture.NativeCaptureTests.test_domain_or_original_reservation_drift_refused', 'test_native_capture.NativeCaptureTests.test_empty_or_path_operation_ids_rejected', 'test_native_capture.NativeCaptureTests.test_export_cannot_nest_original_invocation_control', 'test_native_capture.NativeCaptureTests.test_fixed_artifact_limit_accepts_65536_rejects_65537', 'test_native_capture.NativeCaptureTests.test_interrupted_export_not_adopted_and_original_checkpoint_retained', 'test_native_capture.NativeCaptureTests.test_partial_and_missing_raw_records_never_become_complete', 'test_native_capture.NativeCaptureTests.test_raw_hash_mismatch_refused_before_native_config', 'test_native_capture.NativeCaptureTests.test_real_source_reader_original_files_and_domain_chain', 'test_native_capture.NativeCaptureTests.test_second_sources_drift_refused_before_preserve', 'test_native_capture.NativeCaptureTests.test_wrong_oracle_review_and_overlapping_roots_refused', 'test_native_check_result.NativeCheckResultTests.test_actual_capture_producer_consumer_preserves_original_state', 'test_native_check_result.NativeCheckResultTests.test_case_original_command_input_and_output_binding', 'test_native_check_result.NativeCheckResultTests.test_changed_original_eight_inputs_fail_capture_replay', 'test_native_check_result.NativeCheckResultTests.test_drift_during_final_original_capture_recheck_rejected', 'test_native_check_result.NativeCheckResultTests.test_duplicate_and_extra_result_fields_rejected', 'test_native_check_result.NativeCheckResultTests.test_last_determinate_business_failure_remains_failed', 'test_native_check_result.NativeCheckResultTests.test_last_unknown_is_not_six_case_completion', 'test_native_check_result.NativeCheckResultTests.test_missing_extra_and_unknown_files_rejected', 'test_native_check_result.NativeCheckResultTests.test_original_identity_and_capture_checkpoint_cannot_be_substituted', 'test_native_check_result.NativeCheckResultTests.test_output_directory_replaced_after_construction_rejected', 'test_native_check_result.NativeCheckResultTests.test_oversized_raw_rejected_before_business_interpretation', 'test_native_check_result.NativeCheckResultTests.test_protected_root_overlap_rejected', 'test_native_check_result.NativeCheckResultTests.test_read_only_repeat_and_stable_spec_binding', 'test_native_check_result.NativeCheckResultTests.test_symlink_hardlink_and_fifo_fail_closed', 'test_native_check_result.NativeCheckResultTests.test_truncated_stdout_and_status_are_not_accepted', 'test_native_check_result.NativeCheckResultTests.test_unknown_process_tool_failure_and_bool_types_rejected', 'test_native_check_result.NativeCheckResultTests.test_wrong_result_pin_and_invented_pass_summary_rejected', 'test_bootstrap.ConsoleBootstrapTests.test_binding_mismatch_constructor_failure_releases_lock_without_rewriting_inputs', 'test_bootstrap.ConsoleBootstrapTests.test_complete_attempt_without_receipt_remains_blocked_after_reopen', 'test_bootstrap.ConsoleBootstrapTests.test_directory_or_lock_inode_replacement_blocks_live_controller', 'test_bootstrap.ConsoleBootstrapTests.test_final_directory_fsync_failure_never_writes_store_and_reopened_attempt_stays_blocked', 'test_bootstrap.ConsoleBootstrapTests.test_fork_cannot_use_controller_and_child_close_does_not_unlock_parent', 'test_bootstrap.ConsoleBootstrapTests.test_lifecycle_lock_contends_and_close_preserves_lock_inode', 'test_bootstrap.ConsoleBootstrapTests.test_missing_history_is_not_fresh_and_fresh_never_overwrites_history', 'test_bootstrap.ConsoleBootstrapTests.test_noncanonical_or_duplicate_json_and_private_file_mode_are_refused', 'test_bootstrap.ConsoleBootstrapTests.test_preserve_failure_retains_tail_and_never_reaches_store_change', 'test_bootstrap.ConsoleBootstrapTests.test_prewrite_repreview_is_append_only_and_old_handle_is_invalid', 'test_bootstrap.ConsoleBootstrapTests.test_real_store_journey_reopens_exact_requests_without_worker_or_new_authority_store', 'test_bootstrap.ConsoleBootstrapTests.test_recovery_rejects_missing_sequence_bad_hash_and_uncommitted_tail', 'test_bootstrap.ConsoleBootstrapTests.test_rolled_back_tip_cannot_hide_retained_later_version', 'test_bootstrap.ConsoleBootstrapTests.test_successful_preservation_fsyncs_file_and_directory_before_true', 'test_bootstrap.ConsoleBootstrapTests.test_symlink_hardlink_insecure_directory_and_project_artifacts_refused', 'test_native_console.NativeConsoleCompositionTests.test_body_error_is_not_suppressed_by_boundary', 'test_native_console.NativeConsoleCompositionTests.test_capability_returned_only_once_and_never_in_assets', 'test_native_console.NativeConsoleCompositionTests.test_finite_poll_limit_and_invalid_budget', 'test_native_console.NativeConsoleCompositionTests.test_install_restore_failure_does_not_bind_or_retry', 'test_native_console.NativeConsoleCompositionTests.test_invalid_port_or_partial_launcher_refused_without_effects', 'test_native_console.NativeConsoleCompositionTests.test_lifetime_closes_listener_before_original_app_and_boundary', 'test_native_console.NativeConsoleCompositionTests.test_listener_failure_closes_original_app_without_retry', 'test_native_console.NativeConsoleCompositionTests.test_missing_boundary_refused_before_assets_or_installation', 'test_native_console.NativeConsoleCompositionTests.test_no_fixture_execution_or_installation_api_exposed', 'test_native_console.NativeConsoleCompositionTests.test_original_authorization_forwarded_without_manufacture', 'test_native_console.NativeConsoleCompositionTests.test_original_installation_inputs_default_execution_disabled', 'test_native_console.NativeConsoleCompositionTests.test_original_launcher_worker_forwarded_together', 'test_native_console.NativeConsoleCompositionTests.test_stop_only_stops_accepts', 'test_native_console.NativeConsoleCompositionTests.test_trusted_capture_and_completion_facade_preserve_dependencies', 'test_native_console.NativeConsoleCompositionTests.test_trusted_facade_refuses_closed_or_inherited_lifetime']
ENV = dict(PATH='/usr/bin:/bin', HOME='/tmp/home', TMPDIR='/tmp', LANG='C.UTF-8',
           LC_ALL='C.UTF-8', HOSTNAME='v4-native-user-service-validation-r2', PLAYWRIGHT_BROWSERS_PATH='/ms-playwright',
           PYTHONUNBUFFERED='1', PYTHONDONTWRITEBYTECODE='1', PYTHONNOUSERSITE='1')
REQUIRED = {'source/tests/lifecycle/test_lifecycle.py', 'source/framework/adapters/runspec.py', 'source/tests/quality/test_expense_checker.py', 'source/tests/console/test_native_flow.py', 'source/framework/recovery/checkpoint.py', 'source/framework/lite/native_user_service.py', 'source/templates/project/planned.json', 'source/tests/worker_demo/test_lite_intake.py', 'suite-contract.json', 'source/tests/adapters/test_store_binding.py', 'source/framework/local/linux_fixture_runner.py', 'source/framework/quality/expense_checker.py', 'source/framework/lite/console_native.py', 'source/tests/console/test_native_completion.py', 'source/framework/adapters/native_cgroup.py', 'source/framework/lite/console_quality.py', 'source/framework/local/intake.py', 'source/tests/quality/fixtures/expense-cases.json', 'user-service-validation-harness.py', 'source/framework/adapters/preservation.py', 'source/tests/console/test_native_cgroup_composition.py', 'source/schemas/evidence.schema.json', 'source/framework/lite/delivery.py', 'source/framework/lite/native_task.py', 'source/framework/local/task_registration.py', 'source/framework/adapters/registry.py', 'source/framework/lite/native_completion.py', 'source/framework/lite/native_capture.py', 'source/framework/quality/linux_contract.py', 'source/framework/lite/console_resources.py', 'source/tests/console/test_native_capture.py', 'source/framework/adapters/entries.py', 'dependency-contract.json', 'source/framework/local/store.py', 'source/framework/adapters/invocation.py', 'source/framework/local/handoff.py', 'source/schemas/install-plan.schema.json', 'source/framework/adapters/__init__.py', 'source/tests/console/test_native_check_result.py', 'source/framework/adapters/reconciliation.py', 'source/framework/local/runner.py', 'source/tests/console/test_native_console.py', 'source/framework/adapters/results.py', 'source/framework/lite/__init__.py', 'source/scripts/install_claude_tools.py', 'source/framework/lite/native_check_result.py', 'source/framework/lite/console_bootstrap.py', 'source/framework/lite/console_execution.py', 'source/tests/console/test_native_user_service.py', 'source/framework/local/bootstrap.py', 'source/framework/lite/native_install.py', 'source/framework/lite/console_fixture_launcher.py', 'source/framework/lite/console_flow.py', 'source/examples/protocol/in-progress.json', 'source/tests/adapters/test_native_cgroup.py', 'source/framework/core/protocol.py', 'source/framework/lite/console_native_app.py', 'source/tests/adapters/test_native_cgroup_stop.py', 'source/framework/local/lifecycle.py', 'source/framework/lite/console_transport.py', 'source/framework/local/storage.py', 'source/tests/console/test_native_install.py', 'source/framework/quality/collector.py', 'source/schemas/local-state.schema.json', 'source/templates/project/BOOTSTRAP.md', 'source/framework/lite/native_console.py', 'source/framework/lite/console_server.py', 'readonly-sentinel.txt', 'source/schemas/protocol.schema.json', 'source/framework/local/launch_driver.py', 'source/tests/console/test_fixture_launcher.py', 'source/tests/console/test_execution_flow.py', 'source/framework/adapters/store_binding.py', 'source/framework/quality/gate.py', 'source/tests/console/test_bootstrap.py', 'source/framework/local/task_authorization.py', 'container-preflight.py'}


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
    if set(manifest) != {'format', 'sha256'} or manifest['format'] != 'v4-native-user-service-validation-r2-inputs/1' or set(manifest['sha256']) != REQUIRED:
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
    name = 'v4-native-user-service-validation-r2-20261207-' + role
    seed_name = name + '-input'
    nonce = uuid.uuid4().hex
    env = dict(HOME=str(home), PATH='/usr/bin:/bin:/usr/sbin:/sbin', LANG='C')
    journal = dict(format='v4-native-user-service-validation-r2-runtime/1', role=role, started_at=now(),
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
            or c['Hostname']!='v4-native-user-service-validation-r2' or c['Entrypoint']!=['/usr/bin/python3'] or c['Cmd']!=expected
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
            '--hostname','v4-native-user-service-validation-r2','--workdir','/tmp','--entrypoint','/usr/bin/python3']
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
        pre=[x for x in rows if x.get('format')=='v4-native-user-service-validation-r2-container-preflight/1']
        results=[x for x in rows if x.get('format')=='v4-native-user-service-validation-r2/1']
        if len(pre)!=1 or pre[0].get('passed') is not True or len(results)!=1:
            raise ValueError('missing bounded result')
        result=results[0]
        if (result.get('test_count')!=137 or result.get('passed')!=137 or result.get('failed')!=0 or result.get('errors')!=0
            or result.get('skipped')!=0
            or result.get('expected_failures')!=0 or result.get('unexpected_successes')!=0
            or result.get('linux_fixture_runner_execution') is not False or result.get('input_hashes_unchanged') is not True
            or result.get('service_execution') is not False or result.get('dbus_execution') is not False
            or result.get('cleanup_confirmed') is not True): raise ValueError('incomplete fixed cases')
        if (len(result.get('unit_cases',[]))!=137 or {r.get('name') for r in result['unit_cases']}!=set(EXPECTED_TESTS)
            or not all(r.get('passed') is True for r in result['unit_cases'])
            or any(result.get(k) is not False for k in ('browser_execution','http_execution','provider_live','engineering_accepted','generic_worker_admitted','installation_performed','execution_admitted','real_checker_execution','collector_execution','gate_execution','native_process_execution','proxy_socket_execution','cgroup_effects','bwrap_execution'))):
            raise ValueError('fixed individual outcomes required')
        if (result.get('owned_process_regression_enabled') is not True or result.get('worker_execution_scope')!='fixed_capture_fixture_python' or result.get('checker_transport')!='synthetic_user_service_kernel_and_checker_transport'): raise ValueError('exact owned capture process and fake checker producer/raw-reader scope required')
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

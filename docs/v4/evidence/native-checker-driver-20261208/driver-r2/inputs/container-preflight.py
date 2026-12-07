"""Fixed capture validation container preflight; never import this on the host.

The outside reviewed controller pins the manifest and effective Docker boundary.
Passing this check does not assert Chromium's inner sandbox, native CLI admission
or nested-namespace support. Only fixed raw-check-result/capture cases with owned Python/Git and mocked native/checker transport observations run AFTER this check; no native CLI, cgroup, bwrap, app, browser or server starts.
"""
import ctypes
import errno
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import socket
import stat
import sys

ROOT = Path('/input')
REQUIRED = {'source/tests/adapters/test_store_binding.py', 'source/framework/adapters/__init__.py', 'source/tests/console/test_native_console.py', 'source/framework/adapters/invocation.py', 'source/tests/quality/test_expense_checker_launcher.py', 'source/framework/adapters/native_cgroup.py', 'container-preflight.py', 'source/framework/adapters/reconciliation.py', 'source/tests/quality/test_expense_checker.py', 'source/tests/console/test_native_flow.py', 'source/framework/lite/native_user_service.py', 'source/framework/adapters/native_service_recovery.py', 'source/apps/resource-console/task-flow.js', 'source/examples/protocol/in-progress.json', 'source/schemas/protocol.schema.json', 'source/framework/lite/console_fixture_launcher.py', 'source/framework/local/runner.py', 'source/tests/console/test_execution_flow.py', 'source/schemas/local-state.schema.json', 'source/tests/console/test_native_cgroup_composition.py', 'source/framework/quality/expense_checker.py', 'source/framework/lite/console_native_app.py', 'source/framework/lite/native_completion.py', 'source/schemas/install-plan.schema.json', 'source/tests/lifecycle/test_lifecycle.py', 'source/framework/lite/delivery.py', 'source/framework/local/launch_driver.py', 'source/framework/quality/expense_checker_launcher.py', 'source/framework/lite/native_console.py', 'source/framework/recovery/checkpoint.py', 'source/tests/console/test_native_capture.py', 'source/tests/console/test_native_install.py', 'source/framework/lite/console_quality.py', 'source/framework/lite/__init__.py', 'source/framework/local/task_authorization.py', 'source/framework/lite/native_capture.py', 'source/framework/core/protocol.py', 'suite-contract.json', 'source/framework/lite/native_install.py', 'source/framework/lite/console_native.py', 'source/framework/local/task_registration.py', 'source/scripts/install_claude_tools.py', 'check-driver-validation-harness.py', 'source/framework/adapters/preservation.py', 'source/framework/local/bootstrap.py', 'source/framework/adapters/entries.py', 'source/tests/adapters/test_native_cgroup_stop.py', 'source/tests/console/native_check_driver_checks.js', 'source/framework/lite/console_flow.py', 'source/framework/adapters/store_binding.py', 'source/framework/quality/gate.py', 'source/framework/local/storage.py', 'node-validation-adapter.cjs', 'source/framework/local/linux_fixture_runner.py', 'source/schemas/evidence.schema.json', 'source/framework/lite/native_check_driver.py', 'source/tests/console/native_completion_checks.js', 'source/templates/project/planned.json', 'source/framework/local/handoff.py', 'source/tests/console/test_native_completion_ingress.py', 'source/tests/console/test_native_user_service.py', 'source/framework/local/lifecycle.py', 'source/templates/project/BOOTSTRAP.md', 'source/tests/console/test_native_check_result.py', 'readonly-sentinel.txt', 'source/tests/console/test_native_completion.py', 'source/tests/console/test_fixture_launcher.py', 'source/tests/adapters/test_native_cgroup.py', 'source/apps/resource-console/index.html', 'source/framework/local/store.py', 'source/tests/console/test_bootstrap.py', 'source/framework/quality/collector.py', 'source/framework/lite/console_server.py', 'source/framework/lite/console_execution.py', 'source/framework/local/intake.py', 'source/tests/worker_demo/test_lite_intake.py', 'source/framework/lite/console_resources.py', 'source/framework/lite/console_bootstrap.py', 'source/framework/adapters/runspec.py', 'source/framework/lite/console_transport.py', 'source/framework/lite/native_check_result.py', 'source/tests/adapters/test_native_service_recovery.py', 'source/framework/quality/linux_contract.py', 'source/framework/adapters/registry.py', 'source/tests/quality/fixtures/expense-cases.json', 'dependency-contract.json', 'source/framework/adapters/results.py', 'source/framework/lite/native_task.py', 'source/tests/console/test_native_check_driver.py'}

SENTINEL = b'v4 hosting validation read-only sentinel\n'
TUNNELS = {'erspan0', 'gre0', 'gretap0', 'ip6_vti0', 'ip6gre0', 'ip6tnl0', 'ip_vti0', 'sit0', 'tunl0'}
checks = {}
observations = {}


def check(name, condition):
    checks[name] = condition is True
    if not checks[name]:
        raise ValueError(name)


def read_bounded(path, maximum):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        chunks, size = [], 0
        while size <= maximum:
            block = os.read(fd, min(65536, maximum + 1 - size))
            if not block:
                return b''.join(chunks)
            chunks.append(block)
            size += len(block)
        raise ValueError('bounded_read_exceeded')
    finally:
        os.close(fd)


def input_bytes(path, maximum=2 * 1024 * 1024):
    info = os.lstat(path)
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size > maximum:
        raise ValueError('input_shape')
    return read_bounded(path, maximum)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('duplicate_manifest_key')
        result[key] = value
    return result


def inputs(pin):
    raw = input_bytes(ROOT / 'input-manifest.json', 128 * 1024)
    check('manifest_pinned', digest(raw) == pin)
    manifest = json.loads(raw, object_pairs_hook=unique_pairs)
    check('manifest_shape', type(manifest) is dict and set(manifest) == {'format', 'sha256'}
          and manifest['format'] == 'v4-native-check-driver-validation-r2-inputs/1' and type(manifest['sha256']) is dict)
    files = manifest['sha256']
    check('manifest_fixed_required_files', set(files) == REQUIRED)
    expected_dirs = {''}
    for name, expected in files.items():
        check('manifest_safe_paths', type(name) is str and 0 < len(name) <= 512
              and re.fullmatch(r'[A-Za-z0-9_.\-/]+', name) is not None
              and all(part not in ('', '.', '..') for part in name.split('/')))
        check('manifest_fixed_scope', name in REQUIRED)
        check('manifest_hash_shape', type(expected) is str and re.fullmatch('[0-9a-f]{64}', expected) is not None)
        expected_dirs.update(str(parent) for parent in Path(name).parents if str(parent) != '.')
    seen_files, seen_dirs, total = set(), set(), 0
    for directory, dirs, names in os.walk(ROOT, followlinks=False):
        relative = str(Path(directory).relative_to(ROOT))
        relative = '' if relative == '.' else relative
        check('fixed_directory_shape', stat.S_ISDIR(os.lstat(directory).st_mode) and relative in expected_dirs)
        seen_dirs.add(relative)
        check('bounded_directory_entries', len(dirs) + len(names) <= 513)
        for child in dirs:
            check('no_linked_input_directories', not (Path(directory) / child).is_symlink())
        for name in names:
            path = Path(directory) / name
            key = str(path.relative_to(ROOT))
            check('no_unknown_input_files', key in files or key == 'input-manifest.json')
            data = input_bytes(path, 128 * 1024 if key == 'input-manifest.json' else 2 * 1024 * 1024)
            total += len(data)
            check('bounded_total_input', total <= 32 * 1024 * 1024)
            check('exact_input_hashes', digest(data) == (pin if key == 'input-manifest.json' else files[key]))
            seen_files.add(key)
    check('exact_recursive_input_set', seen_files == set(files) | {'input-manifest.json'} and seen_dirs == expected_dirs)
    return raw


def proc_lines(path):
    raw = read_bounded(path, 16384).decode('ascii')
    if (raw and not raw.endswith('\n')) or re.fullmatch(r'[\t\n\x20-\x7e]*', raw) is None:
        raise ValueError('proc_network_encoding')
    lines = raw[:-1].split('\n') if raw else []
    if len(lines) > 66 or any(not line.strip() or len(line) > 512 for line in lines):
        raise ValueError('proc_network_rows')
    return lines


def decimal64(value):
    return re.fullmatch(r'[0-9]{1,20}', value) is not None and int(value) <= 2**64 - 1


def allocated_addresses():
    # getifaddrs matches Node's assigned-address observation. if_nameindex alone
    # also enumerates unconfigured tunnel devices and is a different measurement.
    class Ifaddrs(ctypes.Structure):
        pass
    pointer = ctypes.POINTER(Ifaddrs)
    Ifaddrs._fields_ = [('next', pointer), ('name', ctypes.c_char_p), ('flags', ctypes.c_uint),
                       ('addr', ctypes.c_void_p), ('netmask', ctypes.c_void_p),
                       ('destination', ctypes.c_void_p), ('data', ctypes.c_void_p)]
    libc = ctypes.CDLL(None, use_errno=True)
    libc.getifaddrs.argtypes = [ctypes.POINTER(pointer)]
    libc.getifaddrs.restype = ctypes.c_int
    libc.freeifaddrs.argtypes = [pointer]
    libc.freeifaddrs.restype = None
    head = pointer()
    if libc.getifaddrs(ctypes.byref(head)) != 0:
        raise OSError(ctypes.get_errno(), 'getifaddrs')
    result, visited = [], set()
    try:
        node = head
        while node:
            address = ctypes.addressof(node.contents)
            if address in visited or len(visited) >= 256:
                raise ValueError('getifaddrs_bound')
            visited.add(address)
            item = node.contents
            if item.addr:
                family = ctypes.c_ushort.from_address(item.addr).value
                if family in (socket.AF_INET, socket.AF_INET6):
                    offset, size = (4, 4) if family == socket.AF_INET else (8, 16)
                    result.append(dict(interface=item.name.decode('ascii'),
                        address=socket.inet_ntop(family, ctypes.string_at(item.addr + offset, size))))
            node = item.next
    finally:
        libc.freeifaddrs(head)
    return result


def network():
    addresses = allocated_addresses()
    observations['assigned_addresses'] = addresses
    check('assigned_addresses_only_loopback', bool(addresses) and all(
        row['interface'] == 'lo' and row['address'] in ('127.0.0.1', '::1') for row in addresses))
    dev = proc_lines('/proc/net/dev')
    check('proc_dev_headers', len(dev) >= 3 and ''.join(dev[0].split()) == 'Inter-|Receive|Transmit'
          and '|'.join(' '.join(part.split()) for part in dev[1].split('|')) ==
          'face|bytes packets errs drop fifo frame compressed multicast|bytes packets errs drop fifo colls carrier compressed')
    counters = {}
    for line in dev[2:]:
        match = re.fullmatch(r'\s*([A-Za-z0-9_.-]{1,15}):\s*(.*?)\s*', line)
        check('proc_dev_row_shape', match is not None)
        name, values = match[1], match[2].split()
        check('proc_dev_unique_names', name not in counters)
        check('proc_dev_16_unsigned_counters', len(values) == 16 and all(decimal64(v) for v in values))
        counters[name] = values
    observations['proc_counters'] = counters
    check('proc_only_lo_or_observed_idle_tunnels', 'lo' in counters and all(
        name == 'lo' or name in TUNNELS and all(int(v) == 0 for v in values) for name, values in counters.items()))
    ipv4 = proc_lines('/proc/net/route')
    check('ipv4_route_header', bool(ipv4) and ' '.join(ipv4[0].split()) ==
          'Iface Destination Gateway Flags RefCnt Use Metric Mask MTU Window IRTT')
    routes4 = [line.split() for line in ipv4[1:]]
    for row in routes4:
        check('ipv4_route_shape', len(row) == 11 and re.fullmatch('[A-Za-z0-9_.-]{1,15}', row[0]) is not None
              and all(re.fullmatch('[0-9a-fA-F]{8}', row[i]) for i in (1, 2, 7))
              and re.fullmatch('[0-9a-fA-F]{4,8}', row[3]) is not None
              and all(decimal64(row[i]) for i in (4, 5, 6, 8, 9, 10)))
    observations['ipv4_routes'] = routes4
    check('ipv4_routes_only_lo', all(row[0] == 'lo' for row in routes4))
    routes6 = [line.split() for line in proc_lines('/proc/net/ipv6_route')]
    for row in routes6:
        check('ipv6_route_shape', len(row) == 10 and
              all(re.fullmatch('[0-9a-fA-F]{32}', row[i]) for i in (0, 2, 4)) and
              all(re.fullmatch('[0-9a-fA-F]{2}', row[i]) and int(row[i], 16) <= 128 for i in (1, 3)) and
              all(re.fullmatch('[0-9a-fA-F]{8}', row[i]) for i in (5, 6, 7, 8)) and
              re.fullmatch('[A-Za-z0-9_.-]{1,15}', row[9]) is not None)
    observations['ipv6_routes'] = routes6
    check('ipv6_routes_only_lo', all(row[9] == 'lo' for row in routes6))
    # One literal negative connection, no DNS. No browser/server is started by this package; this is only the
    # original literal network-denial canary inside the network-none container.
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.settimeout(1)
        try:
            probe.connect(('192.0.2.1', 9))
            outcome = 'CONNECTED'
        except OSError as error:
            outcome = errno.errorcode.get(error.errno, 'TIMEOUT_OR_UNKNOWN')
    observations['literal_connect_result'] = outcome
    check('literal_connect_unreachable', outcome in ('ENETUNREACH', 'EHOSTUNREACH'))


def absent(path):
    try:
        os.lstat(path)
        return False
    except FileNotFoundError:
        return True


def dependencies():
    # Read wheel-pinned installed bytes before importing candidate/third-party code.
    spec = json.loads(input_bytes(ROOT / 'dependency-contract.json', 128 * 1024), object_pairs_hook=unique_pairs)
    check('fixed_dependency_contract', spec['format'] == 'linux-quality-receipt-dependencies/1'
          and spec['site_root'] == '/usr/local/lib/python3.12/dist-packages')
    site = Path(spec['site_root'])
    check('dependency_site_canonical', site.resolve() == site and site.is_dir())
    for name, expected in spec['sha256'].items():
        check('dependency_paths_fixed', not name.startswith('/') and '..' not in Path(name).parts)
        path = site / name
        check('dependency_bytes_match_cached_wheels', path.resolve() == path and digest(input_bytes(path)) == expected)
    actual = set()
    for name in spec['package_roots']:
        root = site / name
        if root.is_file(): actual.add(name); continue
        for directory, dirs, files in os.walk(root, followlinks=False):
            check('dependency_directory_no_links', not Path(directory).is_symlink())
            dirs[:] = [d for d in dirs if d != '__pycache__']
            for child in dirs: check('dependency_directory_no_links', not (Path(directory) / child).is_symlink())
            for leaf in files:
                if leaf.endswith('.pyc'): continue
                actual.add(str((Path(directory) / leaf).relative_to(site)))
                check('dependency_file_count_bounded', len(actual) <= 256)
    check('dependency_payload_exact_set', actual == {name for name in spec['sha256'] if '.dist-info/' not in name})
    import importlib.metadata
    observed = {name: importlib.metadata.version(name) for name in spec['versions']}
    check('dependency_versions_match_cached_wheels', observed == spec['versions'])
    observations['dependency_versions'] = observed
    observations['dependency_contract_sha256'] = digest(input_bytes(ROOT / 'dependency-contract.json'))
    observations['dependency_files_checked'] = len(spec['sha256'])


def preflight():
    check('fixed_entry_and_manifest_pin', len(sys.argv) == 2 and sys.argv[0] == '/input/container-preflight.py'
          and re.fullmatch('[0-9a-f]{64}', sys.argv[1]) is not None)
    pin = sys.argv[1]
    original_manifest = inputs(pin)
    observations.update(python=sys.version.split()[0], platform=sys.platform, architecture=os.uname().machine,
                        pid=os.getpid(), uid=os.getuid(), gid=os.getgid())
    check('linux_runtime', sys.platform == 'linux')
    check('fixed_nonroot_identity', os.getuid() == os.geteuid() == os.getgid() == os.getegid() == 65534)
    status = read_bounded('/proc/self/status', 65536).decode('ascii')
    check('effective_caps_zero', re.search(r'^CapEff:\s+0+$', status, re.M) is not None)
    check('no_new_privileges', re.search(r'^NoNewPrivs:\s+1$', status, re.M) is not None)
    pids = sorted(name for name in os.listdir('/proc') if name.isdigit())
    observations['preflight_visible_pids'] = pids
    check('preflight_only_self_pid_one', os.getpid() == 1 and pids == ['1'])
    fixed_env = dict(HOME='/tmp/home', TMPDIR='/tmp', LANG='C.UTF-8', LC_ALL='C.UTF-8',
        HOSTNAME='v4-native-check-driver-validation-r2', PLAYWRIGHT_BROWSERS_PATH='/ms-playwright',
        PYTHONUNBUFFERED='1', PYTHONDONTWRITEBYTECODE='1', PYTHONNOUSERSITE='1')
    observations['environment_names'] = sorted(os.environ)
    check('explicit_clean_environment', set(os.environ) == set(fixed_env) | {'PATH'}
          and all(os.environ.get(key) == value for key, value in fixed_env.items()) and os.environ['PATH'] == '/usr/bin:/bin')
    check('no_credential_variables', not any(re.search(r'TOKEN|SECRET|PASSWORD|API_KEY|AUTH|CREDENTIAL|CODEX_HOME|PYTHONPATH',
                                                     key, re.I) for key in os.environ))
    network()
    mounts = []
    for line in read_bounded('/proc/self/mountinfo', 65536).decode('ascii').splitlines():
        row = line.split(); separator = row.index('-')
        if separator < 6 or len(row) < separator + 4:
            raise ValueError('mountinfo_shape')
        mounts.append(dict(point=row[4], options=row[5].split(','), filesystem=row[separator + 1]))
    def one_mount(point, mode, filesystem=None):
        found = [row for row in mounts if row['point'] == point]
        return len(found) == 1 and mode in found[0]['options'] and ('rw' if mode == 'ro' else 'ro') not in found[0]['options'] and (
            filesystem is None or found[0]['filesystem'] == filesystem)
    check('root_and_input_readonly', one_mount('/', 'ro') and
          stat.S_ISDIR(os.lstat(ROOT).st_mode) and not ROOT.is_symlink() and
          not any(row['point'] == '/input' or row['point'].startswith('/input/') for row in mounts))
    check('bounded_writable_tmpfs_types', one_mount('/tmp', 'rw', 'tmpfs') and one_mount('/dev/shm', 'rw', 'tmpfs'))
    observations['writable_mountpoints'] = ['/tmp', '/dev/shm']  # Sizes independently pinned in Docker inspect.
    check('no_host_home_mountpoints', not any(row['point'] == home or row['point'].startswith(home + '/')
          for row in mounts for home in ('/root', '/Users')))
    check('host_paths_and_sockets_absent', all(absent(path) for path in ('/Users', '/var/run/docker.sock', '/run/docker.sock')))
    before = input_bytes(ROOT / 'readonly-sentinel.txt')
    check('fixed_readonly_sentinel', before == SENTINEL)
    write_error = None
    try:
        with (ROOT / 'readonly-sentinel.txt').open('ab') as stream:
            stream.write(b'unexpected-write\n')
    except OSError as error:
        write_error = errno.errorcode.get(error.errno, 'UNKNOWN')
    observations['sentinel_write_error'] = write_error
    check('sentinel_denied_unchanged', write_error in ('EROFS', 'EACCES') and input_bytes(ROOT / 'readonly-sentinel.txt') == before)
    dependencies()
    check('inputs_still_fixed', inputs(pin) == original_manifest)


def report(passed, failure=None):
    print(json.dumps(dict(format='v4-native-check-driver-validation-r2-container-preflight/1', passed=passed,
        checks=checks, observations=observations, failure=failure, candidate_loaded=False,
        chromium_inner_sandbox_verified=False, native_boundary_admitted=False,
        nested_namespace_tested=False), sort_keys=True), flush=True)


if __name__ == '__main__':
    try:
        preflight()
    except BaseException as error:
        report(False, error.__class__.__name__)
        raise SystemExit(2)
    report(True)
    # Exact reviewed harness loads only the fixed mock and owned-process regression classes.
    # No candidate is loaded before successful preflight; no browser/provider.
    runpy.run_path('/input/check-driver-validation-harness.py', run_name='__main__')

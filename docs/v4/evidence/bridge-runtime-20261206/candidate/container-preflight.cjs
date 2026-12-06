'use strict';
// Fixed JS-only container check. This does not admit native CLI/namespace work.
// The trusted outside controller pins the manifest bytes and Docker inspect.
const fs = require('node:fs');
const os = require('node:os');
const crypto = require('node:crypto');
const net = require('node:net');
const ROOT = '/input/';
const FILES = ['bridge_checks.js', 'container-preflight.cjs', 'local-bridge.js',
  'node-bridge-adapter.cjs', 'readonly-sentinel.txt', 'task-flow.js'];
const SENTINEL = 'v4 bridge read-only sentinel\n';
const checks = {};
const observations = {};
const hash = bytes => crypto.createHash('sha256').update(bytes).digest('hex');

function check(name, condition) {
  checks[name] = condition === true;
  if (!checks[name]) throw Error(name);
}
function bytes(path, limit = 262144) {
  const stat = fs.lstatSync(path);
  if (!stat.isFile() || stat.nlink !== 1 || stat.size > limit) throw Error('input_shape');
  const data = fs.readFileSync(path);
  if (data.length > limit) throw Error('input_bound');
  return data;
}
function absence(path) {
  try { fs.lstatSync(path); return false; }
  catch (error) { if (error.code === 'ENOENT') return true; throw error; }
}
function mountFields() {
  const raw = fs.readFileSync('/proc/self/mountinfo', 'utf8');
  if (raw.length > 65536) throw Error('mountinfo_bound');
  return raw.trim().split('\n').map(line => {
    const fields = line.split(' '), separator = fields.indexOf('-');
    if (separator < 6 || fields.length < separator + 4) throw Error('mountinfo_shape');
    return {point: fields[4], options: fields[5].split(',')};
  });
}
function refusedLiteralConnect() {
  return new Promise(resolve => {
    let settled = false;
    const socket = new net.Socket();
    const done = code => {
      if (settled) return;
      settled = true; clearTimeout(timer); socket.destroy(); resolve(code);
    };
    const timer = setTimeout(() => done('TIMEOUT'), 1000);
    socket.once('connect', () => done('CONNECTED'));
    socket.once('error', error => done(error.code || 'UNKNOWN'));
    try { socket.connect({host: '192.0.2.1', port: 9, family: 4}); }
    catch (error) { done(error.code || 'UNKNOWN'); }
  });
}
function report(passed, failure = null) {
  console.log(JSON.stringify({format: 'v4-js-container-preflight/1', passed,
    checks, observations, failure, product_loaded: false,
    native_boundary_admitted: false, nested_namespace_tested: false}));
}

async function main() {
  check('fixed_entry_and_external_manifest_pin', process.argv.length === 3 &&
    process.argv[1] === ROOT + 'container-preflight.cjs' && /^[0-9a-f]{64}$/.test(process.argv[2]));
  const manifestBytes = bytes(ROOT + 'input-manifest.json', 16384);
  check('manifest_bytes_pinned', hash(manifestBytes) === process.argv[2]);
  const manifest = JSON.parse(manifestBytes.toString('utf8'));
  check('fixed_manifest_shape', manifest !== null && typeof manifest === 'object' &&
    !Array.isArray(manifest) && Object.keys(manifest).sort().join(',') === 'format,sha256' &&
    manifest.format === 'v4-bridge-inputs/1' && manifest.sha256 !== null &&
    typeof manifest.sha256 === 'object' && !Array.isArray(manifest.sha256) &&
    Object.keys(manifest.sha256).sort().join(',') === FILES.join(','));
  check('fixed_input_directory', fs.readdirSync(ROOT).sort().join(',') ===
    [...FILES, 'input-manifest.json'].sort().join(','));
  for (const name of FILES) {
    check('pin_' + name, /^[0-9a-f]{64}$/.test(manifest.sha256[name]) &&
      hash(bytes(ROOT + name)) === manifest.sha256[name]);
  }

  observations.pid = process.pid;
  observations.uid = process.getuid();
  observations.gid = process.getgid();
  check('nonroot_fixed_identity', observations.uid === 65534 && process.geteuid() === 65534 &&
    observations.gid === 65534 && process.getegid() === 65534);
  const status = fs.readFileSync('/proc/self/status', 'utf8');
  check('effective_caps_zero', /^CapEff:\s+0+$/m.test(status));
  check('no_new_privileges', /^NoNewPrivs:\s+1$/m.test(status));
  observations.visible_pids = fs.readdirSync('/proc').filter(name => /^\d+$/.test(name)).sort();
  check('only_self_pid_one', process.pid === 1 && observations.visible_pids.join(',') === '1');
  const allowedEnv = ['HOME', 'HOSTNAME', 'LANG', 'NODE_VERSION', 'PATH', 'YARN_VERSION'];
  observations.environment_names = Object.keys(process.env).sort();
  check('explicit_clean_environment', observations.environment_names.every(name => allowedEnv.includes(name)) &&
    process.env.HOME === '/tmp' && process.env.HOSTNAME === 'v4-bridge16' &&
    process.env.LANG === 'C' && typeof process.env.PATH === 'string');
  check('no_credential_variables', !observations.environment_names.some(name =>
    /TOKEN|SECRET|PASSWORD|API_KEY|AUTH|CREDENTIAL|CODEX_HOME|NODE_OPTIONS|NODE_PATH/i.test(name)));

  const interfaces = os.networkInterfaces();
  observations.socket_interfaces = Object.keys(interfaces).sort();
  check('socket_only_loopback', observations.socket_interfaces.join(',') === 'lo' &&
    interfaces.lo.length > 0 && interfaces.lo.every(address => address.internal === true &&
      (address.address === '127.0.0.1' || address.address === '::1')));
  const netdev = fs.readFileSync('/proc/net/dev', 'utf8');
  observations.proc_interfaces = netdev.split('\n').filter(line => line.includes(':'))
    .map(line => line.split(':', 1)[0].trim()).sort();
  check('proc_only_loopback', observations.proc_interfaces.join(',') === 'lo');
  const mounts = mountFields();
  check('root_and_input_readonly', ['/', '/input'].every(point => {
    const rows = mounts.filter(row => row.point === point);
    return rows.length === 1 && rows[0].options.includes('ro') && !rows[0].options.includes('rw');
  }));
  check('no_host_home_mountpoint', mounts.every(row =>
    !['/root', '/Users'].some(home => row.point === home || row.point.startsWith(home + '/'))));
  check('users_directory_absent', absence('/Users'));
  // /root may be an image-owned directory. Never open it or inspect its contents;
  // absence of host bind mounts is independently checked by Docker inspect.
  const before = bytes(ROOT + 'readonly-sentinel.txt');
  check('fixed_readonly_sentinel', before.toString('utf8') === SENTINEL);
  let writeError = null;
  try { fs.appendFileSync(ROOT + 'readonly-sentinel.txt', 'unexpected-write\n'); }
  catch (error) { writeError = error.code || 'UNKNOWN'; }
  observations.sentinel_write_error = writeError;
  check('sentinel_write_denied_unchanged', ['EROFS', 'EACCES'].includes(writeError) &&
    bytes(ROOT + 'readonly-sentinel.txt').equals(before));
  observations.literal_connect_result = await refusedLiteralConnect();
  check('literal_connect_unreachable', ['ENETUNREACH', 'EHOSTUNREACH'].includes(observations.literal_connect_result));
  // Recheck exact bytes after all observation, before loading any product adapter.
  check('manifest_still_fixed', hash(bytes(ROOT + 'input-manifest.json', 16384)) === process.argv[2]);
  for (const name of FILES) check('unchanged_' + name, hash(bytes(ROOT + name)) === manifest.sha256[name]);
  report(true);
}
main().then(() => {
  try { require('/input/node-bridge-adapter.cjs'); }
  catch (_) {
    console.log(JSON.stringify({format: 'v4-js-container-adapter-load/1', passed: false,
      product_load_attempted: true, native_boundary_admitted: false}));
    process.exitCode = 2;
  }
}, error => {
  report(false, typeof error.code === 'string' ? error.code : 'preflight_or_adapter_failure');
  process.exitCode = 2;
});

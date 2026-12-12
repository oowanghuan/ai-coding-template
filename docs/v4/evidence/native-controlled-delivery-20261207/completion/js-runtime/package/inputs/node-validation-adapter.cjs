'use strict';
// Fixed thin QuickJS-style test loader, actual pinned engine is Node.
// The outer container, not vm.runInThisContext, is the isolation boundary.
const validationFs=require('fs'),validationVm=require('vm');
const validationAllowed=new Set(["/input/source/apps/resource-console/task-flow.js", "/input/source/apps/resource-console/local-bridge.js", "/input/source/tests/console/flow_checks.js", "/input/source/tests/console/execution_checks.js", "/input/source/tests/console/quality_checks.js", "/input/source/tests/console/native_checks.js", "/input/source/tests/console/native_completion_checks.js"]);
const validationEntries={"flow": "/input/source/tests/console/flow_checks.js", "execution": "/input/source/tests/console/execution_checks.js", "quality": "/input/source/tests/console/quality_checks.js", "native": "/input/source/tests/console/native_checks.js", "completion": "/input/source/tests/console/native_completion_checks.js"};
const validationSuite=process.argv[2];
if(process.argv.length!==3||!Object.prototype.hasOwnProperty.call(validationEntries,validationSuite))throw Error('fixed suite required');
globalThis.CONSOLE_ROOT='/input/source/apps/resource-console';
globalThis.CONSOLE_TEST_ROOT='/input/source/tests/console';
globalThis.CONSOLE_HTML=validationFs.readFileSync(CONSOLE_ROOT+'/index.html','utf8');
globalThis.print=(...values)=>console.log(...values);
globalThis.quit=code=>process.exit(code);
globalThis.load=file=>{
 if(typeof file!=='string'||!validationAllowed.has(file)||validationFs.realpathSync(file)!==file)throw Error('fixed script path');
 validationVm.runInThisContext(validationFs.readFileSync(file,'utf8'),{filename:file,timeout:5000});
};
print(JSON.stringify({format:'v4-native-completion-js-engine/1',engine:'Node',version:process.version,platform:process.platform,arch:process.arch,suite:validationSuite,
 legacy_console_receipt_engine_label:'QuickJS literal retained from original test; actual execution is Node'}));
load(validationEntries[validationSuite]);

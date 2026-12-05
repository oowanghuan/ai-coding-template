// QuickJS --std; invoked only in the existing A01 candidate boundary.
globalThis.CONSOLE_ROOT=scriptArgs[2];
globalThis.CONSOLE_HTML=std.loadFile(CONSOLE_ROOT+'/index.html');
globalThis.CONSOLE_TEST_ROOT=scriptArgs[1].slice(0,scriptArgs[1].lastIndexOf('/'));
globalThis.load=std.loadScript;
globalThis.quit=std.exit;
load(scriptArgs[1]);

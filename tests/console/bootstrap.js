// QuickJS --std; invoked only in the existing A01 candidate boundary.
globalThis.CONSOLE_ROOT=scriptArgs[2];
globalThis.load=std.loadScript;
globalThis.quit=std.exit;
load(scriptArgs[1]);

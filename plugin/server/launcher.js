'use strict';
// The optional plugin uses the same installed server as direct MCP registration.
const {spawn} = require('node:child_process');
const path = require('node:path');
const fs = require('node:fs');
const base = process.env.LOCALAPPDATA;
if (process.platform !== 'win32' || !base || !path.isAbsolute(base)) {
  process.stderr.write('Local Agent Orchestrator requires an installed Windows user profile.\n');
  process.exit(1);
}
const executable = path.join(base, 'Programs', 'LocalAgentOrchestrator', 'LocalAgentOrchestratorMCP.exe');
if (!fs.existsSync(executable)) {
  process.stderr.write('Install Local Agent Orchestrator before enabling this plugin.\n');
  process.exit(1);
}
const child = spawn(executable, [], {stdio: 'inherit', windowsHide: true, shell: false});
child.on('exit', code => process.exit(code ?? 1));
child.on('error', () => { process.stderr.write('Local Agent Orchestrator could not start.\n'); process.exit(1); });
process.on('SIGTERM', () => child.kill());
process.on('SIGINT', () => child.kill());

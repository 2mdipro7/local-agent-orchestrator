"""Check frozen GUI and stdio protocol without contacting providers."""
import json
import io
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import tomllib
import zipfile
from unittest.mock import patch

from agenthub import __version__
from agenthub.install import install_to, register_default_hosts
from agenthub.command_install import register_default_commands
from agenthub.hosts import host_targets, SERVER
from agenthub.connection_check import check_installed_server
from agenthub.presentation_assets import PRESENTATION_FILES


def main():
    root = Path(__file__).resolve().parent
    with tempfile.TemporaryDirectory(prefix="orchestrator-smoke-") as temp:
        from PyInstaller.archive.readers import CArchiveReader
        archive = CArchiveReader(str(root / 'dist/LocalAgentOrchestrator.exe'))
        bundled = Path(temp) / 'payload'
        for member in archive.toc:
            relative = Path(member.replace('\\', '/'))
            if relative.parts[0] == 'resources' or relative.as_posix() == 'agenthub/assets/skills/orchestrator/SKILL.md':
                assert not relative.is_absolute() and '..' not in relative.parts
                destination = bundled / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes(archive.extract(member))
        canonical = root / 'agenthub/assets/skills/orchestrator/SKILL.md'
        skill_payload = bundled / 'agenthub/assets/skills/orchestrator/SKILL.md'
        assert skill_payload.read_bytes() == canonical.read_bytes()
        account_bundle = (bundled / 'resources/Orchestrator-Skill.zip').read_bytes()
        with zipfile.ZipFile(io.BytesIO(account_bundle)) as skill_zip:
            assert skill_zip.namelist() == ['orchestrator/SKILL.md']
            assert skill_zip.read('orchestrator/SKILL.md') == canonical.read_bytes()
        home = Path(temp) / "data"
        messages = [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
                "protocolVersion": "2025-11-25", "clientInfo": {"name": "ReleaseSmoke"}}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
            {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {
                "name": "connection_config", "arguments": {}}},
        ]
        result = subprocess.run([str(root / "dist/LocalAgentOrchestratorMCP.exe"), "--home", str(home)],
                                input="".join(json.dumps(m) + "\n" for m in messages),
                                capture_output=True, text=True, timeout=45, check=True)
        replies = {item["id"]: item for item in map(json.loads, result.stdout.splitlines())}
        identity = replies[1]["result"]["serverInfo"]
        assert identity['name'] == 'local-agent-orchestrator' and identity['version'] == __version__
        assert len(identity['icons']) == 2
        assert all(len(tool['icons']) == 2 for tool in replies[2]['result']['tools'])
        assert len(replies[2]["result"]["tools"]) == 15
        assert {"list_skills", "read_skill"} <= {tool["name"] for tool in replies[2]["result"]["tools"]}
        config = json.loads(replies[3]["result"]["content"][0]["text"])
        entry = config["mcpServers"]["local-agent-orchestrator"]
        assert Path(entry["command"]).name == "LocalAgentOrchestratorMCP.exe" and entry["args"] == []
        subprocess.run([str(root / "dist/LocalAgentOrchestrator.exe"), "--home", str(home), "--smoke-ms", "1200"],
                       timeout=45, check=True)
        # Use the installer's actual setup functions with a disposable profile.
        # No real host config, registry, sign-in or provider process is touched.
        with patch.object(sys, '_MEIPASS', bundled, create=True):
            install = install_to(Path(temp) / 'installed', payload_app=root / 'dist/LocalAgentOrchestrator.exe',
                                 payload_worker=root / 'dist/LocalAgentOrchestratorMCP.exe', register=False)
        assert (install / 'Orchestrator-Skill.zip').read_bytes() == account_bundle
        assert (install / 'docs/COMMANDS.md').is_file()
        profile = Path(temp) / 'fresh-user'
        env = {'LOCALAPPDATA': str(profile / 'AppData/Local'), 'APPDATA': str(profile / 'AppData/Roaming')}
        notes = register_default_hosts(install, home=profile, environ=env)
        commands = register_default_commands(home=profile, environ=env, detailed=True, payload=skill_payload)
        assert len(commands) == 3 and all(c['status'] == 'installed' for c in commands), commands
        for command in commands:
            assert (Path(command['path']) / 'SKILL.md').read_bytes() == canonical.read_bytes()
        assert all(c['status'] == 'already installed' for c in
                   register_default_commands(home=profile, environ=env, detailed=True))
        assert all((install / name).is_file() for name in PRESENTATION_FILES)
        assert len(notes) == 4 and all(': configured' in note for note in notes), notes
        for target in host_targets(profile, env):
            raw = Path(target['path']).read_text(encoding='utf-8')
            obj = tomllib.loads(raw) if target['format'] == 'toml' else json.loads(raw)
            saved = obj['mcp_servers' if target['format'] == 'toml' else 'mcpServers'][SERVER]
            assert Path(saved['command']) == install / 'LocalAgentOrchestratorMCP.exe'
            if target['format'] == 'toml':
                assert saved['startup_timeout_sec'] == 60
            result = subprocess.run([saved['command'], *saved['args'], '--home', str(home)],
                                    input=json.dumps(messages[0]) + '\n', capture_output=True, text=True,
                                    timeout=45, check=True)
            reply = json.loads(result.stdout)
            assert reply['result']['serverInfo']['version'] == __version__, target['id']
        assert all('already configured' in note for note in register_default_hosts(install, home=profile, environ=env))
        # Exercise the real install-time handshake against the frozen executable,
        # using this disposable profile for the server's own local database.
        with patch.dict(os.environ, env):
            assert check_installed_server(install)['ok']
    print("PASS: frozen GUI/MCP, fifteen tools, embedded skill/ZIP installation, three fresh-profile command skills, four host handshakes, Codex timeout and install-time probe; no inference calls or real profile edits.")


if __name__ == "__main__":
    main()

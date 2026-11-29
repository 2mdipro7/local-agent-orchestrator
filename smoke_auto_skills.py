"""Exercise automatic assignment through the frozen MCP with a loopback fixture.

No real model, private skill library, account or external endpoint is used.
Client labels test provider-neutral protocol behavior, not desktop UI behavior.
"""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import queue
import subprocess
import tempfile
import threading
import time

from agenthub import __version__


def main():
    captured = []
    class Provider(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_POST(self):
            payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            if self.path == '/api/show':
                raw = json.dumps({'details': {}, 'model_info': {}}).encode()
            else:
                captured.append(payload["messages"][-1]["content"])
                raw = json.dumps({"model": "fixture:generic", "message": {"content": "SYNTHETIC_SKILL_APPLIED"}, "done": True}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

    server = ThreadingHTTPServer(("127.0.0.1", 0), Provider)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        with tempfile.TemporaryDirectory(prefix="lao-auto-skills-") as temporary:
            root = Path(temporary)
            home = root / "data"
            folder = home / "skills" / "someone-elses-checklist"
            folder.mkdir(parents=True)
            (folder / "SKILL.md").write_text(
                "---\nname: someone-elses-checklist\ndescription: Audit keyboard navigation and screen reader labels.\n---\n"
                "Apply SYNTHETIC_ACCESSIBILITY_GUIDANCE: verify focus order before making a claim.\n", encoding="utf-8")
            (home / "settings.json").write_text(json.dumps({"discover_host_skills": False, "providers": {
                "ollama": {"enabled": True, "base_url": f"http://127.0.0.1:{server.server_port}"}}}), encoding="utf-8")
            workspace = root / "workspace"
            workspace.mkdir()
            exe = Path(__file__).resolve().parent / "dist" / "LocalAgentOrchestratorMCP.exe"
            results = []
            for client in ("Codex", "Claude", "Antigravity"):
                process = subprocess.Popen([str(exe), "--home", str(home)], stdin=subprocess.PIPE,
                                           stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding="utf-8",
                                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                replies = queue.Queue()
                def read(stream=process.stdout, inbox=replies):
                    for line in stream:
                        inbox.put(json.loads(line))
                reader = threading.Thread(target=read, daemon=True)
                reader.start()
                request_id = 0
                def rpc(method, params):
                    nonlocal request_id
                    request_id += 1
                    process.stdin.write(json.dumps({"jsonrpc": "2.0", "id": request_id, "method": method, "params": params}) + "\n")
                    process.stdin.flush()
                    reply = replies.get(timeout=20)
                    assert reply["id"] == request_id and "error" not in reply, reply
                    value = reply["result"]
                    assert not value.get("isError"), value
                    return value
                def call(name, args):
                    return json.loads(rpc("tools/call", {"name": name, "arguments": args})["content"][0]["text"])
                try:
                    identity = rpc("initialize", {"protocolVersion": "2025-11-25", "clientInfo": {"name": client + "-fixture"}})
                    assert identity["serverInfo"]["version"] == __version__
                    schema = rpc("tools/list", {})["tools"]
                    assert "auto_skills" in next(t for t in schema if t["name"] == "submit_task")["inputSchema"]["properties"]
                    task = call("submit_task", {"provider": "ollama", "model": "fixture:generic", "workspace": str(workspace),
                                               "prompt": "Audit keyboard navigation and screen reader labels."})
                    deadline = time.monotonic() + 10
                    while task["status"] in ("queued", "running") and time.monotonic() < deadline:
                        time.sleep(.05)
                        task = call("get_task", {"task_id": task["id"]})
                    assert task["status"] == "succeeded", task
                    assert task["skill_selection"]["mode"] == "automatic"
                    assert [s["name"] for s in task["skills"]] == ["someone-elses-checklist"]
                    assert "SYNTHETIC_ACCESSIBILITY_GUIDANCE" in captured[-1]
                    assert len(captured[-1]) == task["prompt_characters"] <= 8000
                    assert task["review_status"] == "pending"
                    results.append({"client": client, "automatic_skill": task["skills"][0]["name"],
                                    "prompt_characters": task["prompt_characters"], "status": task["status"]})
                finally:
                    process.stdin.close()
                    try:
                        process.wait(timeout=10)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait(timeout=5)
                    reader.join(2)
                    process.stdout.close()
            print(json.dumps({"version": __version__, "checks": results, "provider": "synthetic loopback fixture; no inference"}))
    finally:
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    main()

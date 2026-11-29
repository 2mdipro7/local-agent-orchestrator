# Icons and task status

Local Agent Orchestrator includes its own light and dark icons. Compatible MCP clients receive a server icon and functional tool icons. Clients using MCP 2025-06-18 receive readable tool titles; 2025-11-25 clients also receive icons. Older supported protocol versions continue working without those fields.

Each host decides where to display this metadata. A custom MCP icon does not turn a tool call into a native GPT subagent card, and a host can retain its generic integration symbol.

Task tools return the original JSON as the first text block, followed by a short readable summary:

| Symbol | Meaning |
|---|---|
| ⏳ | Queued, waiting to start |
| 🔄 | Running |
| 🟡 | Finished with review pending, or revision required |
| ✅ | Execution succeeded and the lead recorded acceptance |
| ❌ | Execution failed, or the lead rejected a successful result |
| ⏹ | Cancelled |
| ⚪ | Unknown or unrecognized state |

Execution and review remain separate fields. A successful lookup is not proof that a task succeeded. Workers cannot approve their own work. Lead audit labels are local labels, not authenticated identities; a stored acceptance record documents the lead's judgment, not an independent guarantee of correctness.

For programmatic consumers, parse `content[0].text` as JSON; subsequent text blocks are presentation summaries. Do not concatenate all blocks and parse them as a single JSON value. Task-list summaries show at most ten tasks, while the original JSON retains the full result. Error results retain `isError: true` and do not receive success summaries.

## Optional Codex plugin package

The `plugin/` folder includes `logo`, `composerIcon`, and their dark variants. Its Node launcher starts the installed per-user Windows MCP executable; it does not embed a user name or depend on a project checkout. Node must be available when using this optional package. The normal EXE installer uses direct MCP registration and does not require Node or automatically enable a duplicate plugin route.

The installer and portable archive include the assets and plugin files. The frozen MCP executable also contains its own icons. Icon payloads are compact PNG data URIs and require no external asset server or network request. `generate_icons.py` reproducibly creates the original MIT-licensed symbols using Python's standard library.

See [OpenAI plugin icon metadata](https://developers.openai.com/plugins/deploy/submission) and [MCP icon metadata](https://modelcontextprotocol.io/specification/2025-11-25/basic#icons). Actual host rendering must be checked visually for the installed host version.

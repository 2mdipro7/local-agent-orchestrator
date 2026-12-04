# Orchestrator commands

Use the `orchestrator` skill to check connections, see available models, and ask another agent to handle a bounded task. The assistant in your current chat remains the lead and reviews the result.

## Try a command

In Codex, type `$` and select **orchestrator**. In supported desktop versions it also appears in the `/` menu. In Claude Code and Antigravity, use `/orchestrator`.

```text
/orchestrator status
/orchestrator models
/orchestrator tasks
/orchestrator skills writing
/orchestrator ask claude Review this paragraph for unsupported claims: ...
/orchestrator ask antigravity Compare these two designs: ...
/orchestrator ask codex Check this supplied code for edge cases: ...
/orchestrator review <task-id>
```

Use `$orchestrator status` and the equivalent `$orchestrator ...` forms in Codex. Select the skill from the picker if the host offers more than one match. These are skill requests interpreted by the lead, not terminal commands or a strict command-line parser. `delegate` is an alias for `ask`; `ask auto` follows your routing preferences and existing provider authorization.

`status` and `models` only read information. An enabled provider or listed model is not proof that you are signed in or can run it. Delegation needs a real project workspace and a task the worker can perform. Current workers return responses; they cannot edit your project or execute commands. Existing host approval rules still apply.

## What setup installs

Leave **Configure host MCP connections and compatible /orchestrator skills** selected during installation. Setup registers the MCP server and installs the same command skill in these per-user locations:

| Host | Skill location |
| --- | --- |
| Codex desktop / CLI | `%CODEX_HOME%/skills/orchestrator/SKILL.md`, or `%USERPROFILE%/.codex/skills/orchestrator/SKILL.md` by default |
| Claude Code / Desktop Code tab | `%USERPROFILE%/.claude/skills/orchestrator/SKILL.md` |
| Antigravity App / CLI / supported IDE | `%USERPROFILE%/.gemini/config/skills/orchestrator/SKILL.md` |

No username, model ID, credential or subscription is bundled. Install the host applications and sign in with your own accounts. Restart the host or open a fresh session after setup. Antigravity CLI also supports `/skills reload`.

Setup reports command installation separately from the MCP connection check. It preserves unrelated skills and leaves a conflicting or edited `orchestrator` skill unchanged. Unmodified installer-managed skills can be upgraded with backups. A conflict needs your review; setup does not take over another skill with the same name.

## Claude Chat and Cowork

Claude's Chat and Cowork tabs load skills from your Claude account; they do not read the local Claude Code skill directory. Setup cannot silently add an account skill for every new user.

The installer includes **Orchestrator-Skill.zip** in the application folder (`%LOCALAPPDATA%/Programs/LocalAgentOrchestrator`); the portable package includes it too. Import that ZIP through Claude's **Plugins → Add → Upload plugin** controls; the upload dialog also accepts skills. Older versions may call this **Customize → Skills → Upload skill**. It contains the same instruction-only skill, with no scripts, hooks, credentials or bundled MCP server. Type `/` and select **orchestrator** in a new chat.

Skill discovery and MCP access are separate. The current chat must also expose Local Agent Orchestrator's tools. A local MCP bundled into a plugin is not available in Claude Chat through that plugin; use a supported local connection or the Desktop Code surface. Do not expose the local server publicly to work around a host limitation.

Account import is a one-time step for that Claude account and can follow the account to other PCs. Each PC still needs its own local orchestrator installation and host connection. Organizations can restrict skill imports or local MCP connections.

## Results and troubleshooting

After an `ask` request, the lead reports the task ID and whether it is queued or running. It reads the actual result and records its review. Successful execution and accepted work are different states; a green task tick requires both. The host controls the icons beside tool calls.

- **Command missing:** start a new session, check the setup report, and confirm that the skill is enabled. Claude Chat/Cowork also need the account import above.
- **Tools missing:** reload the MCP connection. A visible skill alone does not prove the server is connected.
- **Signed out or model unavailable:** sign in through the provider's normal controls or explicitly choose an available provider. The skill does not change accounts or billing.
- **Timed-out request:** check the returned task ID before retrying; the worker may still be running.
- **Permission denied:** resolve the named restriction in the host. Installing the command does not grant broader access.

Host references: [Codex skill invocation](https://learn.chatgpt.com/docs/reference/slash-commands), [Claude Code skills](https://code.claude.com/docs/en/skills), [Claude account plugins and skills](https://support.claude.com/en/articles/13837440-use-plugins-in-claude), [Antigravity skills](https://antigravity.google/docs/skills).

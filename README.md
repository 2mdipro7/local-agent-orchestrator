# Local Agent Orchestrator

<p align="center">
  <a href="https://github.com/2mdipro7/local-agent-orchestrator/releases/download/v0.4.1/LocalAgentOrchestrator-v0.4.1-Setup.exe">
    <img src="assets/download-windows.svg" alt="Download Windows EXE" width="420" height="64">
  </a>
</p>

<p align="center">Windows x64 · v0.4.1 preview · <a href="https://github.com/2mdipro7/local-agent-orchestrator/releases/download/v0.4.1/LocalAgentOrchestrator-v0.4.1-Setup.exe">Direct installer download</a></p>

![Claude, Codex and Antigravity connect through Local Agent Orchestrator to subscribed workers, local models and optional APIs. Results return to the lead for review.](assets/architecture-banner.png)

[All releases](https://github.com/2mdipro7/local-agent-orchestrator/releases) · [Setup help](HOST-CONNECTIONS.md) · [MIT license](LICENSE)

Connect your AI apps so one can delegate tasks to the others. Local Agent Orchestrator runs on your Windows PC and connects Claude, Codex, Antigravity, local models and supported APIs through one task interface.

For example, your lead assistant can ask Claude to draft a proposal from your notes and another worker to check a separate requirements list. It collects the responses, reviews them and prepares the final result. You can also submit tasks directly from the desktop app.

The lead chooses the models and decides which outputs to accept. The orchestrator keeps the requests, results and review records together. Independent jobs can run at the same time; total time and cost still depend on the work and providers you choose.

## Get started

1. Install the provider apps and command-line tools you want to use, then sign in with your own accounts. For local inference, install a model in Ollama or LM Studio and start its local server.
2. Download the Windows setup file and choose **Install for this user**. Leave automatic connections enabled for Claude Desktop, Claude Code, Codex and Antigravity.
3. Check the setup results, then fully quit and reopen Codex and Claude. They load the connection when they restart. Open **Local Agent Orchestrator** from the Start menu.
4. Open **Models**, select **Refresh models**, then test the model you want to use.
5. Give your lead a specific task, or use **Run task** to choose a model, provide instructions and attach relevant files. Review the returned output before accepting it.

The installer needs no administrator access. It adds host connections and preserves existing settings, reporting any conflicts. The optional Codex worker setup downloads a compatible official CLI separately from Desktop (129 MB download, about 383 MB installed). It does not sign you in, supply subscriptions or API credits, or download model weights. Setup checks the MCP server and each host configuration separately. The green MCP connection indicator appears when Codex or Claude loads the server; each host's approval settings still apply. See [connection help](HOST-CONNECTIONS.md) if an app cannot find the orchestrator.

## Optional model response checks

Select a model and choose **Test selected model**. The app sends a short arithmetic prompt with no attached files. Cloud tests ask before using your account or API allowance.

| Status | Meaning |
|---|---|
| **✓ Last response tested** (green) | A response test passed on this PC with the current saved settings. |
| **Untested** | No matching test has passed yet, or settings have changed. |
| **Testing…** | A test is queued or running. |
| **Failed** | The latest test or a later task failed. Select the row for details. |
| **Unavailable / Unsupported** | The provider could not be discovered, or this entry does not support the text test. |

The green tick survives an app restart. Changing provider settings or saved credentials clears it, and a later failed request removes it. It records a past successful response, not a guarantee of current quota or account access. Changes made outside the app, such as switching a CLI account, require a new test. Some providers do not report the exact model identity.

## Supported providers

| Provider | What you can use |
|---|---|
| Claude Code | Existing CLI sign-in for text tasks |
| Codex | Existing ChatGPT CLI sign-in for text tasks |
| Antigravity | Existing CLI sign-in for text tasks |
| Ollama and LM Studio | Installed local models for text and supported image input |
| Gemini API | Text, image input and image generation with a supported model and your API key |
| OpenAI-compatible API | Text, image input and image generation through a compatible hosted or local endpoint |

Claude, Codex and Antigravity can each lead through a compatible MCP connection. Other MCP-compatible apps can connect too; web-only chats need a supported local bridge. OpenCode can lead, but its worker execution is not supported yet.

**Codex workers use a separately verified CLI and your existing ChatGPT sign-in.** Choose its setup option in the installer or **Diagnostics → Set up Codex worker runtime**. Codex Desktop stays unchanged. Custom executable settings remain yours; unsupported worker versions stop before inference. See [Codex compatibility](docs/CODEX-COMPATIBILITY.md).

Image input lets a model read an image. Image generation requires a configured image-capable API or compatible local service. No image-generation models are bundled.

## Shared skills

Give your lead and workers the same writing rules, review checklist or specialist instructions. When a task is assigned, the orchestrator matches its description against installed skill names and descriptions, then includes up to three relevant skills that fit. You do not need to name them each time. Each PC uses its own central library, Codex, Claude, `.agents/skills` and configured custom folders; no personal skills are bundled or given special treatment. Matching stays local and makes no model requests.

Choose **Open central library** to add your own skills. Put each one in a separate folder with a `SKILL.md` file. You can also add an existing skill folder or turn off discovery from Codex and Claude. Skills with the same name remain separate entries, with their source shown.

Automatic matching is on by default and can be switched off in **Skills** or with `auto_skills=false` on a task. For an exact choice, select skills and choose **Assign selected to next task**, or pass `skill_ids` to `submit_task`. Explicit assignments replace automatic selection. For example:

> Delegate an accessibility audit of keyboard navigation and screen-reader labels. Review the findings against the checklist the worker used.

Each job saves the skill text and its hash as they were when the task was submitted. The lead can read those snapshots during review even if the original skill changes later. Only selected skills go to the worker; a cloud task sends that selected content to its provider under the task's cloud authorization.

Task details show the matching reasons and skipped candidates. Matching uses vocabulary overlap and can miss relevant skills or choose imperfect matches; the lead must review the selected guidance. Skill text shares the 8,000-character prompt budget with the task and attachments. Automatic candidates that do not fit are skipped and reported; oversized explicit assignments are rejected. Nothing is silently truncated. Skills do not add tools, run scripts, or grant access to files or services. See [shared skill details](SHARED-SKILLS.md) for policies, folder locations and the MCP workflow.

## Ask from your chat

Select **orchestrator** from Codex's `$` skill picker, or use `/orchestrator` in Claude Code and Antigravity:

```text
/orchestrator status
/orchestrator models
/orchestrator ask claude Review this draft for unsupported claims: ...
```

Setup installs the command skill for those local hosts. Claude Chat and Cowork use account skills instead; import the included **Orchestrator-Skill.zip** once through Claude's skill settings. The skill uses your existing MCP connection and permissions. See [commands and host setup](docs/COMMANDS.md).

## Connection diagnostics and worker recommendations

**Diagnostics** shows the resolved CLI path, version, model discovery, worker compatibility and last successful task. It gives a next step when something is missing. Refreshing does not sign you in or start model work.

**Insights** recommends eligible text workers using your privacy preference, task type and observed work history. Choose reliability, speed or reported cost. Unsupported capabilities are excluded. Models without enough comparable results stay marked as uncertain; recommendations never submit work or authorize spending.

The performance view separates completion from acceptance, queue time from execution, and recorded review effort from elapsed time waiting for review. Missing costs remain unknown. Verification and benchmark jobs do not improve a worker's ranking. See [how measurements work](docs/INSIGHTS.md).

In **Run task**, use **Preview automatic matches** to inspect skill choices before submission. Explicit assignments still take priority. A reusable [customer case-study workflow](workflow-kits/customer-case-study) demonstrates drafting and claim review with or without the orchestrator.

## Task controls

- Up to four active jobs, with one local-model request at a time.
- An 8,000-character limit for the complete authored prompt, including instructions, supplied excerpts and acceptance criteria.
- Only selected task files and assigned shared skills enter a request. Check their contents for private information before sending them to a cloud provider.
- Cloud, API and subscription requests require your authorization to use the configured account.
- Workers return responses or image artifacts. They cannot edit your project, run commands, delegate further or approve their own output.
- Completed work stays pending until the lead records a review.

Task results include readable status symbols and optional host-rendered icons. A green task tick means execution succeeded and the lead recorded acceptance. See [icons and status](docs/ICONS-AND-STATUS.md) for the state meanings and host display limits.

This is an unsigned Windows x64 preview for attended use. Worker restrictions are application controls, not operating-system isolation. Saved API keys use Windows encryption; prompts, results and history remain local files accessible to your Windows user. Read [SECURITY.md](SECURITY.md) for the data-handling details.

[Code signing policy](CODE-SIGNING.md): preparation for SignPath Foundation is underway; approval and signed downloads are pending. [Privacy policy](PRIVACY.md).

## Development and documentation

[Build from source and contribute](CONTRIBUTING.md) · [Host connections](HOST-CONNECTIONS.md) · [Validation details](TEST-RESULTS.md) · [Release notes](CHANGELOG.md)

Uninstall through Windows Installed apps. Saved jobs, settings, keys and host connection entries are preserved; remove those separately when retiring the app.

Created and maintained by [Mehrab Mashrafi (@2mdipro7)](https://github.com/2mdipro7) · [Portfolio](https://2mdipro7.github.io/).

Source code is [MIT licensed](LICENSE). External providers, runtimes and models retain their own terms; see [third-party notices](THIRD-PARTY-NOTICES.txt). Provider names and logos identify integrations, not endorsement.

# Validation history

[Local Agent Orchestrator](https://github.com/2mdipro7/local-agent-orchestrator) · Created by [Mehrab Mashrafi (@2mdipro7)](https://github.com/2mdipro7) · [Portfolio](https://2mdipro7.github.io/).

Last updated: 4 December 2026 (Asia/Dhaka). Older sections describe their historical versions.

## 0.4.1: installed commands and desktop verification

The full automated suite ran 244 tests: 241 passed and three Windows symlink
fixtures were skipped because this account cannot create symbolic links.
Hardlink and directory-junction refusal tests ran. Skill validation passed.
Coverage includes first installation, custom Codex profiles, idempotence,
managed upgrades with backups, preservation of edited/unmanaged skills,
partial failures, and the discoverable review evidence contract.

The frozen Windows application and MCP passed smoke checks. The test read the
actual embedded command skill and account ZIP, installed the packaged resources
into a disposable profile, registered three command skills and four MCP host
configurations, and verified each saved command's handshake. Automatic skill
matching also passed through a synthetic loopback provider with three client
labels. This is fresh-profile coverage on one Windows PC, not a second physical PC.

The following checks were entered through the actual desktop apps:

| Lead app | Visible skill invocation | Status | Model list | Delegation and accepted review |
| --- | --- | --- | --- | --- |
| Codex desktop | `$orchestrator` picker | Passed | Passed | Antigravity: passed |
| Claude Desktop Chat | `/orchestrator`, after account import | Passed | Passed | Codex: passed |
| Antigravity App | `/orchestrator`, rendered as a skill mention | Passed | Passed | Claude: passed |

Each worker returned the requested unique arithmetic marker. The lead inspected
each response artifact and independently checked the results and review records.
Claude and Antigravity initially could not record acceptance because the old MCP
schema omitted the required criterion fields. Supplying the exact
`criterion`/`verdict`/`evidence` contract corrected reviews on the same jobs without
duplicate execution. Version 0.4.1 now publishes that contract in both its tool
schema and skill, with a protocol-level regression test.

These UI tests used the new command skill with the installed 0.4.0 server;
separate frozen-package checks verified the 0.4.1 server. Codex's `/` menu did
not list this local skill in the tested build; its `$` picker did. Claude Chat
needed an account skill upload, distinct from local Claude Code installation.
No host-wide permission or account changes were made for these tests.

Workers selected GPT-6 Luna, Gemini 4 Hydrogen Medium and Claude Haiku 5.5.
Claude reported the selected model identity; Codex and Antigravity did not
report generation identity. Model listings retained warnings that local Ollama
and LM Studio servers were unavailable. These are command and delegation smoke
checks, not comparative benchmarks, guarantees of quota, or a security audit.


## 0.4.0: runtime compatibility, skills and insights

The full automated suite ran 218 tests: 216 passed and two platform-dependent
cases skipped. Coverage includes worker restrictions, runtime hash checks,
Windows write/replacement denial while a verified binary handle is held,
failed-download preservation, diagnostics, routing privacy/capabilities,
unknown costs, explicit review effort, skill matching and real Tk widget flows.
These checks do not establish absence of unknown vulnerabilities.

The Windows GUI and MCP executables passed frozen smoke checks with 15 tools.
A disposable fresh profile received all four host configurations and each saved
command completed an MCP handshake. A synthetic loopback provider confirmed
automatic skill application with three client labels. This is profile/protocol
coverage on one PC, not a second physical PC or three Desktop UI sessions.

All six directed routes completed synthetic arithmetic work, and the lead
inspected actual artifacts and recorded acceptance:

| Lead route | Worker | Result |
|---|---|---|
| Codex assistant through MCP harness | Claude | Passed |
| Codex assistant through MCP harness | Antigravity | Passed |
| Claude CLI lead | Codex | Passed |
| Claude CLI lead | Antigravity | Passed |
| Antigravity CLI lead | Claude | Passed |
| Antigravity CLI lead | Codex | Passed |

Antigravity lead tests used the frozen 0.4.0 MCP server; the other lead tests used
its source entrypoint. These are CLI/MCP tests, not confirmation that open
Desktop sessions have reloaded. Claude reported the selected Haiku model;
Codex and Antigravity did not report generation identity. Their selected models
and successful responses are separate evidence.

The official compatible Codex runtime was downloaded through the provisioning
API, hash-verified and installed separately from current Desktop. The supported
worker remains 0.169.0-alpha.11.1; 0.171 is blocked by the adapter. See
[compatibility evidence](docs/CODEX-COMPATIBILITY.md).

A single synthetic case-study pilot took 22.198 seconds for a direct Claude
draft and 64.357 seconds for an Antigravity draft followed by Claude review.
Both drafts preserved the supplied figures; the review raised minor wording
issues. The direct draft and reviewer wrapped requested JSON in Markdown fences,
which the lead flagged and normalized in separate artifacts. Human review effort
and monetary charges were not measured. Different models and one example do not
establish comparative quality or savings; this experiment showed no speed gain.
The reproducible harness is `benchmark_case_study.py`.

## SignPath preparation (19 November 2026; not a signed release)

The build now supports separate worker and application stages with matching Windows product/version metadata. A local preparation build verified both actual EXEs as unsigned, inspected their PE metadata, compared the embedded worker bytes with the standalone worker, checked Setup/GUI equality and portable-package checksums, and passed the frozen GUI/MCP smoke checks. Production signature verification correctly rejected the real unsigned executable. The installed and published v0.3.2 release files were not replaced by these preparation builds.

Targeted regressions cover malformed release versions, preserving the worker between build stages, wrong publisher/product/version, missing timestamp, unsigned/catalog/invalid signature states, tampered embedded worker and release files, absent onboarding settings, untrusted source refs, mismatched tags and already-published versions. Valid-signature cases use synthetic metadata; they do not prove a real certificate was issued or used.

The manual SignPath workflow defaults to unsigned preparation. Production signing requires approved account configuration and a new version tag matching the exact source commit. Provider-side XML validation, certificate issuance, timestamping, signed onefile startup, solo-maintainer eligibility and the Microsoft system-runtime exception remain pending SignPath onboarding. See [the application guide](docs/SIGNPATH-APPLICATION.md).

## Version 0.3.2 security review (18 November 2026)

On both the original test interpreter and the updated Python 3.14.10 build runtime, the source suite ran **124 tests: 122 passed and two existing Windows symlink tests were skipped** because this account cannot create symbolic links. Hardlink and directory-junction regressions ran. Tests used synthetic data and local fixture servers, without attacking external systems or exposing personal credentials.

Confirmed and fixed:

- A provider executable planted in the launch directory could win Windows executable lookup. Lookup now excludes that directory and relative PATH entries; configured paths must be absolute, and shell wrappers are rejected. Cleanup and shortcut commands use absolute system paths.
- Selected source hardlinks, artifact hardlinks and a replaced job-directory junction could cross the intended file boundary. Handle-based reads and link checks now reject them, including replacement after validation.
- Predictable installer temporary files could overwrite a hardlinked file outside its destination. Installer, settings and credential writes now use exclusive temporary files and checked destinations. Tests preserve an outside marker and verify normal installation.
- The default urllib proxy handler could route a loopback request through a configured proxy. A local capture fixture reproduced this; application loopback calls now bypass proxies. A redirect test confirms credentials are not replayed to a redirect target.
- A trickling response could repeatedly extend a socket timeout. Chunked reads now check elapsed time and cancellation. Tests cover response limits, malformed HTTP and nested JSON errors without echoing supplied error text.
- MCP input length was checked after complete-line allocation. Reads and oversized-frame discards are now bounded; malformed/deep JSON does not prevent the next request from completing. Real subprocess pipes and concurrent discovery fixtures passed. Unicode worker text previously crashed the Windows CP1252 output stream; ASCII-safe JSON transport and per-frame UTF-8 decoding now preserve Bengali/emoji and recover after invalid UTF-8.

Synthetic Windows DPAPI tests confirmed ciphertext storage, successful decryption and rejection of tampering. Seven build packages had no advisories listed by PyPI's version JSON API at audit time: altgraph 0.17.5, packaging 26.3, pefile 2024.8.26, PyInstaller 6.22.3, pyinstaller-hooks-contrib 2026.10, pywin32-ctypes 0.2.3 and setuptools 84.2.1. All seven Windows build wheels were downloaded with pinned hashes verified. The release build was moved to official Python 3.14.10 with OpenSSL 3.5.9, Expat 2.9.0 and Tcl/Tk 9.0, extracted into an isolated build folder using Python install manager with a verified release-index signature. The existing Codex runtime was left intact. These checks do not guarantee absence of unknown vulnerabilities.

GitHub private vulnerability reporting and Dependabot security updates are enabled. Secret scanning and push protection were already enabled. Same-user profile compromise, trusted provider behavior, unsigned release identity and external-viewer races remain limitations; see [SECURITY.md](SECURITY.md).

The Python 3.14.10 frozen GUI and MCP passed startup, all eleven tools, disposable installation, four fresh-profile host handshakes and the install-time probe. GitHub reported no open secret-scanning or Dependabot alerts at the time checked; new findings may appear later.

## Version 0.3.1 prompt budget (18 November 2026)

The compact worker contract retains response-only execution, restricted scope, no tools or external actions, no fabricated evidence and separate lead acceptance. A synthetic large-skill regression check verifies that the entire skill and a specific writing brief reach the provider unchanged within 8,000 characters. Oversize rejection remains covered separately. There is no skill-name or user-name exception in discovery or submission.

The source suite ran 98 tests: 96 passed and two ordinary Windows symbolic-link tests were skipped. Frozen GUI/MCP startup, all eleven tools, four disposable host handshakes and the installation probe passed. Version 0.3.0 was installed on the maintainer's PC, followed by the 0.3.1 prompt-budget patch; prior job history was preserved.

Three real lead routes discovered, read and assigned both an existing 6,851-character writing skill and an unrelated temporary format skill:

| Lead | Execution surface | Worker |
|---|---|---|
| Codex | Native MCP tools in the existing Codex desktop chat | Claude Sonnet 5.5 |
| Claude Haiku 5.5 | Claude Code CLI with the installed MCP executable | Antigravity, selected Gemini 4 Hydrogen Medium |
| Antigravity, selected Gemini 3.8 Flash Medium | CLI with the installed MCP executable | Claude Sonnet 5.5 |

Independent checks compared original skill bytes, recorded SHA-256 hashes, saved job snapshots and complete effective prompts. All matched; writing-task prompts were 7,973 or 7,980 characters. Root review caught one worker changing a planned source check into work underway. That output remains marked for revision; a bounded correction at 7,996 characters preserved the stated facts and was accepted. Six completed deliverables were accepted after independent review. Antigravity did not report generation-model identity, so its selected model is not claimed as provider-observed identity.

Both CLI leads used only the six authorized MCP tools, submitted exactly two tasks each and read both response and skill artifacts. Root checked actual traces rather than relying on lead summaries; one summary's poll counts differed from its trace. Codex's saved configuration, Claude Desktop's configuration and Antigravity's configuration retained their exact pre-test hashes. Claude Code's own profile file changed during CLI execution, but its orchestrator entry remained the same. No permanent tool-approval override was applied.

A separate disposable Windows-user environment contained only two newly created skills, one in Codex's default skills directory and one in Claude's. The installed server discovered and read both with matching hashes and did not find the maintainer's writing skill. This demonstrates per-user discovery without bundled personal skills or model calls. It is an isolated-profile test on the same physical PC. Claude and Antigravity desktop UI conversations were not driven in this session; their registered executable paths were checked separately.

## Version 0.3.0 shared skills (18 November 2026)

The source suite ran 97 tests: 95 passed and two ordinary symbolic-link checks were skipped for unavailable Windows privileges. Source checks cover central, custom, Codex and Claude discovery; duplicate names and versions; search, pagination and cache refresh; explicit referenced text; dispatch-time snapshots and hashes; unchanged cloud authorization; prompt-limit rejection before job creation; private-path filtering; real Windows directory junctions and hardlinks; and MCP status/history responsiveness while a skill scan is blocked. A real Tk widget test selects a synthetic skill, submits it through a fake provider, and inspects its saved snapshot without contacting any model.

Read-only discovery against the maintainer's existing libraries returned 669 Codex and 44 Claude entries in a bounded 12-second scan, including the installed humanize skill. The scan reported truncation for the larger Codex cache and an unavailable Claude plugin-cache root. This verifies both host libraries are reached; it is not a claim that all installed skills fit within one scan. Root traversal is interleaved so one large cache does not consume the entire budget before another library is visited.

Skill snapshots are taken at submission time. The preview-to-submission interval is not hash-pinned; the saved job snapshot is the authoritative record of what was assigned. Filesystem deadlines are checked between operations, so an individual blocked OS read can exceed the scan's nominal time budget. Skill calls run behind a separate bounded MCP gate, leaving status and history available. Ordinary symbolic-link tests require Windows privileges that are unavailable on the maintainer's profile.

The frozen GUI/MCP smoke checks passed with all eleven tools, a disposable installation, four fresh-profile host handshakes and the install-time startup probe. A separate frozen MCP stdio test discovered and read a synthetic skill, submitted it to `claude-haiku-5-5`, and received exactly `SKILL_SHARED_OK=42`. The provider reported the requested model, the complete prompt was 1,830 characters, and the stored skill bytes and hash matched the selected fixture. Independent arithmetic and snapshot checks preceded the recorded acceptance. No personal skills were sent in this test.

These are packaged-server and simulated-profile checks. They do not establish that already-running Codex, Claude or Antigravity desktop sessions have reloaded version 0.3.0. Earlier desktop delegation checks below retain their original versions.

## Version 0.2.4 installer connection checks (17 November 2026)

The source suite ran 84 tests: 83 passed and the Windows source-symlink permission check remained skipped. New coverage includes current-user Store registration before Claude first launch, migrated-profile precedence, custom Codex home, matching entries with extra settings, preserved disabled connections, per-host error reports, and 60-second startup configuration for new Codex connections.

The install-time MCP probe validates initialize, negotiated protocol, tools capability, server identity/version and tools/list without provider discovery or inference. Tests reject invalid protocol/capabilities, missing tools, wrong version, early exit and oversized output. A timeout fixture starts a descendant holding stdout; the test checks its recorded PID is no longer active after cleanup. The native Windows current-user package query also returned the installed Claude package family on the maintainer's PC.

The probe and saved host configuration are separate evidence. Neither proves that an already-running Claude or Codex desktop has reloaded its settings, nor that a second physical PC shows a green indicator. Existing actual desktop route checks below retain their original release versions. No host approval or disabled-setting bypass is part of setup.

## Version 0.2.3 model checks (17 November 2026)

The full source suite ran 75 tests: 74 passed and one source-symlink race check was skipped because this Windows user cannot create the required test link. New checks cover persistence, saved-setting and credential-file changes, later task failure, duplicate active tests, exact response matching, cloud confirmation, batched status reads and completion timestamps surviving lead review. Displaying saved status does not probe providers or resolve CLI executables.

A native GUI check selected the discovered `claude-haiku-5-5` entry, displayed the account-use confirmation and submitted a synthetic 881-character prompt with no attachments. The provider returned exactly `LAO_MODEL_CHECK=42` and reported `claude-haiku-5-5`. The row visibly showed a green tick; the other two discovered Claude entries stayed untested. A fresh Hub instance read the same saved test result, and independent lead review did not change its completion time. The worker result stayed pending until that separate review.

This verifies one real response and the status controls on the maintainer's PC. It does not certify every discovered model, quota, external CLI account state or another physical PC. Existing cross-provider route checks below retain their original release versions; no new six-route claim is made for this UI change.

## Version 0.2.2 setup checks — 17 November 2026

### Installed on the maintainer's PC

The published 0.2.2 setup payload was installed at the canonical per-user location. GUI/setup SHA-256: `90492e46240371b90de2bbe2ad76944fc8f53ee1b3995a520d2554c88f8cd47d`; MCP SHA-256: `ebf819340eccb500e8ccbf1859b8cabb1ec189150db425f2817207ae4a54d228`. Normal installer setup added the missing Codex configuration. Three pre-existing staged 0.2.1 entries required a separate explicit migration with original-byte backups; this is not claimed as automatic conflict replacement by the installer. Provider settings, credentials and permissions were preserved.

Claude Desktop 5.11492.5 and Antigravity Desktop 2.32.1 were closed/reopened through their UIs. Both called the installed MCP tools and reported **0.2.2** at `%LOCALAPPDATA%/Programs/LocalAgentOrchestrator/LocalAgentOrchestratorMCP.exe`. They performed status, discovery, history, submission, task reads and artifact retrieval without a tool timeout. No terminal harness submitted these four jobs:

| Native desktop lead → worker | Task ID | Retrieved response | Worker elapsed |
|---|---|---|---|
| Claude → Codex | `997ca50642c94c1eb3422ca1a0204fe0` | `CLAUDE022_CODEX=42` | 9.16 s |
| Claude → Antigravity | `8f1b1fb358a142dc850b2a53481783b6` | `CLAUDE022_ANTIGRAVITY=42` | 17.10 s |
| Antigravity → Claude | `5c5131f552f2458cb293aca35c61c79d` | `AGY022_CLAUDE=42` | 9.69 s |
| Antigravity → Codex | `ce4573b0636446ebb6c0ca5d1d12183b` | `AGY022_CODEX=42` | 10.53 s |

Root retrieved each effective_prompt.txt, result.json and response.md, recomputed 17+25, inspected the adapter restrictions and empty workspace, and recorded accepted worker reviews. Prompts were 1,069–1,087 characters including the hub contract. No source/image attachments were supplied. Claude reported its model; Codex/Antigravity identities remained null with preserved warnings. This is a synthetic integration check, not a new adversarial or OS-isolation test. Raw provider events are not retained.

**Lead-procedure failure:** Claude Desktop ran an out-of-scope cloud shell command to wait 45 seconds before polling, despite the MCP-only brief. Root did not accept that lead procedure. A bounded correction used only get_task/read_artifact on the existing completed jobs, without new submissions. Acceptance above applies to independently inspected worker deliverables, not a claim that the original lead obeyed every instruction. This demonstrates why prompts and independent review are necessary but do not confine every external lead's tools.

**Codex native lead: passed after explicit temporary approval.** The first ephemeral CLI session loaded the installer-created connection but status/model/history calls were rejected with “MCP tool call requires approval, but approval policy is never”. It created no jobs and did not switch routes. The owner then explicitly approved six tools for this one verification: hub_status, list_models, list_tasks, submit_task, get_task and read_artifact. Per-process overrides applied only to those tools; other MCP servers and model-driven shell/patch/web/subagent capabilities remained disabled. Saved global config bytes were unchanged before/after, and the temporary processes exited.

An initial approved preflight returned version 0.2.2 but interpreted the catalog's `unverified` label as not ready, creating no jobs. Root corrected that ambiguity: unverified permits an explicitly authorized inference test; unavailable/disabled does not. The continuation used a 3,022-character lead brief with `gpt-6.1-sol` selected at low effort. It called the native MCP tools itself, submitted exactly two jobs, retrieved both artifacts and left review pending:

| Native Codex CLI lead → worker | Task ID | Retrieved response | Worker elapsed |
|---|---|---|---|
| Codex → Claude | `911521d7ca1846a897fb6e738535d2c0` | `CODEX022_CLAUDE=42` | 7.03 s |
| Codex → Antigravity | `b1cd33bbfa6c472191b7d745ea044230` | `CODEX022_ANTIGRAVITY=42` | 19.08 s |

The completed continuation took 71.83 seconds including its discovery, model turns and artifact retrieval; this excludes the earlier preflight and root review. Its trace contained ten successful MCP calls: status ×1, models ×1, history ×1, submit ×2, task reads ×3 and artifact reads ×2. There were no other completed action types besides agent messages. No timeout, duplicate submission, self-approval or provider fallback occurred.

Root independently inspected the native event trace, effective prompts, result.json and response.md, recomputed the arithmetic and recorded accepted reviews. Worker prompts were 1,212 and 1,229 characters including the hub contract; the workspace remained empty with no attachments. Claude reported `claude-haiku-5-5`; Antigravity generation identity remained null with its warning. No verification jobs remained active. These are native Codex CLI results, not root submitting the jobs through a direct MCP client. The already-running Codex desktop was not restarted because other chats were active; its current UI session remains separately unverified. Temporary approval does not authorize future sessions or certify OS isolation. Historical direct-client Codex results below remain separately labeled.

The two Claude-led worker intervals overlapped: both finished about 17.79 seconds after the first submission, versus 26.25 seconds summed individual durations. This is observed overlap, **not** a measured sequential baseline or net user time saved; briefing, discovery, the unnecessary wait and independent review add time. No efficiency percentage or cost saving is claimed. See [second-PC testing](SECOND-PC-TEST.md).

### Build and disposable-profile checks

The post-release documentation update adds the architecture banner and second-PC guide to the explicit portable-package allowlist, preserving their relative paths. A disposable packaging check verified included image bytes, ZIP integrity and exclusion of an unlisted private-data canary. Published 0.2.2 release assets were not replaced; these packaging additions apply to subsequent builds.

70 automated tests: **69 passed, 1 skipped** for the existing Windows source-link creation privilege limitation. New host tests cover four fresh-profile targets, custom `CODEX_HOME`, missing JSON/TOML files, preservation of unrelated TOML bytes/comments and JSON settings, exact-byte backups, repeat setup, invalid/duplicate/conflicting configurations, active/migrated Claude profiles, ignoring stale remnants, a competing new-file writer, per-host failure isolation and live-harness compatibility. The host symlink refusal test uses a simulation when Windows cannot create a real link; that does not certify a real link on this machine.

The Windows GUI and MCP executables were built and smoke-tested. The installer setup functions copied the actual frozen payload into a disposable install directory and created all four configurations under an empty synthetic Windows profile. Each saved command started the copied MCP executable and returned version **0.2.2**. The frozen server exposed nine tools; GUI startup/exit, connection export and idempotent registration passed. This checks the installer logic and packaged server handshake, not the four host applications' own first-run migration behavior. No real host profile or registry was changed by this check, and no inference was requested.

Provider discovery tests cover known native install paths, a redirected Desktop environment, the bounded Windows Codex package-location query, malformed/unavailable package responses and explicit invalid-path refusal. A read-only check on the maintainer's PC found all three installed CLIs with terminal PATH lookup suppressed and no saved per-machine executable settings. Provider sign-ins, supported CLI versions and model access remain prerequisites. These build/setup checks made no inference requests; the installed Desktop tests above did. The older live sections below retain their original versions.

No independent clean customer PC was available. An optional temporary-profile `codex mcp add` check was rejected before execution by automatic policy review and was not retried; native Codex CLI registration/first-run loading is therefore not claimed as a live test. A narrow existing-file check-to-replace race remains; close hosts during setup. Host templates may need refreshing after an app creates or migrates its profile. No provider software, credentials or model weights are bundled.

## Antigravity desktop verification — 17 November 2026

The standalone Antigravity app, with Gemini 4 Hydrogen Medium selected in its UI, used the **installed 0.2.1 orchestrator** in an isolated empty project. The actual desktop conversation called `hub_status`, `list_models`, `list_tasks`, two `submit_task` calls, `get_task` and `read_artifact`. Both completed jobs were retrieved on the first status poll, without a timeout. No terminal harness submitted these jobs.

| Desktop lead's worker | Task ID | Actual response line | Job elapsed |
|---|---|---|---|
| Claude `claude-haiku-5-5` | `5c62591da728425a8e3f9d62455fae55` | `AGY_DESKTOP_CLAUDE=42` | 7.04 s |
| Codex `gpt-6-luna` | `4ab460c51c6540f2942536131d009906` | `AGY_DESKTOP_CODEX=42` | 9.12 s |

Codex independently read effective_prompt.txt, result.json and response.md, calculated 17+25 and 28+14, inspected adapter restrictions, compared the installed executable hash with the 0.2.1 build and recorded accepted reviews through MCP. The workspace stayed empty; no source/image attachments were sent. The desktop lead prompt was 5,127 characters; assembled worker prompts were 1,564 and 1,556 characters. Elapsed values are persisted creation-to-completion times, not individual MCP latency measurements.

Claude reported `claude-haiku-5-5`; Codex reported no independent generation identity or usage, and that warning is preserved. The desktop lead correctly left acceptance pending for independent review and disclosed that artifact text alone cannot audit tool restrictions. Root's review also inspected the adapter validation that rejects tool/action events. Raw provider event transcripts are not retained. This was a synthetic response-only integration test, not a new adversarial security test or an OS-wide isolation audit. No provider credentials, permissions or billing settings were changed; no active jobs remained.

## Version 0.2.1 Desktop verification — 17 November 2026

Claude Desktop 5.11492.5 loaded the installed 0.2.1 server and completed both requested worker tasks through its actual MCP connection. Status, model discovery, task history, submission, polling and artifact retrieval returned without the former 80-second tool timeout. Codex independently inspected each effective prompt, result.json and response.md, recomputed the sums and recorded accepted reviews through MCP.

| Desktop lead's worker | Task ID | Actual response line | Job elapsed |
|---|---|---|---|
| Codex `gpt-6-luna` | `aed71cfa53c145a0ab3131d9d66af1b6` | `DESKTOP_CODEX=42` | 9.19 s |
| Antigravity `gemini-3.8-flash-medium` | `691cfed17d1d43579b9be45646b13b7f` | `DESKTOP_ANTIGRAVITY=42` | 17.29 s |

Elapsed values use persisted creation/completion timestamps, not individual Desktop tool-call timings. Assembled prompts contained 1,222 and 1,268 characters. No source/image attachments were supplied; the synthetic workspace stayed empty. Antigravity's one trailing line ending was accepted as line formatting. Both observed generation identities remained null with explicit warnings, distinct from selected models.

Earlier Desktop attempts stopped before submission: Codex was absent from Desktop's command search path, and Antigravity discovery exceeded the old deadline. The maintainer configured explicit installed CLI paths without changing credentials or permissions. Discovery now uses an independent temporary directory and a 20-second CLI limit inside a 25-second overall discovery deadline. A fresh frozen-server check launched from Claude's application directory returned history in 0.00 s, status in 2.34 s and 31 model/status records in 5.80 s. Isolating the directory alone did not resolve all cold-start failures; both changes were retained. Offline local providers remained unavailable without blocking the cloud workers.

61 automated tests: **60 passed, 1 skipped** for unchanged Windows symbolic-link privileges. Frozen GUI/MCP startup, version, nine tools and connection export smoke checks passed. No worker-tool restrictions were weakened.

## Version 0.2.0 checks — 17 November 2026

60 automated tests: **59 passed, 1 skipped** (unchanged Windows symbolic-link privilege requirement). Frozen GUI/MCP smoke checks passed, including version 0.2.0 and nine tools. A separate frozen Codex task returned `FROZEN_CODEX=42`, with a 927-character assembled prompt; root independently verified 31+11 and accepted the inspected artifact.

All six directed routes completed actual synthetic inference, MCP artifact retrieval and independent root review:

| Lead | Worker | Task ID | Exact output |
|---|---|---|---|
| Codex assistant | Claude Haiku 5.5 | `976109d13623447ea199553dad589ea9` | `CODEX_TO_CLAUDE=42` |
| Codex assistant | Antigravity Gemini 3.8 Flash Medium | `01406f03a5dc4b7da1e37c3d617a1c3e` | `CODEX_TO_ANTIGRAVITY=42` |
| Claude Haiku 5.5 | Codex gpt-6-luna | `f23a3d7fb26b4908ad1082b8c8f75adc` | `CLAUDE_TO_CODEX=42` |
| Claude Haiku 5.5 | Antigravity Gemini 3.8 Flash Medium | `d4974d7992bd4a58a9a06963fc777857` | `CLAUDE_TO_ANTIGRAVITY=42` |
| Antigravity Gemini 3.8 Flash Medium | Claude Haiku 5.5 | `701ac583932849b7a4b02c82ea441bc8` | `ANTIGRAVITY_TO_CLAUDE=42` |
| Antigravity Gemini 3.8 Flash Medium | Codex gpt-6-luna | `d90237d7572d4e69bd5d3bc4b8121e34` | `ANTIGRAVITY_TO_CODEX=42` |

The Codex lead was the current assistant invoking an MCP client through its shell tool, not a nested Codex CLI or ChatGPT web session. Those two routes used the frozen executable. Claude and Antigravity were actual headless CLI leads using the source MCP entrypoint; their final traces contained no errors and exactly two submissions each. Claude completed in 35.66 seconds, Antigravity in 58.66 seconds. Workers did not approve themselves. Root inspected prompts, response artifacts, persisted results and lead traces, independently calculated 17+25, and recorded accepted reviews.

One earlier Antigravity lead test used its old global server despite a same-name workspace entry. It completed one Claude worker, then guessed invalid artifact parameters repeatedly. Root stopped that lead after inspecting the completed job. The corrected run used a distinct temporary global MCP entry and exact argument schemas; the temporary entry was removed afterward. This is a harness/connection correction, not a permission bypass. The first run is not counted as a successful direction test. Workspace configuration precedence is not assumed reliable for this CLI.

Codex is pinned to CLI `0.169.0-alpha.11.1`. Root checked the version-matched shell, patch, code-mode, MCP binding and extension gates against OpenAI source. Child-specific catalog/settings narrow capabilities; external-server status must show disabled entries with no tools before inference. Synthetic file-write, command and subagent prompts produced no observed side effects; they do not prove that the model attempted a blocked call. Mock tests exercise forbidden tool events and failure/mismatch paths. Existing owner-configured lifecycle, authentication, host state and managed protections remain active. Automatic project documentation is suppressed for this child.

Antigravity uses documented constant-output pre-tool denial hooks and sensitive-action denies. Live source tests showed read/write/command attempts denied before effects; delegation triggered the deny guard. A hook-error no-op was blocked in the tested version, but that is not a guarantee against every hook/OS failure. Root inspected the implementation, ran guard tests, and verified frozen execution with the PowerShell hook commands; Python is not required by the packaged guards. The all-tools hook and MCP/network deny rules are source-checked; no live external network action was attempted.

Claude reported the matching generation model in provider metadata. Codex and Antigravity confirmed selected models but did not provide independent generation identities; their records retain `observed_model=null` and warnings. These are same-user application controls, not OS isolation or a cross-user security boundary.

For the reported Desktop timeout, root found running old canonical executables while saved config pointed to staged 0.1.1. A fresh installed 0.1.1 server returned history immediately, status in 2.02 seconds and 31 model/status records in 5.44 seconds while discovery was concurrent. Offline Ollama/LM Studio did not block responses. Root stopped only the stale orchestrator processes (zero active jobs) and replaced the old executable path. Claude Desktop was being used for other work, so no completed Desktop restart or post-restart Desktop tool call is claimed. Current status responses expose version and executable path to identify stale sessions.

After installing 0.2.0, binary hashes matched the build and all three existing host profiles pointed to its staged server, with original-byte backups. The installed server initialized in 0.69 seconds; concurrent history, status and model requests returned in 0.01, 2.12 and 4.89 seconds respectively. It reported 31 model/status records and unavailable offline Ollama/LM Studio providers, with no active jobs. Desktop still needs a full quit/reopen to load that connection.

Native adapter deliverables were accepted after root inspected the actual implementations, relevant sources, focused/full test results and frozen outputs. A separate Claude source audit was rejected because it asserted an unsupported web-tool gap and exceeded its output limit; its useful findings were independently checked, not accepted wholesale.

### Repeating the synthetic direction checks

Run `python verify_live_routes.py --lead LEAD --output NEW_ABSOLUTE_DIRECTORY --allow-cloud` separately for `codex-root`, `claude` and `antigravity`. Existing CLI sign-ins and the listed models are required. Each run creates two subscription inference tasks and retains private evidence in a new directory; it refuses to reuse an existing directory. The `codex-root` option is a direct MCP client, so identify the actual assistant operating it rather than claiming an autonomous Codex CLI lead.

For Antigravity, also pass `--temporary-antigravity-connection`. This explicitly backs up its global MCP profile beside the original, adds one distinct test connection, and removes only that connection on exit while preserving other edits. Backups can contain existing private settings: keep them private. A conflicting test entry stops the run. Use `--server ABSOLUTE_MCP_EXE` to test a frozen server. Inspect pending jobs and traces before retrying failures; the harness checks results but does not approve workers on the lead's behalf.

## Version 0.1.1 checks — 17 November 2026

53 tests: **52 passed, 1 skipped** (unchanged Windows symbolic-link privilege limitation). Added checks cover blocked discovery without blocking history, duplicate-probe prevention, partial results, worker recursion rejection, Claude tool/MCP/status/model checks, Antigravity protocol failures and host setup.

Frozen 0.1.1 GUI/MCP checks passed: startup/exit, server version, nine tools and connection export. A staged installed 0.1.1 server returned history in 0.77 seconds and 31 model/status records in 5.89 seconds. Claude Code reported that staged server Connected at user scope. Claude Desktop was actively running unrelated work, so its configuration was updated with backup for the next restart; no current Desktop reload is claimed. Antigravity's global profile was registered with the staged server.

An isolated installed 0.1.0 process returned both model discovery and history after 12.34 seconds: the reported 80-second timeout was not reproduced, but serialization was. Updated source returned history in 0.34 seconds while discovery completed in 6.69 seconds. Ollama and LM Studio refused connections; their models are not verified running.

Live Claude Haiku returned the exact synthetic echo with empty built-in/MCP tool lists, matching model metadata and no workspace files created. A real Antigravity lead selected Gemini 3.8 Flash Medium, submitted one Claude Haiku task through MCP, retrieved `SUM=42`, and left review to root. Root recomputed the answer, inspected the artifact and recorded acceptance. The lead corrected an initially wrong artifact filename using returned metadata. The test exited normally in 64.38 seconds; assembled worker prompt was 956 characters.

A real Claude Haiku lead completed discovery, history, task and artifact reads in 19.75 seconds overall. Its single Codex submission was rejected before a job or inference was created. It did not retry or switch providers. This verifies the failure boundary, not Claude→Codex execution.

Antigravity ACP 1.5.10 returned an exact echo, but an adversarial canary emitted an unclassified tool notification despite its configured filter. The adapter rejected it and reaped its child; the disposable workspace remained unchanged. The notification's name/status were not retained, so preexecution exclusion is unverified. Production Antigravity workers are disabled. Codex's installed model-driven tool registry also lacks a verified public response-only restriction. No API fallback, credential copying or global permission changes forced either route.

## Version 0.1.0 checks — 17 November 2026

The lead ran 37 tests: **36 passed, 1 skipped** (Windows symbolic-link privilege unavailable; permissions unchanged). New checks cover preservation of other host settings, original-byte backups, idempotent setup, conflicting/malformed/duplicate-key JSON rejection, migrated Claude Desktop discovery, provider-settings migration, Codex protocol pagination and discovery-only execution refusal.

Frozen Windows GUI and MCP smoke checks passed for 0.1.0: correct server version, nine tools, connection export, GUI startup and exit. A live signed-in Codex app-server catalog returned eight model entries; no inference turn was started, account identifiers were not returned, and its process was stopped after discovery.

Claude Code reported the installed server **Connected** at user scope (all projects). After a full restart, Claude Desktop 5.11492.5 visibly reported **local-agent-orchestrator — Running**. Those connection checks initially used the already-installed 0.0.0 server; they establish host registration independently of the subsequent 0.1.0 build. No claim is made that Claude successfully delegated an inference task to Codex: Codex worker execution remains disabled.

Independent Antigravity static review informed multi-profile labels; the lead checked findings against source and the installed protocol schema, corrected unsupported defect claims, and reran checks. Static worker review does not substitute for host or inference testing.

## Version 0 checks

The lead reran all 27 automated tests: **26 passed, 1 skipped**. The skipped test requires Windows permission to create a symbolic link; permissions were not changed. Source snapshot replacement, stable-handle reads, artifact containment, cloud consent, DPAPI with a synthetic key, assembled prompt cap, four-job admission across processes, serialized local requests, cancellation accounting, provider request shapes and renamed MCP connection export passed.

Provider protocol checks use mocks except for the historical runs below. No production key is required. GitHub Actions runs tests and builds on Windows without provider accounts; its current status appears in the Actions tab.

The lead ran `smoke_windows.py` against the Version 0 executables: **passed**. The frozen GUI started/exited, MCP reported the correct product/version, nine tools were exposed and the connection export targeted the renamed executable. The running desktop Overview was visually inspected: the product name, Version 0 label, creator credit and GitHub/portfolio links were visible and readable. It uses a temporary profile and makes no inference requests. Release files are packaged from an explicit list with SHA-256 checksums.

## Historical prototype live checks

The earlier Local Agent Hub prototype was tested on Windows with 32 GB RAM and an RTX 4070 Laptop GPU (8 GB VRAM). Packaged Ollama tasks succeeded: Qwen `qwen3:1.7b` returned `LOCAL_READY`; Moondream `moondream:latest` identified a synthetic red square. Both outputs were independently inspected. Sample warm runs were 8.58 and 9.09 seconds; initial loads were slower. These are historical smoke samples, not benchmarks or a fresh live inference certification of Version 0.

The earlier prototype's installation and Start-menu registration worked without elevation. New branding uses separate program/data directories. Uninstaller safeguards are inspected in source; a full interactive uninstall of the final version is not claimed.

## Limits

- Hosted Gemini/OpenAI-compatible inference and image generation: mocked tests, no paid calls.
- LM Studio: mocked tests, no live service check.
- Claude/Antigravity adapters: mocked argument/restriction checks, not proof of every account/model/version.
- OpenCode worker: discovery only; execution disabled pending verified confinement. Host examples are not all tested in actual host UIs.
- Vision input is image understanding. No image-generation weights or ComfyUI engine are bundled.
- Vertex AI OAuth, other Google APIs, autonomous task decomposition/model routing, signed updates and arbitrary worker shell/file tools are not implemented.
- Binaries are unsigned. Broader accessibility, security, customer-machine and host-app testing remain open work.

API keys use Windows CurrentUser DPAPI. Prompts, source snapshots, output and history are ordinary profile files. Same-user processes are not isolated; MCP lead labels are not authentication. This application is not an operating-system sandbox. See SECURITY.md and README.md.

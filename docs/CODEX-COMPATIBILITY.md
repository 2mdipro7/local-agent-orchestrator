# Codex worker compatibility

## Setup in 0.4.0

Leave **Download compatible Codex worker runtime** selected in the installer,
or choose **Diagnostics → Set up Codex worker runtime** afterward. The download
is about 129 MB and uses about 383 MB for the executable. Existing Codex sign-in
is required; setup does not sign you in or alter Codex Desktop.

The app keeps the supported runtime under the current user's LocalAgentOrchestrator
application-data folder. Discovery never downloads a runtime. It prefers the
verified runtime for automatic or Windows Store paths, while preserving custom
executable choices. The binary and vendor notices are hash-checked; execution
holds a verified Windows read handle to prevent binary writes or replacement.

If download or verification fails, Diagnostics shows the next step. Other
providers and host connections still work. Runtime versions only change in an
Orchestrator release after compatibility review; a Desktop update does not
silently expand the supported worker versions.

## Verification record

Checked on 29 November 2026 against the installed Windows app-server reporting
`codex-cli 0.171.0-alpha.13.2` and a separately downloaded official
`codex-cli 0.169.0-alpha.11.1` worker executable.

## Execution status

`agenthub.codex_worker.SUPPORTED_VERSIONS` is the execution compatibility contract.
It currently contains only `codex-cli 0.169.0-alpha.11.1`. Model discovery and
sign-in checks do not add a version to that contract. A newer Codex app can still
lead an orchestration session when its response-only worker adapter is unavailable.

The 0.171 worker remains blocked before server discovery or inference. The error
links here because the missing requirement is effective capability verification,
not an absent sign-in or an incorrect model name. A verified side-by-side 0.169
worker can keep worker execution independent of Desktop updates, as described
below. No global settings or credentials were changed, and no API fallback was used.

## Verified side-by-side worker

Known local provider locations contained only the current Desktop executable.
The official [OpenAI release](https://github.com/openai/codex/releases/tag/rust-v0.169.0-alpha.11.1)
publishes the Windows x64 CLI archive
`codex-x86_64-pc-windows-msvc.exe.tar.gz`. The archive was downloaded directly from
that release, verified against its GitHub-published SHA-256 digest, and extracted
without running an installer. The release asset contains one executable. Both
archive and executable hashes matched the corresponding official release digests:

| Artifact | SHA-256 |
| --- | --- |
| Archive, 129,482,865 bytes | `b6bba2d00616086206da4a3316891b89eda673f8b5642fbe3b08f5c46c6a1a9a` |
| Executable, 382,514,992 bytes | `a473edef0d52c4ffa067060ddd48a3d85720a3256cbd0510aab71d406f3af744` |

The executable reported the exact supported CLI version. Windows Authenticode
validation returned `Valid`, with signer `OpenAI OpCo, LLC`. The official tag's
Apache-2.0 `LICENSE` and `NOTICE` were saved alongside it.

One bounded test used the unchanged restricted worker adapter and the existing
CLI sign-in. The cached request model `gpt-6.1-sol` was also listed by the signed-in
CLI. A 656-character synthetic prompt requested only the JSON sum of 17 and 25.
The adapter returned exactly `{"sum":42}` in 11.862 seconds, under a 90-second
generation timeout. The disposable workspace was empty before and after, and a
subsequent check found zero surviving processes for that executable. No retry,
API-key fallback, Desktop replacement, or direct profile/configuration edit was
used. Owner hooks and host policy were retained; ordinary CLI-maintained host
state was not independently audited. Provider-observed generation model and
billing identity remain unverified.

Artifacts are in `../lao-release-qa/codex-runtime-check/`:
`provenance.json`, `LICENSE`, `NOTICE`, `run_canary.py`, `canary-prompt.txt`,
`canary-result.json`, `postflight.json`, and `security-check.json`. The verified
executable is `codex.exe` in that directory. The archive and binary are QA
artifacts outside the repository and are not automatically included in a product
package. Provider-path integration is a separate step; this check did not alter
the configured provider executable.

This allows a current Desktop installation and a separately selected supported
worker runtime. Production acquisition should retain exact version/hash checks
and vendor license/notices, use a runtime location independent of Desktop's
versioned install directory, and keep security review in the update lifecycle.
It must not silently accept a newer worker version merely because Desktop updated.
Shipping the uncompressed binary would add approximately 383 MB to a package;
download and extraction add approximately 129 MB and 383 MB respectively.

The inspected [public security advisory](https://github.com/openai/codex/security/advisories/GHSA-w5fx-fh39-j5rw)
describes a high-severity sandbox path issue affecting CLI 0.2.0 through 0.38.0,
patched in 0.39.0. Its stated range excludes this runtime. The selected release's
body contains no detailed security notes. This limited review does not establish
absence of other vulnerabilities or a complete security comparison with 0.171;
the selected runtime remains a prerelease subject to review.

## Managed runtime provisioning API

`agenthub.codex_runtime` provides an explicit, standard-library-only acquisition
path for ordinary Windows x64 installations. Its default directory is:

```text
%LOCALAPPDATA%/LocalAgentOrchestrator/runtimes/codex/0.169.0-alpha.11.1/
```

The runtime directory contains `codex.exe`, `LICENSE`, and `NOTICE`. Acquisition
uses only the pinned official archive and exact-tag notice URLs documented above.
The archive is bounded to 140 MiB, the executable to 400 MiB, and each notice to
64 KiB. It checks exact archive size/hash, the explicit regular-file tar member,
executable size/hash, and both notice hashes. It never runs an installer or the
downloaded executable. Redirects must remain on approved official HTTPS hosts.
Network reads have a 15-second inactivity timeout and a five-minute aggregate
download budget checked between reads.

Public contracts:

- `managed_codex_executable()` returns an absolute verified executable string or
  `None`. It checks the executable and both notices, hashes their current bytes
  on every call, and never downloads, executes, or creates directories.
- `provision_codex_runtime(progress=None)` explicitly downloads/stages/publishes
  the runtime. The optional progress callback receives stage strings. The safe
  report has `ok`, `status` (`installed`, `reused`, or `error`), `version`,
  `executable`, `error`, and `warnings`. A complete verified existing runtime is
  reused without network access. Failures before publication leave existing files
  in place. Publication uses same-volume directory renames and rollback; no
  recursive user-directory deletion is performed. Unexpected files in an old
  directory are preserved and reported as `preserved_previous_runtime`.
- `verified_runtime(executable)` is a context manager for execution callers. A
  managed runtime is hashed while a read-only Windows handle is held with only
  read sharing; writes and replacement are denied until the context exits.
  Notice/path checks also apply. Verification/locking failures raise a sanitized
  `RuntimeError`; exceptions from the caller propagate unchanged. Explicit custom
  executable paths pass through unchanged and remain subject to the worker
  adapter's separate version/tool restrictions.

The private `_destination` override on these functions is reserved for synthetic
tests. Production callers omit it. Root/home, relative override paths, existing
symlinks/reparse points, and hardlinked target files are rejected through the
shared `fileio` checks. This does not claim isolation from all other same-user
processes. An interrupted process can leave a provisioning lock or preserved old
directory; the API reports an active/stale lock rather than deleting it blindly.
If the operating system prevents rollback or cleanup, retained artifacts are
reported for recovery.

Installation or a deliberate GUI action can call provisioning in a background
worker, then inspect the structured report. Read-only provider discovery must
call only `managed_codex_executable()`. For execution, retain the guard around the
entire existing adapter call:

```python
with verified_runtime(executable) as stable_executable:
    result = codex_worker.generate(stable_executable, model, prompt, output_dir)
```

Synthetic provisioning, tampering, archive traversal/link rejection, bounded
downloads, rollback, path safety, and reuse checks are in
`tests/test_codex_runtime.py`. The Windows held-handle test independently attempts
replacement and write-open while the guard is active and confirms both are
denied. No second real download or inference was used to test this module.
`python -m unittest tests.test_codex_runtime tests.test_codex_worker -v` passes
34 tests: 20 provisioning/guard checks and 14 worker-adapter regressions, with the
Windows share-mode test executed rather than skipped on the checked machine.

## What was verified

The installed executable generated its experimental RPC schemas locally. An
initial read-only preflight with the existing child restrictions reported:

- A ChatGPT account and the exact cached request model `gpt-6.1-sol` at thread start.
- Read-only sandbox with network disabled, and no selected environments.
- Four MCP inventory entries, all disabled, with zero tools and no next page.

That initial preflight was captured in session tool output, not a saved transcript.
It established startup behavior only; it sent no inference turn and did not prove
provider-observed generation identity or billing identity.

A second preflight added the 0.171 core utility and feature restrictions. Its
sanitized result is saved in `../lao-release-qa/codex171-preflight.json`. It verified
35 requested feature flags as false, cloud skills disabled, web search disabled,
and a narrowed single-model catalog. The catalog selected direct tool mode,
disabled shell, no patch tool, no experimental tools, and no search tool.

The second preflight stopped at configuration verification, before starting a
thread or sending an inference turn. Its child was stopped. A subsequent process
check found no matching preflight child.

## Exact unresolved requirement

The newer source separates utility tools from feature flags. Its configuration
resolver defaults `experimental_request_user_input` to enabled when its setting is
absent; `update_plan` defaults to disabled. The tool registry consults those
resolved settings separately from the shell, MCP, and model catalog restrictions.

The preflight explicitly supplied both of these child-only overrides:

```toml
tools.update_plan.enabled = false
tools.experimental_request_user_input.enabled = false
```

However, the installed `config/read` response returned:

```json
{"tools":{"web_search":null}}
```

Its generated `ConfigReadResponse` schema defines `ToolsV2` with only
`web_search`; it does not expose the effective state of either utility tool. The
installed thread response likewise does not enumerate the complete model tool
registry. An accepted configuration argument is insufficient evidence that the
effective utility tool surface is empty.

The release source also defines an internal startup ceiling,
`ToolPolicy.allowed_tools`, where an empty list permits no tools. Its documented
entry point is host `ExtensionDataInit`. The inspected installed CLI help and RPC
schemas do not expose that entry point to this stdio adapter. This is a specific
verification gap, not a claim that compatibility can never be implemented.

Allowing 0.171 requires a verified preexecution mechanism that exposes or enforces
the complete empty tool surface, while retaining owner hooks and managed policy.
After that mechanism is available, add negative capability and protocol tests,
then run a bounded synthetic response canary. A model saying it used no tools or a
successful arithmetic reply alone does not close this gap. The skipped-canary
record is `../lao-release-qa/codex171-canary.json`; inference turns sent: zero.

## Source and test evidence

The evidence manifest, copied installed schemas, and inspected release-tag source
are in `../lao-release-qa/codex171-evidence-manifest.json`,
`../lao-release-qa/codex171-schemas/`, and
`../lao-release-qa/codex171-source/`. The manifest records SHA-256 hashes. Source
at a matching version tag is evidence about that source; it is not a cryptographic
attestation of the installed binary's build.

Relevant official release-tag sources:

- [Core tool registry](https://github.com/openai/codex/blob/rust-v0.171.0-alpha.13.2/codex-rs/core/src/tools/spec_plan.rs)
- [Configuration resolution](https://github.com/openai/codex/blob/rust-v0.171.0-alpha.13.2/codex-rs/core/src/config/mod.rs)
- [Startup tool policy](https://github.com/openai/codex/blob/rust-v0.171.0-alpha.13.2/codex-rs/ext/extension-api/src/tool_policy.rs)
- [App-server extension contributors](https://github.com/openai/codex/blob/rust-v0.171.0-alpha.13.2/codex-rs/app-server/src/extensions.rs)

`python -m unittest tests.test_codex_worker -v` passes 14 tests. These preserve the
0.169 success path and cover unsupported versions, model mismatch, forbidden tool
events, unexpected server requests, incomplete/enabled/tool-bearing MCP inventory,
sanitized errors, deadline/cancellation cleanup, and child-only startup restrictions.
They are mocked regression tests, not a new live verification of 0.169 or 0.171
generation. Their saved summary is `../lao-release-qa/codex-worker-tests.json`.

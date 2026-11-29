# Diagnostics, recommendations and measurements

Use Diagnostics to distinguish an installed executable, a model listing, a
supported worker adapter and historical execution. A version or listing does
not verify current sign-in, quota or billing. Version checks have a four-second
limit; discovery runs outside the UI and MCP status request loop.

The `recommend_workers` tool filters enabled providers by task kind, requested
capabilities, local-only privacy and explicit inclusion of cloud candidates.
It returns advice, never a submitted task or new authorization. CLI workers are
response-only; requesting shell, browser, editing or further delegation produces
no eligible worker. The UI currently recommends text workers.

Ranking uses the last 30 days of same-model, same-profile work under matching
provider settings and known executable metadata. Five comparable observations
are required. Reliability uses accepted jobs divided by terminal jobs, followed
by completion rate. Speed uses median execution time of accepted successful
jobs. Cost uses provider-reported USD across terminal jobs per accepted result,
requires complete cost coverage and at least five accepted jobs, and does not
mix currencies. Insufficient evidence is sorted by name, not claimed quality.
These are user-reviewed observations, not controlled intelligence benchmarks.

Choose `task_profile` from general, writing, coding, extraction or review. Mark
test work with `purpose=verification` or `benchmark`; it is excluded from rankings
and ordinary-work summaries. Legacy work without a profile remains visible but
does not establish profile-specific performance. History reads are bounded to
5,000 records, prioritizing ordinary work; truncation is disclosed.

Queue time is creation to execution start. Execution time is start to completion.
Older jobs missing a start time have no queue/execution split. Time to review is
elapsed waiting time, not human effort. Enter actual `review_minutes` separately
if measured. Use `revision_of` to link a follow-up to a terminal job in the same
workspace and lead audit label. Labels are not authenticated identities.

Missing prices, review effort and usage are unknown, never zero. Reported costs
are not billing invoices. Different tasks, selected reviews, account changes and
small samples limit comparisons. The app does not claim time saved.

Ollama discovery inspects remote-model metadata and submission checks `/api/show`
before transmitting a prompt. This catches cloud aliases beyond name suffixes.
Loopback redirects and ambient proxies are blocked. A local endpoint remains a
trusted service on your PC; the orchestrator cannot prove how arbitrary third-party
server software handles data. See the [official Ollama API types](https://github.com/ollama/ollama/blob/main/api/types.go)
for the remote model fields.

`preview_skills` returns metadata matches and reasons without model execution.
Complete budget, source integrity and policy checks happen at submission. Skill
matching is a vocabulary heuristic, not a semantic guarantee. Inspect duplicate
name warnings or explicitly assign the desired skill when sources differ.

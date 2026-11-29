# Shared skills

Any connected MCP lead uses the same local skill library. Task submission automatically matches relevant installed skills and includes their guidance, so the lead does not need to name skills each time. The lead still chooses the task, model and review criteria.

## Library locations

The central library is `%LOCALAPPDATA%\LocalAgentOrchestrator\data\skills`. Create one folder per skill, containing a UTF-8 `SKILL.md` file. A minimal skill looks like this:

```markdown
---
name: clear-project-update
description: Write a short project update from supplied facts.
---

Lead with the current result. Separate completed work from planned work.
Include a next action only when the supplied facts identify one.
Do not invent progress, deadlines or promises.
```

With host discovery enabled, the app also searches:

- `%USERPROFILE%\.codex\skills` and `.codex\plugins\cache`. A configured `CODEX_HOME` replaces `.codex`.
- `%USERPROFILE%\.claude\skills` and `.claude\plugins\cache`.
- `%USERPROFILE%\.agents\skills`.

Use **Skills → Add skill folder** for another local library. **Remove custom folders** removes these search locations from settings; it does not delete their files. Turning off host discovery leaves the central library and custom locations available. Existing host skills are read in place, not copied into the application or uploaded by discovery.

Discovery has depth, file-count and time limits, and a 60-second cache. The catalog reports a truncated scan when a limit is reached. Files must be UTF-8 text and at most 32,000 bytes; each task can explicitly select up to eight skill files, including references. If a skill is missing, add its smaller containing library explicitly. Duplicate names retain distinct IDs for explicit selection; automatic matching deduplicates matching names or identical file hashes and records the chosen ID. It does not infer which version is newest.

## Automatic matching

Matching is on by default for all leads and providers. It uses the task prompt and the installed skill's name and description, without a model request, remote embedding service, personal-name rules or hardcoded skill catalog. Attached source bodies, filenames and skill bodies do not influence ranking. Describe the actual task clearly: for example, an audit of keyboard navigation and screen-reader labels can match an accessibility checklist without naming it.

The matcher requires multiple meaningful shared terms, or an exact specific one-word skill name. It filters common scaffolding and simple negative clauses, prefers name matches and distinguishing vocabulary, and breaks ties by stable skill ID. Candidates scoring below 65% of the strongest match are excluded to reduce weak incidental matches. It includes at most three whole skills within the complete 8,000-character budget. No matching candidate means no skill is added. This is conservative vocabulary matching, not semantic reasoning: synonyms, complex negations, conflicting guidance and ambiguous tasks can still need lead intervention. In particular, a specialist skill can overlap a generic task; the lead must verify its applicability.

Set `auto_skills=false` in `submit_task`, or turn off **Automatically apply relevant shared skills to tasks** in the desktop Skills tab. The saved `auto_skills` setting is the default when the task parameter is omitted. Nonempty explicit `skill_ids` override automatic matching entirely, even if automatic matching is enabled. Model connection tests never add automatic skills.

`agents/openai.yaml` with a conventional `policy` block containing `allow_implicit_invocation: false`, or frontmatter `disable-model-invocation: true`, makes a skill explicit-only. Missing policy allows matching. Unsupported or malformed policy forms are explicit-only; the application does not evaluate YAML aliases, constructors or scripts. These file policies govern shared matching; host-specific UI enablement settings are not imported. Remove unwanted libraries from the configured roots or disable host discovery if their cached skills should not be considered.

Every task records `skill_selection`: mode, matching reasons, scores, chosen hashes, scan limitations and up to 32 skipped candidates. Automatic files changed since discovery, unreadable/unsafe paths, restricted policies or common credential patterns are skipped. Size skips are identified separately. Refresh discovery after editing a skill. Secret-pattern detection is best effort, not proof that skill text contains no private data.

## Lead workflow

1. Submit a specific bounded task with acceptance criteria and the usual provider authorization. Omit `skill_ids` to use automatic matching.
2. Inspect the returned `skill_selection` record for matching decisions and skips.
3. For an exact override, use `list_skills` and `read_skill`, then submit `skill_ids: ["<returned ID>"]`. Use `next_offset` for pages and `refresh=true` to rescan.
4. Inspect the worker output and the job's `skills` metadata. Use `read_artifact` with each recorded `artifact` path to read the exact assigned snapshot.
5. Record a review against the task requirements and the relevant skill instructions. A successful worker run is not an accepted result.

Only assigned skills enter the worker prompt, whether matched automatically or explicitly selected. Assignment is implemented inside the orchestrator, so it works even when the lead does not call the skill tools first. It does not change a host application's native skill menu or guarantee that the model follows every instruction correctly. Review remains necessary.

## Referenced documents

`read_skill` accepts an optional `resource` for a relative text document referenced by `SKILL.md`. To include that document in a worker assignment, use `skill_resources: [{"skill_id": "<returned ID>", "relative_path": "references/checklist.md"}]` alongside the skill ID.

Resources must stay inside that skill's folder. Supported text extensions are `.md`, `.mdx`, `.rst` and `.txt`. External paths, linked folders, credentials, binary attachments and executable scripts are excluded. Reading a reference does not execute anything or authorize a tool mentioned in it.

## Assignment and privacy

The job freezes the files at submission time and records their hashes. A preview can become outdated if a file changes before submission; review the job snapshot when the exact version matters. Saved snapshots remain with local job history.

The complete prompt, including skills, referenced text, guardrails and task sources, must fit within 8,000 characters. An oversized automatic candidate is skipped and reported; an oversized task or explicit assignment fails before a worker starts. No skill is truncated or summarized. Select fewer skills or create a shorter, task-specific skill when necessary.

Worker capabilities do not change. A skill cannot grant commands, project edits, external actions, subdelegation or self-approval. Native provider skill and hook loading remains disabled in the response-only adapters. Unsupported requirements must be reported to the lead.

Cloud assignments transmit selected skill text along with the task. Unselected skill bodies stay local during worker submission. Skill instructions must not contain secrets; local job files have the same Windows-user accessibility as other task records. Private libraries are not included in the public repository or release packages.

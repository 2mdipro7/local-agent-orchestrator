# Customer case study workflow kit

A reusable skill for turning source notes into a draft and checking its claims.
Copy this folder into your host's skill directory or the Orchestrator's shared
skill folder. Preview automatic matches with a case-study request, or assign it
explicitly. It works with any user's source notes; no personal skills are bundled.

For a local demonstration, run `benchmark_case_study.py` from the repository with
`--allow-cloud --output <new-evidence-directory>`. It uses synthetic notes and
existing CLI sign-ins. One Claude baseline is compared with an Antigravity draft
and a Claude fact check. This is a small feasibility experiment, not a benchmark
of which model is best. It does not contact customers or publish anything.

Use the same acceptance rubric for both paths:

- Every factual claim is supported by the notes.
- Metrics retain their period, scope and baseline.
- Calculations are accurate and assumptions explicit.
- No invented quotations, revenue or causal claims.
- The draft is readable for the intended audience.
- Missing evidence and required publication approval remain visible.

Before offering a paid workflow, test with consenting users, measure revision
and review effort, and validate the marketplace's format, license and payout
requirements. A skill package does not install or replace the Windows app.

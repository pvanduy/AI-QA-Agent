---
name: "validate-bug"
description: "Use when the user types /validate-bug MART-xxxx [...] to retest/verify one or more Jira bugs on a2zflow."
---

# /validate-bug

Syntax: `/validate-bug MART-xxxx [MART-yyyy ...]`

Shortcut for skill `verify-bug-jira`. For each key, run the full `verify-bug-jira` flow (read ticket, retest, capture evidence, draft Jira comment). Never post to Jira before the user approves.

## Model (save tokens)

- **1 key:** main session does it, no subagent.
- **≥ 2 keys:** main session reads all tickets first (`verify-bug-jira` §1). Retest + evidence per key goes to one `Agent` subagent with `model: "sonnet"`, run sequentially (shared Chrome). Self-contained brief: key, environment, Steps to Reproduce, Expected, clarifying comments, retest checklist (§2), screenshot save path; tell it to follow `verify-bug-jira` §3–§5, not write to Jira, not ask the user. Return compactly: `{key, result: Fixed|Not fixed|Blocked, observed, evidence_paths}`.
- Main session drafts the Jira comments (§6) and the summary table.

Multiple keys → process one by one, then send one summary table: key, result (Fixed / Not fixed / Blocked), evidence link, drafted comment.

Reply to the user in Vietnamese.

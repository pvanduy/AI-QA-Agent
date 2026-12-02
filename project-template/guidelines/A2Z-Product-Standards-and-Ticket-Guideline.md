# ATHENA HUB | Product Standards & Ticket Writing Guideline v1.0

---

## Table of Contents

- [PART A — PLATFORM STANDARDS](#part-a--platform-standards)
  - [1. Node Structure](#-1-node-structure)
  - [2. Validation Standards](#-2-validation-standards)
  - [3. Error Message Standards](#-3-error-message-standards)
  - [4. Execution Standards](#-4-execution-standards)
  - [5. Output Payload Standards](#-5-output-payload-standards)
  - [6. Out of Scope Standards](#-6-out-of-scope-standards)
- [PART B — TICKET WRITING GUIDE](#part-b--ticket-writing-guide)
  - [7. How to Use These Standards](#-7-how-to-use-these-standards)
  - [8. Ticket Header Template](#-8-ticket-header-template)
  - [9. Epic Summary Fields](#-9-epic-summary-fields)
  - [10. Bug Structure Template](#-10-bug-structure-template)
  - [11. Epic/User Story/Task Structure (BA Style)](#-11-epicuser-storytask-structure-ba-style)
  - [12. Acceptance Criteria (AC) Format](#-12-acceptance-criteria-ac-format)
  - [13. Story 1: Fixed Template](#-13-story-1-fixed-template)
  - [14. Error Handling Story: Fixed Template](#-14-error-handling-story-fixed-template)
  - [15. Dependencies & Out of Scope Templates](#-15-dependencies--out-of-scope-templates)
  - [16. Full Ticket Skeleton (Copy-Paste Ready)](#-16-full-ticket-skeleton-copy-paste-ready)
- [PART C — JIRA WORKFLOW & TICKET OWNERSHIP](#part-c--jira-workflow--ticket-ownership)
  - [17. Jira Workflow Overview](#-17-jira-workflow-overview)
  - [18. Swimlane Diagram](#-18-swimlane-diagram)
  - [19. Ticket Ownership & Watch Rule](#-19-ticket-ownership--watch-rule)

---

# PART A — PLATFORM STANDARDS

## § 1 Node Structure

Every node in Athena Hub follows a 4-step structure:

| Step | Name | Purpose |
|------|------|---------|
| 1 | **Connect** | Select provider account (OAuth) |
| 2 | **Configure** | Set the action's main parameters |
| 3 | **Advanced** | Optional settings (rename node, skip output, etc.) |
| 4 | **Test** | Run a live test and show output |

### 1.1 Connect Step

- Always the first step in every node
- User selects or connects an OAuth account
- "Account *" field is required — cannot proceed without it
- "Action *" dropdown is pre-selected with the node's action name and cannot be changed

### 1.2 Configure Step

- Core fields for the action (e.g., folder, file, model, prompt)
- Required fields marked with asterisk (*)
- Validation triggers on "Continue" click

### 1.3 Advanced Step

Fields available in every node:

| Field | Description |
|-------|-------------|
| Node Name | Custom label (default: "[Service] - [Action]") |
| Skip Output | Boolean — if true, this node's output is excluded from the workflow's final output |

### 1.4 Test Step

- Executes the action with real data
- Displays output payload or error message
- Payload follows the Output Payload Standards (§ 5)

---

## § 2 Validation Standards

### 2.1 General Rules

- Validation runs when the user clicks "Continue" on each step
- If any required field is empty or invalid, the "Continue" button is disabled
- Validation error appears inline below the field
- Error format: `"[Field Name] is required."` or `"Invalid [field type]. Please enter a valid [field type]."`

### 2.2 Text Field

- Required fields cannot be empty or whitespace-only
- Trim leading/trailing whitespace before validation
- Validation error: `"[Field Name] is required."`

### 2.3 Email Field

- Must match standard email format: `local@domain.tld`
- Validation error: `"Invalid email address. Please enter a valid email."`

### 2.4 URL Field

- Must start with `http://` or `https://`
- Must contain a valid domain
- Validation error: `"Invalid URL. Please enter a valid URL starting with http:// or https://."`

### 2.5 Number Field

- Must be a valid number (integer or decimal)
- Respect min/max constraints if defined
- Validation error: `"[Field Name] must be a number."` or `"[Field Name] must be between [min] and [max]."`

### 2.6 Date/Time Field

- Must follow ISO 8601 format or the format specified by the API
- Validation error: `"Invalid date format. Expected: YYYY-MM-DD."` or appropriate format

### 2.7 File Name Field

- Must not contain invalid characters: `\ / : * ? " < > |`
- Must not be empty
- Validation error: `"File name contains invalid characters."` or `"File name is required."`

### 2.8 Dropdown / Select Field

- Required dropdowns must have a selection (not "Select..." placeholder)
- Validation error: `"[Field Name] is required."`

### 2.9 Range / Limit Field

- If the field has a minimum and maximum, the value must be within range
- If the field has a step, the value must be a valid step increment
- Validation error: `"[Field Name] must be between [min] and [max]."`

### 2.10 UI Labels

- All field labels use Title Case (e.g., "Folder Name", "Output Format")
- Required fields are marked with an asterisk: `Field Name *`
- Help text below the field uses sentence case

### 2.11 Binary File Validation

- If a file field expects a specific type (PDF, image, etc.), validate the MIME type
- Max file size is defined per action/API
- Validation error: `"Unsupported file type. Expected: [types]."` or `"File size exceeds the maximum of [limit]."`

### 2.12 Node Naming Convention

Default node name format: `[Service] - [Action Name]`

Examples:
- `Google Drive - Copy File`
- `Google Gemini - Generate Content`
- `Slack - Send Message`

User can override in the Advanced step.

### 2.13 Google Drive Specific

- Folder picker: show folder tree, allow search
- File picker: show file list, allow search, filter by MIME type
- Shared drives: list only drives the connected account has access to
- Validation: resource must exist and account must have required permission

### 2.14 Google Sheets Specific

- Spreadsheet picker: list spreadsheets from Drive
- Sheet tab picker: list tabs within the selected spreadsheet
- Range: validate A1 notation format (e.g., `Sheet1!A1:D10`)
- Validation error: `"Invalid range format. Expected A1 notation (e.g., A1:D10)."`

### 2.15 AI Model Management

- Model dropdown: list models available from the provider's API
- If the model list fails to load: show error and disable "Continue"
- Temperature/Top-P: validate range (typically 0.0–2.0 for temperature, 0.0–1.0 for Top-P)

### 2.16 Execution Log Fields

- Execution ID: auto-generated UUID
- Status: one of `success`, `failed`, `running`, `pending`
- Timestamps: ISO 8601 format in UTC
- Duration: in milliseconds

---

## § 3 Error Message Standards

### 3.1 Format Rules

- Error messages are user-facing — written in plain English
- Structure: `"[What went wrong]. [What to do about it]."`
- No technical jargon (no stack traces, no raw HTTP status codes in the message)
- Include the resource name or identifier when available

### 3.2 Error Categories

| Category | HTTP Code | Template |
|----------|-----------|----------|
| Authentication | 401 | `"Authentication failed. Please reconnect your [service] account."` |
| Permission | 403 | `"Cannot [action]: the connected account does not have [permission level] access to [resource]. Check the sharing settings."` |
| Not Found | 404 | `"[Resource] not found. It may have been deleted or moved."` |
| Rate Limit | 429 | `"[Service] rate limit reached. Retrying with exponential backoff (max 3 attempts)."` |
| Validation | 400 | `"Invalid [field]: [reason]."` |
| Server Error | 500+ | `"[Service] is temporarily unavailable. Please try again later."` |
| Timeout | — | `"Request to [service] timed out after [duration]. Please try again."` |

### 3.3 Error Message Templates

```
Authentication failed. Please reconnect your [service] account.

Cannot [action]: the connected account does not have
    read access to [resource]. Check the sharing settings.

[Resource] not found. It may have been deleted or moved.

[Service] rate limit reached. Retrying with exponential
    backoff (max 3 attempts).

Invalid [field]: [reason].

[Service] is temporarily unavailable. Please try again later.

Request to [service] timed out after [duration]. Please try again.
```

---

## § 4 Execution Standards

### 4.1 Execution States

| State | Description |
|-------|-------------|
| `pending` | Workflow queued, not yet started |
| `running` | Currently executing |
| `success` | Completed without errors |
| `failed` | Completed with an error |

### 4.2 Retry Policy

- Applies to rate-limit (429) and transient server errors (500, 502, 503)
- **Strategy:** Exponential backoff
- **Delays:** 2s → 4s → 8s
- **Max attempts:** 3
- If all retries fail, mark execution as `failed` and surface the error message

### 4.3 Error Handling

- Every node catches errors and surfaces a user-readable message (see § 3)
- Failed nodes do NOT crash the workflow — the workflow continues to the next node unless it depends on the failed node's output
- If a node fails:
  - Log the error with execution ID, node ID, error code, and message
  - Display the error in the Test step or execution log
  - Mark the execution state as `failed`

---

## § 5 Output Payload Standards

### 5.1 Required Fields

Every node output payload includes:

| Field | Type | Description |
|-------|------|-------------|
| `nodeId` | string | Unique node identifier |
| `nodeName` | string | Display name of the node |
| `status` | string | `success` or `failed` |
| `data` | object | The action's output data |
| `error` | object \| null | Error details if `status` is `failed` |
| `executedAt` | string | ISO 8601 timestamp |
| `duration` | number | Execution time in ms |

### 5.2 Naming Conventions

- Field names use camelCase
- Boolean fields prefixed with `is`, `has`, or `can` (e.g., `isPublic`, `hasAttachment`)
- Date fields suffixed with `At` (e.g., `createdAt`, `updatedAt`)
- ID fields suffixed with `Id` (e.g., `fileId`, `folderId`)

### 5.3 Skip Output

- If "Skip Output" is enabled in the Advanced step, the node's output is excluded from the workflow's final aggregated output
- The node still executes and its output is available for downstream nodes to reference
- Skip Output only affects the final output payload

---

## § 6 Out of Scope Standards

### 6.1 Definition

Out of scope items are features, behaviors, or edge cases that are explicitly NOT included in the current ticket's scope. They are documented to prevent scope creep and to track where they will be handled.

### 6.2 Format

```
## Out of Scope
- **[Feature / case]** — [reason it is out of scope / which ticket covers it].
- **[Feature / case]** — [reason].
```

### 6.3 Common Out of Scope Items

| Item | Example |
|------|---------|
| Related operations in other nodes | "Copying a file — handled by Duplicate File action." |
| API capabilities not exposed in the UI | "allowFileDiscovery: true — not exposed in current UI." |
| Batch / bulk operations | "Moving multiple files at once — single item only." |
| Reverse / undo operations | "Rollback — run Move File again to reverse." |
| Edge cases deferred to a later phase | "Partial range export — deferred to Phase 2." |
| Third-party dependencies out of scope | "PDF password protection — not supported by the API." |

---

# PART B — TICKET WRITING GUIDE

## § 7 How to Use These Standards

1. **Before writing a ticket:** Read Part A to understand the platform's standard behaviors
2. **When writing a ticket:** Use the templates in Part B; replace all `[bracketed placeholders]`
3. **Reference the standards:** In each ticket, link to the relevant sections (e.g., "Per § 2 Validation, § 3 Error Messages")
4. **Don't duplicate:** If a behavior is already defined in the standards, reference it instead of rewriting it

---

## § 8 Ticket Header Template

Every ticket (Epic) starts with this header block:

```
# User Stories: [Platform] – [Action Name]
**Last updated:** YYYY-MM-DD
**Reference:** [API name] — [endpoint 1 (METHOD)], [endpoint 2 (METHOD)]
**Related Standard:** Product Standards & Ticket Guide v1.0
                      (§ 2 Validation, § 3 Error Messages, § 4 Execution)
**UI verified:** [Screenshot reference or "Pending UI confirmation"]
```

---

## § 9 Epic Summary Fields

| Field | Required | Description |
|-------|----------|-------------|
| Epic Name | Yes | `[Platform] - [Action Name]` |
| Goal | Yes | 1–2 sentences. Who can do what and why. |
| Context | Yes | Technical approach — API endpoints, call sequence, key differences from similar actions. |

---

## § 10 Bug Structure Template

### 10.1 Bug Template

**Title format:** `[Environment][Feature/Function][Short Issue Summary]`

**Example:** `[STG][Generate Content] Prompt field accepts empty whitespace without validation`

```
Description:** [Short description of the bug and which function it affects]
---
Steps to reproduce:
1. [Step 1]
2. [Step 2]
3. [Step 3]
4. Observe result
---
Actual result:
- [Describe exactly what happens — include error message if any]
----
Evidence:
- [Attach screenshot / video / console log]
----
Expected result:
- [Describe expected result per AC — reference AC ID if available,
   e.g., "Per AC.05 Story 1, validation error 'Model is required.'
   should be displayed"]
----
Additional info:
Sprint: [Current sprint]
Parent/Epic: [Epic key — e.g., MART-1828 – Google Gemini – Action – Generate Content]
Assign to: @[Developer responsible]
Reporter: @[QA reporter]
----
Note (nice to have):
- [Additional context, edge case, or special conditions]
```

### 10.2 Bug Example

```
Title: [STG][Generate Content] Model dropdown allows saving without selecting a model

Description: When user creates a node Generate Content without selecting a
Model, the system does not show a validation error and allows saving the node,
leading to failure when running the workflow.

Steps to reproduce:
B1: Open Workflow Builder → add node Google Gemini – Generate Content
B2: Enter Prompt (e.g., "Summarize this text")
B3: Leave Model field empty (no value selected)
B4: Click Save
B5: Observe result

Actual result:
- Node saved successfully without validation error
- When running workflow, node fails with error: "model" is required but was not provided

Evidence:
- Screenshot: [attach screenshot of node saved without model]
- Console log: [attach error log from execution]
```

---

## § 11 Epic/User Story/Task Structure (BA Style)

Each ticket contains multiple stories. Follow the standard story order below.

> **Note:** Story count varies per action. Add or remove stories based on the actual scope. Never skip Story 1 or the error-handling story.

### Standard Story Order

| # | Story Name | Required | Notes |
|---|-----------|----------|-------|
| 1 | Connect account and select action | Yes | Always first. Full English. Same template across all nodes. |
| 2 | [Core action story] | Yes | Main happy path — the primary thing this node does. |
| 3 | [Identify target resource] | Yes | How the user identifies the file, folder, sheet, etc. |
| 4 | [Configure output or destination] | If applicable | Name, destination folder, output format, etc. |
| 5 | [Handle errors] | Yes | Always last. Auth errors, permission errors, rate limit. |

### Per-Story Fields

| Field | Required | Format |
|-------|----------|--------|
| Story title | Yes | English. Verb phrase (e.g., "Connect account and select action") |
| Story sentence | Yes | "As a [role], I want [action], so that [outcome]." |
| Priority | Yes | Must-have / Should-have / Nice-to-have |
| AC block(s) | Yes | See § 12 AC format |
| Edge Cases | Yes | Bullet list. "What happens when X?" format. |
| Notes | If needed | Technical clarification, known bugs, API limitations |

### Priority Definitions

| Priority | Definition |
|----------|-----------|
| **Must-have** | Core functionality. Ticket cannot ship without it. |
| **Should-have** | Important but not blocking. Ship in same or next sprint. |
| **Nice-to-have** | Enhancement. Defer if time-constrained. |

---

## § 12 Acceptance Criteria (AC) Format

### 12.1 Structure Rules

- Each AC has a unique ID: AC.01, AC.02, ... in sequence per story
- AC ID + one-line title on the same line (English)
- Given / When / Then / And — each keyword on its own new line
- No punctuation at the end of the last line; other lines end with no punctuation (or a comma if part of a list)
- And is used to chain additional conditions or outcomes after Given, When, or Then
- Do not write all conditions inline — each line = one condition

### 12.2 Given / When / Then Guidance

| Keyword | Purpose | Tip |
|---------|---------|-----|
| **Given** | Pre-condition / context that must be true | Start with the state of the system or user |
| **When** | The action or trigger | One action per When — if two actions, split into two ACs |
| **Then** | The expected outcome | Describe observable result, not internal logic |
| **And** | Additional condition or outcome (chain) | Use sparingly — if too many Ands, split the AC |

### 12.3 AC Template

```
AC.NN. [One-line summary in English]
Given [pre-condition]
And [additional pre-condition if needed]
When [trigger / action]
Then [expected outcome]
And [additional outcome]
```

### 12.4 Rendered Example

```
AC.01. Account * is required — cannot continue if not selected
Given the Connect step is open
When the "Account *" field has no account selected
Then the "Continue" button is disabled
And if the user clicks "Continue", a validation error is shown: "Account is required."
```

### 12.5 AC with Table (for multi-option fields)

When an AC covers multiple options (e.g., a dropdown), embed a table inside the AC body:

```
AC.NN. [Title]
Given [pre-condition]
When user opens the dropdown
Then system displays the following options:
| UI Label | API value | Description |
| Option A | value_a   | What it does |
| Option B | value_b   | What it does |
```

### 12.6 Validation AC Rules

For any required field validation AC, always follow this pattern from § 2:

- Use a separate AC per field (do not combine multiple fields in one AC)
- Title format: `"[Field Name] * is required — cannot continue if empty"`
- Apply the correct error message template from § 3.3

### 12.7 Error Handling AC Rules

Error handling ACs must align with § 3 and § 4:

- One AC per error type (auth, permission, not-found, rate-limit, etc.)
- Use the exact error message templates from § 3.3 — do not paraphrase
- Include retry behaviour in the rate-limit AC per the retry policy in § 4.2

---

## § 13 Story 1: Fixed Template

Story 1 is identical across all nodes. Copy-paste this block into every ticket and replace `[Action Name]` only.

```markdown
### Story 1: Connect account and select action
**Story:** As an automation workflow builder, I want to
connect an account and confirm
            the action type, so that the [Action Name] action
runs under the correct
            authenticated identity.
**Priority:** Must-have
**Acceptance Criteria:**

AC.01. Account * is required — cannot continue if not selected
Given the Connect step is open
When the "Account *" field has no account selected
Then the "Continue" button is disabled
And if the user clicks "Continue", a validation error is
shown: "Account is required."

AC.02. User selects or connects an account via the "Select" button
Given the user clicks the "Select" button
Then the system displays a list of already-connected accounts
And the user can select an account from the list
And if no account exists, the system redirects to the OAuth
flow to connect a new one

AC.03. Selected account displays name and email for confirmation
Given the user has selected an account
Then the "Account" field displays the account name and email
    (e.g., Nguyen (nguyennnp@company.io))
And the user can switch accounts by clicking "Select" again

AC.04. Action * displays "[Action Name]" as pre-selected value
Given the user is configuring this node
When the user views the "Action *" field
Then the dropdown shows "[Action Name]" already pre-selected
And the value cannot be changed within this action's context
```

---

## § 14 Error Handling Story: Fixed Template

The error handling story is always the last story in a ticket. Adapt the AC list to include only the error types relevant to this node. Error messages must follow § 3.

```markdown
### Story [N]: Handle authentication and permission errors
**Story:** As an automation workflow builder, I want clear
and actionable error messages
            when issues occur, so that I can quickly identify
and resolve the root cause.
**Priority:** Must-have
**Acceptance Criteria:**

AC.01. OAuth token expired or revoked
Given the connected account's OAuth token has expired or been revoked
When the action attempts to execute
Then the action fails with: "Authentication failed. Please
reconnect your [service] account."
And the workflow execution is marked as failed

AC.02. Insufficient read permission on source resource
Given the connected account does not have read access to the source resource
When the action runs
Then the API returns HTTP 403
And the action surfaces: "Cannot [action]: the connected account does not have
    read access to [resource]. Check the sharing settings."
And the resource ID and account email are included in the error detail

AC.03. Resource not found
Given the resource ID does not exist or has been deleted
When the action runs
Then the API returns HTTP 404
And the action surfaces: "[Resource] not found. It may have been deleted or moved."
And the workflow execution is marked as failed

AC.04. Rate limit exceeded — automatic retry with exponential backoff
Given the API returns HTTP 429 or rate limit error
When the error occurs
Then the action surfaces: "[Service] rate limit reached.
Retrying with exponential
    backoff (max 3 attempts)."
And if all retries fail, the workflow execution is marked as failed

**Edge Cases:**
- Service account email included in error detail
```

---

## § 15 Dependencies & Out of Scope Templates

### 15.1 Dependencies Template

The Dependencies section appears after all stories. It documents both inter-story dependencies and external technical requirements.

```markdown
## Dependencies
**Between Stories:**
- Story [N] ([Name]) must complete before Story [M] ([Name]) can run.
- Story [N] depends on the output of Story [M] to obtain [specific value].
- Story [N] (Error Handling) is a cross-cutting concern that applies to all other stories.

**External Dependencies:**
- **[Service] API** — [endpoint 1] ([method]), [endpoint 2] ([method])
- **OAuth 2.0** — requires scope: [scope string]
- **Connected Account** — must have [minimum permission level] on [resource]
- **[Other dependency]** — [description]
```

### 15.2 Out of Scope Template

The Out of Scope section is mandatory in every ticket. See § 6 for full guidance.

```markdown
## Out of Scope
- **[Feature / case]** — [reason it is out of scope / which ticket covers it].
- **[Feature / case]** — [reason].
```

### Minimum Out of Scope Checklist

| Item to Consider | Example |
|-----------------|---------|
| Related operations in other nodes | "Copying a file — handled by Duplicate File action." |
| API capabilities not exposed in the UI | "allowFileDiscovery: true — not exposed in current UI." |
| Batch / bulk operations | "Moving multiple files at once — single item only." |
| Reverse / undo operations | "Rollback — run Move File again to reverse." |
| Edge cases deferred to a later phase | "Partial range export — deferred to Phase 2." |
| Third-party dependencies out of scope | "PDF password protection — not supported by the API." |

---

## § 16 Full Ticket Skeleton (Copy-Paste Ready)

Use this skeleton for every new ticket. Replace all `[bracketed placeholders]`.

```markdown
# User Stories: [Platform] – [Action Name]
**Last updated:** YYYY-MM-DD
**Reference:** [API name] — [endpoint 1 (METHOD)], [endpoint 2 (METHOD)]
**Related Standard:** Product Standards & Ticket Guide v2.0
                      (§ 2 Validation, § 3 Error Messages, § 4 Execution)
**UI verified:** [Screenshot reference or "Pending UI confirmation"]
---
## Epic Summary
**Epic Name:** [Platform] - [Action Name]
**Goal:** [1–2 sentences. Who can do what and why.]
**Context:** [Technical approach — API endpoints, call sequence,
            key differences from similar actions.]
---
## User Stories
---
### Story 1: Connect account and select action
(see § 13 — copy-paste the fixed template here)
---
### Story 2: [Core action story title]
**Story:** As an automation workflow builder, I want [action],
            so that [outcome].
**Priority:** Must-have
**Acceptance Criteria:**
AC.01. [Title]
Given [pre-condition]
When [trigger]
Then [outcome]
And [additional outcome]

AC.02. [Title]
Given [pre-condition]
When [trigger]
Then [outcome]

**Edge Cases:**
**Notes:** [Optional]
---
### Story [N]: Handle authentication and permission errors
(see § 14 — copy-paste the fixed template here, remove unused ACs)
---
## Dependencies
**Between Stories:**
- Story [N] must complete before Story [M] can run.
- Story [N] (Error Handling) is a cross-cutting concern for all stories.
**External Dependencies:**
- **[Service] API** — [endpoint] ([method])
- **OAuth 2.0** — requires scope: [scope]
- **Connected Account** — requires [permission level] on [resource]
---
## Out of Scope
- **[Feature]** — [reason].
- **[Feature]** — [reason].
```

---

# PART C — JIRA WORKFLOW & TICKET OWNERSHIP

## § 17 Jira Workflow Overview

The table below defines every Jira status, its badge category, the role that owns it, their responsibilities, and where the ticket moves next.

| Status | Badge | Owner | Responsibilities | Transitions To |
|--------|-------|-------|-----------------|----------------|
| **NEW** | Gray | Product Owner (PO) | Create issue, assign priority and labels, move to REQ GATHER or TO DO | REQ GATHER / TO DO |
| **REQ GATHER** | Gray | Business Analyst (BA) | Gather requirements, write US & AC, align with PO, update ticket details | TO DO |
| **TO DO** | — | BA / PO | Confirm ticket meets Definition of Ready; ticket sits in sprint backlog awaiting dev pick-up | IN PROGRESS |
| **IN PROGRESS** | — | Developer (FE/BE) | Implement feature; update ticket daily; flag blockers immediately | READY TO REVIEW |
| **READY TO REVIEW** | — | Developer → Tech Lead | Developer marks PR ready and transitions ticket; Tech Lead is notified | IN REVIEW |
| **IN REVIEW** | — | Tech Lead / Senior Dev | Code review: check quality, logic, test coverage; approve or request changes | APPROVED / IN PROGRESS |
| **APPROVED** | — | Tech Lead | Code approved and merged; hand off to QC for testing | READY FOR TESTING |
| **READY FOR TESTING** | — | QC Lead | Prepare test cases; assign to QC; confirm build is deployed to test env | IN TEST |
| **IN TEST** | — | QC | Execute test cases; report bugs; move to REOPEN if fail, READY FOR RELEASE if pass | READY FOR RELEASE / REOPEN |
| **REOPEN** | — | BA (confirms) → Developer (fixes) | QC reports bug with evidence to BA. BA confirms it is a valid bug and triggers REOPEN. If BA rejects, ticket stays — no REOPEN. Developer receives the reopened ticket and fixes it. | IN PROGRESS |
| **READY FOR RELEASE** | — | Tech Lead / Team Lead | Coordinate deployment; confirm release notes; approve release window | DONE |
| **DONE** | — | Product Owner (PO) | Verify delivery meets acceptance criteria; close ticket; communicate to stakeholders | — |

> **Note:** The REOPEN status is an exception path, not a standard forward transition. When a ticket is reopened, the QC must attach a bug report (screenshot, steps to reproduce, expected vs actual) before transitioning.

---

## § 18 Swimlane Diagram

The diagram below shows which role owns each Jira status. Each horizontal row is a swimlane. Coloured cells indicate active ownership; grey cells indicate no ownership for that phase.

| Role / Lane | Discovery | Backlog Ready | Development | Code Review | QA Testing | Bug Confirm | Release |
|-------------|-----------|---------------|-------------|-------------|------------|-------------|---------|
| **Product Owner (PO)** | NEW: Create & triage, assign priority | — | — | — | — | — | DONE: Verify delivery & close ticket |
| **Business Analyst (BA)** | REQ GATHER: Gather & document requirements | TO DO: Confirm ticket is dev-ready | — | — | — | BUG CONFIRM: Review QC evidence. Bug → trigger REOPEN. Not bug → reject & note | — |
| **Developer (FE/BE)** | — | — | IN PROGRESS: Implement feature. READY TO REVIEW: Submit PR for review | — | — | REOPEN: BA confirmed bug → fix & re-submit (back to IN PROGRESS) | — |
| **Tech Lead / Team Lead** | — | — | — | IN REVIEW: Code review. APPROVED: Approve & merge PR | — | — | READY FOR RELEASE: Coordinate deployment |
| **QC / QC Lead** | — | — | — | — | READY FOR TESTING: Prepare test cases. IN TEST: Execute & verify | Bug found: Log evidence (screenshot + steps) | — |

### Legend

| Colour | Role / Lane |
|--------|-------------|
| Light Blue | Product Owner (PO) |
| Light Orange | Business Analyst (BA) |
| Light Green | Developer FE/BE |
| Light Pink | Tech Lead / Team Lead |
| Light Yellow | QC / QC Lead |

> **Note:** Bug Confirm is a mandatory gate before REOPEN. QC must log evidence (screenshot + steps to reproduce + expected vs actual) and report to BA. BA reviews and decides: confirmed bug → ticket is REOPENed and assigned back to Developer; not a bug → BA rejects with a comment explaining why, ticket stays.

---

## § 19 Ticket Ownership & Watch Rule

### 19.1 Ownership Principles

Every ticket must have a clear, accountable owner at every stage. Ownership transfers explicitly — not by assumption.

**Core principles:**

- One owner per ticket at any given status — shared ownership = no accountability
- The owner is responsible for keeping the ticket updated, not just completing the work
- When ownership transfers (e.g., from Dev to Tech Lead), the previous owner must comment with a handover note
- Blockers must be flagged in Jira within the same working day they are discovered
- Do not close a ticket without confirming the PO has reviewed it

### 19.2 Role Ownership Summary

| Role | Owns These Statuses | Accountable For |
|------|-------------------|----------------|
| Product Owner (PO) | NEW · DONE | Issue creation, priority assignment, final acceptance, ticket closure |
| Business Analyst (BA) | REQ GATHER · TO DO | Requirements completeness, Definition of Ready, US & AC quality |
| Developer (FE/BE) | IN PROGRESS · READY TO REVIEW · (REOPEN) | Implementation quality, daily status updates, PR submission, bug fixes |
| Tech Lead / Team Lead | IN REVIEW · APPROVED · READY FOR RELEASE | Code quality gate, merge decisions, deployment coordination |
| QC / QC Lead | READY FOR TESTING · IN TEST · (REOPEN trigger) | Test case coverage, bug reporting with evidence, release sign-off |

### 19.3 The "Watch" Rule — Stay Informed on Your Tickets

**Why this matters:**

- "I didn't know" is not a valid reason if you are the ticket owner and you were not watching it
- All official decisions and handover notes are recorded as Jira comments — not in Slack DMs or chat threads
- Watching ensures you get notified when someone moves your ticket, blocks it, or needs your input
- It creates a passive audit trail — who was watching = who was accountable

**How to watch a Jira issue:**

1. Open the issue in Jira
2. Click the eye icon next to the issue title — top-right area of the issue view
3. Confirm "Watching" is active — the icon will be filled/highlighted
4. To stop watching: click the same icon again

### Who Should Watch

| Role | Watch Rule |
|------|-----------|
| Ticket Creator (BA / PO) | **Must watch** |
| Current Status Owner | **Must watch** |
| Previous Owner | Should watch |
| Stakeholders (PO review) | Should watch |
| Referenced team members | Optional |

> **Note:** Slack and chat messages are NOT the official record for ticket decisions. If an important discussion or decision happens in Slack, the owner must summarise it as a Jira comment. The Jira issue is the single source of truth.

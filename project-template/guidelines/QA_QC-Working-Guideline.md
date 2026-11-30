## **QA/QC Working Guideline**

Goal: standardize QA/QC work so the team keeps quality, speed and transparency as it grows.

### Test Case Definition

Detailed test cases are managed centrally here: [2. Test Case](https://drive.google.com/drive/folders/1MPTdjSpXhmf9HQdA0hlcUEt6XYnMOQum)

**Test case writing standards**
- Clear and repeatable by someone else with the same result.
- One main objective per test case.
- Measurable steps; avoid vague words like "check correct".
- Specific expectations (UI, API code, DB, logs if relevant).
- Clearly identified test data (user ID, role, input data).

**Naming convention**
- Format: TC_<Node/Feature>_<Scenario>_<Expected>_ID
- Example: TC_AUTH_LOGIN_ValidCredential_LoginSuccess_01

**Required sections**
Test Case ID · Scenario · Pre-condition (optional) · Test Data (optional) · Steps · Actual Result · Expected Result · Severity · Type (Positive/Negative/Edge) · Automation Candidate (Yes/No + reason) · Owner

| Test Case ID | Scenario | Pre-condition | Test Data | Steps | Actual Result | Expect Result | Severity | Type | Status | Automation Candidate | Owner |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |

**Example template**: [Template test case](https://docs.google.com/spreadsheets/d/1BkqARgRfd12jp3lCIFrE_hxptI0eVzawnEENhnb--iM/edit?gid=0#gid=0)

**Coverage rule (Positive/Negative/Edge)**
- 100% of Acceptance Criteria (AC) have test cases.
- Each AC: at least 1 Positive + 1 Negative.
- Edge cases required for boundary, null/empty, max length, timeout, concurrency, permission.
- Flows need happy path + failure path + recovery path.

**Severity**

| Definition | Example |
| --- | --- |
| Blocker/Critical | Can't checkout/navigate/crash |
| Major | Main business logic wrong |
| Minor | UI wrong but flow not blocked |
| Trivial | Typo |

### Cross Review Process

**Test case review checklist**
- Linked to the correct requirement/Jira.
- Steps and Expected clear and re-runnable.
- Positive/Negative/Edge all present.
- Reasonable severity.
- Test data clear and preparable.
- Automation candidate marked.

**Automation script review checklist**
- Clear test name reflecting the business flow.
- Strong asserts, not just "Element Exists".
- No hard-coded sensitive data.
- Sensible retry/wait, no flakiness.
- Independent script, runs on CI.
- Logging/screenshot on failure.
- Test data cleanup.

### Automation Coverage Commitment

**Targets**
- Each sprint: automate at least 20–30% of new test cases for stable features.
- Each release: automate at least 60% of the regression suite's happy paths.

**Automation candidate criteria**
- Run repeatedly with success.
- Stable, few UI/business rule changes.
- High business risk if broken.
- Time-consuming manually.
- Data can be created/cleaned automatically.

**Setup & environment for automation tests**: [Git Setup & Clone Repository](https://docs.google.com/document/d/1_kGOqMOi_6vlK7__oZiqj9-raCB7PSMr8-OSVRecJh0/edit?tab=t.0#heading=h.jo0x2ufou2df)

### Bug Reporting and Jira Structure

Title: `[Environment][Feature/Function][Short Issue Summary]`

**E.g.:** Title: [STAG][Login] Password field accepts invalid characters.

**Description:** Password input field allows users to enter invalid characters without validation or restriction.

- Steps to reproduce
- Actual result
- Evidence: attachments, screenshots or videos
- Expected result
- Sprint / Parent / Epic
- Assign to the developer & report by @QA
- Note (nice to have, for explanation)

=> Always add data / payload so the dev can reproduce easily.

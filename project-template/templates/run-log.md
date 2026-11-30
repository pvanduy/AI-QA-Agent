# Run log — <KEY> / <tab or feature> — <scope>
Env: https://dev.a2zflow.ai (DEV) · Build: <vX.Y.Z> · Run: <YYYY-MM-DD> ICT · Account: <name>
Executor: agy (<model>) + Claude review · Sheet write: option <A/B>
Run folder: tickets/<KEY>/runs/<YYYY-MM-DD>_<scope>/

| TC | Status | Executor | Verified | Actual (short) | Evidence |
|---|---|---|---|---|---|
| TC_001 | PASSED | agy | auto | ... | evidence/TC_001_1.png |
| TC_002 | FAILED | agy | evidence | ... | evidence/TC_002_2.png |

Verified: auto = clean PASSED, no image opened · evidence = Claude viewed image · chrome = Claude reproduced · spot = spot-check.

**Totals:** X PASSED · X FAILED · X BLOCKED · X not executed
**Sheet write:** <n>/<N> verified · problems: <none / list>
**Test data created:** <list>
**Bug drafts:** see bug-drafts.md
**Needs TC review:** <list>

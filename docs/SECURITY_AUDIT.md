# Aftercompile audit baseline

Local report supplied by the project owner, scanner 0.9.4: 65 files read, one skipped, 63/194 rules evaluated, 36 findings (0 critical, 1 high, 2 medium, 33 low). These are review signals, not confirmed vulnerabilities. 131 rules were not verified. The last owner-reported regression baseline was 135 passing tests before remediation.

| Finding IDs | Disposition |
|---|---|
| AC-0001 | Local .env exists; .gitignore excludes it. The submission review covered reachable Git history. The owner must review local files and rotate any exposed credentials before public release. |
| AC-0002, AC-0006 | Router complexity/length: pending branch-coverage and maintainability review; do not change evidence gates just to reduce a metric. |
| AC-0003 | Confirmed silent socket exception; added diagnostic logging of exception type without credentials. Regression execution pending. |
| AC-0004–0005 | Potential unused imports; check public re-exports and callers before removal. |
| AC-0007–0016 | Function length review pending; archive prototype is excluded from Git, verify tracking separately. Function length alone is not a security vulnerability. |
| AC-0017 | CI now installs the cross-platform lock in a new virtual environment and exercises an isolated PostgreSQL service. Never use live provider credentials for untrusted CI runs. |
| AC-0018 | Wildcard SQL projection; pending caller and schema review, no measured performance defect established. |
| AC-0019–0035 | Direct manifest is unpinned; existing requirements-lock.txt pins resolved versions and README uses it. Clean Linux installation checked. This does not constitute an advisory review. |
| AC-0036 | Existing title retained; missing description added. Browser and rescan verification pending. |

Local audit outputs are ignored because they may contain sensitive evidence. Keep the original report outside the public repository. Repeat the same scanner version and comparable scope after regression tests. A decrease in findings alone does not establish security.

Outstanding evidence: secret history, dependency advisories, request/resource bounds, browser behavior, provider quota, and deployment isolation. The application remains localhost-only as described in SECURITY.md. No production-readiness claim.

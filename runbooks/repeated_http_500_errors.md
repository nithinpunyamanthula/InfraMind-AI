# Runbook: Repeated HTTP 500 Errors

**Incident Type:** HTTP 500 Errors  
**Severity Triggers:** Spike in 5xx responses, unhandled serializer/handler exceptions

## Diagnostic Checklist (Read-Only)
1. Group 500 responses by route, status, and exception traceback in application logs.
2. Check recent schema/config changes or malformed payloads triggering unhandled KeyError/TypeError.
3. Verify downstream cache/DB responses returned to web workers.

## Safe Remediation Options (Requires Human Approval)
- Deploy hotfix or roll back breaking commit affecting the failing endpoint.
- Add defensive payload validation and graceful 4xx/5xx error handling.

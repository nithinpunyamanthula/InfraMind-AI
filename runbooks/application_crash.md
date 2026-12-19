# Runbook: Application Crash

**Incident Type:** Application Crash  
**Severity Triggers:** ExitCode != 0, Segmentation fault, AccessViolation, unhandled panic

## Diagnostic Checklist (Read-Only)
1. Inspect recent crash stack traces, exit codes, and core dump / Windows Event Viewer logs.
2. Correlate crash timestamp with recent deployments, config changes, or OOM events.
3. Verify shared library/runtime dependencies and environment variables.

## Safe Remediation Options (Requires Human Approval)
- Roll back to the last known healthy release artifact.
- Fix null/unhandled exception paths and deploy patched build.
- Restart service under supervisor only after capturing diagnostic trace.

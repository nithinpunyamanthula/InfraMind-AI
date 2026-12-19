# Runbook: Service Unavailability

**Incident Type:** Service Unavailable  
**Severity Triggers:** HTTP 503, health probe failed, daemon stopped

## Diagnostic Checklist (Read-Only)
1. Check process/service state (`systemctl status` or Windows Service status) and port listeners.
2. Inspect startup logs for port conflicts, missing config, or dependency failures.
3. Verify load balancer target health checks and upstream backend registration.

## Safe Remediation Options (Requires Human Approval)
- Resolve underlying dependency or port conflict, then restart service with engineer approval.
- Drain unhealthy node from load balancer until health probe passes consistently.

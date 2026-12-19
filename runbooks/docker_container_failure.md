# Runbook: Docker Container Failure

**Incident Type:** Docker Container Failure  
**Severity Triggers:** CrashLoopBackOff, ExitCode 137 (OOMKilled), ExitCode 1, unhealthy probe

## Diagnostic Checklist (Read-Only)
1. Inspect container status and exit reason (`docker ps -a`, `docker inspect`, `docker logs --tail 200`).
2. Check if ExitCode 137 indicates cgroup memory limit hit vs ExitCode 139/1 application fault.
3. Verify mounted volume permissions, bridge network, and healthcheck command.

## Safe Remediation Options (Requires Human Approval)
- Adjust container memory limit or fix application memory usage if OOMKilled.
- Repair missing env config / volume mount and redeploy container cleanly.

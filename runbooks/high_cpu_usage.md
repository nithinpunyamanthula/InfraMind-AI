# Runbook: High CPU Usage

**Incident Type:** High CPU Usage  
**Severity Triggers:** Warning >= 75%, Critical >= 90%

## Diagnostic Checklist (Read-Only)
1. Identify top CPU-consuming PIDs (`top -b -n 1`, `ps -eo pid,ppid,cmd,%cpu,%mem --sort=-%cpu | head -n 15`, or Windows `Get-Process | Sort-Object CPU -Descending`).
2. Inspect application and supervisor logs for stuck worker loops, retry storms, or unscheduled compression/backup jobs.
3. Check whether CPU saturation correlates with an active deployment, cron job, or external traffic spike.

## Safe Remediation Options (Requires Human Approval)
- Pause or throttle runaway batch jobs / non-critical compression tasks (`nice`/`ionice` or job queue pause).
- Roll back faulty worker code introducing infinite loops or tight polling.
- Scale worker replicas horizontally or apply rate-limiting if caused by legitimate load.

## Escalation Criteria
- CPU >= 95% sustained for > 10 minutes with service health degradation.

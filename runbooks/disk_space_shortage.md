# Runbook: Disk Space Shortage

**Incident Type:** Disk Space Shortage  
**Severity Triggers:** Warning >= 80%, Critical >= 95%

## Diagnostic Checklist (Read-Only)
1. Check filesystem capacity (`df -h`) and inode usage (`df -i`).
2. Locate largest directories (`du -sh /var/log/* /var/lib/* /tmp/*`).
3. Check for unlinked open files held by running processes (`lsof +L1`) and failed `logrotate` locks.

## Safe Remediation Options (Requires Human Approval)
- Archive or compress rotated application logs older than retention policy.
- Clear stale `logrotate` lockfiles and temporary build artifacts after engineer verification.
- Expand volume size or move cold backups to object storage.

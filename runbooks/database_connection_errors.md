# Runbook: Database Connection Errors

**Incident Type:** Database Connection Failure  
**Severity Triggers:** Pool exhaustion, connection refused, operational timeout

## Diagnostic Checklist (Read-Only)
1. Verify PostgreSQL/SQLite health, active connection count vs `max_connections`, and `pgbouncer` pool saturation.
2. Check for long-running idle-in-transaction queries holding locks and connections.
3. Inspect network reachability on DB port (`5432`) and TLS/credential validity.

## Safe Remediation Options (Requires Human Approval)
- Terminate confirmed stuck idle-in-transaction sessions after DBA approval.
- Tune pool `pool_size` / `max_overflow` and ensure application code closes sessions cleanly.
- Scale PgBouncer or read replicas if legitimate concurrency grew.

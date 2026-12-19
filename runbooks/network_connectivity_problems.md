# Runbook: Network Connectivity Problems

**Incident Type:** Network Connectivity Problems  
**Severity Triggers:** Packet loss, DNS failure, connection reset, high socket timeouts

## Diagnostic Checklist (Read-Only)
1. Verify DNS resolution, routing table, and interface counters (`ip -s link`, `ss -s`).
2. Check firewall/security group rules and TLS certificate expiration.
3. Inspect TCP retransmission rate and interface saturation.

## Safe Remediation Options (Requires Human Approval)
- Fix misconfigured DNS/security group rule or renew expired TLS certificate.
- Route traffic via healthy availability zone or secondary link.

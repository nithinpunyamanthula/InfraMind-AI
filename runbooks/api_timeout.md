# Runbook: API Timeout

**Incident Type:** API Timeout  
**Severity Triggers:** Upstream timeout, HTTP 504, ReadTimeoutError

## Diagnostic Checklist (Read-Only)
1. Identify which upstream dependency or downstream endpoint exceeded timeout thresholds.
2. Inspect latency percentiles (p95/p99), DNS resolution, TLS handshake times, and circuit-breaker state.
3. Check downstream database or third-party API health.

## Safe Remediation Options (Requires Human Approval)
- Enable/verify circuit breaker and exponential backoff with jitter to prevent retry storms.
- Increase read timeouts only if downstream latency is legitimately bounded.
- Fail over or shed non-critical traffic while upstream recovers.

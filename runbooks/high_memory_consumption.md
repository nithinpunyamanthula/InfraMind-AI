# Runbook: High Memory Consumption & Memory Leak

**Incident Type:** Memory Exhaustion / Memory Leak  
**Severity Triggers:** Warning >= 75%, Critical >= 90%

## Diagnostic Checklist (Read-Only)
1. Inspect process RSS/heap consumption and compare against recent snapshots for monotonic upward drift.
2. Check kernel logs (`dmesg -T | grep -i oom`) and runtime GC/heap logs (`JavaScript heap out of memory`, `MemoryError`).
3. Verify cache eviction limits (Redis `maxmemory`, in-process LRU bounds, connection/buffer caches).

## Safe Remediation Options (Requires Human Approval)
- Capture heap dump/profile before restarting the leaking service.
- Perform a controlled graceful restart of the affected worker after draining traffic.
- Enforce bounded cache sizes and fix unclosed stream/object references in code.

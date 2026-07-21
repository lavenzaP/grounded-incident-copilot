# Container memory pressure and OOM termination

## Signals

- Kubernetes reports `OOMKilled`, exit code 137, or repeated container restarts.
- Resident memory rises across requests and does not return to baseline.
- Large payload, image, archive, or batch work precedes the failure.

## Immediate checks

- Compare working-set memory with the container request and limit before the restart.
- Identify the endpoint, job, or payload size that preceded the allocation spike.
- Check restart count and verify that readiness probes prevent traffic during recovery.
- Reduce concurrency or oversized batch input before raising the memory limit.

## Recovery notes

A higher limit can hide a leak. Capture a heap or allocation profile on a safe replica and confirm whether memory grows with traffic, payload size, or uptime.

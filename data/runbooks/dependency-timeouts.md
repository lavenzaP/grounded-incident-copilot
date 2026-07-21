# Upstream dependency timeout

## Signals

- Gateway or application logs contain `upstream timeout`, `deadline exceeded`, or repeated retries.
- P95 and P99 latency rise while local CPU and memory remain stable.
- Failures cluster around one dependency, region, or DNS target.

## Immediate checks

- Compare dependency latency and error rate with the caller's timeout budget.
- Verify DNS resolution, TLS negotiation, and network reachability from one affected instance.
- Check whether retries are multiplying load and disable nonessential retries if approved.
- Route to a healthy dependency or cached response only when the service runbook permits it.

## Recovery notes

Do not increase timeouts first. A longer timeout can consume worker capacity and widen the outage. Preserve request IDs and dependency response codes for the owning team.

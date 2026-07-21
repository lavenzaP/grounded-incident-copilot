# PostgreSQL connection pool exhaustion

## Signals

- Requests return 500 or 503 while database acquire time rises.
- Logs mention `pool exhausted`, `too many connections`, or `db acquire timeout`.
- Application latency increases before database CPU or query time changes.

## Immediate checks

- Compare active, idle, and waiting connections with the configured pool maximum.
- Check for slow transactions and code paths that fail to return a connection.
- Compare application replica count with the database connection limit.
- Reduce nonessential traffic before changing pool limits during an active incident.

## Recovery notes

Increasing the pool can move the bottleneck to PostgreSQL. Confirm database headroom first. Prefer cancelling leaked or long-idle transactions and restoring bounded traffic. Any connection-limit change requires an on-call engineer's approval.

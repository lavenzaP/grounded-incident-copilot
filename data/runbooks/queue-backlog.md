# Queue backlog and consumer lag

## Signals

- Queue depth, oldest-message age, or consumer lag increases continuously.
- Producers remain healthy while consumers time out, restart, or process slowly.
- Dead-letter volume or repeated delivery count rises.

## Immediate checks

- Compare publish rate, consume rate, and oldest-message age over the same window.
- Check consumer errors, partition ownership, and downstream dependency latency.
- Confirm whether one poison message is causing repeated retries.
- Scale consumers only after checking partition and downstream capacity limits.

## Recovery notes

Do not purge a queue during triage. Quarantine poison messages through the documented workflow and preserve message IDs for replay analysis.

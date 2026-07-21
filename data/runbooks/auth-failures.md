# Authentication and token validation failures

## Signals

- Requests return 401 or 403 after a deploy, key rotation, or clock change.
- Logs mention expired JWTs, unknown key IDs, invalid audience, or signature errors.
- One issuer, region, client, or service account is affected more than others.

## Immediate checks

- Compare token issuer, audience, expiry, and key ID with the service configuration.
- Verify system clock drift and the identity provider's current signing keys.
- Check whether a recent secret rotation reached every replica.
- Roll back an authentication configuration only through the approved change path.

## Recovery notes

Never paste complete tokens into an incident channel. Preserve only redacted headers, key IDs, timestamps, and request IDs. Treat unexplained authorization bypass or cross-tenant access as P1.

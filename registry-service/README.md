# LUMA Public Package Registry

Deployable Cloudflare Workers registry API. The service is intentionally not considered public until a maintainer provisions the Cloudflare resources, sets the secret, deploys it, and configures DNS.

## Architecture

- Workers: HTTPS API and validation.
- D1: publishers, package metadata, ownership, versions, dependencies and download counts.
- R2: immutable package archive objects.
- Publisher credentials: random bearer tokens stored only as SHA-256 hashes in D1.
- Archives: 50 MiB compressed limit; SHA-256 calculated by the registry; immutable name/version pairs.

## Endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | /health | Health check |
| GET | /api/v1/search?q=... | Search package metadata |
| GET | /api/v1/packages/:name | Package and version metadata |
| GET | /index/:name.json | LPM-compatible metadata route |
| GET | /packages/:name/:version.tar.gz | Immutable archive download |
| GET | /api/v1/whoami | Verify publisher token |
| GET | /api/v1/owners?package=... | Package owners |
| POST | /api/v1/publish | Publish a version |

Public reads require no token. Publishing, identity and owner queries require a publisher bearer token.

## Provision

1. Install Node.js 20+ and Wrangler: `npm install -g wrangler`.
2. Create a D1 database and an R2 bucket:
   `npx wrangler d1 create luma-registry`
   `npx wrangler r2 bucket create luma-packages`
3. Put the returned D1 database ID into `wrangler.toml`.
4. Apply schema: `npx wrangler d1 migrations apply luma-registry --remote`.
5. Set a high-entropy bootstrap secret: `npx wrangler secret put REGISTRY_ADMIN_TOKEN`.
6. Deploy: `npx wrangler deploy`.
7. Configure the chosen registry hostname and TLS/DNS in Cloudflare.

## Bootstrap publishers

Publisher rows contain a hash, never a plaintext token. Generate a high-entropy token offline, calculate its SHA-256, then insert the publisher row through an authenticated operator workflow or a one-time secure provisioning script. Never place the token in source control or D1 plaintext. The publisher's username must be unique. This initial phase intentionally does not expose a public self-service account-registration endpoint.

Example hash generation (do not use this sample as a credential):

```sh
python -c "import hashlib; print(hashlib.sha256(input('Token: ').encode()).hexdigest())"
```

Then use Wrangler D1 execute with a secure shell prompt/parameterized script to insert `username`, `token_hash` and `created_at`. Avoid shell history for real secrets.

## Security and operational limitations

- The service validates metadata, gzip framing, request size, publisher identity, ownership and immutable versions. It does not yet inspect the tar member table server-side; clients independently reject traversal, links, special files, duplicates and oversized extraction. Add server-side archive scanning before accepting anonymous community publishing.
- No self-service publisher registration, password reset, token rotation UI, malware scanning, moderation queue, abuse automation, signatures or transparency log yet.
- D1 and R2 operations are not a distributed transaction. An orphaned R2 object may remain if metadata insertion fails; a repair/garbage-collection task is needed.
- Package code is executable when imported. Hashes prove integrity, not trustworthiness. LPM never runs install hooks.
- Apply edge rate limiting/WAF rules before public launch. Monitor Worker errors, D1 storage, R2 bandwidth and abuse reports.
- The API is deployable but has not been deployed from this repository; no public registry availability is claimed.

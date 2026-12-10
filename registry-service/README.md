# LUMA Public Package Registry

Deployable Cloudflare Workers registry API. The service is intentionally not considered public until a maintainer provisions the Cloudflare resources, sets the secret, deploys it, and configures DNS.

## Architecture

- Workers: HTTPS API and validation.
- D1: publishers, package metadata, ownership, versions, dependencies and download counts.
- R2: immutable package archive objects.
- Publisher credentials: random 256-bit bearer tokens stored only as SHA-256 hashes in D1.
- Archives: 50 MiB compressed limit; SHA-256 calculated by the registry; immutable name/version pairs.

## Endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | /health | Health check |
| GET | /api/v1/search?q=... | Search package metadata |
| GET | /api/v1/packages/:name | Package and version metadata |
| GET | /index/:name.json | LPM-compatible metadata route |
| GET | /index/search.json?query=... | LPM-compatible search route |
| GET | /packages/:name/:version.tar.gz | Immutable archive download |
| GET | /api/v1/whoami | Verify publisher token |
| GET | /api/v1/owners?package=... | Package owners |
| POST | /api/v1/admin/publishers | Operator creates publisher and one-time token |
| POST | /api/v1/publish | Publish a version |

Public reads require no token. Publishing, identity and owner queries require a publisher bearer token.

## Provision

1. Install Node.js 20+ and Wrangler: npm install.
2. Create a D1 database and an R2 bucket:
   - npx wrangler d1 create luma-registry
   - npx wrangler r2 bucket create luma-packages
3. Put the returned D1 database ID into wrangler.toml.
4. Apply schema: npm run db:remote.
5. Set a high-entropy administrator secret: npx wrangler secret put REGISTRY_ADMIN_TOKEN.
6. Deploy: npm run deploy.
7. Configure the chosen registry hostname and TLS/DNS in Cloudflare.

Run npm run dev for a local Worker. The local D1/R2 bindings are managed by Wrangler. npm run typecheck validates the Worker TypeScript.

## Create publisher accounts

Call the operator endpoint with the administrator secret. It generates a random 256-bit token, stores only its SHA-256 hash, and returns the plaintext token exactly once:

~~~sh
curl -X POST "https://YOUR-REGISTRY/api/v1/admin/publishers" \
  -H "Authorization: Bearer $REGISTRY_ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"username":"publisher-name"}'
~~~

Store the returned token in a password manager and give it to the publisher through a secure channel. The publisher runs lpm login and pastes it at the hidden prompt. Never put tokens in source control, manifests, URLs or shell history. Revoke a publisher by setting publishers.revoked_at in D1; a dedicated token rotation/revocation API is future work.

## Security and operational limitations

- The service validates metadata, gzip framing, request size, publisher identity, ownership and immutable versions. It does not yet inspect every tar member server-side; clients independently reject traversal, links, special files, duplicates and oversized extraction. Add server-side archive scanning before accepting anonymous community publishing.
- No self-service publisher registration, password reset, token rotation UI, malware scanning, moderation queue, abuse automation, signatures or transparency log yet.
- D1 and R2 operations are not a distributed transaction. An orphaned R2 object may remain if metadata insertion fails; a repair/garbage-collection task is needed.
- Package code is executable when imported. Hashes establish integrity, not trustworthiness. LPM never runs install hooks.
- Apply Cloudflare rate limiting/WAF rules before public launch. Monitor Worker errors, D1 storage, R2 bandwidth and abuse reports.
- The API is deployable but has not been deployed from this repository; no public registry availability is claimed.

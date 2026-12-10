# Deployment

Build from the project root:

    luma web build
    luma web start --host 0.0.0.0 --port 3000

The build validates the entry program and routes, then copies the manifest, LUMA source and public assets into dist/ and writes .luma-build.json. It is a deployable source/runtime bundle, not ahead-of-time compiled machine code; the target environment must have the same or a compatible LUMA 0.5.x runtime installed.

Run the server behind a TLS-terminating reverse proxy or a managed application platform. Configure process restarts, persistent storage for SQLite, backups, logs, health checks and network access controls. Do not expose the development server directly to the public internet.

The built-in server is a useful foundation, not a hardened high-scale production gateway. It has no built-in authentication system, rate limiter, multipart upload parser, distributed session store, database migration runner or automatic HTTPS.
